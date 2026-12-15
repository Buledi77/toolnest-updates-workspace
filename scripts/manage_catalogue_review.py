#!/usr/bin/env python3
"""Prepare an offline field review; dry-run by default. Not an auth/API boundary.

--write requires a reviewed evidence file. Changes still require authenticated
repository review. Distinct actor-ID strings do not establish real identities.
"""
import argparse
import json
from pathlib import Path

from build_catalogue_verification import ROOT, REGISTRY, atomic_json
from catalogue_verification import apply_review, digest, reconcile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', type=Path, default=REGISTRY)
    parser.add_argument('--record-id', required=True)
    parser.add_argument('--field', required=True)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    current = json.loads(args.registry.read_text())
    review = json.loads(args.review.read_text())
    catalogue = json.loads((ROOT / 'data/tools-v1.json').read_text())
    claims = json.loads((ROOT / 'data/evidence/evidence-ledger.json').read_text()).get('claims', [])
    if reconcile(catalogue, current, claims, review.get('reviewed_at')) != current:
        raise SystemExit('Reconcile registry drift before preparing a review')
    result = apply_review(current, args.record_id, args.field, review)
    if args.write:
        backup = ROOT / 'reports/verification/backups' / (digest(current) + '.json')
        atomic_json(backup, current)
        atomic_json(args.registry, result)
    print(json.dumps({'mode': 'written_for_repository_review' if args.write else 'dry_run_no_changes',
                      'record_id': args.record_id, 'field': args.field,
                      'proposed_status': review['status'], 'source_catalogue_modified': False}, indent=2))


if __name__ == '__main__':
    main()
