#!/usr/bin/env python3
"""Fill the empty alternatives pages with real alternatives and guidance.

These 16 pages carried the line "No specific alternatives identified yet."
This script replaces that placeholder with a shortlist of tools that solve a
similar job, adds choice guidance and a pre-switch checklist, then marks the
page indexable and adds it to the sitemap.

Run: python3 scripts/upgrade_empty_alternatives.py [--dry-run]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from content_metrics import measure, unique_marked_sections  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITEMAP = ROOT / "sitemap.xml"
BASE = "https://www.toolnestai.tech"
LAST_MOD = "2026-12-09"
CATALOG_PATH = ROOT / "data" / "tools-v1.json"

# slug: (name, category, why, [ (slug, name, what it is, best if, trade-off) ], how to choose)
PLAN: dict[str, tuple[str, str, str, list[tuple[str, str, str, str, str]], list[str]]] = {
    "activecampaign": (
        "ActiveCampaign",
        "email marketing",
        "ActiveCampaign combines email marketing with automation and a light CRM. Teams leave it when the price per contact rises or when the automation builder feels heavy for simple campaigns.",
        [
            ("mailchimp", "Mailchimp", "Email marketing platform with templates, audiences and automation.", "you want a well-known platform with fast setup and ready-made templates", "automation depth on entry plans is lower than ActiveCampaign"),
            ("brevo", "Brevo", "Email, SMS and CRM suite.", "you want email plus SMS in one place at a low entry cost", "marketing automation is simpler than ActiveCampaign's"),
            ("getresponse", "GetResponse", "Email marketing with landing pages and webinar tools.", "you need landing pages or webinars next to email", "advanced automation flows are less flexible"),
            ("klaviyo", "Klaviyo", "Ecommerce email and SMS platform built around shop data.", "you run an online store and want product-based automation", "it is less useful outside ecommerce"),
            ("kit", "Kit", "Newsletter and creator email platform.", "you send regular newsletters and sell digital products", "complex B2B automation is weaker"),
        ],
        [
            "Start with your list size and send volume. Most email tools price on contacts, so the cheapest plan can change quickly as your list grows.",
            "List the automation you actually use today. If you only send a welcome email and a monthly newsletter, a simple tool will do. If you run multi-step journeys with tags and scores, keep that depth on your shortlist.",
            "Check the editor and templates with one real campaign. A tool can look complete in a demo but slow down when you build a full email.",
            "Confirm deliverability support, sender authentication and the export options before you move a large list.",
        ],
    ),
    "beautifulai": (
        "Beautiful.AI",
        "presentation",
        "Beautiful.AI builds presentations with design rules that keep slides tidy. Teams leave it when they need more layout freedom or a deck tool that works closely with their brand assets.",
        [
            ("gamma", "Gamma", "AI presentation and document tool.", "you want a first draft of a deck from a short prompt", "you get less control over the exact slide layout"),
            ("canva", "Canva", "Design platform with presentation templates.", "you want full visual control and brand assets in one place", "it is not AI-first for deck drafting"),
            ("pitch", "Pitch", "Collaborative presentation tool.", "your team builds and reviews decks together", "the template library is smaller than Canva's"),
            ("tome", "Tome", "AI storytelling and presentation tool.", "you need a narrative deck rather than a data-heavy one", "layout and export options are fewer"),
        ],
        [
            "Decide whether you need a drafting tool or a design tool. AI deck tools save time on the first draft; design tools give you exact control of every slide.",
            "Test one real deck end to end. Import your content, apply your brand colours and export to PDF and PowerPoint.",
            "Check collaboration. Comments, shared libraries and version history matter if more than one person edits the deck.",
            "Confirm the export formats your client or team expects before you build a library of decks.",
        ],
    ),
    "close": (
        "Close",
        "sales CRM",
        "Close is a sales CRM built around calling, emailing and pipeline work. Teams leave it when they need deeper marketing automation or a wider integration list.",
        [
            ("pipedrive", "Pipedrive", "Sales CRM built around pipeline stages.", "your team wants a simple pipeline-first CRM", "marketing automation is limited"),
            ("hubspot", "HubSpot", "CRM suite with marketing, sales and service hubs.", "you want one suite for marketing and sales", "costs rise as you add hubs and contacts"),
            ("salesforce", "Salesforce", "Enterprise CRM platform.", "you have complex processes and an admin to run them", "setup and cost are higher"),
            ("zoho-crm", "Zoho CRM", "CRM with a broad range of plans.", "you want room to grow on a tighter budget", "the interface is less polished"),
            ("freshsales", "Freshsales", "Sales CRM with built-in phone and email.", "small teams want calling and email inside the CRM", "there are fewer third-party integrations"),
        ],
        [
            "Map your sales stages first. A CRM should match the way your team already sells, not force a new process on day one.",
            "Check the work you do every day: calls, email sync, task reminders and pipeline reports. Test those before you look at advanced features.",
            "Confirm how contacts and deals export. A CRM is hard to leave later if your data is locked in.",
            "Compare the price at your real seat count, not the entry plan. Most CRMs charge per user.",
        ],
    ),
    "connecteam": (
        "Connecteam",
        "team operations",
        "Connecteam covers shift scheduling, time tracking and daily checklists for frontline teams. Teams leave it when they need project management or HR and payroll instead.",
        [
            ("monday", "monday.com", "Work management platform with boards and automations.", "you want visual boards and task tracking", "it is not built for shift scheduling or time clocks"),
            ("asana", "Asana", "Task and project management platform.", "your team works in projects with clear owners", "it has no employee scheduling or time clock"),
            ("deel", "Deel", "Global payroll and HR platform.", "you hire contractors or staff across countries", "it covers HR and payroll, not daily team operations"),
        ],
        [
            "Write down the daily tasks you need to run: shifts, time clocks, checklists, updates or project work. Pick the tool that covers the most important one first.",
            "Check mobile use. Frontline teams often work from a phone, so the app matters more than the desktop view.",
            "Confirm how hours and schedules export to payroll. Manual re-entry costs time every pay period.",
            "Compare the price per active user. Some tools charge for every seat, others only for admins.",
        ],
    ),
    "consensus": (
        "Consensus",
        "AI research",
        "Consensus answers questions from published research and shows study evidence. Teams leave it when they need full literature search or answers from their own documents.",
        [
            ("perplexity", "Perplexity", "AI answer engine with cited sources.", "you want quick answers with links to sources", "it is less focused on peer-reviewed papers"),
            ("semantic-scholar", "Semantic Scholar", "Academic search engine for published papers.", "you need a literature search across research", "it does not hold a conversational summary"),
            ("notebooklm", "NotebookLM", "AI notebook that answers from your own documents.", "you work from your own PDFs and notes", "it is limited to the sources you upload"),
            ("chatgpt", "ChatGPT", "General AI assistant.", "you need broad questions and drafting help", "citations are not guaranteed"),
        ],
        [
            "Decide whether you need an answer, a paper list or a summary of your own files. Each job fits a different tool.",
            "Check the sources behind an answer. A tool that links to the paper lets you verify the claim.",
            "Test with a question from your field. General assistants often sound confident on narrow topics.",
            "Keep a record of the papers you use. Citation exports save time when you write up the work.",
        ],
    ),
    "freshdesk": (
        "Freshdesk",
        "helpdesk",
        "Freshdesk is a helpdesk for support tickets, email and chat. Teams leave it when they need deeper automation, ecommerce support or a simpler shared inbox.",
        [
            ("zendesk", "Zendesk", "Helpdesk and support suite.", "you need a mature ticketing system at scale", "the cost is higher as the team grows"),
            ("intercom", "Intercom", "Customer messaging and support platform.", "you want live chat and support in one inbox", "pricing grows with seats and usage"),
            ("help-scout", "Help Scout", "Shared inbox helpdesk.", "a small team wants simple email support", "automation and reporting are lighter"),
            ("gorgias", "Gorgias", "Helpdesk for ecommerce stores.", "you support orders and returns for an online store", "it is shop-focused and less general"),
            ("tidio", "Tidio", "Live chat and chatbot tool.", "a small site wants chat with basic bots", "deep ticketing is limited"),
        ],
        [
            "Count your channels. Email, chat, social and phone each add setup work, so pick a tool that covers the channels you use now.",
            "Check the ticket workflow: assignment, tags, saved replies and escalation. These decide how fast your team answers.",
            "Confirm reporting. Response time and resolution time reports show where support slows down.",
            "Test the price at your agent count and ticket volume, not the entry plan.",
        ],
    ),
    "gamma": (
        "Gamma",
        "AI presentation",
        "Gamma drafts presentations and documents from a prompt. Teams leave it when they need exact design control or a deck tool built for collaboration.",
        [
            ("beautifulai", "Beautiful.AI", "AI-assisted presentation design.", "you want clean decks with design help", "layout control is less flexible"),
            ("canva", "Canva", "Design platform with presentation templates.", "you want full design control and brand templates", "it does not draft a deck from a prompt"),
            ("tome", "Tome", "AI storytelling and presentation tool.", "you need a narrative deck", "layout and export options are fewer"),
            ("pitch", "Pitch", "Collaborative presentation tool.", "your team reviews and shares decks together", "the template library is smaller than Canva's"),
        ],
        [
            "Decide if you want a draft or a finished design. AI tools save time at the start; design tools save time at the end.",
            "Test one real deck. Check the layout, the brand colours and the PDF and PowerPoint exports.",
            "Check collaboration and comments if other people edit the deck.",
            "Confirm how images and fonts are handled so the deck looks right on a client machine.",
        ],
    ),
    "getresponse": (
        "GetResponse",
        "email marketing",
        "GetResponse combines email marketing with landing pages, webinars and automation. Teams leave it when another tool does one of those jobs better or at a lower price.",
        [
            ("mailchimp", "Mailchimp", "Email marketing platform with templates and automation.", "you want a familiar platform with fast setup", "webinar tools are not included"),
            ("brevo", "Brevo", "Email, SMS and CRM suite.", "you want email and SMS in one place", "the automation builder is simpler"),
            ("activecampaign", "ActiveCampaign", "Email marketing with deep automation and a light CRM.", "you run complex journeys and need CRM fields", "the price rises with contacts"),
            ("klaviyo", "Klaviyo", "Ecommerce email and SMS platform.", "you run an online store", "it is less useful outside ecommerce"),
            ("moosend", "Moosend", "Email marketing with automation.", "you want low-cost automation for a small list", "the integration list is smaller"),
        ],
        [
            "List the channels you send on. Email only, email plus SMS, or email plus webinars changes the shortlist.",
            "Check how contacts are priced. Some tools charge by contacts, others by sends.",
            "Test the automation builder with one journey you already run.",
            "Confirm the landing pages and forms you need, and whether they match your site style.",
        ],
    ),
    "gorgias": (
        "Gorgias",
        "ecommerce helpdesk",
        "Gorgias is a helpdesk built for online stores, with order data next to each ticket. Teams leave it when they need general support or a lower cost per agent.",
        [
            ("zendesk", "Zendesk", "General helpdesk and support suite.", "you support customers across many channels", "ecommerce order tools need setup"),
            ("freshdesk", "Freshdesk", "Helpdesk for tickets, email and chat.", "you want a broad helpdesk at a lower entry price", "shop order data is not built in"),
            ("intercom", "Intercom", "Customer messaging and support platform.", "you want live chat and support together", "pricing grows with seats and usage"),
            ("help-scout", "Help Scout", "Shared inbox helpdesk.", "a small team wants simple email support", "deep automation is lighter"),
            ("tidio", "Tidio", "Live chat and chatbot tool.", "you want chat and basic bots on a small site", "full ticketing is limited"),
        ],
        [
            "Check the store integration first. Order lookup, returns and refunds inside the ticket save the most time for shop support.",
            "Count the channels you answer. Social messages and chat add value only if your team watches them.",
            "Confirm the price per agent and per ticket or conversation.",
            "Test the reporting on response and resolution time before you switch.",
        ],
    ),
    "instapage": (
        "Instapage",
        "landing pages",
        "Instapage builds landing pages with testing and personalisation tools. Teams leave it when they need a full website, simpler pages or a lower price.",
        [
            ("unbounce", "Unbounce", "Landing page builder with testing tools.", "you run A/B tests on paid traffic", "the price is higher than simple builders"),
            ("leadpages", "Leadpages", "Landing page and lead capture tool.", "you need quick lead-generation pages", "design freedom is limited"),
            ("webflow", "Webflow", "Visual website builder with a CMS.", "you want a full marketing site with custom design", "the learning curve is steeper"),
            ("framer", "Framer", "Design-first website builder.", "you want fast, polished marketing pages", "built-in testing is lighter"),
            ("systeme", "Systeme.io", "All-in-one funnel and email tool.", "you want low-cost funnels plus email", "design depth is limited"),
        ],
        [
            "Decide if you need pages or a site. Landing page tools win on speed; website builders win on structure.",
            "Check the testing tools. A/B tests and personalisation are the main reason to pay more for a page builder.",
            "Confirm page speed and mobile layout on a real page.",
            "Check how forms connect to your email tool and CRM.",
        ],
    ),
    "lemlist": (
        "lemlist",
        "cold email",
        "lemlist runs cold email campaigns with personalisation and follow-ups. Teams leave it when they need more sending capacity, a prospect database or a full sales platform.",
        [
            ("instantly", "Instantly", "Cold email sending platform with inbox warm-up.", "you send volume from many inboxes", "CRM features are limited"),
            ("smartlead", "Smartlead", "Cold email infrastructure tool.", "an agency runs many campaigns at once", "it is not a full sales CRM"),
            ("apollo", "Apollo", "Prospecting database plus outreach.", "you want to find contacts and send in one place", "data quality varies by region"),
            ("outreach", "Outreach", "Sales engagement platform.", "your sales team runs structured sequences", "cost and setup are higher"),
            ("woodpecker", "Woodpecker", "Cold email tool for small teams.", "a small team needs simple sequences", "advanced deliverability controls are fewer"),
        ],
        [
            "Start with deliverability. Inbox warm-up, domain setup and sending limits decide whether any campaign lands.",
            "Check how many inboxes and leads you need. Pricing usually follows both.",
            "Test the personalisation fields with a real list before you send at scale.",
            "Confirm the CRM sync so replies and meetings do not get lost.",
        ],
    ),
    "manychat": (
        "Manychat",
        "chat marketing",
        "Manychat builds chat flows for social messaging and website chat. Teams leave it when they need a support desk, a simpler chat widget or a wider channel mix.",
        [
            ("tidio", "Tidio", "Live chat and chatbot tool.", "a small site wants chat with basic bots", "marketing automation is lighter"),
            ("intercom", "Intercom", "Customer messaging and support platform.", "you want chat and support in one inbox", "pricing grows with seats and usage"),
            ("drift", "Drift", "Conversational marketing and chat.", "a B2B site wants chat-led lead capture", "advanced routing costs more"),
            ("crisp", "Crisp", "Chat and chatbot inbox.", "a small team wants chat plus bots at low cost", "fewer marketing automation features"),
            ("zendesk", "Zendesk", "Support suite with messaging.", "support teams need a full helpdesk", "it is not built for social chat marketing"),
        ],
        [
            "Decide if the chat is for marketing or support. Marketing flows capture leads; support desks resolve tickets.",
            "Check the channels you need. Social messaging, website chat and email all behave differently.",
            "Test one flow end to end, including what happens when a person takes over.",
            "Confirm the price per contact or conversation, and what counts toward the limit.",
        ],
    ),
    "moosend": (
        "Moosend",
        "email marketing",
        "Moosend is a low-cost email marketing tool with automation. Teams leave it when they need more templates, a larger integration list or stronger automation.",
        [
            ("mailchimp", "Mailchimp", "Email marketing platform with templates and automation.", "you want a large template and integration library", "the price rises with contacts"),
            ("brevo", "Brevo", "Email, SMS and CRM suite.", "you want email plus SMS in one place", "the automation builder is simpler"),
            ("getresponse", "GetResponse", "Email marketing with landing pages and webinars.", "you need landing pages or webinars too", "the entry plan is priced higher"),
            ("activecampaign", "ActiveCampaign", "Email marketing with deep automation and a light CRM.", "you run complex customer journeys", "the cost is higher for a small list"),
            ("kit", "Kit", "Newsletter and creator email platform.", "you are a creator sending regular newsletters", "ecommerce automation is limited"),
        ],
        [
            "Compare the cost at your list size, not the entry plan. Contact-based pricing grows with your audience.",
            "Check the automation you need. Simple welcome sequences fit most tools; complex journeys do not.",
            "Test the editor with one real campaign and check how it looks on a phone.",
            "Confirm the sign-up forms and landing pages match your site.",
        ],
    ),
    "murf": (
        "Murf AI",
        "AI voice",
        "Murf turns text into voiceovers with a studio editor. Teams leave it when they need voice cloning, video avatars or cheaper volume.",
        [
            ("elevenlabs", "ElevenLabs", "AI voice generation and cloning platform.", "you need natural voices and voice cloning", "the price scales with characters"),
            ("descript", "Descript", "Audio and video editing with voice tools.", "you edit recordings and fix audio", "the voice library is smaller"),
            ("synthesia", "Synthesia", "AI video with avatars.", "you make training or explainer videos", "raw voice control is limited"),
            ("speechify", "Speechify", "Text-to-speech for reading and listening.", "you turn documents into audio", "studio controls are limited"),
        ],
        [
            "Decide if you need a voiceover, a video avatar or an audio editor. Each job fits a different tool.",
            "Test the voices in your script. Pronunciation of names and technical terms matters more than the voice count.",
            "Check the licence for commercial use and where the audio can be published.",
            "Compare the price per character or minute at your real volume.",
        ],
    ),
    "netlify": (
        "Netlify",
        "web hosting",
        "Netlify hosts static sites and front-end apps with builds and previews. Teams leave it when they need more backend control, lower costs or a different deploy workflow.",
        [
            ("vercel", "Vercel", "Front-end hosting and deployment platform.", "you build Next.js or modern front-end apps", "usage pricing can grow with traffic"),
            ("render", "Render", "Cloud hosting for apps, databases and static sites.", "you need a backend service next to the front end", "setup takes more work"),
            ("railway", "Railway", "App hosting with databases and services.", "you want to ship a full app stack quickly", "it is less focused on static sites"),
        ],
        [
            "Decide what you deploy. A static site needs less than an app with a database and background jobs.",
            "Check the build limits and preview features your team uses on every pull request.",
            "Compare the bandwidth and usage pricing at your traffic level.",
            "Confirm how custom domains, redirects and HTTPS are handled.",
        ],
    ),
    "pipedrive": (
        "Pipedrive",
        "sales CRM",
        "Pipedrive organises sales around a visual pipeline. Teams leave it when they need marketing tools, deeper customisation or a lower price per seat.",
        [
            ("close", "Close", "Sales CRM built around calling and emailing.", "your team works mainly by phone and email", "marketing tools are limited"),
            ("hubspot", "HubSpot", "CRM suite with marketing, sales and service hubs.", "you want marketing and sales in one suite", "costs rise as contacts grow"),
            ("salesforce", "Salesforce", "Enterprise CRM platform.", "you have complex processes and an admin", "setup and cost are higher"),
            ("zoho-crm", "Zoho CRM", "CRM with a broad range of plans.", "you want to grow on a tighter budget", "the interface is less polished"),
            ("freshsales", "Freshsales", "Sales CRM with built-in phone and email.", "small teams want calling inside the CRM", "there are fewer integrations"),
        ],
        [
            "Map your pipeline stages before you compare tools. The CRM should match how your team sells.",
            "Check the daily work: calls, email sync, reminders and reports.",
            "Confirm the data export and import tools so a later move is possible.",
            "Compare the price at your real seat count, not the entry plan.",
        ],
    ),
}


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def build_shortlist(items: list[tuple[str, str, str, str, str]]) -> str:
    parts = ['<div class="p-ranks">']
    for index, (slug, name, what, fit, tradeoff) in enumerate(items, start=1):
        parts.append(
            f'<article class="p-rank"><div class="rk-n">{index}</div><div>'
            f'<div class="p-plate"><div><h2><a href="/tools/{slug}.html">{esc(name)}</a>: review and fit</h2></div></div>'
            f"<p>{esc(what)}</p>"
            f'<p class="rk-why">Best if {esc(fit)}.</p>'
            f"<p><strong>Trade-off:</strong> {esc(tradeoff)}.</p>"
            "</div></article>"
        )
    parts.append("</div>")
    return "".join(parts)


def load_catalog() -> dict[str, dict]:
    records = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    by_slug: dict[str, dict] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        slug = record.get("slug") or record.get("id")
        if slug:
            by_slug[str(slug)] = record
    return by_slug


def build_faq(
    name: str, base_slug: str, picks: list[str], catalog: dict[str, dict]
) -> str:
    priced = [
        (float(catalog[s].get("price_from")), catalog[s].get("name", s))
        for s in picks
        if s in catalog and isinstance(catalog[s].get("price_from"), (int, float))
    ]
    if priced:
        price, tool_name = min(priced)
        cheapest = (
            (f"The lowest entry price on this list is {esc(tool_name)} on a free entry plan in the "
                "ToolNest catalog. Prices change, so confirm the current plan on the vendor site."
                if price == 0 else
                f"The lowest entry price on this list is {esc(tool_name)} at ${price:g} per month in the "
                "ToolNest catalog. Prices change, so confirm the current plan on the vendor site.")
        )
    else:
        cheapest = (
            "The catalog does not record entry prices for this shortlist. Compare current plans on each "
            "vendor site before you choose."
        )
    base = catalog.get(base_slug) or {}
    if base.get("has_free_tier"):
        free = f"The catalog records a free tier for {esc(name)}. Check the current limits before you rely on it."
    else:
        free = (
            f"The catalog does not record a free tier for {esc(name)}, so plan for a paid subscription or a "
            "time-limited trial."
        )
    return (
        '<section class="p-sec" id="questions"><h2>Frequently asked questions</h2>\n'
        f"<h3>What is the cheapest {esc(name)} alternative on this list?</h3><p>{cheapest}</p>\n"
        f"<h3>Does {esc(name)} have a free plan?</h3><p>{free}</p>\n"
        f"<h3>Can I move my data to a new {esc(name)} alternative?</h3>"
        "<p>Most tools can export contacts, projects or content as CSV or a native archive. Ask the new vendor "
        "which import formats it accepts, and run a small test import before you move the full account.</p>\n"
        "</section>\n"
    )


def article(category: str) -> str:
    return "an" if category[:1].lower() in "aeiou" else "a"


def build_sections(name: str, category: str, why: str, steps: list[str]) -> str:
    step_html = "".join(f"<p>{esc(step)}</p>\n" for step in steps)
    tool_list = "".join(
        f"<li>{esc(item)}</li>"
        for item in (
            "Export contacts, projects or content from the current tool and confirm the new tool imports the file.",
            "Confirm the entry price, billing period and what the plan includes.",
            "Check usage limits that affect you: seats, contacts, projects, credits or minutes.",
            "Confirm trial length, cancellation terms and refund policy.",
            "Run one real task in the new tool before you cancel the old plan.",
        )
    )
    return (
        f'<section class="p-sec" id="why-switch"><h2>Why people look for {esc(name)} alternatives</h2>'
        f"<p>{esc(why)}</p></section>\n"
        f'<section class="p-sec" id="how-to-choose"><h2>How to choose {article(category)} {esc(category)} alternative</h2>\n'
        f"{step_html}</section>\n"
        '<section class="p-sec" id="what-to-check"><h2>What to check before you switch</h2>\n'
        f'<ul class="tl">{tool_list}</ul>\n'
        "</section>\n"
        '<section class="p-sec" id="sources"><h2>Sources and how this page was checked</h2>\n'
        f"<p>This page lists tools from the ToolNest catalog that serve a similar job to {esc(name)}. "
        "Entries are based on published product information and category fit. Prices, plans and features change, "
        "so confirm current details on each vendor site. ToolNest earns a commission on some outbound links; "
        "placement is not sold.</p>\n"
        '<p><a href="/how-we-test.html">How we research tools</a> · '
        '<a href="/editorial-policy.html">Editorial policy</a> · '
        '<a href="/corrections.html">Corrections</a></p>\n'
        "</section>\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    sm_text = SITEMAP.read_text(encoding="utf-8")
    added: list[str] = []
    catalog = load_catalog()

    for base, (name, category, why, items, steps) in PLAN.items():
        path = ROOT / "alternatives" / f"{base}-alternatives.html"
        content = path.read_text(encoding="utf-8")
        if 'id="shortlist-glance"' in content or 'id="how-to-choose"' in content:
            continue
        shortlist = build_shortlist(items)
        new_sections = build_sections(name, category, why, steps)
        new_sections += build_faq(name, base, [item[0] for item in items], catalog)
        content, count = re.subn(
            r'<div class="p-ranks"><p>No specific alternatives identified yet\..*?</p>\s*</div>',
            shortlist,
            content,
            count=1,
            flags=re.S,
        )
        if count == 0:
            print(f"WARN: placeholder not found in {path.name}")
            continue
        content = re.sub(
            r'<section class="p-sec"><h2>Start with why you are switching</h2>.*?</section>\s*',
            "",
            content,
            count=1,
            flags=re.S,
        )
        content = content.replace("</div></div>\n</main>", new_sections + "</div></div>\n</main>", 1)
        content = re.sub(
            r'<meta\s+name="robots"\s+content="noindex[^"]*">',
            '<meta name="robots" content="index, follow">',
            content,
            count=1,
        )
        content = re.sub(
            r'<meta\s+content="noindex[^"]*"\s+name="robots"\s*/?>',
            '<meta content="index,follow,max-image-preview:large" name="robots"/>',
            content,
            count=1,
        )
        if args.dry_run:
            print(f"dry: {path.relative_to(ROOT)} words={measure(content).words}")
            continue
        path.write_text(content, encoding="utf-8")
        route = f"/alternatives/{base}-alternatives.html"
        if f"{BASE}{route}" not in sm_text:
            block = f"  <url>\n    <loc>{BASE}{route}</loc>\n    <lastmod>{LAST_MOD}</lastmod>\n  </url>\n"
            sm_text = sm_text.replace("</urlset>", block + "</urlset>", 1)
            added.append(route)

    if not args.dry_run:
        SITEMAP.write_text(sm_text, encoding="utf-8")
        metrics = {
            base: measure(
                (ROOT / "alternatives" / f"{base}-alternatives.html").read_text(encoding="utf-8")
            )
            for base in PLAN
        }
        unique = unique_marked_sections(metrics)
        for base, metric in metrics.items():
            print(
                f"{base}: words={metric.words} unique_section={bool(unique[base])} "
                f"passes={metric.words >= 450 and bool(unique[base])}"
            )
        print(f"sitemap entries added: {len(added)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
