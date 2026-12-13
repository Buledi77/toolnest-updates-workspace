"""Regression checks for the directory's inline application script."""
import shutil
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.collecting = False
        self.current = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            attrs = dict(attrs)
            self.collecting = not attrs.get('src') and not attrs.get('type')
            self.current = []

    def handle_data(self, data):
        if self.collecting:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self.collecting:
            self.scripts.append(''.join(self.current))
            self.collecting = False

class DirectoryScriptTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node is required for JavaScript syntax checks')
    def test_directory_application_parses(self):
        parser = Scripts()
        parser.feed((ROOT / 'tools/index.html').read_text(encoding='utf-8'))
        script = next(s for s in parser.scripts if 'var PER_PAGE = 24' in s)
        result = subprocess.run(['node', '--check'], input=script, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('state.researchedOnly && !t.researchBacked', script)

if __name__ == '__main__':
    unittest.main()
