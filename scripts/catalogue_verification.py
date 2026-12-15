"""Non-destructive identity and field-level review sidecar for the mixed catalogue.

This is an offline, Git-reviewed operations foundation, NOT an authenticated admin
service. Recorded legacy labels never automatically become accepted verification.
"""
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5

VERSION = 'catalogue-verification-v1'
FIELDS = ('identity', 'official_website', 'functionality', 'core_features',
          'advanced_capabilities', 'pricing', 'free_plan', 'free_trial', 'usage_limits',
          'platforms', 'integrations', 'api', 'security', 'privacy', 'deployment',
          'support', 'target_audience', 'alternatives', 'limitations', 'availability', 'hands_on')
REQUIRED_RESEARCH_FIELDS = tuple(field for field in FIELDS if field != 'hands_on')
STATUSES = ('not_yet_reviewed', 'website_verified', 'source_verified', 'pricing_verified',
            'hands_on_tested', 'vendor_claimed', 'needs_reverification', 'discontinued_or_unavailable')
ACCEPTED = {'website_verified', 'source_verified', 'pricing_verified', 'hands_on_tested'}
SCOPED = {'website_verified': {'identity', 'official_website'}, 'pricing_verified': {'pricing'},
          'hands_on_tested': {'hands_on'}, 'discontinued_or_unavailable': {'availability'}}
PRIMARY_TYPES = {'official_product', 'official_documentation', 'official_pricing',
                 'official_changelog', 'official_security', 'official_privacy'}
