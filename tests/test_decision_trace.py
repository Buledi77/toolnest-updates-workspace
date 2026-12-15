"""Calculation explanations are readable, safe and not verification badges."""
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def render(trace, evidence=None):
    js = 'const p=require("./assets/js/decision-trace.js"); console.log(p.render(' + json.dumps(trace) + ',' + json.dumps(evidence) + '));'
    return subprocess.check_output(['node', '-e', js], cwd=ROOT, text=True)


def test_recorded_match_is_not_labelled_verified():
    text = render([{'rule': 'Category Match', 'field': 'cat', 'state': 'RECORDED_MATCH', 'points': 20, 'max': 20}])
    assert 'Recorded match' in text
    assert '20 / 20' in text
    assert 'scope="col"' in text
    assert 'not independent verification' in text
    assert 'scores are not probabilities' in text


def test_escape_every_recorded_value():
    bad = '<img src=x onerror=alert(1)>'
    text = render([{'rule': bad, 'field': bad, 'state': bad, 'points': bad, 'max': bad}], {'verified_count': bad})
    assert '<img' not in text
    assert text.count('&lt;img') == 4
    assert 'Legacy verified claims: 0' in text


@pytest.mark.parametrize('state,label', [('RECORDED_MISMATCH','Recorded mismatch'), ('UNKNOWN','Unknown / skipped'), ('VERIFIED_MATCH','Unknown / skipped')])
def test_unsupported_legacy_state_does_not_imply_verification(state, label):
    assert label in render([{'state': state}])


def test_evidence_counts_remain_separate_and_invalid_counts_do_not_inflate():
    text = render([], {'verified_count': 1, 'editorial_count': 2, 'unknown_count': 3, 'conflict_count': -1})
    assert 'Legacy verified claims: 1; editorial assessments: 2; unknown/ineligible claims: 3; conflicting claims: 0' in text
    assert 'do not represent hands-on testing' in text


def test_null_trace_and_entries_do_not_crash():
    assert '<tbody></tbody>' in render(None)
    assert 'Unknown / skipped' in render([None])
