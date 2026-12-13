"""Catalog routes must be identified separately, not mistaken for v2 research."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_tool_inventory import check_each_html_page_has_v2_record

class CatalogOnlyInventoryTests(unittest.TestCase):
    def test_only_explicit_catalog_routes_are_allowed_without_v2(self):
        pages = {'researched', 'catalog', 'unknown'}
        v2 = {'researched': {}}
        errors = check_each_html_page_has_v2_record(pages, v2, {'catalog'})
        self.assertEqual(len(errors), 1)
        self.assertIn('unknown', errors[0])
        self.assertTrue(check_each_html_page_has_v2_record({'catalog'}, v2))
