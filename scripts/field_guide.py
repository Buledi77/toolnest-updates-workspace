"""Apply the shared navigation and buyer controls to published HTML, including regenerated pages."""
from pathlib import Path
from html import escape
import json
import re

catalog = {t['id']:t for t in json.loads(Path('scripts/directory/src/catalog.json').read_text())}
trials = {
    'Productivity':'Recreate a project with dependencies and a guest. Reassign an overdue task and check what the guest can see.',
    'Design':'Hand off a real design to a reviewer. Confirm whether commenting or exporting the file adds a paid seat.',
    'Automation':'Replay one failed workflow. Check how retries and each successful action affect the usage meter.',
    'AI Assistants':'Run the same task three times with a public document. Check each citation and count how many corrections you make.',
    'Development':'Try a small change in a sample project. Run your existing tests, review the diff and time the rollback.',
    'SEO':'Run the same set of keywords for mobile and desktop in your target country. Check how many credits each report uses.',
    'Marketing':'Recreate a campaign with sample data. Export the report and check whether teammates can review it without upgrading.',
    'Email Marketing':'Import a sample list with duplicates and unsubscribed contacts. Check the billable count and suppression rules before sending.',
    'Sales':'Import sample deals with owners and activity history. Move a deal and check that reminders and reports update correctly.',
    'Analytics':'Reconcile one week of sample transactions against your source totals. Check timezone boundaries and late events.',
    'Website Builder':'Publish a sample page on a test domain. Check mobile load time, redirects and whether you can take the content elsewhere.',
    'Research':'Use a question whose answer you know. Open each cited source and check whether the passage actually supports the claim.',
    'Voice & Video':'Produce a one-minute sample. Check export resolution, watermarking and how many credits a second render consumes.',
    'Image Generation':'Create three variations from one brief. Check consistency, export rights and the cost per usable image.',
    'Education':'Enroll a test learner. Complete a lesson, issue a refund and check which fees and progress records remain.',
    'Writing':'Edit a real draft with a style guide. Count edits you keep and verify names, quotes and formatting after export.',
    'Finance':'Use sample invoices and a partial refund. Reconcile the balance and export the audit trail for an accountant.',
    'Customer Support':'Pass a test request between two agents. Check that private notes stay private and response timers remain accurate.',
    'Hosting':'Deploy a sample project, restore a backup and check the traffic and build limits in the billing dashboard.',
}
assert set(trials)=={t['category'] for t in catalog.values()}
nav='''<header id="field-top"><div class="field-row">
<a class="field-brand" href="/"><img src="/mark.svg" width="44" height="40" alt="">ToolNest</a>
<nav aria-label="Main"><a href="/#picker">Explore</a><a href="/category/index.html">Categories</a><a href="/?compare=">Compare</a><a href="/?budget=">Cost calculator</a><a href="/best/index.html">Buying guides</a></nav>
<div class="field-links"><a href="/?saved=1#picker" aria-label="Saved tools"><svg width="19" height="20" viewBox="0 0 20 22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 2h12q1 0 1 2v16l-7-5-7 5V4q0-2 1-2Z"/></svg><span>Saved</span></a><a class="field-go" href="/tools/decision-engine.html">Tool finder ↗</a></div>
<details><summary>Menu</summary><div><a href="/tools/index.html">Explore tools</a><a href="/category/index.html">Categories</a><a href="/?compare=">Compare</a><a href="/?budget=">Cost calculator</a><a href="/tools/decision-engine.html">Tool finder</a><a href="/best/index.html">Buying guides</a><a href="/alternatives/index.html">Alternatives</a></div></details>
</div></header>'''
footer='''<footer id="field-footer"><div class="field-row"><div><a class="field-brand" href="/"><img src="/mark.svg" width="44" height="40" alt="">ToolNest</a><p>Software field guide</p></div>'''
for title,links in [('Discover', [('All tools','tools/index'),('Categories','category/index'),('Buying guides','best/index'),('Alternatives','alternatives/index')]),('Decide',[('Comparisons','compare/index'),('Tool finder','tools/decision-engine'),('Stack analyzer','tools/stack-analyzer'),('Workflow explorer','tools/workflow-explorer')]),('Research',[('How we research','how-we-test'),('Editorial policy','editorial-policy'),('Corrections','corrections'),('Affiliate disclosure','affiliate-disclosure')]),('ToolNest',[('About','about'),('Contact','contact'),('Privacy','privacy'),('Terms','terms')])]:
    footer+=f'<div><strong>{title}</strong>'+''.join(f'<a href="/{url}.html">{label}</a>' for label,url in links)+'</div>'
