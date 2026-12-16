import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import fetch_sitemap_urls  # noqa: E402

RAW_ROWS = [
    {
        "url": "https://apify.com/",
        "lastmod": None,
        "changefreq": None,
        "priority": None,
        "source_sitemap": "https://apify.com/sitemap/pages.xml",
    },
    {
        "url": "https://apify.com/about",
        "lastmod": None,
        "changefreq": None,
        "priority": None,
        "source_sitemap": "https://apify.com/sitemap/pages.xml",
    },
    {
        "url": "https://apify.com/actors",
        "lastmod": None,
        "changefreq": None,
        "priority": None,
        "source_sitemap": "https://apify.com/sitemap/pages.xml",
    },
]

DATED_ROWS = [
    {
        "url": "https://shop.example.com/products/item-1?ref=a",
        "lastmod": "2026-07-01T10:00:00Z",
        "changefreq": "weekly",
        "priority": "0.8",
        "source_sitemap": "https://shop.example.com/sitemap-products.xml",
    },
    {
        "url": "https://shop.example.com/blog/post",
        "lastmod": "2025-12-31",
        "changefreq": "daily",
        "priority": "0.5",
        "source_sitemap": "https://shop.example.com/sitemap-posts.xml",
    },
    {
        "url": "not a url",
        "lastmod": "",
        "changefreq": None,
        "priority": None,
        "source_sitemap": None,
    },
]


class SitemapUrlExtractorStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamps(self) -> None:
        payload = fetch_sitemap_urls.build_input()
        self.assertEqual(payload["sitemapUrls"], ["https://apify.com/sitemap.xml"])
        self.assertTrue(payload["includeNested"])
        self.assertEqual(payload["maxUrls"], 10)

        payload = fetch_sitemap_urls.build_input(
            sitemap_urls=[" https://example.com/sitemap.xml ", "https://example.com/sitemap.xml", "http://example.com/index.xml"],
            include_nested=False,
            max_urls=500000,
        )
        self.assertEqual(payload["sitemapUrls"], ["https://example.com/sitemap.xml", "http://example.com/index.xml"])
        self.assertFalse(payload["includeNested"])
        self.assertEqual(payload["maxUrls"], 100000)

        payload = fetch_sitemap_urls.build_input(sitemap_urls=[], max_urls=0)
        self.assertEqual(payload["sitemapUrls"], ["https://apify.com/sitemap.xml"])
        self.assertEqual(payload["maxUrls"], 1)

    def test_build_input_validates_sitemap_urls(self) -> None:
        with self.assertRaises(ValueError):
            fetch_sitemap_urls.build_input(sitemap_urls=["ftp://example.com/sitemap.xml"])
        with self.assertRaises(ValueError):
            fetch_sitemap_urls.build_input(sitemap_urls=["example.com/sitemap.xml"])
        with self.assertRaises(ValueError):
            fetch_sitemap_urls.build_input(sitemap_urls=["https://"])
        with self.assertRaises(ValueError):
            fetch_sitemap_urls.build_input(sitemap_urls=[f"https://example.com/sitemap-{i}.xml" for i in range(21)])

    def test_estimate_cap_and_run_url(self) -> None:
        payload = fetch_sitemap_urls.build_input(max_urls=10)
        self.assertAlmostEqual(fetch_sitemap_urls.estimate_cap(payload), 0.01005, places=6)
        three = fetch_sitemap_urls.build_input(max_urls=3)
        self.assertAlmostEqual(fetch_sitemap_urls.estimate_cap(three), 0.00305, places=6)
        self.assertAlmostEqual(fetch_sitemap_urls.estimate_cap(three, memory_mb=2048), 0.0031, places=6)
        url = fetch_sitemap_urls.build_run_url(max_charge_usd=0.00305, memory_mb=512)
        self.assertIn("/acts/benthepythondev~sitemap-url-extractor/run-sync-get-dataset-items?", url)
        self.assertIn("maxTotalChargeUsd=0.00305", url)
        self.assertIn("memory=512", url)

    def test_normalize_rows_adds_url_and_summary_fields(self) -> None:
        rows = fetch_sitemap_urls.normalize_rows(DATED_ROWS)
        self.assertEqual(rows[0]["host"], "shop.example.com")
        self.assertEqual(rows[0]["path"], "/products/item-1")
        self.assertEqual(rows[0]["path_depth"], 2)
        self.assertEqual(rows[0]["url_length"], len(DATED_ROWS[0]["url"]))
        self.assertTrue(rows[0]["has_lastmod"])
        self.assertEqual(rows[0]["lastmod_year"], 2026)
        self.assertEqual(rows[1]["lastmod_year"], 2025)
        self.assertEqual(rows[0]["records_returned"], 3)
        self.assertEqual(rows[0]["unique_urls"], 3)
        self.assertEqual(rows[0]["unique_hosts"], 1)
        self.assertEqual(rows[0]["unique_source_sitemaps"], 2)
        self.assertEqual(rows[0]["with_lastmod"], 2)
        self.assertEqual(rows[0]["latest_lastmod"], "2026-07-01T10:00:00Z")
        self.assertEqual(rows[0]["changefreq"], "weekly")
        self.assertEqual(rows[0]["priority"], "0.8")

    def test_derived_fields_handle_missing_and_invalid_urls(self) -> None:
        rows = fetch_sitemap_urls.normalize_rows(DATED_ROWS)
        self.assertIsNone(rows[2]["host"])
        self.assertIsNone(rows[2]["path"])
        self.assertIsNone(rows[2]["path_depth"])
        self.assertEqual(rows[2]["url_length"], len("not a url"))
        self.assertFalse(rows[2]["has_lastmod"])
        self.assertIsNone(rows[2]["lastmod_year"])
        self.assertEqual(fetch_sitemap_urls.normalize_rows([]), [])
        stats = fetch_sitemap_urls.run_stats([])
        self.assertEqual(stats["records_returned"], 0)
        self.assertIsNone(stats["latest_lastmod"])
        self.assertIn("0 sitemap URL", fetch_sitemap_urls.summarize([]))

    def test_summarize_counts_hosts_and_lastmod(self) -> None:
        rows = fetch_sitemap_urls.normalize_rows(DATED_ROWS)
        text = fetch_sitemap_urls.summarize(rows)
        self.assertIn("3 sitemap URL(s)", text)
        self.assertIn("1 host(s)", text)
        self.assertIn("2 sitemap file(s)", text)
        self.assertIn("2 with lastmod", text)

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = fetch_sitemap_urls.normalize_rows(DATED_ROWS)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "urls.csv"
            fetch_sitemap_urls.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 3)
        self.assertEqual(list(out[0].keys()), fetch_sitemap_urls.CSV_COLUMNS)
        self.assertEqual(out[0]["host"], "shop.example.com")
        self.assertEqual(out[0]["has_lastmod"], "True")
        self.assertEqual(out[0]["lastmod_year"], "2026")
        self.assertEqual(out[0]["latest_lastmod"], "2026-07-01T10:00:00Z")
        self.assertEqual(out[2]["has_lastmod"], "False")

    def test_python_cli_dry_run(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                "python/fetch_sitemap_urls.py",
                "--sitemap-url", "https://apify.com/sitemap.xml",
                "--max-urls", "3",
                "--dry-run",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"], {
            "sitemapUrls": ["https://apify.com/sitemap.xml"],
            "includeNested": True,
            "maxUrls": 3,
        })
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00305, places=6)
        self.assertIn("memory=512", payload["url"])

        nested_off = subprocess.run(
            [
                sys.executable,
                "python/fetch_sitemap_urls.py",
                "--sitemap-url", "https://example.com/sitemap.xml,https://example.com/posts.xml",
                "--no-nested",
                "--dry-run",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        off = json.loads(nested_off.stdout)
        self.assertEqual(off["input"]["sitemapUrls"], ["https://example.com/sitemap.xml", "https://example.com/posts.xml"])
        self.assertFalse(off["input"]["includeNested"])
        self.assertAlmostEqual(off["max_total_charge_usd"], 0.01005, places=6)

    def test_node_cli_dry_run(self) -> None:
        result = subprocess.run(
            [
                "node", "node/fetch_sitemap_urls.mjs",
                "--sitemap-url", "https://apify.com/sitemap.xml",
                "--no-nested",
                "--max-urls", "3",
                "--dry-run",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["input"]["sitemapUrls"], ["https://apify.com/sitemap.xml"])
        self.assertFalse(payload["input"]["includeNested"])
        self.assertEqual(payload["input"]["maxUrls"], 3)
        self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00305, places=6)
        self.assertIn("memory=512", payload["url"])

    def test_python_and_node_dry_run_agree(self) -> None:
        py = subprocess.run(
            [
                sys.executable, "python/fetch_sitemap_urls.py",
                "--sitemap-url", "https://example.com/sitemap.xml",
                "--max-urls", "25",
                "--dry-run",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        node = subprocess.run(
            [
                "node", "node/fetch_sitemap_urls.mjs",
                "--sitemap-url", "https://example.com/sitemap.xml",
                "--max-urls", "25",
                "--dry-run",
            ],
            cwd=ROOT, text=True, capture_output=True, check=True,
        )
        self.assertEqual(json.loads(py.stdout), json.loads(node.stdout))

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(sample, fetch_sitemap_urls.normalize_rows(RAW_ROWS))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(sample_input["maxUrls"], 3)
        self.assertEqual(sample_input["sitemapUrls"], ["https://apify.com/sitemap.xml"])
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "LjvKMYRXTf48rNrkx")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/sitemap-url-extractor")
        self.assertAlmostEqual(snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.001, places=6)
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=6)
        self.assertEqual(snapshot["sampleRun"]["runId"], "p94IQFD88hAvzzuL9")

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/sitemap-url-extractor",
            "python/fetch_sitemap_urls.py",
            "node/fetch_sitemap_urls.mjs",
            "maxTotalChargeUsd",
            "source_sitemap",
            "robots.txt",
        ):
            self.assertIn(needle, readme)
        skill = (ROOT / "skills/sitemap-url-extractor-starter/SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: sitemap-url-extractor-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap URL Extractor", llms)
        self.assertIn("sitemapUrls", llms)


if __name__ == "__main__":
    unittest.main()
