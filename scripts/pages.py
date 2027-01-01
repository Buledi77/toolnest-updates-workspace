"""Refresh static directory landings and repair legacy generator artifacts."""
from html import escape
from pathlib import Path
from urllib.parse import quote_plus
from xml.etree import ElementTree as xml
import json
from field_guide import apply
import re

root = Path('.')
tools = json.loads(Path('scripts/directory/src/catalog.json').read_text())
by_id = {t['id']: t for t in tools}
categories = sorted({t['category'] for t in tools})
domain = 'https://www.toolnestai.tech'
routes = {c: c.lower().replace(' & ', '-').replace(' ', '-') for c in categories}
routes.update({'Development':'developer-tools','Website Builder':'website-builders'})
ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
xml.register_namespace('', ns)
tree = xml.ElementTree(xml.Element(f'{{{ns}}}urlset'))
urls = {'/'}
assert len(by_id) == len(tools) == 153

def landing(path, category=None):
    label = category+' tools' if category else 'Software categories'
    entries = [t for t in tools if t['category']==category] if category else tools
    description = f'Browse {len(entries)} {category or "software"} listings, compare tools and check plan availability.'
    content = []
    if path=='category/index.html':
        description = 'Explore software by category, from AI assistants and analytics to sales and web hosting.'
        for c in categories:
            count = sum(t['category']==c for t in tools)
            content.append(f'<a class="entry" href="/category/{routes[c]}.html">{escape(c)} <small>{count} tools →</small></a>')
        entries = []
    if path=='tools/index.html':
        label = 'All software tools'
    for t in sorted(entries,key=lambda x:(not x['researched'],x['name'].lower())):
        logo = f'<img loading="lazy" width="42" height="42" alt="" src="{escape(t["logo"])}">' if t['logo'] else ''
        kind = escape(t['status'])
        content.append(f'''<a class="entry product" href="/tools/{t['id']}.html">{logo}
        <span>{escape(t['name'])}<small>{escape(t['category'])} · {kind}</small>
        <small>{escape(t['summary'])}</small></span></a>''')
    route = '/'+path
    (root/path).write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{escape(label)}: Compare software | ToolNest</title>
    <meta name="description" content="{escape(description)}">
    <meta name="robots" content="index,follow"><link rel="canonical" href="{domain}{route}">
    <link rel="icon" href="/mark.svg"><link rel="stylesheet" href="/directory.css">
    <script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"CollectionPage","name":label,"url":domain+route})}</script></head>
    <body><header><a class="brand" href="/"><img width="34" height="34" alt="" src="/mark.svg">ToolNest</a>
    <a href="/category/index.html">Categories</a><a href="/best/index.html">Guides</a></header>
    <main><section><h1>{escape(label)}</h1><p>{escape(description)}</p>
    <a class="browse" href="/?cat={quote_plus(category or "All tools")}#picker">Filter &amp; compare →</a></section>
    <label>Search this directory <input type="search" placeholder="Tool name or category"></label>
    <div class="cards">{''.join(content)}</div><p hidden id="empty">No results. Try another name.</p></main>
    <footer><a href="/how-we-test.html">Research method</a><a href="/affiliate-disclosure.html">Affiliate disclosure</a><a href="/contact.html">Contact</a></footer>
    <script>
    const field=document.querySelector('input'), params=new URLSearchParams(location.search);
    field.value=params.get('q')||(params.get('cat')==='All tools'?'':params.get('cat'))||'';
    function filter(){{
      const q=field.value.trim().toLowerCase();
      for(const link of document.querySelectorAll('.entry'))link.hidden=!link.textContent.toLowerCase().includes(q);
      document.querySelector('#empty').hidden=!!document.querySelector('.entry:not([hidden])');
    }}
    field.oninput=filter;filter()
    </script></body></html>''')

for c in categories:
    landing(f'category/{routes[c]}.html',c)
landing('category/index.html')
landing('tools/index.html')
for retired in ('commerce','security'):
    (root/f'category/{retired}.html').unlink(missing_ok=True)

# Replace shortlists that depended on retired products, not unrelated editorial copy.
shortlists = {
    'activecampaign':'brevo getresponse mailchimp kit',
    'beautifulai':'gamma canva storydoc',
    'close':'pipedrive hubspot nutshell',
    'consensus':'perplexity notebooklm',
    'freshdesk':'helpscout zendesk intercom',
    'gamma':'beautifulai canva storydoc',
    'getresponse':'brevo mailchimp activecampaign',
    'gorgias':'helpscout zendesk freshdesk',
    'instapage':'unbounce webflow framer',
    'lemlist':'instantly smartlead replyio',
    'manychat':'tidio intercom',
    'murf':'elevenlabs descript',
    'netlify':'hostinger',
    'pipedrive':'close hubspot nutshell',
    'notion':'clickup asana monday',
    'instantly':'smartlead lemlist replyio',
    'smartlead':'instantly lemlist replyio',
    'flocksy':'canva adobeexpress',
    'windsorai':'hightouch zapier',
    'ueni':'squarespace webflow framer',
}

def shortlist(slug):
    cards = []
    for rank, key in enumerate(shortlists[slug].split(),1):
        t = by_id[key]
        cards.append(f'''<article class="p-rank"><div class="rk-n">{rank}</div><div>
        <h3><a href="/tools/{key}.html">{escape(t['name'])}</a></h3>
        <p>{escape(t['summary'])}</p><p class="rk-why">{escape(t['skip'])}</p></div></article>''')
    note = {
        'notion':'For task tracking, compare the options below. For a wiki, test page nesting, search and document exports before moving.',
        'netlify':'For a managed website, consider Hostinger. If you rely on Git previews, serverless functions or build hooks, test those workflows before migrating.',
        'consensus':'For broader searches or analysis of your own papers, try these workflows. Neither replaces checking the original studies.',
        'flocksy':'For occasional design work, consider these self-service editors instead of outsourcing production. Your team will need to create and revise the assets.',
        'windsorai':'If you need data activation or event-based transfers rather than reporting, compare these options. Check connector coverage and historical imports.',
        'ueni':'These builders give you more hands-on control. Budget time for setup, writing copy and maintaining your own pages.',
    }.get(slug,'Compare the workflow and limitations of each option before moving your data.')
    return f'<section class="p-sec"><h2>Shortlist</h2><p>{note}</p><div class="p-ranks">{"".join(cards)}</div></section>'

def keep_card(match):
    target = re.search(r'href="/tools/([\w-]+)\.html"',match[0])
    return '' if target and (target[1] not in by_id or target[1] in buying_checks) else match[0]

buying_checks = {
    'flocksy':('https://www.flocksy.com/pricing','Estimate your monthly volume of design requests. Ask how many projects can run at once and whether revision rounds count against capacity. Compare the retainer with the cost of the same work from a freelancer.'),
    'windsorai':('https://windsor.ai/pricing','List your ad accounts, reporting destinations and refresh schedule. During a trial, reconcile one week of spend against each ad platform before relying on the dashboard.'),
    'ueni':('https://www.ueni.com/pricing','Separate setup costs from recurring hosting and support fees. Ask who owns the domain, how long edits take and what content you can export if you move.'),
}

def corrected_profile(t):
    key, name, cat = t['id'], escape(t['name']), t['category']
    pricing, check = buying_checks[key]
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="robots" content="index,follow,max-image-preview:large">
    <link rel="canonical" href="{domain}/tools/{key}.html">
    <title>{name}: pricing checks, fit and alternatives | ToolNest</title>
    <meta name="description" content="{escape(t['summary'])} Check when to choose {name}, when to skip it and what to ask before buying.">
    <link rel="stylesheet" href="/directory.css"><link rel="icon" href="/mark.svg"></head>
    <body><header><a class="brand" href="/"><img width="34" height="34" alt="" src="/mark.svg">ToolNest</a>
    <a href="/category/{routes[cat]}.html">{escape(cat)}</a><a href="/tools/index.html">All tools</a></header>
    <main><section><img src="{t['logo']}" width="72" height="72" alt=""><h1>{name}</h1>
    <p>{escape(t['summary'])}</p><a class="browse" href="{pricing}">Check official pricing →</a></section>
    <h2 id="overview">Best fit</h2><p>{escape(t['summary'])}</p><p>{escape(t['skip'])}</p>
    <h2 id="pricing">Before you buy</h2><p>{check}</p>
    <p>Evidence status: {escape(t['status'])}. Confirm current terms with the provider.</p>
    <div id="alternatives">{shortlist(key)}</div></main>
    <footer><a href="/how-we-test.html">Research method</a><a href="/corrections.html">Suggest a correction</a></footer></body></html>'''

