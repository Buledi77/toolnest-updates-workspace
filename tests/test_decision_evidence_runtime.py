"""A static bundle must not freeze confidence beyond a claim's deadline."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_decision_engine_data import build_evidence_map, compute_evidence_confidence


def evaluate(claims, as_of='2026-12-14'):
    code = 'const p=require("./assets/js/decision-evidence.js"); console.log(JSON.stringify(p.confidence(' + json.dumps(claims) + ',' + json.dumps(as_of) + ')));'
    return json.loads(subprocess.check_output(['node', '-e', code], cwd=ROOT, text=True))


def claim(**changes):
    return dict({'claim_id': 'fixture', 'status': 'verified', 'scoring_state': 'VERIFIED_MATCH',
                 'verified_at': '2020-01-01', 'stale_after': '2030-01-01'}, **changes)


@pytest.mark.parametrize('changes', [
    {'stale_after': '2026-12-14'}, {'stale_after': None}, {'verified_at': None},
    {'verified_at': '2999-01-01'}, {'stale_after': '2026-02-30'},
    {'status': 'needs_review'}, {'scoring_state': 'UNKNOWN'},
    {'status': 'vendor_claimed'}, {'claim_id': ''},
])
def test_cannot_present_invalid_or_ineligible_claim_as_verified(changes):
    result = evaluate([claim(**changes)])
    assert result['level'] == 'limited'
    assert result['verified_count'] == 0


def test_expiry_boundary_rechecked_without_rebuilding():
    claims = [claim(stale_after='2026-12-15')]
    assert evaluate(claims, '2026-12-14')['verified_count'] == 1
    assert evaluate(claims, '2026-12-15')['verified_count'] == 0


def test_duplicate_claim_ids_do_not_inflate_badge():
    result = evaluate([claim(), claim(), claim()])
    assert result['verified_count'] == 1
    assert result['level'] == 'moderate'


def test_conflicts_downgrade_but_are_not_lost_at_expiry():
    claims = [claim(claim_id=str(i)) for i in range(3)]
    claims.append(claim(claim_id='dispute', status='disputed', stale_after='2000-01-01'))
    result = evaluate(claims)
    assert result['has_conflict']
    assert result['level'] == 'moderate'


def test_editorial_is_counted_separately_not_verified():
    result = evaluate([claim(status='editorial_assessment', scoring_state='EDITORIAL_ASSESSMENT')])
    assert result['editorial_count'] == 1
    assert result['verified_count'] == 0


def test_malformed_input_fails_to_limited():
    assert evaluate(None)['level'] == 'limited'
    assert evaluate([None, 'bad'])['level'] == 'limited'
    assert evaluate([claim()], 'not-a-date')['verified_count'] == 0


def test_bundle_preserves_check_date_for_browser_policy():
    ledger = {'claims': [dict(claim(), tool_id='fixture', field_path='pricing.tiers')]}
    summary = build_evidence_map(ledger)['fixture'][0]
    assert summary['verified_at'] == '2020-01-01'
    assert compute_evidence_confidence([summary]) == evaluate([summary])
