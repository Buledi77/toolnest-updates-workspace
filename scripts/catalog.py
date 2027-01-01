"""Build search records and a review queue without promoting link checks to fact checks."""
import csv
import json
from pathlib import Path

root = Path('.')
source = root/'data/tools-v1.json'
records = json.loads(source.read_text())
rows = [row for row in records if row.get('id')]
ids = {row['id'] for row in rows}
assert len(rows) == len(ids) == 153
for slug in {r['slug'] for r in records if not r.get('id')} - ids:
    assert slug and Path(slug).name == slug
    (root/'tools'/f'{slug}.html').unlink(missing_ok=True)
status = json.loads(Path('scripts/link-checks.json').read_text())
groups = {
    'AI Assistants': 'google-gemini microsoft-copilot mistral-ai deepseek xai-grok',
    'Design': 'figma adobeexpress canva flocksy logome pixelunion xtiles tome beautifulai pitch chronicle napkin-ai excalidraw mermaid photoroom clipdrop topaz-photo-ai figjam adobe-photoshop adobe-illustrator adobe-indesign adobe-xd sketch affinity-photo affinity-designer affinity-publisher lottiefiles rive spline blender cinema-4d autocad fusion-360 miro whimsical lucidchart draw-io xmind mindmeister',
    'Development': 'cursor windsurf tabnine codeium cody continue-dev aider v0-by-vercel replit-agent devin cline roo-code openrouter hugging-face ollama lm-studio groq together-ai fireworks-ai cohere postman insomnia hoppscotch docker kubernetes github gitlab bitbucket jira confluence sentry datadog new-relic grafana prometheus uptimerobot better-stack pingdom linear shortcut',
    'Marketing': 'klaviyo mailerlite aweber constant-contact substack ghost buttondown customer-io braze iterable onesignal pusher-beams moengage webengage optinmonster sumo wisepops sleeknote justuno privy',
    'Productivity': 'fathom tl-dv grain tactiq krisp calendly cal-com savvycal tidycal chili-piper oncehub youcanbook-me trello coda airtable smartsheet basecamp hive paymo scoro harvest toggl-track clockify rescuetime hubstaff everhour tempo obsidian logseq roam-research craft capacities anytype heptabase tana bear ulysses ia-writer scrivener things-3 omnifocus ticktick microsoft-to-do google-keep',
    'Customer Support': 'freshdesk gorgias drift crisp tawk-to livechat kustomer front missive kayako hiver zoho-desk jira-service-management',
    'Analytics': 'google-analytics google-tag-manager hotjar microsoft-clarity fullstory logrocket posthog mixpanel amplitude heap segment rudderstack snowflake bigquery databricks looker-studio tableau power-bi metabase windsorai',
    'Commerce': 'shopify woocommerce bigcommerce magento prestashop ecwid gumroad lemon-squeezy paddle stripe paypal authorize-net chargebee recurly zuora memberstack outseta samcart thrivecart clickfunnels kartra builderall groove-cm',
    'Education': 'teachable learnworlds skool mighty-networks thinkific kajabi podia',
    'Security': '1password bitwarden dashlane keeper lastpass nordpass tailscale zerotier wireguard proton-vpn mullvad-vpn expressvpn surfshark nordvpn imperva',
    'Voice & Video': 'pika luma-dream-machine kling-ai hailuo-ai d-id captions opusclip veed-io fliki play-ht speechify suno udio descript-overdub cleanvoice adobe-podcast topaz-video-ai adobe-premiere-pro adobe-after-effects davinci-resolve final-cut-pro capcut',
    'Image Generation': 'dall-e-3 adobe-firefly flux-ai playground-ai krea-ai magnific-ai',
    'Writing': 'rytr sudowrite novelai wordtune sapling languagetool',
    'Research': 'perplexity-pages elicit scispace connected-papers semantic-scholar you-com phind kagi',
    'Website Builder': 'leadpages carrd wix ueni',
    'Hosting': 'netlify bunny-cdn fastly akamai stackpath',
    'Finance': 'bill quickbooks freshbooks xero dext shoeboxed',
}
override = {key: cat for cat, ids in groups.items() for key in ids.split()}
fallback = {'seo':'SEO','crm-sales':'Sales','hosting':'Hosting','ai-tools':'AI Assistants',
            'marketing-email':'Marketing','productivity-design':'Productivity','Developer Tools':'Development'}