for page in root.rglob('*.html'):
    raw = s = page.read_text()
    s = re.sub(r'(>Visit [^<]+)</span><span class="sr">',r'\1<span class="sr">',s)
    s = s.replace('$custom/mo','Contact vendor').replace('custom: True, selected limits: ', 'Selected limits: ')
    s = re.sub(r'\[&#x27;([^<\]]+)&#x27;\]',lambda m:m[1].replace('&#x27;, &#x27;',', '),s)
    s = s.replace('<dt>Free trial</dt><dd></dd>', '<dt>Free trial</dt><dd>Check with vendor</dd>')
    s = re.sub(r'<section class="p-sec" id="click-first">(?:(?!</section>).)*no ledger-verified price for \..*?</section>', '',s,flags=re.S|re.I)
    if page.parent.name=='compare' and ' vs Comparison</h2>' in s:
        heading = re.search(r'<h1>([^<]+)</h1>',s)
        if heading:
            s = re.sub(r'for [^<>]+ vs Comparison</h2>',lambda _: 'for '+heading[1]+'</h2>',s)
    if page.parent.name=='tools' and page.stem in by_id:
        tool = by_id[page.stem]
        s = s.replace('Buyers who need a different workflow or pricing model.',escape(tool['skip']))
        cat = tool['category']
        peers = sorted((t for t in tools if t['category']==cat and t!=tool),key=lambda t:t['name'].lower())[:5]
        links = ''.join(f'<li><a href="/tools/{t["id"]}.html">{escape(t["name"])}</a> — {escape(t["summary"])}</li>' for t in peers)
        related = f'<p>Other tools in {escape(cat)}, in alphabetical order:</p><ul class="tn-related-list">{links}</ul>'
        s = re.sub(r'<p>[^<]*</p>\s*<ul class="tn-related-list">.*?</ul>',lambda _:related,s,flags=re.S)
        s = re.sub(r'<a class="tn-pro-alt" .*?</a>|<article class="pp-alt">.*?</article>',keep_card,s,flags=re.S)
        s = re.sub(r' at a glance \(2\)</h2>', ' at a glance</h2>', s)
        s = re.sub(r'<div [^>]*class="pp-rating"[^>]*>.*?</div>',f'<p class="pp-rating">Evidence status: {escape(tool["status"])}</p>',s,flags=re.S)
        s = re.sub(r'<section [^>]*id="user-reviews"[^>]*>.*?</section>', '', s, flags=re.S)
        s = re.sub(r'<script [^>]*src="/assets/js/(?:firebase|tool-page)-reviews.js"[^>]*></script>', '', s)
        s = s.replace('href="#user-reviews">Write Review','href="/corrections.html">Suggest a correction').replace('href="#user-reviews">Reviews','href="/how-we-test.html">Research method')
        s = s.replace('AI-powered tool</p>',escape(tool['summary'])+'</p>')
        alternatives = list(dict.fromkeys(re.findall(r'class="tn-pro-alt" href="/tools/([\w-]+).html"',s)))
        if page.stem=='notion':
            alternatives = shortlists['notion'].split()
        if alternatives:
            names = ', '.join(escape(by_id[k]['name']) for k in alternatives)
            s = re.sub(r'Buyers most often compare it with [^<]+',lambda _:f'Options to compare: {names}.',s)
        if page.stem in buying_checks:
            s = corrected_profile(tool)
        if 'id="alternatives"' not in s:
            s = s.replace('id="related">','id="related"><span id="alternatives"></span>',1)
        # Profiles without any recorded source remain accessible from the directory.
        directive = 'index,follow,max-image-preview:large' if tool['sources'] else 'noindex,follow'
        s = re.sub(r'<meta[^>]*name="robots"[^>]*>',f'<meta name="robots" content="{directive}">',s)
        if not tool['sources']:
            s = re.sub(r'Information last checked \d{4}-\d{2}-\d{2}', 'No source check recorded', s)
            s = s.replace('Research-backed assessment — pricing not yet verified','Pricing not verified')
            s = s.replace('Research-based assessment','Editorial overview')
    if page.parent.name=='best':
        s = re.sub(r'<div class="p-feat"><h3>UENI</h3>.*?</div>','',s,flags=re.S)
    if page.parent.name=='alternatives':
        slug = page.stem.removesuffix('-alternatives')
        if slug in shortlists:
            s = re.sub(r'<section class="p-sec"><h2>Shortlist</h2>.*?</section>',lambda _:shortlist(slug),s,flags=re.S)
            s = re.sub(r'<h3>What is the cheapest [^<]+</h3><p>[^<]*</p>', '<h3>How should I compare costs?</h3><p>Check the same billing period, seats and usage limits on each vendor’s pricing page. Include migration costs.</p>',s)
        if slug=='netlify':
            s = s.replace('content="index, follow"','content="noindex, follow"')
    robots = re.findall(r'<meta[^>]*name="robots"[^>]*>',s,re.I)
    assert len(robots)==1,page
    if 'noindex' not in robots[0].lower():
        urls.add('/'+page.relative_to(root).as_posix())
    if s!=raw:
        page.write_text(s)

for route in sorted(urls):
    xml.SubElement(xml.SubElement(tree.getroot(),f'{{{ns}}}url'),f'{{{ns}}}loc').text = domain+route
xml.indent(tree)
tree.write(root/'sitemap.xml',encoding='utf-8',xml_declaration=True)
print(len(urls),'indexable URLs')

apply()
