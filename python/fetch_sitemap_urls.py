#!/usr/bin/env python3
"""Zero-dependency CLI starter for the Sitemap URL Extractor Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --max-urls 10
    python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --csv urls.csv
    python3 python/fetch_sitemap_urls.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~sitemap-url-extractor"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/sitemap-url-extractor"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_SITEMAP_URLS = ["https://apify.com/sitemap.xml"]
MAX_URLS_LIMIT = 100000
MAX_TARGETS = 20
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.001
DEFAULT_MEMORY_MB = 512

CSV_COLUMNS = [
    "url",
    "lastmod",
    "changefreq",
    "priority",
    "source_sitemap",
    "host",
    "path",
    "path_depth",
    "url_length",
    "has_lastmod",
    "lastmod_year",
    "records_returned",
    "unique_urls",
    "unique_hosts",
    "unique_source_sitemaps",
    "with_lastmod",
    "latest_lastmod",
]


def _clean_sitemap_urls(values: Optional[List[str]]) -> List[str]:
    out: List[str] = []
    for raw in values or []:
        text = str(raw or "").strip()
        if not text:
            continue
        parsed = urlparse(text)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("sitemap URLs must be absolute http or https URLs")
        if text not in out:
            out.append(text)
    if len(out) > MAX_TARGETS:
        raise ValueError(f"at most {MAX_TARGETS} sitemap URLs are accepted")
    return out or list(DEFAULT_SITEMAP_URLS)


def build_input(
    sitemap_urls: Optional[List[str]] = None,
    include_nested: bool = True,
    max_urls: int = 10,
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    clean_urls = _clean_sitemap_urls(sitemap_urls)
    try:
        max_int = int(max_urls)
    except (TypeError, ValueError):
        max_int = 10
    return {
        "sitemapUrls": clean_urls,
        "includeNested": bool(include_nested),
        "maxUrls": max(1, min(MAX_URLS_LIMIT, max_int)),
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed URL."""
    results = max(0, int(actor_input.get("maxUrls", 0) or 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + results * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _url_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    url = str(row.get("url") or "").strip()
    parsed = urlparse(url)
    host = parsed.hostname.lower() if parsed.hostname else None
    path = (parsed.path or "/") if host else None
    path_depth = len([part for part in path.split("/") if part]) if host and path else None
    lastmod = row.get("lastmod")
    lastmod_text = str(lastmod).strip() if lastmod is not None else ""
    year = re.search(r"(\d{4})", lastmod_text)
    return {
        "host": host,
        "path": path,
        "path_depth": path_depth,
        "url_length": len(url),
        "has_lastmod": bool(lastmod_text),
        "lastmod_year": int(year.group(1)) if year else None,
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    urls = {str(row.get("url") or "").strip() for row in rows if str(row.get("url") or "").strip()}
    hosts = {str(row.get("host")).strip() for row in rows if row.get("host")}
    sitemaps = {
        str(row.get("source_sitemap") or "").strip()
        for row in rows
        if str(row.get("source_sitemap") or "").strip()
    }
    lastmods = [str(row.get("lastmod")).strip() for row in rows if row.get("has_lastmod")]
    return {
        "records_returned": len(rows),
        "unique_urls": len(urls),
        "unique_hosts": len(hosts),
        "unique_source_sitemaps": len(sitemaps),
        "with_lastmod": len(lastmods),
        "latest_lastmod": max(lastmods) if lastmods else None,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add URL and run summary fields for audits and spreadsheets."""
    normalized = [dict(row, **_url_fields(row)) for row in rows if isinstance(row, dict)]
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return normalize_rows([row])[0]


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {column: row.get(column) for column in CSV_COLUMNS}


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(max_charge_usd=max_charge_usd, timeout_secs=timeout_secs, memory_mb=memory_mb)
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-sitemap-url-extractor/1.0",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 sitemap URL rows returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} sitemap URL(s) across {stats['unique_hosts']} host(s) "
        f"from {stats['unique_source_sitemaps']} sitemap file(s), "
        f"{stats['with_lastmod']} with lastmod"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract URLs from XML sitemaps with the Sitemap URL Extractor Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--sitemap-url",
        action="append",
        help="XML sitemap or sitemap index URL; comma separated or repeated (default: https://apify.com/sitemap.xml)",
    )
    parser.add_argument(
        "--no-nested",
        dest="include_nested",
        action="store_false",
        default=True,
        help="Read only the sitemap files given and do not follow sitemap indexes",
    )
    parser.add_argument("--max-urls", type=int, default=10, help="Maximum URL rows, 1-100000 (default 10)")
    parser.add_argument("--max-charge", type=float, default=None, help="Apify maxTotalChargeUsd cap; defaults to the computed worst case")
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument("--memory", type=int, default=DEFAULT_MEMORY_MB, help="Apify run memory in MB (default 512)")
    parser.add_argument("--token", default=None, help="Apify token (default: APIFY_TOKEN environment variable)")
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument("--dry-run", action="store_true", help="Print the request without calling Apify")
    return parser.parse_args(argv)


def _split(values: Optional[List[str]]) -> List[str]:
    out: List[str] = []
    for value in values or []:
        for part in str(value).split(","):
            part = part.strip()
            if part:
                out.append(part)
    return out


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < 128:
        print("Input error: --memory must be at least 128", file=sys.stderr)
        return 2
    try:
        payload = build_input(
            sitemap_urls=_split(args.sitemap_url),
            include_nested=args.include_nested,
            max_urls=args.max_urls,
        )
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if cap <= 0:
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(json.dumps({
            "url": url,
            "input": payload,
            "max_total_charge_usd": cap,
            "estimated_max_charge_usd": computed_cap,
        }, indent=2))
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.", file=sys.stderr)
        return 2
    try:
        rows = fetch(payload, token, max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
