"""Identity triage must never become a merge or approval operation."""
from copy import deepcopy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalogue_verification import reconcile
from build_identity_review_batch import build_batch


def fixture_registry():
    return reconcile([{'id': 'same', 'name': 'Same'}, {'slug': 'same', 'name': 'Same'},
                      {'id': 'different', 'name': 'First'}, {'slug': 'different', 'name': 'Second'}],
                     as_of='2026-12-14')


def test_disagreements_first_and_no_mutation_or_approval():
    data = fixture_registry(); before = deepcopy(data)
    batch = build_batch(data, 1)
    assert batch['groups'][0]['route_slug'] == 'different'
    assert batch['remaining_groups'] == 1
    assert batch['total_shared_route_groups'] == 2
    assert not batch['groups'][0]['approved_merge']
    assert data == before
    assert build_batch(data, 1) == batch


def test_name_match_is_not_product_identity_approval():
    batch = build_batch(fixture_registry())
    matched = next(g for g in batch['groups'] if g['route_slug'] == 'same')
    assert matched['name_match_only']
    assert not matched['approved_merge']
    assert len(matched['records']) == 2
    assert matched['required_evidence']


@pytest.mark.parametrize('limit', [0, -1, True, '10'])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        build_batch(fixture_registry(), limit)


def test_invalid_registry_rejected():
    with pytest.raises(ValueError):
        build_batch({})