aliases = dict(zip('surfer-seo copy-ai bolt-new otter-ai fireflies-ai remove-bg beautiful-ai apollo-io reply-io help-scout monday-com time-doctor systeme-io google-gemini perplexity-ai leonardo-ai instantly-ai campaign-monitor convertkit activecampaign-email capsule-crm streak-crm invideo-ai murf-ai'.split(),
                   'surferseo copyai bolt otter fireflies removebg beautifulai apollo replyio helpscout monday timedoctor systeme gemini perplexity leonardo instantly campaignmonitor kit activecampaign capsule streak invideo murf'.split(), strict=True))
descriptions = {
    'activecampaign':'Build email sequences that respond to customer activity and sales stages.',
    'beautifulai':'Create presentations with slide layouts that adjust as content changes.',
    'circle':'Host member discussions, courses and events in a branded community.',
    'close':'Track leads and manage sales calls and email from a shared CRM.',
    'consensus':'Search academic research and explore findings across published papers.',
    'deel':'Manage contracts, onboarding and payroll for international teams.',
    'flocksy':'Manage recurring design and creative production requests.',
    'freshdesk':'Turn support requests into tickets and assign them to agents.',
    'gamma':'Turn outlines into presentations, documents and web pages.',
    'getresponse':'Create newsletters, signup pages and automated email campaigns.',
    'gorgias':'Handle ecommerce support tickets alongside customer order information.',
    'instapage':'Build landing pages and test variations for paid campaigns.',
    'lemlist':'Plan personalized outbound sales sequences across multiple channels.',
    'manychat':'Automate customer conversations and follow-ups in messaging apps.',
    'moosend':'Send email campaigns and automate follow-ups for subscriber segments.',
    'murf':'Create and edit AI voiceovers for videos and presentations.',
    'netlify':'Deploy web projects from a Git repository and preview proposed changes.',
    'nutshell':'Organize customer records, sales pipelines and email outreach.',
    'pipedrive':'Track deals through a visual pipeline and schedule sales follow-ups.',
    'quo':'Share a business phone number, calls and messages across a team.',
    'survicate':'Collect product feedback with targeted web, email and in-app surveys.',
    'tidio':'Combine live chat and automated replies for website visitors.',
    'ueni':'Build a small business website with a managed setup service.',
    'windsorai':'Connect marketing data sources to dashboards and reporting tools.',
}
corrected = {
    'flocksy':['creative services','design requests'],
    'ueni':['local business websites','managed website setup'],
    'windsorai':['marketing data integration','reporting'],
}
catalog = {}
with open('scripts/research-queue.csv','w') as out:
    writer = csv.writer(out)
    writer.writerow(['record','canonical','category','vendor','HTTP HEAD','catalog price status'])
    for row in rows:
        slug = row.get('id') or row['slug']
        key = aliases.get(slug, slug)
        trust = row['toolnestTrust']
        url = trust['officialSiteUrl']
        base = row.get('cat') or row['category']
        cat = override.get(key, fallback.get(base, base))
        code = status.get(url,'unchecked')
        writer.writerow([slug,key,cat,url,code,trust['pricingStatus']])
        if key in catalog or slug != key:
            continue
        assert (root/f'tools/{key}.html').is_file()
        logo = row.get('logo','')
        best = row.get('best','')
        best = descriptions.get(key,best)
        assert best and best != 'AI-powered tool'
        row['best'] = best
        row['cat'] = cat
        route = {'Development':'developer-tools','Website Builder':'website-builders'}.get(cat,cat.lower().replace(' & ','-').replace(' ','-'))
        row['category'] = {'label':cat,'slug':route}
        row['alternatives'] = [a for a in row['alternatives'] if a['tool_id'] in ids and a['tool_id'] not in corrected]
        if 'comparisons' in row:
            row['comparisons'] = [a.lower() for a in row['comparisons'] if a.lower() in ids]
        if key in corrected:
            row.update(pros=[],cons=[],bestFor=[best],skipIf=[row['skip_if']],useCaseTags=corrected[key],alternatives=[],comparisons=[])
        catalog[key] = dict(id=key,name=row['name'],category=cat,logo=logo if logo and (root/logo.lstrip('/')).is_file() else '',
            summary=best, skip=row.get('skip_if',''), url=url if code.startswith('2') else '',
            sources=trust['sourceCount'], checked=trust['lastChecked'], researched=True, status=trust['verificationStatus'],
            free=row.get('has_free_tier') if trust['sourceCount'] and trust['pricingStatus'].startswith('Source-checked') and 'no free plan' not in row.get('skip_if','').lower() else None)
assert catalog.keys() == ids
source.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
Path('scripts/directory/src/catalog.json').write_text(json.dumps(list(catalog.values()),ensure_ascii=False,indent=1))
print(len(rows),'records,',len(catalog),'directory entries')
