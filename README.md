# Sitemap URL Extractor Starter: Python and Node.js CLI for XML Sitemaps

Run the [Sitemap URL Extractor - XML Sitemap Scraper Apify Actor](https://apify.com/benthepythondev/sitemap-url-extractor) from a terminal with zero third-party dependencies. Pass one or more XML sitemap or sitemap index URLs and get one structured row per page URL: `url`, `lastmod`, `changefreq`, `priority` and the `source_sitemap` file that contained it. Python 3.9+ and Node.js 18+ clients share the same flags.

The Actor follows nested sitemap indexes when `includeNested` is true, resolves relative `<loc>` values against the final sitemap URL and stops at `maxUrls`. This starter handles the Apify API request, input validation, worst-case spending cap, dry-run preview, JSON output and flat CSV export. You need a free Apify API token. No account on the target site, login or browser is required.

Last verified: December 16, 2026.

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Extract URLs from a sitemap with Python:

```bash
python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --max-urls 10
```

4. Or run the same query with Node.js 18+:

```bash
node node/fetch_sitemap_urls.mjs --sitemap-url https://apify.com/sitemap.xml --max-urls 10
```

Both commands print a JSON array of URL rows. Add `--csv urls.csv` for a spreadsheet file, or `--output urls.json` to save the rows.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~sitemap-url-extractor/run-sync-get-dataset-items?maxTotalChargeUsd=0.00305&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"sitemapUrls":["https://apify.com/sitemap.xml"],"includeNested":true,"maxUrls":3}'
```

## What is included

| File | Purpose |
| --- | --- |
| `python/fetch_sitemap_urls.py` | Zero-dependency Python CLI for `run-sync-get-dataset-items`, with JSON and CSV output |
| `node/fetch_sitemap_urls.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags |
| `examples/sample-input.json` | Ready input for the Apify sitemap with 3 rows |
| `examples/sample-output.json` | Three real rows from public actor run `p94IQFD88hAvzzuL9` on December 16, 2026 (dataset `c9m3bYmSNcEefNZpP`), plus starter fields |
| `tests/test_starter.py` | Unit tests for input mapping, URL fields, run summary, CSV output and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, source behavior and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live actor identity, per-plan pricing and sample run snapshot |
| `skills/sitemap-url-extractor-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Sitemap URL | `--sitemap-url https://example.com/sitemap.xml` | `--sitemap-url https://example.com/sitemap.xml` | XML sitemap or sitemap index URL. Comma separated or repeated, maximum 20. Default: `https://apify.com/sitemap.xml`. |
| Follow indexes | `--no-nested` | `--no-nested` | Set `includeNested` to false and read only the sitemap files you pass. Nested indexes are followed by default. |
| Max URLs | `--max-urls 10` | `--max-urls 10` | Maximum URL rows, 1 to 100000 (default: 10). |
| Spending cap | `--max-charge 0.05` | `--max-charge 0.05` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxUrls` and memory. |
| Timeout | `--timeout 120` | `--timeout 120` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB (default: 512, keeps `apify-actor-start` at one event). |
| JSON file | `--output urls.json` | `--output urls.json` | Write full rows to a file. |
| CSV file | `--csv urls.csv` | `--csv urls.csv` | Write the flat URL table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Extract URLs from two sitemaps and save a CSV
python3 python/fetch_sitemap_urls.py \
  --sitemap-url https://example.com/sitemap.xml,https://example.com/blog-sitemap.xml \
  --max-urls 500 --csv example-urls.csv

# Read only the index file itself, without following nested sitemaps
node node/fetch_sitemap_urls.mjs --sitemap-url https://example.com/sitemap_index.xml --no-nested --max-urls 20

# Inspect the request and spending cap before running
python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --max-urls 3 --dry-run
```

## Output and derived fields

Every row keeps the Actor fields: `url`, `lastmod`, `changefreq`, `priority` and `source_sitemap`.

The starter adds URL and run summary fields that make a sitemap export easier to audit, filter and load into a spreadsheet or warehouse:

| Field | Meaning |
| --- | --- |
| `host` | Lowercased hostname from `url`, or `null` when `url` is not a valid absolute URL |
| `path` | URL path, `/` for the root, or `null` when `url` is invalid |
| `path_depth` | Number of non-empty path segments, `0` for the root, or `null` when `url` is invalid |
| `url_length` | Character length of `url` |
| `has_lastmod` | True when `lastmod` is non-empty |
| `lastmod_year` | First four-digit year in `lastmod`, or `null` when missing |
| `records_returned` | Number of URL rows in the run |
| `unique_urls` | Number of distinct non-empty URLs in the run |
| `unique_hosts` | Number of distinct hostnames in the run |
| `unique_source_sitemaps` | Number of distinct `source_sitemap` files in the run |
| `with_lastmod` | Number of rows with a non-empty `lastmod` |
| `latest_lastmod` | Last `lastmod` string in sorted order across the run, or `null` when none is present |

