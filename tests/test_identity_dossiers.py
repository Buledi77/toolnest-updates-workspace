"""Repository-only evidence must be exact, reproducible and non-authoritative."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalogue_verification import reconcile
from build_identity_dossiers import build_dossiers, local_path


def fixture_rows():
    return [{'id': 'fixture', 'name': 'Fixture', 'optional': None, 'number': 1},
            {'slug': 'fixture', 'name': 'Fixture', 'number': True}]


def site(root):
    (root / 'tools').mkdir()
    (root / 'tools/fixture.html').write_text('<link rel="canonical" href="https://www.toolnestai.tech/tools/fixture.html"><meta name="robots" content="noindex">')
    (root / 'index.html').write_text('<a href="/tools/fixture.html?x=1#info">One</a><a href="https://evil.example/tools/fixture.html">External</a><a href="/tools/fixture.html">Two</a><a href="/tools/fixture-other.html">Other</a>')
    (root / 'sitemap.xml').write_text('<urlset><url><loc>https://www.toolnestai.tech/tools/fixture.html</loc></url></urlset>')


def test_exact_differences_and_route_evidence(tmp_path):
    site(tmp_path)
    rows = fixture_rows(); registry = reconcile(rows, as_of='2026-12-14')
    before = deepcopy((rows, registry))
    result = build_dossiers(registry, rows, tmp_path)
    assert (rows, registry) == before
    group = result['groups'][0]
    fields = {d['field']: d for d in group['field_differences']}
    assert 'name' not in fields
    assert 'number' in fields  # bool and int must not collapse
    assert [v['present'] for v in fields['optional']['values']] == [False, True]
    impact = group['route_impact']
    assert impact['inbound_anchor_page_count'] == 1
    assert impact['inbound_anchor_occurrences'] == 2
    assert impact['profile_exists']
    assert len(impact['sitemap_locations']) == 1
    assert impact['robots_content_recorded'] == ['noindex']
    assert not impact['redirect_change_approved']
    assert not group['approved_merge']
    assert result == build_dossiers(registry, rows, tmp_path)


def test_generated_and_private_documents_excluded(tmp_path):
    site(tmp_path)
    for folder in ['dist', 'reports', 'docs', 'node_modules']:
        (tmp_path / folder).mkdir()
        (tmp_path / folder / 'private.html').write_text('<a href="/tools/fixture.html">Not public source</a>')
    result = build_dossiers(reconcile(fixture_rows(), as_of='2026-12-14'), fixture_rows(), tmp_path)
    assert result['input_provenance']['html_pages_scanned'] == 2


def test_base_tag_pages_explicitly_excluded(tmp_path):
    site(tmp_path)
    (tmp_path / 'base.html').write_text('<base href="https://example.com"><a href="/tools/fixture.html">Unresolved</a>')
    result = build_dossiers(reconcile(fixture_rows(), as_of='2026-12-14'), fixture_rows(), tmp_path)
    assert result['input_provenance']['base_tag_pages_excluded_from_inbound_resolution'] == ['/base.html']
    assert result['groups'][0]['route_impact']['inbound_anchor_page_count'] == 1


@pytest.mark.parametrize('change', ['content', 'missing', 'duplicate'])
def test_stale_or_ambiguous_sources_fail_closed(tmp_path, change):
    rows = fixture_rows(); registry = reconcile(rows, as_of='2026-12-14')
    if change == 'content':
        rows[0]['name'] = 'Changed'
    elif change == 'missing':
        rows.pop()
    else:
        rows.append(deepcopy(rows[0]))
    with pytest.raises(ValueError):
        build_dossiers(registry, rows, tmp_path)


def test_missing_profile_is_recorded_not_invented(tmp_path):
    result = build_dossiers(reconcile(fixture_rows(), as_of='2026-12-14'), fixture_rows(), tmp_path)
    assert not result['groups'][0]['route_impact']['profile_exists']
    assert result['groups'][0]['route_impact']['profile_content_digest'] is None


@pytest.mark.parametrize('url,page,expected', [
    ('fixture.html?x=1#y', '/tools/other.html', '/tools/fixture.html'),
    ('https://toolnestai.tech/tools/fixture.html', '/index.html', '/tools/fixture.html'),
    ('https://toolnestai.tech.evil.test/tools/fixture.html', '/index.html', None),
    ('mailto:x@example.com', '/index.html', None),
    ('../tools/fixture.html', '/category/ai.html', '/tools/fixture.html'),
])
def test_reference_resolution(url, page, expected):
    assert local_path(url, page) == expected
