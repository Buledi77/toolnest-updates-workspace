"""Audit the built directory, canonical URLs, crawler directives and internal paths."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
import json

root = Path('scripts/directory/dist')
origin = 'https://www.toolnestai.tech'
catalog = json.loads(Path('scripts/directory/src/catalog.json').read_text())
ids = {item['id'] for item in catalog}
assert len(ids) == len(catalog) == 153
for records in (json.loads((root/'data/tools-v1.json').read_text()),
                json.loads((root/'data/decision-engine-bundle.json').read_text())['tools']):
    assert len(records) == len(ids) and {item['id'] for item in records} == ids
utilities = {'index','automation-budget-estimator','overlap-checker','price-and-limit-changes',
             'seo-cost-calculator','stack-analyzer','state-of-seo-pricing-2026','workflow-explorer','decision-engine'}
assert {p.stem for p in (root/'tools').glob('*.html')} == ids | utilities

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonical = []
        self.robots = []
        self.links = set()
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'meta' and data.get('name') == 'robots':
            self.robots.append(data['content'].lower().replace(' ','').split(','))
        if tag == 'link' and data.get('rel') == 'canonical':
            self.canonical.append(data['href'])
        if tag in ('a','img','script','link'):
            self.links.add(data.get('href') or data.get('src') or '')

indexable = set()
excluded = set()
for path in root.rglob('*.html'):
    route = '/' if path == root/'index.html' else '/'+path.relative_to(root).as_posix()
    url = origin+route
    page = Page(path)
    assert page.canonical == [url], (route,page.canonical)
    assert len(page.robots) == 1, (route,page.robots)
    policy = page.robots[0]
    assert ('index' in policy) != ('noindex' in policy), (route,policy)
    (excluded if 'noindex' in policy else indexable).add(url)
    for link in page.links:
        target = urlsplit(urljoin(url,link))
        if target.netloc == urlsplit(origin).netloc and target.path:
            assert (root/target.path.lstrip('/')).exists(), (route,link)
    if route == '/tools/index.html':
        assert all(f'/tools/{key}.html' in page.links for key in ids)

for tool in catalog:
    assert (origin+'/tools/'+tool['id']+'.html' in indexable) == bool(tool['sources']),tool['id']
    if tool['logo']:
        assert (root/tool['logo'].lstrip('/')).is_file()
locations = [n.text for n in ElementTree.parse(root/'sitemap.xml').findall('.//{*}loc')]
assert len(locations) == len(set(locations))
assert set(locations) == indexable, set(locations) ^ indexable
robots = (root/'robots.txt').read_text().splitlines()
assert 'Disallow: /' not in robots and 'Sitemap: '+origin+'/sitemap.xml' in robots
print(f'{len(ids)} profiles; {len(indexable)} sitemap URLs; {len(excluded)} noindex pages. Internal paths and canonicals OK.')
