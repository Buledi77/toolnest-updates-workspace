#!/usr/bin/env python3
"""Reconcile the offline verification registry; build an actual-count read-only dashboard.

No source fetching, product merging, verification promotion or public deployment.
"""
import argparse
from collections import Counter, defaultdict
from datetime import date
import html
import json
from pathlib import Path
import tempfile
import os

from catalogue_verification import (FIELDS, REQUIRED_RESEARCH_FIELDS, ACCEPTED,
                                    effective_status, reconcile, rows_of, validate_registry)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / 'data/catalog/verification-registry-v1.json'


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=1)
            stream.write('\n')
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def summarize(registry, as_of):
    if validate_registry(registry):
        raise ValueError('Cannot report an invalid registry')
    active = [r for r in registry['records'] if r['lifecycle'] == 'active']
    groups = defaultdict(list)
    imported = Counter()
    partial = complete = hands_on = updates = discontinued = conflicts = accepted_fields = 0
    queue = []
    for record in active:
        groups[record['route_group_slug']].append(record['record_id'])
        imported[record['imported'].get('verification_label_recorded') or 'Unknown recorded label'] += 1
        statuses = {field: effective_status(record, field, as_of) for field in FIELDS}
        accepted = sum(statuses[field] in ACCEPTED for field in REQUIRED_RESEARCH_FIELDS)
        accepted_fields += accepted
        complete += accepted == len(REQUIRED_RESEARCH_FIELDS)
        partial += 0 < accepted < len(REQUIRED_RESEARCH_FIELDS)
        hands_on += statuses['hands_on'] == 'hands_on_tested'
        needs_update = 'needs_reverification' in statuses.values()
        updates += needs_update
        discontinued += statuses['availability'] == 'discontinued_or_unavailable'
        has_conflict = bool(record.get('conflicts')) or record['imported'].get('verification_label_recorded') == 'Conflicting sources'
        conflicts += has_conflict
        missing = [field for field in REQUIRED_RESEARCH_FIELDS if statuses[field] not in ACCEPTED]
        score = 100 * has_conflict + 50 * needs_update + len(missing)
        reasons = (['recorded_conflict_needs_review'] if has_conflict else []) + (['reverification_due'] if needs_update else [])
        if not record['imported'].get('official_website_recorded'):
            score += 15; reasons.append('official_url_not_recorded')
        queue.append({'record_id': record['record_id'], 'source_key': record['source_key'],
                      'name': record['imported']['name_recorded'], 'route_slug': record['route_group_slug'],
                      'priority_score': score, 'reasons': reasons + ['legacy_evidence_mapping_pending'],
                      'missing_review_fields': missing, 'popularity_rank': None, 'traffic_rank': None})
    for row in queue:
        if len(groups[row['route_slug']]) > 1:
            row['priority_score'] += 30
            row['reasons'].append('shared_route_identity_review')
    queue.sort(key=lambda row: (-row['priority_score'], row['source_key']))
    for index, row in enumerate(queue, 1):
        row['queue_rank'] = index
    denominator = len(active) * len(REQUIRED_RESEARCH_FIELDS)
    return {'schema_version': 'verification-dashboard-v1', 'as_of': as_of,
            'scope': 'offline registry rows, not live database products; existing research not auto-approved',
            'counts': {'total_registry_records': len(registry['records']), 'active_listings': len(active),
                       'missing_from_source': len(registry['records']) - len(active),
                       'unique_route_groups': len(groups), 'shared_route_groups': sum(len(v) > 1 for v in groups.values()),
                       'fully_reviewed_listings': complete, 'partially_reviewed_listings': partial,
                       'without_accepted_field_reviews': len(active) - complete - partial,
                       'hands_on_tested': hands_on, 'requiring_updates': updates,
                       'discontinued_or_unavailable': discontinued, 'records_with_conflict_signals': conflicts,
                       'accepted_research_fields': accepted_fields, 'required_research_fields': denominator},
            'approved_field_coverage_percent': round(100 * accepted_fields / denominator, 2) if denominator else None,
            'full_research_completion_percent': None,
            'imported_display_labels_not_independent_approval': dict(sorted(imported.items())),
            'identity_review_groups': [{'route_slug': slug, 'record_ids': sorted(ids), 'resolution': 'unapproved_no_merge'}
                                       for slug, ids in sorted(groups.items()) if len(ids) > 1],
            'queue': queue}


