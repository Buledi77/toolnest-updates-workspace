#!/usr/bin/env python3
"""Build reproducible repository-only identity dossiers. Never approves merges."""
import argparse
from copy import deepcopy
from html.parser import HTMLParser
import json
import posixpath
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

from build_catalogue_verification import ROOT, REGISTRY, atomic_json
from build_identity_review_batch import build_batch
from catalogue_verification import digest, rows_of, source_key
from build_public_artifact import PUBLIC_DIRS

ORIGIN = 'https://www.toolnestai.tech'


def local_path(url, page='/index.html'):
    """Resolve exact same-origin HTML references; never substring-match a slug."""
    parsed = urlsplit(urljoin(ORIGIN + page, url))
    if parsed.scheme not in ('https', 'http') or parsed.netloc not in ('www.toolnestai.tech', 'toolnestai.tech'):
        return None
    return posixpath.normpath(unquote(parsed.path))


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.canonicals = []
        self.robots = []
        self.has_base = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'base':
            self.has_base = True
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
        if tag == 'link' and 'canonical' in attrs.get('rel', '').lower().split():
            self.canonicals.append(attrs.get('href', ''))
        if tag == 'meta' and attrs.get('name', '').lower() == 'robots':
            self.robots.append(attrs.get('content', ''))


def field_differences(records, sources):
    """Preserve absent versus null, types and exact raw values; no semantic inference."""
    keys = sorted({key for record in records for key in sources[record['source_key']]})
    result = []
    for key in keys:
        values = [{'source_key': record['source_key'], 'present': key in sources[record['source_key']],
                   'value': deepcopy(sources[record['source_key']].get(key))} for record in records]
        if len({digest({'present': v['present'], 'value': v['value']}) for v in values}) > 1:
            result.append({'field': key, 'classification': 'raw_difference_not_confirmed_conflict', 'values': values})
    return result


def build_dossiers(registry, catalogue, root=ROOT, limit=10):
    batch = build_batch(registry, limit)
    sources = {}
    for row in rows_of(catalogue):
        key = source_key(row)
        if key in sources:
            raise ValueError('Duplicate source identity')
        sources[key] = row
    active = [r for r in registry['records'] if r['lifecycle'] == 'active']
    if set(sources) != {r['source_key'] for r in active}:
        raise ValueError('Source membership drift: reconcile registry first')
    if any(digest(sources[r['source_key']]) != r['imported']['source_hash'] for r in active):
        raise ValueError('Source content drift: reconcile registry first')
    root = Path(root)
    pages = {}
    public_pages = set(root.glob('*.html')) | {p for folder in PUBLIC_DIRS for p in (root / folder).rglob('*.html')}
    for path in sorted(public_pages):
        rel = '/' + path.relative_to(root).as_posix()
        parser = References()
        content = path.read_text(encoding='utf-8')
        parser.feed(content)
        pages[rel] = {'hash': digest(content), 'parser': parser}
    sitemap = root / 'sitemap.xml'
    sitemap_content = sitemap.read_text(encoding='utf-8') if sitemap.exists() else None
    locations = [] if sitemap_content is None else [e.text or '' for e in ET.fromstring(sitemap_content).iter() if e.tag.split('}')[-1] == 'loc']
    for group in batch['groups']:
        target = '/tools/' + group['route_slug'] + '.html'
        inbound = []
        for page, info in sorted(pages.items()):
            parser = info['parser']
            # Base-tag documents need explicit review; do not guess their resolution.
            matches = [] if parser.has_base else [href for href in parser.links if local_path(href, page) == target]
            if matches:
                inbound.append({'page': page, 'page_content_digest': info['hash'],
                                'hrefs': sorted(set(matches)), 'occurrences': len(matches)})
        target_info = pages.get(target)
        group['field_differences'] = field_differences(group['records'], sources)
        group['route_impact'] = {
            'target': target, 'profile_exists': target_info is not None,
            'profile_content_digest': target_info['hash'] if target_info else None,
            'canonical_hrefs_recorded': target_info['parser'].canonicals if target_info else [],
            'robots_content_recorded': target_info['parser'].robots if target_info else [],
            'sitemap_locations': [url for url in locations if local_path(url) == target],
            'inbound_anchor_pages': inbound, 'inbound_anchor_page_count': len(inbound),
            'inbound_anchor_occurrences': sum(r['occurrences'] for r in inbound),
            'redirect_change_approved': False}
    batch['schema_version'] = 'identity-dossiers-v1'
    batch['input_provenance'] = {
        'catalogue_digest': digest(catalogue),
        'html_content_manifest_digest': digest({p: info['hash'] for p, info in sorted(pages.items())}),
        'html_pages_scanned': len(pages), 'sitemap_digest': digest(sitemap_content),
        'base_tag_pages_excluded_from_inbound_resolution': sorted(p for p, info in pages.items() if info['parser'].has_base)}
    batch['limitations'] = [
        'Raw field differences are not proven factual contradictions.',
        'Anchor references only: JavaScript navigation, JSON consumers, redirects and live analytics are not inventoried here.',
        'Canonical and robots values are recorded, not a live indexability verdict.',
        'Matching names or website strings do not establish common product identity.',
        'No external sources fetched, independent reviews completed, or merge decisions approved.']
    return batch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit', type=int, default=10)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/verification/identity-dossiers.json')
    args = parser.parse_args()
    result = build_dossiers(json.loads(REGISTRY.read_text()), json.loads((ROOT / 'data/tools-v1.json').read_text()), limit=args.limit)
    atomic_json(args.output, result)
    print(json.dumps({'prepared_groups': len(result['groups']), 'remaining_groups': result['remaining_groups'],
                      'html_pages_scanned': result['input_provenance']['html_pages_scanned'],
                      'source_or_registry_modified': False}, indent=2))


if __name__ == '__main__':
    main()