footer+='</div></footer>'

def actions(keys):
    query=','.join(keys)
    names=' and '.join(escape(catalog[k]['name']) for k in keys)
    single=len(keys)==1
    label='Build a shortlist' if single else 'Compare side by side'
    save=f'<button type="button" data-save="{query}" hidden>Save tool</button>' if single else ''
    checks=''
    if single:
        t=catalog[query]
        if Path(f'alternatives/{query}-alternatives.html').exists():save+=f'<a href="/alternatives/{query}-alternatives.html">Alternatives</a>'
        checks=f'''<details><summary>Try before you buy: {names}</summary><p>{escape(trials[t['category']])}</p>
        <label><input type="checkbox"> I tested my main workflow on the plan I can afford.</label>
        <label><input type="checkbox"> I checked renewal rates, extra seats and usage charges.</label>
        <label><input type="checkbox"> I tested export and cancellation before importing live data.</label>
        <output>0 of 3 checks complete</output></details>'''
    return f'''<!--field-actions--><div class="field-actions"><div><strong>{'Evaluate' if single else 'Compare'} {names}</strong>{save}<a href="/?compare={query}">{label}</a><a class="field-go" href="/?budget={query}">Calculate cost ↗</a></div>{checks}</div><!--/field-actions-->'''

head='<link rel="stylesheet" href="/assets/field-guide.css"><link rel="icon" href="/mark.svg"><script src="/assets/field-guide.js" defer></script>'

rates=json.loads(Path('scripts/directory/src/rates.json').read_text())

def buyer_copy(s,keys):
    if len(keys)==2:
        a,b=[catalog[k] for k in keys]
        category=' / '.join(dict.fromkeys([a['category'],b['category']]))
        def table(match):
            text=match[0]
            text=re.sub(r'<span class="tn-pro-tag">[^<]+</span>',f'<span class="tn-pro-tag">{escape(category)}</span>',text)
            cells=[]
            for k in keys:
                r=rates.get(k)
                if r:
                    cells.append(f'<a href="{r["url"]}">{escape(r["plan"])}: ${r["amount"]}</a><br>{escape(r["note"])}')
                else:
                    cells.append(f'<a href="/tools/{k}.html#pricing">Check {escape(catalog[k]["name"])} plans</a>')
            if any(k in rates for k in keys):
                text=re.sub(r'(<td><strong>Pricing / Tier</strong></td>)\s*<td>.*?</td>\s*<td>.*?</td>',lambda m:m[1]+''.join(f'<td>{v}</td>' for v in cells),text,flags=re.S)
            return re.sub(r'(<td><strong>Best Fit</strong></td>)\s*<td>.*?</td>\s*<td>.*?</td>',lambda m:m[1]+''.join(f'<td>{escape(t["summary"])}</td>' for t in (a,b)),text,flags=re.S)
        s=re.sub(r'<section [^>]*id="tn-side-by-side".*?</section>',table,s,flags=re.S)
        if any(k in rates for k in keys):
            s=re.sub(r'<section [^>]*id="click-first".*?</section>','',s,flags=re.S)
    if len(keys)==1 and keys[0] in rates:
        key=keys[0]; r=rates[key]; name=escape(catalog[key]['name'])
        pricing=f'''<section class="p-sec" id="pricing"><h2>{name} pricing</h2>
        <div class="pp-plans"><article class="pp-plan"><h3>Free</h3><p>{r['free']}.</p></article>
        <article class="pp-plan"><h3>{r['plan']} · ${r['amount']}</h3><p>{r['note']}</p></article></div>
        <p>Selected plans in USD, not a live quote. <a href="{r['url']}">Check current vendor pricing</a> or <a href="/?budget={key}">estimate your first year</a>.</p></section>'''
        s=re.sub(r'<section [^>]*id="pricing".*?</section>',lambda _:pricing,s,flags=re.S)
        s=re.sub(r'<p>[^<>]*paid plans start at \$[^<]*</p>',f'<p>{r["plan"]}: ${r["amount"]}. {r["note"]}</p>',s)
        s=re.sub(r'<li>(?:Asana Premium costs|ClickUp Pro costs|Zapier Platform costs)[^<]*</li>',f'<li>{r["plan"]}: ${r["amount"]}. {r["note"]}</li>',s)
        if key=='clickup':s=s.replace('100MB storage','60 MB storage')
        label=f'{r["plan"]}: ${r["amount"]}/mo'
        s=re.sub(r'(<span class="pp-chip">|Paid plans from |<dt>Starting price</dt><dd>)(?:From )?\$(?:19|7|29|16)/mo\b',lambda m:m[1].replace('Paid plans from ','')+label,s)
    s=re.sub(r'(<a class="pp-alt-main" href="/tools/(?:asana|clickup|zapier).html">(?:(?!</a>).)*?<small>[^<>]*?) · (?:From |Plus: |Core: |Starter: |Professional: )\$[^·<]+',r'\1',s)
    return s


