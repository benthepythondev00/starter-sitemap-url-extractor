---
name: sitemap-url-extractor-starter
description: Extract URLs from XML sitemaps and sitemap indexes with the Sitemap URL Extractor Apify Actor. Returns one structured row per URL with url, lastmod, changefreq, priority, source_sitemap and starter fields (host, path, path_depth, url_length, has_lastmod, lastmod_year, records_returned, unique_urls, unique_hosts, unique_source_sitemaps, with_lastmod, latest_lastmod). Use for sitemap URL exports, SEO audits, crawl seed lists, migration URL inventories and XML sitemap parsing in Python or Node.js. No account on the target site needed.
---

# Sitemap URL Extractor Starter

## What this skill does

This skill runs the public [Sitemap URL Extractor - XML Sitemap Scraper Apify Actor](https://apify.com/benthepythondev/sitemap-url-extractor) and returns one structured row per URL found in the XML sitemaps you pass. Each row carries `url`, `lastmod`, `changefreq`, `priority`, `source_sitemap` and starter fields for host, path depth, URL length, lastmod year and run summary counts. The Actor follows nested sitemap indexes when `includeNested` is true. Only a free Apify token is needed.

Use it when a task asks for an XML sitemap URL export, a crawl seed list, a sitemap-to-CSV conversion, a migration URL inventory or a scheduled sitemap pull. It does not discover sitemaps from robots.txt, unpack `.xml.gz` files, parse plain-text sitemaps, crawl pages or check HTTP status codes.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --max-urls 10 --csv urls.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~sitemap-url-extractor/run-sync-get-dataset-items?maxTotalChargeUsd=0.00305&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"sitemapUrls":["https://apify.com/sitemap.xml"],"includeNested":true,"maxUrls":3}'
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `sitemapUrls` | array of strings | XML sitemap or sitemap index URLs; starter accepts up to 20 and defaults to `["https://apify.com/sitemap.xml"]` |
| `includeNested` | boolean | Follow sitemap indexes and read nested sitemap files (default `true`) |
| `maxUrls` | integer | 1 to 100000 URL rows (Actor default 1000, prefill 100; starter default 10) |

## Output fields

| Field | Meaning |
| --- | --- |
| `url` | Page or asset URL listed in the sitemap |
| `lastmod`, `changefreq`, `priority` | Optional sitemap fields; `null` when the site does not publish them |
| `source_sitemap` | The sitemap file that contained the URL |
| `host`, `path`, `path_depth`, `url_length` | URL breakdown from the starter |
| `has_lastmod`, `lastmod_year` | Lastmod presence and first four-digit year, or `null` |
| `records_returned`, `unique_urls`, `unique_hosts`, `unique_source_sitemaps`, `with_lastmod`, `latest_lastmod` | Run summary counts repeated on every row |

## Cost rule

The Free Apify plan charges $0.001 per result ($1.00 per 1,000 results) plus a $0.00005 Actor Start event. Gold plans pay $0.0008 per result ($0.80 per 1,000) and $0.00004 per start event. Pass `maxTotalChargeUsd` (the starter computes the worst case from `maxUrls`), inspect the request with `--dry-run` before spending, and use `memory=512` so the start event is charged once.

## Limits

The Actor expects XML sitemaps. It does not read `robots.txt`, does not unpack `.xml.gz`, does not parse text sitemaps and does not crawl pages. A sitemap URL that returns HTML or invalid XML logs a warning and is skipped. Use `source_sitemap` to see which sitemap file produced each row when auditing locale duplicates or sitemap sections.

## Files

- `python/fetch_sitemap_urls.py` and `node/fetch_sitemap_urls.mjs`: zero-dependency CLIs with `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and output from public run `p94IQFD88hAvzzuL9`
- `docs/starter-research.md`: live pricing, adjacent listings and source notes
- `llms.txt`: compact repository map
