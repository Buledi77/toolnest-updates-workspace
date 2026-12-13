"""Bundled CSS must contain real rules, not merely a filename marker."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from stylesheet_contract import loads_stylesheet


class StylesheetContractTests(unittest.TestCase):
    def test_direct_and_bundled_styles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'assets/bundles').mkdir(parents=True)
            (root / 'assets/site.css').write_text('body { color: black }')
            bundle = root / 'assets/bundles/test.css'
            page = '<link rel="stylesheet" href="/assets/bundles/test.css">'
            self.assertTrue(loads_stylesheet('<link href="/assets/site.css">', '/assets/site.css', root))
            bundle.write_text('/* /assets/site.css */\nbody { color: black }')
            self.assertTrue(loads_stylesheet(page, '/assets/site.css', root))
            bundle.write_text('/* /assets/site.css */\n/* /assets/other.css */\na { color: red }')
            self.assertFalse(loads_stylesheet(page, '/assets/site.css', root))
            bundle.unlink()
            self.assertFalse(loads_stylesheet(page, '/assets/site.css', root))
