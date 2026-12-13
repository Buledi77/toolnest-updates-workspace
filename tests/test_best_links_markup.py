"""Regression: ranked tool CTAs must remain valid anchors."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class BestLinksMarkupTests(unittest.TestCase):
    def test_ranked_second_pick_has_complete_safe_anchor(self):
        for category in ('ai-assistants', 'automation', 'seo', 'voice-video'):
            html = (ROOT / 'best' / f'best-{category}-tools.html').read_text(encoding='utf-8')
            match = re.search(r'<a\b[^>]*data-pos="pick-2"[^>]*>', html)
            self.assertIsNotNone(match, category)
            anchor = match.group()
            self.assertNotIn('<span', anchor, category)
            self.assertIn('rel="sponsored nofollow noopener"', anchor, category)
            self.assertIn('target="_blank"', anchor, category)
