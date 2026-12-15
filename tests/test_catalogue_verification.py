"""Synthetic fixtures test policy; no fixture reviews are applied to real products."""
from copy import deepcopy
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from catalogue_verification import (FIELDS, STATUSES, apply_review, effective_status,
                                     reconcile, validate_registry)
from build_catalogue_verification import summarize, dashboard_html

DAY = '2026-12-14'


def fixture_rows():
    return [{'id': 'fixture-tool', 'name': 'Fixture tool', 'site': 'https://example.com'},
            {'slug': 'fixture-tool', 'name': 'Fixture legacy', 'pricing_status': 'verified_manual'},
            {'slug': 'other-fixture', 'name': 'Other fixture'}]


def registry():
    return reconcile(fixture_rows(), as_of=DAY)


def primary(data):
    return next(row for row in data['records'] if row['source_key'] == 'primary:fixture-tool')


def fixture_review(status='source_verified'):
    return {'status': status, 'collector_id': 'fixture-collector', 'reviewer_id': 'fixture-reviewer',
            'reviewed_at': '2020-01-02', 'expires_at': '2030-01-01', 'rationale': 'Synthetic test evidence only',
            'value': ['fixture capability'], 'sources': [{'url': 'https://example.com/docs',
            'source_type': 'official_documentation', 'collected_at': '2020-01-01', 'excerpt': 'Fixture excerpt'}]}


def test_all_rows_preserved_and_route_collisions_not_merged():
    data = registry()
    summary = summarize(data, DAY)
    assert len(data['records']) == 3
    assert len({r['record_id'] for r in data['records']}) == 3
    assert summary['counts']['unique_route_groups'] == 2
    assert summary['counts']['shared_route_groups'] == 1
    assert all(r['identity_resolution'] == 'unapproved' for r in data['records'])


def test_ids_stable_when_rows_reorder():
    first = registry()
    second = reconcile(list(reversed(fixture_rows())), first, as_of=DAY)
    assert {r['source_key']: r['record_id'] for r in first['records']} == {r['source_key']: r['record_id'] for r in second['records']}
    assert len(first['audit_log']) == len(second['audit_log'])


def test_idempotent_and_does_not_mutate_inputs():
    rows = fixture_rows(); original = deepcopy(rows)
    first = reconcile(rows, as_of=DAY)
    second = reconcile(rows, first, as_of=DAY)
    assert first == second
    assert rows == original


def test_duplicate_source_identity_fails_without_mutation():
    first = registry(); before = deepcopy(first)
    with pytest.raises(ValueError, match='Duplicate source'):
        reconcile(fixture_rows() + [fixture_rows()[0]], first, as_of=DAY)
    assert first == before


def test_primary_route_change_preserves_identity():
    first = registry(); rows = fixture_rows(); rows[0]['slug'] = 'renamed-fixture'
    second = reconcile(rows, first, as_of=DAY)
    assert primary(first)['record_id'] == primary(second)['record_id']
    assert primary(second)['route_group_slug'] == 'renamed-fixture'


def test_removed_rows_retained_not_declared_discontinued():
    first = registry()
    second = reconcile([], first, as_of=DAY)
    assert len(second['records']) == 3
    assert all(r['lifecycle'] == 'missing_from_source' for r in second['records'])
    assert all(effective_status(r, 'availability', DAY) == 'not_yet_reviewed' for r in second['records'])
    returned = reconcile(fixture_rows(), second, as_of=DAY)
    assert len(returned['records']) == 3
    assert all(r['lifecycle'] == 'active' for r in returned['records'])
    assert validate_registry(returned) == []


def test_raw_verified_labels_never_promote_fields():
    data = registry()
    assert all(not r['field_reviews'] for r in data['records'])
    result = summarize(data, DAY)
    assert result['counts']['accepted_research_fields'] == 0
    assert result['approved_field_coverage_percent'] == 0
    assert result['full_research_completion_percent'] is None


