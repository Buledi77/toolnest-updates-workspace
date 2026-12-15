"""Release gates must catch broken executable code, not just static markup."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from validate_site_runtime import validate
from build_seo_cost_calculator import price, usable_evidence
from build_decision_engine_data import build_evidence_map, build_bundle
from build_public_artifact import build


def test_real_runtime_sources_parse():
    assert validate()['errors'] == []


def test_gate_catches_javascript_json_and_python(tmp_path):
    (tmp_path / 'index.html').write_text('<script>var broken = a • b;</script><script type="application/json">{bad}</script>')
    (tmp_path / 'scripts').mkdir()
    (tmp_path / 'scripts/broken.py').write_text('x = (')
    errors = validate(tmp_path)['errors']
    assert any('Unexpected' in error or 'Invalid' in error for error in errors)
    assert any('invalid JSON' in error for error in errors)
    assert any('broken.py' in error for error in errors)


def test_json_is_not_html_unescaped(tmp_path):
    (tmp_path / 'index.html').write_text('<script type="application/json">{"name":"A &amp; B","ok":[1,2]}</script>')
    assert validate(tmp_path)['errors'] == []


def test_prices_do_not_guess_annual_terms_or_drop_zero():
    assert price({'monthly_usd': 0}, False) == 0
    assert price({'monthly_usd': 99}, True) is None
    assert price({'annual_monthly_equivalent_usd': 0}, True) == 0


def test_review_and_expiry_exclude_pricing():
    current = {'status': 'verified', 'verified_at': '2026-11-01', 'stale_after': '2026-12-15'}
    assert usable_evidence(current, date(2026, 12, 14))
    assert not usable_evidence(current, date(2026, 12, 15))
    assert not usable_evidence(dict(current, status='needs_review'), date(2026, 12, 14))
    assert not usable_evidence(dict(current, stale_after=None), date(2026, 12, 14))


def test_needs_review_does_not_gain_editorial_confidence():
    ledger = {'claims': [{'tool_id': 'test', 'claim_id': 'test-price', 'status': 'needs_review'}]}
    assert build_evidence_map(ledger)['test'][0]['scoring_state'] == 'UNKNOWN'


def test_bundle_uses_only_explicit_ids_without_collapsing_catalogue_rows():
    bundle = build_bundle()
    source = json.loads((ROOT / 'data/tools-v1.json').read_text())
    assert any(not row.get('id') for row in source), 'Fixture must cover slug-only records'
    ids = [row['id'] for row in source if row.get('id')]
    assert [row['id'] for row in bundle['tools']] == ids
    assert len(ids) == len(set(ids))


def test_public_artifact_never_copies_private_build_inputs(tmp_path):
    (tmp_path / 'data').mkdir()
    for name in ['tools-v1.json', 'decision-engine-config.json', 'decision-engine-bundle.json']:
        (tmp_path / 'data' / name).write_text(json.dumps({'tools': [{'id': 'example'}]}))
    (tmp_path / 'data/private.json').write_text('{"not_public":true}')
    (tmp_path / 'functions').mkdir()
    (tmp_path / 'functions/index.js').write_text('privateSource()')
    (tmp_path / 'index.html').write_text('<h1>Public</h1>')
    (tmp_path / 'dist').mkdir()
    (tmp_path / 'dist/old.json').write_text('{}')
    output = build(tmp_path)
    assert (output / 'index.html').exists()
    assert (output / 'data/decision-engine-bundle.json').exists()
    assert not (output / 'data/private.json').exists()
    assert not (output / 'functions').exists()
    assert not (output / 'old.json').exists()


def test_source_enumerator_excludes_artifacts_and_dependencies(tmp_path):
    from content_metrics import iter_source_html
    for folder in ['tools', 'dist/tools', '.venv/fixtures', 'node_modules/package', '.vercel/output/static']:
        path = tmp_path / folder / 'index.html'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('<h1>Fixture</h1>')
    assert [p.relative_to(tmp_path).as_posix() for p in iter_source_html(tmp_path)] == ['tools/index.html']


def test_expired_claim_is_unknown_even_if_legacy_status_says_verified():
    ledger = {'claims': [{'tool_id': 'test', 'claim_id': 'test-price', 'status': 'verified',
                          'verified_at': '2000-01-01', 'stale_after': '2000-02-01'}]}
    assert build_evidence_map(ledger)['test'][0]['scoring_state'] == 'UNKNOWN'


def test_payload_refresh_is_idempotent():
    from refresh_decision_payloads import refresh
    paths = [ROOT / 'tools/workflow-explorer.html', ROOT / 'tools/seo-cost-calculator.html']
    before = [p.read_bytes() for p in paths]
    refresh()
    assert [p.read_bytes() for p in paths] == before