def apply():
    count=0
    pages=[p for d in ['tools','category','compare','best','goals','authors','alternatives','.'] for p in Path(d).glob('*.html') if p.name not in ('index.html',) or d!='.']
    for page in pages:
        if page.name.startswith('google'):continue
        s=page.read_text()
        s=re.sub(r'<!--field-actions-->.*?<!--/field-actions-->','',s,flags=re.S)
        s=re.sub(r'<link[^>]*fonts.googleapis.com/css2[^>]*>','',s)
        s=s.replace(head,'').replace('</head>',head+'</head>')
        if '<header' in s:s=re.sub(r'<header\b.*?</header>',lambda _:nav,s,count=1,flags=re.S)
        else:s=s.replace('<main',nav+'<main',1)
        s=re.sub(r'<footer\b.*?</footer>',lambda m:footer+''.join(re.findall('<script[^>]*>.*?</script>',m[0],re.S)),s,count=1,flags=re.S)
        if page.parent.name=='best':
            # A number of older guides had the scenarios and verdict above their title.
            s=re.sub(r'(<main[^>]*>\s*)((?:<section class="p-sec"[^>]*>.*?</section>\s*)+?)(<section class="hero phero"[^>]*>.*?</section>)',r'\1\3\2',s,count=1,flags=re.S)
        keys=[]
        if page.parent.name=='tools' and page.stem in catalog:keys=[page.stem]
        if page.parent.name=='compare' and '-vs-' in page.stem:keys=page.stem.split('-vs-')
        if page.parent.name=='alternatives' and page.stem.endswith('-alternatives'):
            key=page.stem.removesuffix('-alternatives')
            main=s.split('<main',1)[1].split('</main>',1)[0]
            group=list(dict.fromkeys([key]+[k for k in re.findall(r'href="/tools/([\w-]+)\.html',main) if k in catalog]))[:3]
            names=', '.join(escape(catalog[k]['name']) for k in group)
            query=','.join(group)
            control=f'''<!--field-actions--><div class="field-actions"><div><strong>Shortlist: {names}</strong><a href="/?compare={query}">Edit &amp; compare</a><a class="field-go" href="/?budget={query}">Calculate cost ↗</a></div></div><!--/field-actions-->'''
            position=s.index('</section>',s.index('<main'))+len('</section>')
            s=s[:position]+control+s[position:]
            s=s.replace('Custom: True, ', '').replace('Custom: True','Custom quote').replace('selected limits:','Selected limits:').replace('upfront annual usd:', 'Annual upfront (USD):').replace('monthly billing usd:', 'Monthly billing (USD):')
        if s.count('/assets/mobile-nav.min.js')>1:
            s=s.replace('<script src="/assets/mobile-nav.min.js"></script>','',1)
        if keys and all(k in catalog for k in keys):
            s=buyer_copy(s,keys)
            position=s.index('</section>',s.index('<main'))+len('</section>')
            if 'class="pp-trust-panel"' in s:position=s.index('</section>',position)+len('</section>')
            s=s[:position]+actions(keys)+s[position:]
        if '<main>' in s:s=s.replace('<main>','<main id="top">',1)
        assert s.count('id="field-top"')==s.count('id="field-footer"')==1,page
        if page.read_text()!=s:page.write_text(s)
        count+=1
    print('Field guide:',count,'pages')

if __name__=='__main__':apply()