def test_claims_are_not_inherited_through_slug_collision():
    claims = [{'tool_id': 'fixture-tool', 'claim_id': 'fixture-claim'}]
    data = reconcile(fixture_rows(), claims=claims, as_of=DAY)
    legacy = next(r for r in data['records'] if r['source_key'] == 'legacy:fixture-tool')
    assert primary(data)['imported']['claim_ids_recorded'] == ['fixture-claim']
    assert legacy['imported']['claim_ids_recorded'] == []


def test_review_is_field_scoped_and_preserves_original_registry():
    first = registry(); rid = primary(first)['record_id']
    second = apply_review(first, rid, 'functionality', fixture_review())
    assert not primary(first)['field_reviews']
    assert effective_status(primary(second), 'functionality', DAY) == 'source_verified'
    assert effective_status(primary(second), 'pricing', DAY) == 'not_yet_reviewed'
    assert summarize(second, DAY)['counts']['partially_reviewed_listings'] == 1
    assert validate_registry(second) == []


@pytest.mark.parametrize('field,status', [('pricing','source_verified'), ('identity','source_verified'),
    ('official_website','source_verified'), ('security','pricing_verified'), ('functionality','website_verified'),
    ('pricing','hands_on_tested'), ('functionality','discontinued_or_unavailable')])
def test_verification_classes_are_not_interchangeable(field, status):
    data = registry()
    with pytest.raises(ValueError):
        apply_review(data, primary(data)['record_id'], field, fixture_review(status))


def test_same_collector_and_reviewer_rejected():
    data = registry(); review = fixture_review(); review['reviewer_id'] = review['collector_id']
    with pytest.raises(ValueError, match='Distinct'):
        apply_review(data, primary(data)['record_id'], 'functionality', review)


@pytest.mark.parametrize('change', [
    {'sources': []}, {'rationale': ''}, {'reviewed_at': '2999-01-01'},
    {'expires_at': '2019-01-01'}, {'sources': 'not a list'}, {'value': None}])
def test_incomplete_or_future_review_rejected(change):
    data = registry(); review = dict(fixture_review(), **change)
    with pytest.raises(ValueError):
        apply_review(data, primary(data)['record_id'], 'functionality', review)


def test_exact_source_url_and_collection_date_required():
    data = registry(); review = fixture_review()
    review['sources'][0]['url'] = 'https://user:password@example.com/'
    with pytest.raises(ValueError):
        apply_review(data, primary(data)['record_id'], 'functionality', review)
    review = fixture_review(); review['sources'][0]['collected_at'] = '2021-01-01'
    with pytest.raises(ValueError):
        apply_review(data, primary(data)['record_id'], 'functionality', review)


def test_pricing_requires_official_pricing_source():
    data = registry(); review = fixture_review('pricing_verified')
    with pytest.raises(ValueError, match='official pricing'):
        apply_review(data, primary(data)['record_id'], 'pricing', review)
    review['sources'][0]['source_type'] = 'official_pricing'
    result = apply_review(data, primary(data)['record_id'], 'pricing', review)
    assert effective_status(primary(result), 'pricing', DAY) == 'pricing_verified'


def test_hands_on_requires_actual_test_documentation():
    data = registry(); review = fixture_review('hands_on_tested')
    with pytest.raises(ValueError, match='documented test'):
        apply_review(data, primary(data)['record_id'], 'hands_on', review)
    review.update(test_artifact='fixture-only.md', test_procedure='Fixture procedure', test_outcome='Fixture result')
    result = apply_review(data, primary(data)['record_id'], 'hands_on', review)
    assert summarize(result, DAY)['counts']['hands_on_tested'] == 1


def test_expiry_is_effective_without_overwriting_historical_review():
    data = registry(); review = fixture_review(); review['expires_at'] = '2020-02-01'
    result = apply_review(data, primary(data)['record_id'], 'functionality', review)
    assert effective_status(primary(result), 'functionality', '2020-01-31') == 'source_verified'
    assert effective_status(primary(result), 'functionality', '2020-02-01') == 'needs_reverification'
    assert primary(result)['field_reviews']['functionality']['status'] == 'source_verified'


