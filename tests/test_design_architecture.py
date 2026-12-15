"""Design preview must remain isolated from the production publishing surface."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_public_artifact import PUBLIC_DIRS, RUNTIME_DATA
from preview_design import Preview


def test_preview_is_not_a_public_artifact_directory():
    assert 'ui' not in PUBLIC_DIRS
    assert not any('workspace' in p for p in RUNTIME_DATA)
    assert '\nui/\n' in (ROOT / '.vercelignore').read_text()
    assert 'noindex,nofollow' in (ROOT / 'ui/index.html').read_text()


def test_prototype_javascript_parses():
    subprocess.run(['node', '--check', str(ROOT / 'ui/workspace.js')], check=True, capture_output=True)


def test_preview_serves_ui_and_public_artifact_not_private_repo():
    handler = Preview.__new__(Preview)
    assert handler.translate_path('/') == str(ROOT / 'ui/index.html')
    assert handler.translate_path('/data/tools-v1.json') == str(ROOT / 'dist/data/tools-v1.json')
    assert handler.translate_path('/.git/config') == str(ROOT / 'dist/.git/config')
    assert handler.translate_path('/ui/../../.git/config') == str(ROOT / 'dist/__not_found__')
    assert handler.translate_path('/ui/%2e%2e/%2e%2e/.git/config') == str(ROOT / 'dist/__not_found__')


def test_prototype_no_tracking_or_external_dependencies():
    source = (ROOT / 'ui/workspace.js').read_text()
    assert 'localStorage' not in source
    assert 'sessionStorage' not in source
    assert 'gtag(' not in source
    assert 'innerHTML' not in source
    html = (ROOT / 'ui/index.html').read_text()
    assert 'https://' not in html
