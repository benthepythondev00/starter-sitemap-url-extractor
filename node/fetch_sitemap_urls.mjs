#!/usr/bin/env node
// Zero-dependency Node.js 18+ CLI starter for the Sitemap URL Extractor Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/fetch_sitemap_urls.mjs --sitemap-url https://apify.com/sitemap.xml --max-urls 10
//   node node/fetch_sitemap_urls.mjs --sitemap-url https://apify.com/sitemap.xml --csv urls.csv
//   node node/fetch_sitemap_urls.mjs --dry-run

import { writeFile } from "node:fs/promises";

const ACTOR_ID = "benthepythondev~sitemap-url-extractor";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/sitemap-url-extractor";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const DEFAULT_SITEMAP_URLS = ["https://apify.com/sitemap.xml"];
const MAX_URLS_LIMIT = 100000;
const MAX_TARGETS = 20;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.001;
const DEFAULT_MEMORY_MB = 512;

export const CSV_COLUMNS = [
  "url", "lastmod", "changefreq", "priority", "source_sitemap",
  "host", "path", "path_depth", "url_length", "has_lastmod", "lastmod_year",
  "records_returned", "unique_urls", "unique_hosts", "unique_source_sitemaps",
  "with_lastmod", "latest_lastmod",
];

function cleanSitemapUrls(values = []) {
  const out = [];
  for (const raw of values ?? []) {
    const text = String(raw ?? "").trim();
    if (!text) continue;
    let parsed;
    try {
      parsed = new URL(text);
    } catch {
      throw new Error("sitemap URLs must be absolute http or https URLs");
    }
    if (!["http:", "https:"].includes(parsed.protocol) || !parsed.hostname) {
      throw new Error("sitemap URLs must be absolute http or https URLs");
    }
    if (!out.includes(text)) out.push(text);
  }
  if (out.length > MAX_TARGETS) throw new Error(`at most ${MAX_TARGETS} sitemap URLs are accepted`);
  return out.length > 0 ? out : [...DEFAULT_SITEMAP_URLS];
}

export function buildInput({ sitemapUrls = [], includeNested = true, maxUrls = 10 } = {}) {
  const cleanUrls = cleanSitemapUrls(sitemapUrls);
  let maxInt = Math.trunc(Number(maxUrls));
  if (!Number.isFinite(maxInt)) maxInt = 10;
  return {
    sitemapUrls: cleanUrls,
    includeNested: Boolean(includeNested),
    maxUrls: Math.max(1, Math.min(MAX_URLS_LIMIT, maxInt)),
  };
}

export function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const results = Math.max(0, Math.trunc(Number(actorInput.maxUrls ?? 0) || 0));
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Math.round((startEvents * START_EVENT_USD + results * RESULT_EVENT_USD) * 1e6) / 1e6;
}

