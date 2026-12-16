# Sitemap URL Extractor starter: research and verification notes

Checked on 2026-12-16 against the live Apify Store API, the live actor build, the actor source and a public actor run.

## Product facts

- Actor: `benthepythondev/sitemap-url-extractor` (id `LjvKMYRXTf48rNrkx`), page https://apify.com/benthepythondev/sitemap-url-extractor
- Live title: "Sitemap URL Extractor - XML Sitemap Scraper"
- Actor stats on 2026-12-16: 149 total runs, 4 total users, 1 monthly user, 1 of 1 public run succeeded in the last 30 days, no ratings (Store API and actor markdown twin)
- Build checked: `OIdXyVnYEUou9oqsD` (build 1.0.3, finished 2026-08-06, status SUCCEEDED)
- Default run options on the Actor: build `latest`, timeout 3600 seconds, memory 4096 MB; the starter pins `memory=512` to keep the start event at one event
- Input schema: `sitemapUrls` (array of strings, default and prefill `["https://apify.com/sitemap.xml"]`), `includeNested` (boolean, default true), `maxUrls` (integer 1 to 100000, default 1000, prefill 100)
- Output: one row per URL with `url`, `lastmod`, `changefreq`, `priority` and `source_sitemap`
- Sample run used for example rows: `p94IQFD88hAvzzuL9` on 2026-12-16, dataset `c9m3bYmSNcEefNZpP`, build 1.0.3, SUCCEEDED, 3 rows for `{"sitemapUrls":["https://apify.com/sitemap.xml"],"includeNested":true,"maxUrls":3}` (charged events: 1 actor start and 3 dataset items)

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold |
| --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 |
| `apify-default-dataset-item` | $0.001 | $0.0009 | $0.00085 | $0.0008 |

The Free plan price is $1.00 per 1,000 results. The Gold plan price is $0.80 per 1,000 results (the Store page lists "from $0.80 / 1,000 results"). The start event is charged once per GB of memory, minimum one event.

## Source behavior verified from `sitemap-url-extractor/apify-actor/src/main.py`

- Fetches each URL in `sitemapUrls` with httpx, follows redirects and parses XML with ElementTree.
- Accepts the standard sitemap namespace `http://www.sitemaps.org/schemas/sitemap/0.9` and falls back to plain tags.
- For a `<sitemapindex>`, follows `<sitemap><loc>` entries recursively when `includeNested` is true and resolves relative locations with `urljoin(final_url, loc)`.
- For a `<urlset>`, pushes one row per `<url>` with `url`, `lastmod`, `changefreq`, `priority` and `source_sitemap` (the final sitemap URL after redirects).
- Stops pushing rows at `maxUrls`. A fetch or parse error logs a warning and continues with the next sitemap URL.
- Does not read `robots.txt`, does not unpack `.xml.gz`, does not parse plain-text sitemaps and does not request the page URLs or check HTTP status codes. The starter documentation states these limits plainly.

## Adjacent and competing Store listings (Apify Store API, 2026-12-16)

Searching the Apify Store API for `sitemap` returns 30 listings (API page limit), so the category is crowded at the top and long-tail level. The listings below are sorted by monthly active users from the same Store API response:

| Actor | Developer | Price | Users (30 days) | Total users | Rating | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| https://apify.com/apify/sitemap-extractor | apify | $0.0005 per result ($0.50 per 1,000) | 55 | 542 | 3.2 from 8 reviews | Discovers and parses sitemaps, optional HEAD status checks and last-modified fallback; review and GitHub issue complaints below |
| https://apify.com/boxbox10/sitemap-extractor | boxbox10 | Free | 40 | 126 | No ratings yet | Auto-discovers sitemap.xml and robots.txt Sitemap directives, follows nested indexes, returns loc, lastmod, changefreq and priority |
| https://apify.com/onescales/sitemap-url-extractor | onescales | $0.00005 start plus $0.03 per result ($30.00 per 1,000) | 8 | 673 | 5.0 from 3 reviews | Takes a sitemap.xml URL and lists URLs plus extra sitemap data; highest per-result price in the set |
| https://apify.com/pink_comic/sitemap-url-extractor | pink_comic | $0.0005 per result ($0.50 per 1,000) | 4 | 29 | No ratings yet | Parses XML sitemaps, discovers sitemap files from robots.txt, follows nested indexes, exports url, lastmod, priority and changefreq |
| https://apify.com/dataquarry/sitemap-url-extractor | dataquarry | Free | 2 | 11 | No ratings yet | Parses sitemap.xml and sitemap indexes found via robots.txt or the default location, with a same-site crawl fallback and URL plus lastmod output |
| https://apify.com/logiover/sitemap-to-url-crawler | logiover | $0.0015 per result ($1.50 per 1,000) | 1 | 65 | No ratings yet | Recursive sitemap URL extraction for CSV and JSON exports |
| https://apify.com/benthepythondev/sitemap-url-extractor | benthepythondev | $0.00005 start plus $0.001 per result ($1.00 per 1,000) | 1 | 4 | No ratings yet | Current actor for this starter; compact URL, lastmod, changefreq, priority and source_sitemap rows |

The Store API does not return written review text for these listings. Review text for apify/sitemap-extractor and onescales/sitemap-url-extractor was read from their public Reviews tabs on 2026-12-16.