`lastmod`, `changefreq` and `priority` are optional in the sitemap protocol. The live sample from `https://apify.com/sitemap.xml` only publishes `<loc>` values, so those three fields are `null` in `examples/sample-output.json`; the starter keeps them `null` instead of inventing dates or priorities.

## Cost formula

The Actor is priced per event with no monthly fee. On the Apify Free plan, each run costs `$0.00005` for `apify-actor-start` (one event per GB of memory, minimum one) plus `$0.001` per dataset row. The starter requests `memory=512` so the start event is charged once and sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxUrls * $0.001`. For `maxUrls=3` that cap is `$0.00305`; for `maxUrls=10` it is `$0.01005`. Paid Apify plans reduce the per-row price to `$0.0008` on Gold ($0.80 per 1,000) and the start event to `$0.00004`. The `maxUrls` cap also stops the Actor from reading more nested sitemap files than needed.

## What the Actor does, and what it does not do

The Actor fetches the sitemap XML URLs you pass, follows `<sitemapindex>` entries when `includeNested` is true and pushes one row per `<url>` entry in a `<urlset>`. It logs a warning and continues with the next sitemap when a file returns HTML, fails to load or is not valid XML.

It does not discover sitemap URLs from `robots.txt`, unpack `.xml.gz` files, parse plain-text sitemaps, crawl pages or check HTTP status codes. Pass every sitemap URL you want to read in `sitemapUrls`. For a status audit, use this Actor as the URL discovery step and pass the rows into a crawler or status checker.

## Who is this for?

SEO engineers exporting a site's declared URL inventory, migration teams comparing old and new sitemap URL sets, publishers building crawl seed lists, and developers feeding sitemap URLs into RAG or content pipelines. It suits quick capped runs from a terminal and scheduled pulls through the Apify API.

## FAQ

### How do I extract URLs from an XML sitemap with Python?

Export a free Apify API token as `APIFY_TOKEN`, then run `python3 python/fetch_sitemap_urls.py --sitemap-url https://example.com/sitemap.xml --max-urls 10`. The script calls the Sitemap URL Extractor Actor through the Apify API and prints one JSON row per sitemap URL with `lastmod`, `changefreq`, `priority`, `source_sitemap` and the starter's URL fields. No account on the target site or browser is needed.

### Does it follow nested sitemap indexes?

Yes. `includeNested` defaults to true, so a `<sitemapindex>` is followed and URLs are collected from the nested sitemap files up to `maxUrls`. Use `--no-nested` to read only the sitemap files you pass.

### Does it find sitemap URLs from robots.txt?

No. The Actor reads the XML sitemap URLs you provide. It does not fetch `robots.txt`, guess `/sitemap.xml` or unpack gzip archives. Pass each sitemap URL explicitly in `--sitemap-url`.

### Why are `lastmod`, `changefreq` or `priority` null?

Those fields are optional in the sitemap protocol. Many sites publish only `<loc>`, including `https://apify.com/sitemap.xml`. The Actor returns `null` when a field is absent and the starter preserves that instead of filling in dates or priorities.

### Does it crawl the pages or check status codes?

No. It extracts URLs from sitemap XML and does not request the pages themselves. Use the output as start URLs for a crawler, status checker or page analyzer.

### How much does a run cost?

On the Free plan, `$0.00005` for the start event plus `$0.001` per URL row. Three rows cost at most `$0.00305` and ten rows at most `$0.01005`. Preview the request with `--dry-run` before running, and use `--max-charge` to set your own cap.

### Can I export sitemap URLs to CSV?

Yes. Add `--csv urls.csv`. The CSV columns are `url, lastmod, changefreq, priority, source_sitemap, host, path, path_depth, url_length, has_lastmod, lastmod_year, records_returned, unique_urls, unique_hosts, unique_source_sitemaps, with_lastmod, latest_lastmod`.

### Does it support gzip or plain-text sitemaps?

No. The Actor expects standard XML sitemaps and sitemap indexes. Sites serving `.xml.gz` or text sitemaps are outside this Actor's scope.

### Can I schedule it or run it from a workflow?

Yes. Save an Apify task with your sitemap URLs and `maxUrls`, schedule it in Apify, or call the documented Apify API endpoint from your own service, cron, n8n, Make or Zapier. Both scripts have no third-party dependencies and exit non-zero on input or API errors.

### Is scraping public sitemaps legal?

Sitemaps are public files that site owners publish for crawlers. You are responsible for following each site's terms, robots guidance and applicable laws when you store or republish the output. This project is independent and is not affiliated with or endorsed by Apify or the sites whose sitemaps you read.

## Attribution and data source

- Apify Actor: [Sitemap URL Extractor - XML Sitemap Scraper](https://apify.com/benthepythondev/sitemap-url-extractor)
- Sitemap protocol: [sitemaps.org](https://www.sitemaps.org/protocol.html)
- Google guidance: [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview)
- Independent MIT-licensed starter, not an official Apify product.

## Related links

- [Sitemap URL Extractor on Apify Store](https://apify.com/benthepythondev/sitemap-url-extractor)
- [Actor markdown twin](https://apify.com/benthepythondev/sitemap-url-extractor.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/sitemap-url-extractor/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