export function buildRunUrl({ maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null && maxChargeUsd !== undefined) {
    params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  }
  if (timeoutSecs !== null && timeoutSecs !== undefined) {
    params.set("timeout", String(Math.trunc(timeoutSecs)));
  }
  if (memoryMb !== null && memoryMb !== undefined) {
    params.set("memory", String(Math.trunc(memoryMb)));
  }
  const query = params.toString();
  return `${API_BASE}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function urlFields(row) {
  const url = String(row?.url ?? "").trim();
  let parsed = null;
  try {
    parsed = new URL(url);
  } catch {
    parsed = null;
  }
  const host = parsed && parsed.hostname ? parsed.hostname.toLowerCase() : null;
  const path = host ? (parsed.pathname || "/") : null;
  const pathDepth = host && path ? path.split("/").filter(Boolean).length : null;
  const lastmod = row?.lastmod;
  const lastmodText = lastmod !== null && lastmod !== undefined ? String(lastmod).trim() : "";
  const year = lastmodText.match(/(\d{4})/);
  return {
    host,
    path,
    path_depth: pathDepth,
    url_length: url.length,
    has_lastmod: Boolean(lastmodText),
    lastmod_year: year ? Number(year[1]) : null,
  };
}

export function runStats(rows = []) {
  const urls = new Set(rows.map((row) => String(row?.url ?? "").trim()).filter(Boolean));
  const hosts = new Set(rows.map((row) => String(row?.host ?? "").trim()).filter(Boolean));
  const sitemaps = new Set(rows.map((row) => String(row?.source_sitemap ?? "").trim()).filter(Boolean));
  const lastmods = rows
    .filter((row) => row?.has_lastmod)
    .map((row) => String(row?.lastmod ?? "").trim());
  lastmods.sort();
  return {
    records_returned: rows.length,
    unique_urls: urls.size,
    unique_hosts: hosts.size,
    unique_source_sitemaps: sitemaps.size,
    with_lastmod: lastmods.length,
    latest_lastmod: lastmods.length > 0 ? lastmods[lastmods.length - 1] : null,
  };
}

export function normalizeRows(rows = []) {
  const normalized = rows
    .filter((row) => row && typeof row === "object")
    .map((row) => ({ ...row, ...urlFields(row) }));
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

export function normalizeRow(row) {
  return normalizeRows([row])[0];
}

export function flattenRow(row) {
  const flat = {};
  for (const column of CSV_COLUMNS) flat[column] = row?.[column] ?? null;
  return flat;
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function toCsv(rows) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    const flat = flattenRow(row);
    lines.push(CSV_COLUMNS.map((column) => csvCell(flat[column])).join(","));
  }
  return `${lines.join("\n")}\n`;
}

export async function fetchRows(actorInput, token, { maxChargeUsd = null, timeoutSecs = null, memoryMb = null } = {}) {
  const url = buildRunUrl({ maxChargeUsd, timeoutSecs, memoryMb });
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      "User-Agent": "starter-sitemap-url-extractor/1.0",
    },
    body: JSON.stringify(actorInput),
  });
  if (!response.ok) {
    const detail = (await response.text()).slice(0, 500);
    throw new Error(`Apify API returned HTTP ${response.status}: ${detail}`);
  }
  const payload = await response.json();
  if (!Array.isArray(payload)) throw new Error(`Unexpected response from the Apify API: ${JSON.stringify(payload).slice(0, 500)}`);
  return payload;
}

export function summarize(rows) {
  if (rows.length === 0) return "0 sitemap URL rows returned";
  const stats = runStats(rows);
  return `${stats.records_returned} sitemap URL(s) across ${stats.unique_hosts} host(s) from ${stats.unique_source_sitemaps} sitemap file(s), ${stats.with_lastmod} with lastmod`;
}

function parseArgs(argv) {
  const args = {
    sitemapUrl: [], includeNested: true, maxUrls: 10,
    maxCharge: null, timeout: null, memory: DEFAULT_MEMORY_MB, token: null,
    output: null, csv: null, dryRun: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    const next = () => {
      if (i + 1 >= argv.length) throw new Error(`Missing value for ${flag}`);
      i += 1;
      return argv[i];
    };
    switch (flag) {
      case "--sitemap-url": args.sitemapUrl.push(next()); break;
      case "--no-nested": args.includeNested = false; break;
      case "--include-nested": args.includeNested = true; break;
      case "--max-urls": args.maxUrls = Number(next()); break;
      case "--max-charge": args.maxCharge = Number(next()); break;
      case "--timeout": args.timeout = Number(next()); break;
      case "--memory": args.memory = Number(next()); break;
      case "--token": args.token = next(); break;
      case "--output": args.output = next(); break;
      case "--csv": args.csv = next(); break;
      case "--dry-run": args.dryRun = true; break;
      case "--help":
      case "-h": args.help = true; break;
      default: throw new Error(`Unknown option: ${flag}`);
    }
  }
  return args;
}

const HELP = `Extract URLs from XML sitemaps with the Sitemap URL Extractor Apify Actor.

Options:
  --sitemap-url <url>   XML sitemap or sitemap index URL (repeatable or comma separated; default https://apify.com/sitemap.xml)
  --no-nested           Read only the sitemap files given; do not follow sitemap indexes
  --include-nested      Follow sitemap indexes (default)
  --max-urls <n>        Maximum URL rows, 1-100000 (default 10)
  --max-charge <usd>    Apify maxTotalChargeUsd cap; defaults to the computed worst case
  --timeout <secs>      Apify run timeout
  --memory <mb>         Apify memory in MB (default 512)
  --token <token>       Apify token (default APIFY_TOKEN environment variable)
  --output <file>       Write full JSON rows to a file
  --csv <file>          Write a flat CSV to a file
  --dry-run             Print the request without calling Apify

Actor page: ${PRODUCT_URL}
`;

function split(values) {
  const out = [];
  for (const value of values ?? []) {
    for (const part of String(value).split(",")) {
      const trimmed = part.trim();
      if (trimmed) out.push(trimmed);
    }
  }
  return out;
}

export async function main(argv = process.argv.slice(2)) {
  let args;
  try {
    args = parseArgs(argv);
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  if (args.help) {
    console.log(HELP);
    return 0;
  }
  if (!Number.isFinite(args.memory) || args.memory < 128) {
    console.error("Input error: --memory must be at least 128");
    return 2;
  }
  let payload;
  try {
    payload = buildInput({
      sitemapUrls: split(args.sitemapUrl),
      includeNested: args.includeNested,
      maxUrls: Number.isFinite(args.maxUrls) ? args.maxUrls : 10,
    });
  } catch (error) {
    console.error(`Input error: ${error.message}`);
    return 2;
  }
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!Number.isFinite(cap) || cap <= 0) {
    console.error("Input error: --max-charge must be greater than 0");
    return 2;
  }
  const url = buildRunUrl({ maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory });
  if (args.dryRun) {
    console.log(JSON.stringify({
      url, input: payload,
      max_total_charge_usd: cap, estimated_max_charge_usd: computedCap,
    }, null, 2));
    return 0;
  }
  const token = args.token ?? process.env.APIFY_TOKEN ?? "";
  if (!token) {
    console.error(`Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`);
    return 2;
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, {
      maxChargeUsd: cap, timeoutSecs: args.timeout, memoryMb: args.memory,
    });
  } catch (error) {
    console.error(error.message);
    return 1;
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    await writeFile(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csv) {
    await writeFile(args.csv, toCsv(normalized), "utf8");
  }
  if (args.output || args.csv) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csv) console.error(`CSV: ${args.csv}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
  return 0;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().then((code) => process.exit(code));
}