def test_source_changes_preserve_history_and_require_reverification():
    data = registry()
    reviewed = apply_review(data, primary(data)['record_id'], 'functionality', fixture_review())
    rows = fixture_rows(); rows[0]['name'] = 'Changed fixture name'
    changed = reconcile(rows, reviewed, as_of=DAY)
    assert primary(changed)['field_reviews']['functionality']['status'] == 'needs_reverification'
    assert reviewed['audit_log'][-1]['after']['status'] == 'source_verified'
    assert validate_registry(changed) == []


def test_audit_chain_and_direct_state_tampering_detected():
    data = registry(); data['audit_log'][0]['date'] = '2001-01-01'
    assert 'Audit chain mismatch' in validate_registry(data)
    data = registry(); primary(data)['field_reviews']['functionality'] = fixture_review()
    assert 'Field state is not backed by the review audit trail' in validate_registry(data)


def test_vendor_claim_is_not_independent_verification():
    data = registry(); review = fixture_review('vendor_claimed')
    review['sources'][0]['source_type'] = 'vendor_submission'
    result = apply_review(data, primary(data)['record_id'], 'functionality', review)
    assert summarize(result, DAY)['counts']['accepted_research_fields'] == 0


def test_dashboard_escapes_imported_content():
    rows = [{'slug': 'fixture', 'name': '<img src=x onerror=alert(1)>'}]
    text = dashboard_html(summarize(reconcile(rows, as_of=DAY), DAY))
    assert '<img src=x' not in text
    assert '&lt;img src=x' in text
    assert 'Read-only local snapshot' in text


def test_real_registry_accounts_for_catalogue_without_awarding_new_verification():
    from catalogue_verification import rows_of
    catalogue = json.loads((ROOT / 'data/tools-v1.json').read_text())
    stored = json.loads((ROOT / 'data/catalog/verification-registry-v1.json').read_text())
    ledger = json.loads((ROOT / 'data/evidence/evidence-ledger.json').read_text())
    assert validate_registry(stored) == []
    assert reconcile(catalogue, stored, ledger['claims'], DAY) == stored
    summary = summarize(stored, DAY)
    assert summary['counts']['active_listings'] == len(rows_of(catalogue))
    assert len(summary['queue']) == len(rows_of(catalogue))
    assert not any(r['field_reviews'] for r in stored['records'])


def test_schema_and_runtime_status_vocabulary_match():
    schema = json.loads((ROOT / 'data/schemas/catalogue-verification.schema.json').read_text())
    assert set(schema['$defs']['review']['properties']['status']['enum']) == set(STATUSES)
    assert set(schema['$defs']['record']['properties']['field_reviews']['propertyNames']['enum']) == set(FIELDS)


@pytest.mark.parametrize('payload', [None, [], {}, {'schema_version': 'catalogue-verification-v1', 'records': [None], 'audit_log': []}, {'schema_version': 'catalogue-verification-v1', 'records': [], 'audit_log': [None]}])
def test_malformed_registry_is_reported_not_crashed(payload):
    assert validate_registry(payload)


def test_audit_attribution_checked_even_after_hash_recalculation():
    from catalogue_verification import digest
    data = registry()
    reviewed = apply_review(data, primary(data)['record_id'], 'functionality', fixture_review())
    event = reviewed['audit_log'][-1]
    event['reviewer_id'] = 'other-fixture-reviewer'
    event['event_hash'] = digest({k: v for k, v in event.items() if k != 'event_hash'})
    assert 'Review audit attribution mismatch' in validate_registry(reviewed)


def test_operations_sidecar_is_not_public_runtime_data():
    from build_public_artifact import RUNTIME_DATA, PUBLIC_DIRS
    assert 'verification-registry-v1.json' not in RUNTIME_DATA
    assert 'reports' not in PUBLIC_DIRS
    assert 'data' not in PUBLIC_DIRS