## Voice of the customer and market context

- apify/sitemap-extractor reviews (https://apify.com/apify/sitemap-extractor/reviews): "Clean output and easy to plug into a crawl pipeline." (believable_hailstone, 5 months ago) and "Doesn't work even with easy tasks. burns money only." (contenteam_igtl, 6 months ago). The developer replied that the failing site had no proper sitemap and returned randomized responses.
- onescales/sitemap-url-extractor reviews (https://apify.com/onescales/sitemap-url-extractor/reviews): "works as needed" (ohmylo, 2 years ago).
- apify/actor-scraper GitHub issue #240 (https://github.com/apify/actor-scraper/issues/240): running Sitemap Extractor with Apify Proxy on some domains "fails early with No valid sitemaps were discovered from the provided startUrls" while the same run passes without proxy.
- Developer writeup on DEV Community (2026-12-13, https://dev.to/davidchan3194/get-every-url-of-any-website-from-its-sitemap-and-get-alerted-when-new-pages-appear-1lgi): a sitemap extractor read 27 sitemap files in 30 requests and returned 5,576 product URLs in 8 seconds at 118 MB peak memory. The author also documented two traps: duplicate locale URLs (Gymshark returned 2,113 products twice) and `lastmod` values that reflect sitemap regeneration time rather than page edits. The article used `pricetools/sitemap-url-extractor`, a separate listing with pattern filters and new-URL tracking.
- Market signals: the sitemap protocol is a public standard (https://www.sitemaps.org/protocol.html) and Google publishes sitemap guidance (https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview). Python CLI and library demand exists around sitemap parsing, for example the PyPI packages `sitemap-markitdown`, `sitemapxml` and `siteprobe`. Exact category revenue and conversion rates are not public, so this research makes no revenue claim.

## Data rights and attribution

- XML sitemaps are public files published by site owners for crawlers. The Actor reads the XML sitemap URLs a caller passes and does not bypass authentication or scrape private pages.
- The sitemap protocol is documented at https://www.sitemaps.org/protocol.html. Target-site terms and robots guidance remain the caller's responsibility when storing or republishing URLs.
- The starter links only to Apify pages, the Apify Console token page, Apify API docs and official sitemap documentation. It copies no competitor code, branding, listing text or review content into the package.

## Why a starter for this actor

- No public runnable starter repository existed for this actor: `gh api repos/benthepythondev00/starter-sitemap-url-extractor` returned 404 before publishing.
- The actor has 1 monthly user and 4 total users. Competitor apify/sitemap-extractor has 55 monthly users and boxbox10/sitemap-extractor has 40, so the category has buyers but our listing is not yet discovered.
- The starter answers common sitemap pain points with a reproducible first run: a computed worst-case `maxTotalChargeUsd` cap, `--dry-run`, JSON and CSV export, `source_sitemap` visibility for locale or section audits, and URL breakdown fields for filtering and spreadsheets. It states plainly what the actor does not do (robots.txt discovery, gzip, page status checks) so callers do not expect missing features.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `host` | Lowercased hostname from `url`, or null when `url` is invalid |
| `path` | URL path, `/` for root, or null when `url` is invalid |
| `path_depth` | Count of non-empty path segments, 0 for root, or null when `url` is invalid |
| `url_length` | Character count of `url` |
| `has_lastmod` | True when `lastmod` is non-empty |
| `lastmod_year` | First four-digit year in `lastmod`, or null |
| `records_returned` | Number of rows in the run |
| `unique_urls` | Distinct non-empty URLs in the run |
| `unique_hosts` | Distinct hostnames in the run |
| `unique_source_sitemaps` | Distinct `source_sitemap` values in the run |
| `with_lastmod` | Rows with a non-empty `lastmod` |
| `latest_lastmod` | Last `lastmod` string in sorted order across the run, or null |

The CLI also validates sitemap URLs, deduplicates targets, caps them at 20, computes the Free-plan worst-case `maxTotalChargeUsd` from `maxUrls`, sets `memory=512` so the start event is one event, and supports flat CSV output.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/fetch_sitemap_urls.py --sitemap-url https://apify.com/sitemap.xml --max-urls 3 --dry-run
node node/fetch_sitemap_urls.mjs --sitemap-url https://apify.com/sitemap.xml --max-urls 3 --dry-run
```

## Sources

- https://apify.com/benthepythondev/sitemap-url-extractor
- https://api.apify.com/v2/acts/LjvKMYRXTf48rNrkx
- https://apify.com/apify/sitemap-extractor
- https://apify.com/apify/sitemap-extractor/reviews
- https://github.com/apify/actor-scraper/issues/240
- https://apify.com/boxbox10/sitemap-extractor
- https://apify.com/onescales/sitemap-url-extractor
- https://apify.com/onescales/sitemap-url-extractor/reviews
- https://apify.com/pink_comic/sitemap-url-extractor
- https://apify.com/dataquarry/sitemap-url-extractor
- https://apify.com/logiover/sitemap-to-url-crawler
- https://apify.com/pricetools/sitemap-url-extractor
- https://dev.to/davidchan3194/get-every-url-of-any-website-from-its-sitemap-and-get-alerted-when-new-pages-appear-1lgi
- https://www.sitemaps.org/protocol.html
- https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview
- https://docs.apify.com/platform/actors/monetize/pay-per-event
