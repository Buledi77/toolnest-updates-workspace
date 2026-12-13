"""Keep profile layout independent of cached legacy stylesheets."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LINK = '/assets/profile-layout.css?v=20261213-1'


def test_all_profile_pages_load_versioned_layout_directly():
    profiles = []
    for page in (ROOT / 'tools').glob('*.html'):
        html = page.read_text(encoding='utf-8')
        if re.search(r'<body\b[^>]*\bclass=["\'][^"\']*\btn-profile\b', html, re.I):
            profiles.append(page)
            assert f'href="{LINK}"' in html, str(page)
    assert len(profiles) >= 575


def test_both_profile_generators_emit_layout_link():
    source = (ROOT / 'scripts/regenerate_tool_profiles.py').read_text(encoding='utf-8')
    assert source.count(LINK) >= 2