SLUG = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def iso_day(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Expected an ISO calendar date')
    return date.fromisoformat(value)


def rows_of(data):
    rows = data if isinstance(data, list) else data.get('tools', []) + data.get('directory_listings', [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError('Catalogue must contain object rows')
    return rows


def source_key(row):
    kind = 'primary' if row.get('id') else 'legacy'
    key = row.get('id') or row.get('slug')
    if not isinstance(key, str) or not SLUG.fullmatch(key):
        raise ValueError('Every source row needs a valid explicit ID or legacy slug')
    return kind + ':' + key


def record_id(key):
    return 'tnv-' + str(uuid5(NAMESPACE_URL, 'toolnest:catalogue-verification:' + key))


def append_event(registry, event):
    entry = dict(event)
    entry['previous_event_hash'] = registry['audit_log'][-1]['event_hash'] if registry['audit_log'] else None
    entry['event_hash'] = digest(entry)
    registry['audit_log'].append(entry)


def import_snapshot(row, index, claims):
    trust = row.get('toolnestTrust') or {}
    category = row.get('category')
    return {'source_index': index, 'source_hash': digest(row), 'tool_id_recorded': row.get('id'),
            'slug_recorded': row.get('slug') or row.get('id'), 'name_recorded': row.get('name'),
            'official_website_recorded': row.get('site') or trust.get('officialSiteUrl') or None,
            'category_recorded': row.get('cat') or (category.get('label') if isinstance(category, dict) else category),
            'verification_label_recorded': trust.get('verificationStatus'),
            'pricing_status_raw': row.get('pricing_status'), 'pricing_label_recorded': trust.get('pricingStatus'),
            'last_checked_recorded': trust.get('lastChecked'),
            # Slug collisions must not inherit primary-record claim approval.
            'claim_ids_recorded': sorted(c['claim_id'] for c in claims if row.get('id') and c.get('tool_id') == row['id']),
            'claim_join_scope': 'explicit_id_only' if row.get('id') else 'no_claim_inheritance',
            'legacy_evidence_review': 'pending_independent_mapping'}


def reconcile(data, previous=None, claims=(), as_of=None):
    """Preserve every source row and every previous review; never merge by route."""
    day = as_of or date.today().isoformat()
    iso_day(day)
    registry = deepcopy(previous) if previous else {'schema_version': VERSION, 'records': [], 'audit_log': []}
    errors = validate_registry(registry)
    if errors:
        raise ValueError('; '.join(errors))
    existing = {r['source_key']: r for r in registry['records']}
    seen = set()
    for index, row in enumerate(rows_of(data)):
        key = source_key(row)
        if key in seen:
            raise ValueError('Duplicate source identity: ' + key)
        seen.add(key)
        snapshot = import_snapshot(row, index, claims)
        record = existing.get(key)
        if record is None:
            record = {'record_id': record_id(key), 'source_key': key, 'lifecycle': 'active',
                      'route_group_slug': row.get('slug') or row.get('id'),
                      'identity_resolution': 'unapproved', 'imported': snapshot,
                      'field_reviews': {}, 'conflicts': [], 'research_assignment': None}
            # Absence in field_reviews means explicitly NOT YET REVIEWED. Sparse
            # storage preserves clarity without 13,000 identical empty objects.
            registry['records'].append(record)
            append_event(registry, {'action': 'source_import', 'record_id': record['record_id'],
                                   'date': day, 'source_hash': snapshot['source_hash'], 'actor': 'catalogue-import-v1'})
        else:
            if record['imported']['source_hash'] != snapshot['source_hash']:
                for review in record['field_reviews'].values():
                    if review['status'] in ACCEPTED:
                        review['status_before_source_change'] = review['status']
                        review['status'] = 'needs_reverification'
                append_event(registry, {'action': 'source_changed', 'record_id': record['record_id'],
                                       'date': day, 'old_hash': record['imported']['source_hash'],
                                       'new_hash': snapshot['source_hash'], 'actor': 'catalogue-import-v1'})
            if record['lifecycle'] != 'active':
                append_event(registry, {'action': 'source_returned', 'record_id': record['record_id'],
                                       'date': day, 'actor': 'catalogue-import-v1'})
            record['imported'] = snapshot
            record['route_group_slug'] = row.get('slug') or row.get('id')
            record['lifecycle'] = 'active'
    for record in registry['records']:
        if record['source_key'] not in seen and record['lifecycle'] != 'missing_from_source':
            record['lifecycle'] = 'missing_from_source'
            append_event(registry, {'action': 'source_missing', 'record_id': record['record_id'],
                                   'date': day, 'actor': 'catalogue-import-v1'})
    registry['records'].sort(key=lambda record: record['record_id'])
    errors = validate_registry(registry)
    if errors:
        raise ValueError('; '.join(errors))
    return registry


def effective_status(record, field, as_of):
    review = record['field_reviews'].get(field)
    if not review:
        return 'not_yet_reviewed'
    if review['status'] in ACCEPTED and iso_day(review['expires_at']) <= iso_day(as_of):
        return 'needs_reverification'
    return review['status']


def check_review(field, review):
    if not isinstance(review, dict) or field not in FIELDS or review.get('status') not in STATUSES:
        raise ValueError('Unknown field or verification status')
    status = review['status']
    if status in SCOPED and field not in SCOPED[status]:
        raise ValueError('Verification status is not valid for this field')
    if status == 'source_verified' and field in {'identity', 'official_website', 'pricing', 'hands_on'}:
        raise ValueError('Identity, pricing and hands-on work require their specific verification types')
    collector, reviewer = review.get('collector_id'), review.get('reviewer_id')
    actor_pattern = r'[A-Za-z][A-Za-z0-9._:-]{1,79}'
    if not all(isinstance(actor, str) and re.fullmatch(actor_pattern, actor) for actor in (collector, reviewer)) or collector == reviewer:
        raise ValueError('Distinct accountable collector and reviewer IDs are required')
    checked = iso_day(review.get('reviewed_at'))
    if checked > date.today() or not str(review.get('rationale') or '').strip():
        raise ValueError('Review needs a non-future date and rationale')
    sources = review.get('sources', [])
    if not isinstance(sources, list) or any(not isinstance(source, dict) for source in sources):
        raise ValueError('Sources must be a list of evidence objects')
    if status in ACCEPTED | {'discontinued_or_unavailable', 'vendor_claimed'}:
        if 'value' not in review or review['value'] is None or not sources:
            raise ValueError('Accepted/vendor claims require a value and exact evidence sources')
        expiry = iso_day(review.get('expires_at'))
        if expiry <= checked:
            raise ValueError('Expiry must follow the review date')
        for source in sources:
            url = urlsplit(source.get('url', ''))
            if url.scheme != 'https' or not url.hostname or url.username or url.password:
                raise ValueError('Evidence requires an HTTPS URL without credentials')
            if iso_day(source.get('collected_at')) > checked or not str(source.get('excerpt') or '').strip():
                raise ValueError('Source needs a collection date and supporting excerpt')
            if status != 'vendor_claimed' and source.get('source_type') not in PRIMARY_TYPES:
                raise ValueError('Independent verification needs documented primary-source evidence')
        if status == 'pricing_verified' and not any(s.get('source_type') == 'official_pricing' for s in sources):
            raise ValueError('Pricing verification requires official pricing evidence')
        if status == 'hands_on_tested' and not all(review.get(k) for k in ('test_artifact', 'test_procedure', 'test_outcome')):
            raise ValueError('Hands-on status requires an actual documented test artifact/procedure/outcome')


def apply_review(registry, target_id, field, review):
    """Pure offline review operation; caller saves changes for authenticated PR review.

    Distinct ID strings are a workflow constraint, not proof of authenticated people.
    Nothing here may be exposed as an unauthenticated write endpoint.
    """
    if validate_registry(registry):
        raise ValueError('Registry is invalid')
    check_review(field, review)
    result = deepcopy(registry)
    record = next((r for r in result['records'] if r['record_id'] == target_id), None)
    if record is None or record['lifecycle'] != 'active':
        raise ValueError('Review target must be an active known record')
    before = deepcopy(record['field_reviews'].get(field))
    record['field_reviews'][field] = deepcopy(review)
    append_event(result, {'action': 'field_review', 'record_id': target_id, 'field': field,
                          'date': review['reviewed_at'], 'collector_id': review['collector_id'],
                          'reviewer_id': review['reviewer_id'], 'before': before, 'after': deepcopy(review)})
    return result


def _validate_registry(registry):
    errors = []
    if not isinstance(registry, dict) or registry.get('schema_version') != VERSION or not isinstance(registry.get('records'), list) or not isinstance(registry.get('audit_log'), list):
        return ['Invalid registry envelope']
    ids, keys = set(), set()
    for record in registry['records']:
        try:
            key, rid = record['source_key'], record['record_id']
            if not re.fullmatch(r'(?:primary|legacy):[a-z0-9]+(?:-[a-z0-9]+)*', key):
                errors.append('Invalid source identity key')
            if record['route_group_slug'] != record['imported']['slug_recorded']:
                errors.append('Route grouping differs from import provenance')
            if key in keys or rid in ids or rid != record_id(key):
                errors.append('Duplicate or changed stable identity: ' + str(key))
            keys.add(key); ids.add(rid)
            if record['lifecycle'] not in {'active', 'missing_from_source'} or record['identity_resolution'] != 'unapproved':
                errors.append('Unsupported identity resolution or lifecycle')
            if not isinstance(record['imported'], dict) or not record['imported'].get('source_hash'):
                errors.append('Missing import provenance')
            for field, review in record['field_reviews'].items():
                check_review(field, review)
        except (KeyError, TypeError, ValueError) as exc:
            errors.append('Invalid record: ' + str(exc))
    previous = None
    projected_reviews = {}
    projected_hashes = {}
    projected_lifecycle = {}
    for event in registry['audit_log']:
        if event.get('previous_event_hash') != previous or event.get('event_hash') != digest({k: v for k, v in event.items() if k != 'event_hash'}):
            errors.append('Audit chain mismatch')
        previous = event.get('event_hash')
        iso_day(event.get('date'))
        rid = event.get('record_id')
        action = event.get('action')
        if rid not in ids:
            errors.append('Audit event references an unknown record')
        if action == 'source_import':
            if rid in projected_reviews:
                errors.append('Repeated source import')
            projected_reviews[rid] = {}
            projected_hashes[rid] = event.get('source_hash')
            projected_lifecycle[rid] = 'active'
        elif action == 'field_review':
            check_review(event.get('field'), event.get('after'))
            if any(event.get(k) != event['after'].get(k) for k in ('collector_id', 'reviewer_id')) or event.get('date') != event['after'].get('reviewed_at'):
                errors.append('Review audit attribution mismatch')
            if projected_lifecycle.get(rid) != 'active':
                errors.append('Review target was not active')
            if rid not in projected_reviews:
                errors.append('Review precedes source import')
            else:
                before = projected_reviews[rid].get(event.get('field'))
                if before != event.get('before'):
                    errors.append('Review history does not match previous state')
                projected_reviews[rid][event.get('field')] = deepcopy(event.get('after'))
        elif action == 'source_changed':
            if projected_hashes.get(rid) != event.get('old_hash'):
                errors.append('Source change does not match previous import')
            projected_hashes[rid] = event.get('new_hash')
            for review in projected_reviews.get(rid, {}).values():
                if review['status'] in ACCEPTED:
                    review['status_before_source_change'] = review['status']
                    review['status'] = 'needs_reverification'
        elif action in {'source_missing', 'source_returned'}:
            projected_lifecycle[rid] = 'active' if action == 'source_returned' else 'missing_from_source'
        else:
            errors.append('Unknown audit action')
    for record in registry['records']:
        rid = record.get('record_id')
        if record.get('field_reviews') != projected_reviews.get(rid):
            errors.append('Field state is not backed by the review audit trail')
        if record.get('imported', {}).get('source_hash') != projected_hashes.get(rid):
            errors.append('Import hash is not backed by the audit trail')
        if record.get('lifecycle') != projected_lifecycle.get(rid):
            errors.append('Lifecycle is not backed by the audit trail')
    return errors


def validate_registry(registry):
    """Return validation errors, including for malformed/untrusted JSON shapes."""
    try:
        return _validate_registry(registry)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return ['Malformed registry: ' + str(exc)]
