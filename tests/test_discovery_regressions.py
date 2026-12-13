"""Small regression tests for the discovery page templates."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class DiscoveryRegressionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node is needed to check JavaScript syntax')
    def test_directory_application_parses(self):
        html = (ROOT / 'tools/index.html').read_text(encoding='utf-8')
        scripts = re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>', html, re.S | re.I)
        app = next(script for script in scripts if 'var PER_PAGE = 24' in script)
        result = subprocess.run(['node', '--check'], input=app, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('class="catalog-skip"', app)
        self.assertNotIn('class="skip"><strong>', app)

    def test_comparison_faq_uses_document_instance(self):
        for name in ('chatgpt-vs-claude', 'chatgpt-vs-gemini', 'claude-vs-gemini',
                     'elevenlabs-vs-descript', 'jasper-vs-semrush'):
            html = (ROOT / 'compare' / (name + '.html')).read_text(encoding='utf-8')
            self.assertNotIn('Document.querySelectorAll', html)
            self.assertNotIn('Window.dataLayer', html)

if __name__ == '__main__':
    unittest.main()