def dashboard_html(summary):
    esc = lambda value: html.escape(str(value), quote=True)
    cards = ''.join(f'<article><strong>{esc(value)}</strong><span>{esc(key.replace("_", " "))}</span></article>'
                    for key, value in summary['counts'].items())
    rows = ''.join('<tr><td>' + '</td><td>'.join(esc(value) for value in
                   (r['queue_rank'], r['name'], r['source_key'], r['priority_score'], ', '.join(r['reasons']))) + '</td></tr>'
                   for r in summary['queue'])
    labels = ''.join(f'<li>{esc(k)}: {v}</li>' for k, v in summary['imported_display_labels_not_independent_approval'].items())
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>ToolNest research operations — local snapshot</title>
<style>*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;color:#19342e;background:#f3f7f5;margin:0}main{max-width:1200px;margin:auto;padding:24px}h1{line-height:1.15}a{color:#0b5b47}.note{background:#fff3da;border-left:4px solid #9a6800;padding:16px}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:24px 0}article{background:#fff;border:1px solid #cbded6;border-radius:12px;padding:16px}article strong{display:block;font-size:2rem}article span{display:block}.scroll{overflow:auto;background:#fff;border:1px solid #cbded6}table{border-collapse:collapse;width:100%;min-width:850px}th,td{text-align:left;border-bottom:1px solid #dbe5e0;padding:12px;vertical-align:top}th{background:#e8f2ec}input{padding:12px;border:1px solid #668c7d;border-radius:8px;width:100%;font:inherit}input:focus-visible{outline:3px solid #0b5b47;outline-offset:3px}[hidden]{display:none!important}</style></head><body><main>
<a href="#queue">Skip to research queue</a><p>TOOLNEST · RESEARCH OPERATIONS</p><h1>Verification and identity review</h1>
<div class="note"><strong>Read-only local snapshot — not a public admin application.</strong> No login, assignment or approval endpoint is exposed. Imported labels are not new verification. Route groups are unresolved proposals, not merged products.</div>
''' + f'<p>Snapshot: {esc(summary["as_of"])}. Counts derive from the actual sidecar registry.</p><div class="metrics">{cards}</div>' + '''
<h2>Understand these numbers</h2><p>Fully reviewed means all 20 required research fields have accepted, unexpired reviews in this new workflow. Hands-on testing is separate. Zero accepted fields at import does not erase existing research; legacy evidence still needs independent mapping and approval. Overall research completion is not yet measured.</p>
<h2>Legacy labels (preserved, not promoted)</h2><ul>''' + labels + '''</ul>
<section id="queue"><h2>Prioritized research queue</h2><p>Ordering uses recorded conflicts, reverification, shared routes and missing official URLs. Traffic and popularity remain unknown. Each row is a distinct listing; no records were deleted.</p>
<label for="filter">Filter by product, stable source key or reason</label><input id="filter" type="search" placeholder="Search queue…"><p id="count" role="status" aria-live="polite"></p>
<div class="scroll" tabindex="0" aria-label="Research queue, scroll horizontally on narrow screens"><table><thead><tr><th>Rank</th><th>Product</th><th>Source key</th><th>Priority</th><th>Reasons</th></tr></thead><tbody>''' + rows + '''</tbody></table></div></section>
<script>(function(){var input=document.getElementById('filter'),rows=Array.from(document.querySelectorAll('tbody tr')),count=document.getElementById('count');function update(){var term=input.value.trim().toLowerCase(),n=0;rows.forEach(function(row){row.hidden=term&&!row.textContent.toLowerCase().includes(term);if(!row.hidden)n++;});count.textContent=n+' of '+rows.length+' listing records shown';}input.addEventListener('input',update);update();})();</script>
</main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry', type=Path, default=REGISTRY)
    parser.add_argument('--as-of', default=date.today().isoformat())
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/verification')
    parser.add_argument('--check', action='store_true', help='Fail on registry drift; never rewrite registry')
    args = parser.parse_args()
    catalogue = json.loads((ROOT / 'data/tools-v1.json').read_text())
    ledger = json.loads((ROOT / 'data/evidence/evidence-ledger.json').read_text())
    previous = json.loads(args.registry.read_text()) if args.registry.exists() else None
    result = reconcile(catalogue, previous, ledger.get('claims', []), args.as_of)
    if args.check:
        if previous != result:
            raise SystemExit('Verification registry drift: reconcile and review the diff')
    else:
        atomic_json(args.registry, result)
    summary = summarize(result, args.as_of)
    args.output.mkdir(parents=True, exist_ok=True)
    atomic_json(args.output / 'summary.json', summary)
    (args.output / 'dashboard.html').write_text(dashboard_html(summary), encoding='utf-8')
    print(json.dumps({'counts': summary['counts'], 'dashboard': str(args.output / 'dashboard.html')}, indent=2))


if __name__ == '__main__':
    main()
