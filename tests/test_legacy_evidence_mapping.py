"""Metadata mapping cannot independently approve historical claims."""
from copy import deepcopy
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalogue_verification import reconcile
from audit_legacy_evidence_mapping import audit_mapping

DAY = '2026-12-14'


def inputs():
    registry = reconcile([{'id': 'fixture', 'name': 'Fixture'}, {'slug': 'fixture', 'name': 'Fixture'}], as_of=DAY)
    ledger = {'claims': [{'claim_id': 'fixture-claim', 'tool_id': 'fixture',
        'field_path': 'pricing.tiers', 'status': 'verified', 'supporting_excerpt': 'Synthetic fixture',
        'accessed_at': '2020-01-01', 'verified_at': '2020-01-02', 'stale_after': '2030-01-01',
        'source_ids': ['fixture-source']}],
        'sources': [{'source_id': 'fixture-source', 'url': 'https://example.com/pricing',
        'status': 'active', 'accessed_at': '2020-01-01', 'verified_at': '2020-01-02'}]}
    return registry, ledger


def test_explicit_id_only_no_promotion_or_mutation():
    registry, ledger = inputs(); before = deepcopy((registry, ledger))
    result = audit_mapping(registry, ledger, DAY)
    row = result['claims'][0]
    target = next(r for r in registry['records'] if r['source_key'] == 'primary:fixture')
    assert row['record_id_candidate'] == target['record_id']
    assert row['field_candidate_not_approved'] == 'pricing'
    assert row['issues'] == ['independent_editorial_mapping_pending']
    assert not row['may_promote_verification']
    assert result['counts']['approved_mappings'] == 0
    assert (registry, ledger) == before
    assert result == audit_mapping(registry, ledger, DAY)


def test_legacy_slug_never_inherits_claims():
    registry, ledger = inputs()
    registry = reconcile([{'slug': 'fixture', 'name': 'Fixture'}], registry, as_of=DAY)
    result = audit_mapping(registry, ledger, DAY)
    assert result['claims'][0]['record_id_candidate'] is None
    assert 'no_active_explicit_id_record' in result['claims'][0]['issues']


def test_unknown_fields_remain_unresolved():
    registry, ledger = inputs(); ledger['claims'][0]['field_path'] = 'pricing.unrecognized'
    row = audit_mapping(registry, ledger, DAY)['claims'][0]
    assert row['field_candidate_not_approved'] is None
    assert 'field_mapping_unresolved' in row['issues']


@pytest.mark.parametrize('field,value,issue', [
    ('stale_after', DAY, 'reverification_due'),
    ('stale_after', None, 'stale_after_missing_or_invalid'),
    ('verified_at', '2999-01-01', 'verified_at_in_future'),
    ('accessed_at', '2020-02-01', 'collection_after_verification'),
    ('status', 'editorial_assessment', 'legacy_status_not_verified'),
    ('supporting_excerpt', '', 'supporting_excerpt_missing'),
    ('source_ids', [], 'source_references_missing'),
    ('source_ids', ['absent'], 'source_not_found'),
])
def test_missing_stale_or_unsupported_metadata_is_flagged(field, value, issue):
    registry, ledger = inputs(); ledger['claims'][0][field] = value
    assert issue in audit_mapping(registry, ledger, DAY)['claims'][0]['issues']


@pytest.mark.parametrize('url', ['http://example.com', 'https://user:password@example.com', 'not-a-url', 'https://[broken'])
def test_invalid_evidence_url_is_not_accepted(url):
    registry, ledger = inputs(); ledger['sources'][0]['url'] = url
    assert 'source_https_url_invalid' in audit_mapping(registry, ledger, DAY)['claims'][0]['issues']


@pytest.mark.parametrize('kind', ['claims', 'sources'])
def test_duplicate_identity_rejected(kind):
    registry, ledger = inputs(); ledger[kind].append(deepcopy(ledger[kind][0]))
    with pytest.raises(ValueError, match='Duplicate'):
        audit_mapping(registry, ledger, DAY)


def test_missing_reference_and_unused_source_remain_visible():
    registry, ledger = inputs(); ledger['claims'][0]['source_ids'] = ['missing']
    result = audit_mapping(registry, ledger, DAY)
    assert result['unreferenced_source_ids'] == ['fixture-source']
    assert result['claims'][0]['sources'][0]['recorded_source'] is None


def test_bad_source_reference_shape_rejected():
    registry, ledger = inputs(); ledger['claims'][0]['source_ids'] = 'fixture-source'
    with pytest.raises(ValueError):
        audit_mapping(registry, ledger, DAY)
