#!/usr/bin/env python3
"""Every indexable page must have >=5 crawlable inbound links and be reachable."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_site import make_description, make_title, parse_page  # noqa: E402
from build_internal_link_graph import build_link_graph, find_orphans  # noqa: E402
from growth_metrics import duplicate_headings, measure_all  # noqa: E402


class InternalCrawlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = measure_all()

    def test_no_orphans(self):
        orphans = self.report["zero_inbound"]
        self.assertEqual(orphans, [], f"pages with no inbound links: {orphans[:15]}")

    def test_root_navigation_connects_homepage_in_link_graph(self):
        _, reverse_graph, all_files = build_link_graph()
        self.assertTrue(
            any(source != "index.html" for source in reverse_graph.get("index.html", []))
        )
        self.assertNotIn("index.html", find_orphans({}, reverse_graph, all_files))

    def test_sitemap_urls_reachable_from_homepage(self):
        self.assertEqual(self.report["unreachable_from_home"], [],
                         "sitemap URLs not reachable by internal crawl")

    def test_sitemap_equals_indexable(self):
        self.assertEqual(self.report["sitemap_missing_indexable"], [])
        self.assertEqual(self.report["sitemap_extra"], [])

    def test_titles_under_60_chars(self):
        self.assertEqual(self.report["titles_over_60"], [],
                         f"titles over 60 chars: {self.report['titles_over_60'][:10]}")

    def test_descriptions_under_155_chars(self):
        self.assertEqual(self.report["descs_over_155"], [],
                         f"descriptions over 155 chars: {self.report['descs_over_155'][:10]}")

    def test_h2s_unique(self):
        self.assertEqual(self.report["pages_with_duplicate_h2"], 0)

    def test_same_heading_across_pages_is_not_a_page_duplicate(self):
        pages, values = duplicate_headings({
            "tools/one.html": ["Overview", "Pricing"],
            "tools/two.html": ["Overview", "Pricing"],
        })
        self.assertEqual(pages, set())
        self.assertEqual(values, set())

    def test_repeated_heading_within_a_page_is_counted(self):
        pages, values = duplicate_headings({
            "tools/one.html": ["Overview", "Pricing", "Overview"],
            "tools/two.html": ["Overview", "Pricing"],
        })
        self.assertEqual(pages, {"tools/one.html"})
        self.assertEqual(values, {"Overview"})

    def test_build_metadata_respects_current_length_limits(self):
        directory = ROOT / "tools" / "index.html"
        directory_parser = parse_page(directory.read_text(encoding="utf-8"))
        title = make_title(directory_parser, directory, set())
        self.assertLessEqual(len(title), 60)
        self.assertIn("633", title)
        self.assertIn("153", title)

        profile = ROOT / "tools" / "adcreative.html"
        profile_parser = parse_page(profile.read_text(encoding="utf-8"))
        description = make_description(profile_parser, profile, set())
        self.assertGreaterEqual(len(description), 140)
        self.assertLessEqual(len(description), 155)


if __name__ == "__main__":
    unittest.main()
