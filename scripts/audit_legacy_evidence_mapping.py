#!/usr/bin/env python3
"""Audit legacy evidence joins and freshness without awarding verification."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
from urllib.parse import urlsplit

from build_catalogue_verification import ROOT, REGISTRY, atomic_json
from catalogue_verification import digest, iso_day, validate_registry

# Exact path hints only. Unlisted paths remain unresolved; no keyword guesses.
FIELD_HINTS = {
    'factual_profile.capabilities': 'core_features',
    'factual_profile.limitations': 'limitations',
    'factual_profile.platforms': 'platforms',
    'factual_profile.pricing_model': 'pricing',
    'factual_profile.trial_status': 'free_trial',
    'factual_profile.core_use_case': 'functionality',
    'factual_profile.target_user': 'target_audience',
    'factual_profile.free_plan_status': 'free_plan',
    'factual_profile.pricing': 'pricing',
    'factual_profile.pricing_status': 'pricing',
    'pricing.tiers': 'pricing', 'pricing.model': 'pricing',
    'pricing.freePlan': 'free_plan', 'pricing.freeTrial': 'free_trial',
}


def indexed(rows, key):
    if not isinstance(rows, list):
        raise ValueError('Expected a list of evidence objects')
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError('Missing evidence identity: ' + key)
        if row[key] in result:
            raise ValueError('Duplicate evidence identity: ' + row[key])
        result[row[key]] = row
    return result


def valid_day(value):
    try:
        return iso_day(value)
    except (ValueError, TypeError):
        return None


def audit_mapping(registry, ledger, as_of):
    today = iso_day(as_of)
    if validate_registry(registry):
        raise ValueError('Invalid registry')
    if not isinstance(ledger, dict):
        raise ValueError('Invalid ledger')
    claims = indexed(ledger.get('claims'), 'claim_id')
    sources = indexed(ledger.get('sources'), 'source_id')
    primary = {r['source_key'][8:]: r for r in registry['records']
               if r['source_key'].startswith('primary:') and r['lifecycle'] == 'active'}
    rows = []
    used_sources = set()
    for cid, claim in sorted(claims.items()):
        issues = ['independent_editorial_mapping_pending']
        record = primary.get(claim.get('tool_id'))
        if record is None:
            issues.append('no_active_explicit_id_record')
        field = FIELD_HINTS.get(claim.get('field_path'))
        if field is None:
            issues.append('field_mapping_unresolved')
        if claim.get('status') not in {'verified', 'verified_official'}:
            issues.append('legacy_status_not_verified')
        if not isinstance(claim.get('supporting_excerpt'), str) or not claim['supporting_excerpt'].strip():
            issues.append('supporting_excerpt_missing')
        dates = {key: valid_day(claim.get(key)) for key in ('accessed_at', 'verified_at', 'stale_after')}
        for key, day in dates.items():
            if day is None:
                issues.append(key + '_missing_or_invalid')
            elif key != 'stale_after' and day > today:
                issues.append(key + '_in_future')
        if dates['stale_after'] and dates['stale_after'] <= today:
            issues.append('reverification_due')
        if dates['accessed_at'] and dates['verified_at'] and dates['accessed_at'] > dates['verified_at']:
            issues.append('collection_after_verification')
        if dates['stale_after'] and dates['verified_at'] and dates['stale_after'] <= dates['verified_at']:
            issues.append('invalid_expiry_order')
        refs = claim.get('source_ids')
        if not isinstance(refs, list) or any(not isinstance(s, str) for s in refs):
            raise ValueError('Invalid source reference list: ' + cid)
        if not refs:
            issues.append('source_references_missing')
        if len(refs) != len(set(refs)):
            issues.append('duplicate_source_reference')
        source_rows = []
        for sid in refs:
            source = sources.get(sid)
            used_sources.add(sid)
            source_issues = []
            if source is None:
                source_issues.append('source_not_found')
            else:
                try:
                    url = urlsplit(source.get('url', ''))
                    safe = url.scheme == 'https' and bool(url.hostname) and not url.username and not url.password
                except (TypeError, ValueError, AttributeError):
                    safe = False
                if not safe:
                    source_issues.append('source_https_url_invalid')
                if source.get('status') != 'active':
                    source_issues.append('source_not_active')
                for key in ('accessed_at', 'verified_at'):
                    day = valid_day(source.get(key))
                    if day is None or day > today:
                        source_issues.append('source_' + key + '_invalid_or_future')
            issues.extend(source_issues)
            source_rows.append({'source_id': sid, 'recorded_source': source, 'issues': source_issues})
        rows.append({'claim_id': cid, 'claim_digest': digest(claim), 'tool_id_recorded': claim.get('tool_id'),
                     'record_id_candidate': record['record_id'] if record else None,
                     'join_scope': 'active_explicit_id_only', 'field_path_recorded': claim.get('field_path'),
                     'field_candidate_not_approved': field, 'legacy_status_recorded': claim.get('status'),
                     'issues': sorted(set(issues)), 'sources': source_rows, 'approval': 'pending',
                     'may_promote_verification': False})
    return {'schema_version': 'legacy-evidence-mapping-audit-v1', 'as_of': as_of,
            'scope': 'Repository metadata only; URLs and claims not independently checked',
            'registry_digest': digest(registry), 'ledger_digest': digest(ledger),
            'counts': {'claims': len(rows), 'sources': len(sources),
                       'explicit_id_join_candidates': sum(r['record_id_candidate'] is not None for r in rows),
                       'field_mapping_candidates': sum(r['field_candidate_not_approved'] is not None for r in rows),
                       'approved_mappings': 0},
            'issue_counts': dict(sorted(Counter(i for r in rows for i in r['issues']).items())),
            'unreferenced_source_ids': sorted(set(sources) - used_sources), 'claims': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', default=date.today().isoformat())
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/verification/legacy-evidence-mapping.json')
    args = parser.parse_args()
    result = audit_mapping(json.loads(REGISTRY.read_text()),
                           json.loads((ROOT / 'data/evidence/evidence-ledger.json').read_text()), args.as_of)
    atomic_json(args.output, result)
    print(json.dumps({'counts': result['counts'], 'issue_counts': result['issue_counts']}, indent=2))


if __name__ == '__main__':
    main()
