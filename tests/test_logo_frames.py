"""Ensure site templates load the shared product-logo fitting rules."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class LogoFrameTests(unittest.TestCase):
    def test_site_templates_load_logo_frames(self):
        missing = []
        for path in ROOT.rglob('*.html'):
            if any(part in {'node_modules', '.git', '.cache'} for part in path.parts):
                continue
            html = path.read_text(encoding='utf-8')
            if ('/assets/site.min.css' in html or '/assets/bundles/' in html) and '/assets/logo-frames.css' not in html:
                missing.append(str(path.relative_to(ROOT)))
        self.assertEqual(missing, [])

    def test_fitting_keeps_aspect_ratio_and_comparison_fallbacks(self):
        css = (ROOT / 'assets/logo-frames.css').read_text(encoding='utf-8')
        self.assertIn('object-fit:contain', css)
        self.assertIn('.comparison-card .cc-logo > img', css)
        self.assertIn('img.de-card-logo', css)
        self.assertNotIn('object-fit:cover', css)

if __name__ == '__main__':
    unittest.main()
