#!/usr/bin/env python3
"""Prepare source-only identity triage. No network research or merge approvals."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from build_catalogue_verification import ROOT, REGISTRY, atomic_json
from catalogue_verification import digest, validate_registry


def build_batch(registry, limit=10):
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError('Limit must be a positive integer')
    if validate_registry(registry):
        raise ValueError('Invalid registry')
    groups = defaultdict(list)
    for record in registry['records']:
        if record['lifecycle'] == 'active':
            groups[record['route_group_slug']].append(record)
    candidates = []
    for slug, records in sorted(groups.items()):
        if len(records) < 2:
            continue
        names = {str(r['imported'].get('name_recorded') or '').strip().casefold() for r in records}
        same_name = len(names) == 1 and '' not in names
        candidates.append({
            'route_slug': slug,
            'priority': 'name_disagreement' if not same_name else 'shared_route',
            'name_match_only': same_name,
            'proposal': 'retain_separate_records_pending_independent_identity_review',
            'approved_merge': False,
            'required_evidence': ['dated official product identity and ownership source',
                                  'exact source-row comparison including conflicting facts',
                                  'canonical route and redirect impact assessment',
                                  'independent reviewer decision and reversible migration plan'],
            'records': [{'record_id': r['record_id'], 'source_key': r['source_key'],
                         'source_hash': r['imported']['source_hash'],
                         'source_index': r['imported']['source_index'],
                         'name_recorded': r['imported'].get('name_recorded'),
                         'website_recorded_not_verified': r['imported'].get('official_website_recorded'),
                         'legacy_claim_references_not_approval': r['imported'].get('claim_ids_recorded', [])}
                        for r in sorted(records, key=lambda r: r['source_key'])]})
    candidates.sort(key=lambda g: (g['name_match_only'], g['route_slug']))
    return {'schema_version': 'identity-triage-v1', 'registry_digest': digest(registry),
            'scope': 'Repository source triage only; no independent external verification',
            'total_shared_route_groups': len(candidates), 'batch_limit': limit,
            'groups': candidates[:limit], 'remaining_groups': max(0, len(candidates) - limit)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=10)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/verification/identity-batch.json')
    args = parser.parse_args()
    batch = build_batch(json.loads(REGISTRY.read_text()), args.limit)
    atomic_json(args.output, batch)
    print(json.dumps({'prepared_groups': len(batch['groups']), 'remaining_groups': batch['remaining_groups'],
                      'source_or_registry_modified': False}, indent=2))


if __name__ == '__main__':
    main()
