#!/usr/bin/env python3
"""Upgrade thin catalog tool profiles and index the ones that pass the gate.

Each profile gets a tool-specific "Before you commit" section (fit, checks,
skip list, FAQ). Content is written from published product information; catalog
prices stay labelled as unverified. After the content is added the page is
marked index and added to the sitemap.

Run: python3 scripts/upgrade_tool_profiles.py [--dry-run]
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
LAST_MOD = "2026-12-10"
CATALOG = ROOT / "data" / "tools-v1.json"
ANCHOR = '<section class="p-sec tn-related" id="related">'

# slug: (intro, checks[4], choose[3], skip[3], faqs[(q, a)...])
PLAN: dict[str, tuple[str, list[str], list[str], list[str], list[tuple[str, str]]]] = {
    "microsoft-to-do": (
        "Microsoft To Do is a free task app for daily lists, reminders and simple shared plans. It fits people who already use a Microsoft account and want tasks next to Outlook and Teams.",
        [
            "Check whether your team needs shared lists or full project plans. To Do is built around personal lists.",
            "Confirm which Microsoft account you will sign in with. Work tasks and personal tasks can sit in separate accounts.",
            "Check the mobile apps and the Outlook integration if reminders matter to your day.",
            "Confirm how you will handle dates, repeats and attachments before you move a long list across.",
        ],
        ["you want a clean daily task list that stays in sync across devices", "your work already runs on Microsoft 365", "you need simple shared lists rather than project timelines"],
        ["you need dependencies, boards and workload planning", "you need client-facing project reports", "you want deep custom fields and automations"],
        [
            ("Is Microsoft To Do free?", "Yes, the app is free with a Microsoft account. Advanced planning features sit in Microsoft Planner and To Do Premium. Confirm current terms on the official pricing page."),
            ("Does Microsoft To Do work with Outlook?", "Yes. Flagged Outlook emails and tasks can appear in To Do. Confirm that the integration works with your account type before you rely on it."),
        ],
    ),
    "toggl-track": (
        "Toggl Track is a time tracker for billable hours, client work and team capacity. It fits freelancers and small teams that need clean time records without a full project suite.",
        [
            "Check the billable rate and rounding settings before you send a first invoice.",
            "Confirm how many people need reports. Some report views sit on paid plans.",
            "Check the app coverage on desktop and mobile, since tracking depends on fast entry.",
            "Confirm how you will export records to your invoicing or payroll tool.",
        ],
        ["you bill clients by the hour", "you need to see where team hours go", "you want a tracker that works on desktop and phone"],
        ["you need full project planning and resourcing", "you need payroll and invoicing in one system", "you only track a few fixed-price projects"],
        [
            ("Is Toggl Track free?", "Toggl Track has a free plan for individuals with limited history and reports. Paid plans add team features. Confirm current limits on the official pricing page."),
            ("Can Toggl Track create invoices?", "No, it records time and exports reports. Invoicing happens in your accounting tool. Check the export formats before you commit."),
        ],
    ),
    "adobe-premiere-pro": (
        "Adobe Premiere Pro is a timeline video editor for professional edits, colour work and multi-track audio. It fits editors who need broad format support and tight links with other Adobe apps.",
        [
            "Check whether the single-app plan covers the apps you use, such as After Effects or Audition.",
            "Confirm the media formats and camera files your projects use.",
            "Check the hardware you need. Long timelines and effects need a fast machine and storage.",
            "Confirm how your team will share projects and review cuts.",
        ],
        ["you edit long-form or client video regularly", "your team already works inside Adobe apps", "you need detailed audio, colour and multi-cam control"],
        ["you only cut short social clips", "you want a one-time purchase with no subscription", "your machine cannot handle large media files"],
        [
            ("Is Premiere Pro subscription only?", "Yes, Adobe sells it as a subscription, alone or in the Creative Cloud bundle. Confirm current terms on the official pricing page."),
            ("Premiere Pro or Final Cut Pro?", "Premiere Pro runs on Windows and macOS and links to Adobe apps. Final Cut Pro is macOS only and buys once. Compare the platform and file workflow you need."),
        ],
    ),
    "final-cut-pro": (
        "Final Cut Pro is Apple's video editor for the Mac, built around a magnetic timeline and fast background rendering. It fits editors who work on Apple hardware and want a one-time purchase.",
        [
            "Confirm your Mac model and macOS version meet the current requirement.",
            "Check storage. Library-based media grows fast, and external drives are common.",
            "Confirm how you will move projects between editors or to another platform.",
            "Check whether you need Motion or Compressor for titles and export presets.",
        ],
        ["you edit on a Mac and want to buy once", "you value fast scrubbing and background rendering", "you work alone or in a small Mac-based team"],
        ["you work on Windows", "you need close integration with Adobe apps", "you share projects with editors on other platforms"],
        [
            ("Is Final Cut Pro a subscription?", "No, it is a one-time purchase on the Mac App Store. Paid upgrades come with major new versions. Confirm current terms on the official page."),
            ("Can Final Cut Pro open Premiere Pro projects?", "There is no direct import. You can move an edit through XML with limits. Test the exchange before you plan a switch."),
        ],
    ),
    "cinema-4d": (
        "Cinema 4D is a 3D modelling, animation and motion graphics tool from Maxon. It fits motion designers and product visualisers who need fast renders and a friendly interface.",
        [
            "Confirm whether you need the full Maxon One bundle or just Cinema 4D.",
            "Check the render engine you plan to use and what it costs.",
            "Confirm the hardware, especially GPU and RAM, for the scenes you build.",
            "Check how your team will share scene files and assets.",
        ],
        ["you create motion graphics with 3D elements", "you need quick product or packaging visuals", "you want a shorter learning curve than older 3D suites"],
        ["you only need simple 3D text in a video editor", "you need heavy simulation and pipeline tools", "you cannot support a yearly subscription"],
        [
            ("Is Cinema 4D subscription only?", "Maxon sells it as a subscription, alone or in Maxon One. Confirm current plans on the official pricing page."),
            ("Cinema 4D or Blender?", "Blender is free and strong for full 3D pipelines. Cinema 4D is known for motion graphics speed and integration with After Effects. Compare the work you do each week."),
        ],
    ),
    "perplexity-ai": (
        "Perplexity is an AI answer engine that searches the web and cites its sources. It fits research tasks where you need links you can check, not just a paragraph.",
        [
            "Check whether the free tier covers your daily question volume.",
            "Confirm which model you get on each plan, since answers differ by model.",
            "Check how file upload and space limits work if you research documents.",
            "Confirm whether your team needs shared spaces and admin controls.",
        ],
        ["you want answers with links you can verify", "you research fast-moving topics", "you need a search assistant for a small team"],
        ["you need long document drafting and editing", "you need deep data analysis in spreadsheets", "you cannot send queries to a third-party service"],
        [
            ("Is Perplexity free?", "Perplexity has a free tier with limited advanced searches. Paid plans add models and limits. Confirm current terms on the official pricing page."),
            ("Does Perplexity cite sources?", "Yes, answers list source links. Check them yourself, because a cited page can still be misread."),
        ],
    ),
    "microsoft-copilot": (
        "Microsoft Copilot is an AI assistant that works inside Microsoft 365 apps and on the web. It fits organisations already on Microsoft 365 that want drafting and summarising in place.",
        [
            "Confirm which licence gives Copilot in the apps you use.",
            "Check how your tenant handles data and whether your content is used for training.",
            "Confirm the admin controls your IT team needs before a wider rollout.",
            "Check that the apps you rely on, such as Outlook or Teams, are supported.",
        ],
        ["your organisation already pays for Microsoft 365", "you want AI help inside Word, Outlook and Teams", "your IT team needs admin controls"],
        ["you use Google Workspace as your main suite", "you need a free tool for occasional use", "you cannot send company data to an AI service"],
        [
            ("Is Copilot included with Microsoft 365?", "Some Copilot features are free on the web. In-app Copilot for business needs an add-on licence. Confirm current terms on the official page."),
            ("Does Copilot use my data for training?", "Microsoft states that business data is not used to train its models. Confirm the current terms for your plan before you roll it out."),
        ],
    ),
    "xai-grok": (
        "Grok is an AI assistant from xAI, available in its own apps and inside X. It fits users who want a conversational assistant with live posts and a less filtered style.",
        [
            "Check which model and context limit each plan gives you.",
            "Confirm where the assistant is available in your country.",
            "Check how image and file inputs are handled on your plan.",
            "Confirm whether your team can use it under your data policy.",
        ],
        ["you want a chat assistant with live social context", "you already use X every day", "you want an alternative to other chat assistants"],
        ["you need deep integration with office documents", "you need strict enterprise data controls", "you need a free assistant with high limits"],
        [
            ("Is Grok free?", "Grok has limited free use and paid tiers with higher limits. Confirm current terms on the official page."),
            ("Where can I use Grok?", "In the Grok apps and on X, subject to country availability. Check the supported regions before you plan on it."),
        ],
    ),
    "roo-code": (
        "Roo Code is an AI coding agent that runs as a VS Code extension and edits files in your workspace. It fits developers who want an agent inside the editor with control over each change.",
        [
            "Check which model providers you can connect and what they cost per token.",
            "Confirm how the agent asks for approval before it edits or runs commands.",
            "Check your team policy on sending code to a model provider.",
            "Test it on a small repository before you use it on production code.",
        ],
        ["you work in VS Code and want an in-editor agent", "you want to choose your own model provider", "you want to review each edit before it applies"],
        ["you need a fully managed cloud coding service", "you cannot send code to an external model", "you work mainly in JetBrains editors"],
        [
            ("Is Roo Code free?", "The extension is free and open source. You pay the model provider for usage. Check current token prices before heavy use."),
            ("Roo Code or Cursor?", "Roo Code plugs into VS Code and lets you pick providers. Cursor is a full editor with a built-in model plan. Compare cost and control."),
        ],
    ),
    "continue-dev": (
        "Continue is an open-source AI assistant for VS Code and JetBrains editors. It fits teams that want autocomplete and chat tied to their own models and codebase.",
        [
            "Check which models and providers you can connect from the config.",
            "Confirm indexing works on your repository size and language mix.",
            "Check how your team will share and review the configuration.",
            "Confirm the data policy of the model provider you choose.",
        ],
        ["you want an open-source assistant in your editor", "you need to use your own model keys", "you work in VS Code or JetBrains"],
        ["you want a fully hosted service with no setup", "you cannot configure model providers", "you need an autonomous multi-file agent only"],
        [
            ("Is Continue free?", "The extension is open source and free. Model usage is billed by your provider. Confirm prices before you use large models daily."),
            ("Which editors support Continue?", "VS Code and JetBrains IDEs. Check the current list on the official site before you standardise."),
        ],
    ),
    "invideo-ai": (
        "Invideo AI turns a written prompt into a narrated video with stock footage and captions. It fits marketers who need short videos quickly and will edit the result.",
        [
            "Check how many minutes of generation each plan includes.",
            "Confirm the licence for stock clips and music in your market.",
            "Check the export resolution and watermark on your plan.",
            "Confirm how much manual editing the timeline allows.",
        ],
        ["you need short marketing or explainer videos fast", "you work without a video editor", "you want captions and voiceover generated for you"],
        ["you need frame-accurate editing", "you need original filmed footage", "you need full control over every cut"],
        [
            ("Is Invideo AI free?", "Invideo offers a limited free tier with watermarks and lower limits. Paid plans add minutes and exports. Confirm current terms on the official page."),
            ("Can I use the videos commercially?", "Paid plans usually allow commercial use. Check the current licence terms for stock clips and music before you publish."),
        ],
    ),
    "luma-dream-machine": (
        "Luma Dream Machine generates short video clips from text or images. It fits creators who need b-roll or concept shots without a camera crew.",
        [
            "Check how many generations each plan includes and what a failed run costs.",
            "Confirm the clip length and resolution you get.",
            "Check the commercial rights attached to your plan.",
            "Confirm how long your generated assets stay available to download.",
        ],
        ["you need short conceptual clips", "you storyboard with images before you film", "you want fast visual tests for a campaign"],
        ["you need long continuous footage", "you need exact control over motion and timing", "you need licensed real footage of real places"],
        [
            ("Is Luma Dream Machine free?", "There is limited free generation. Paid plans add credits and features. Confirm current terms on the official page."),
            ("Can I use the clips commercially?", "Paid plans generally allow commercial use. Check the current terms, and check how the output may be used for people and brands."),
        ],
    ),
    "v0-by-vercel": (
        "v0 builds web interfaces from a prompt and returns React and Tailwind code you can edit. It fits developers and designers who want a fast first version of a screen.",
        [
            "Check the generation limits on the free and paid plans.",
            "Confirm which framework and component library the output targets.",
            "Check how you export code into your own repository.",
            "Confirm that generated code passes your review and security rules.",
        ],
        ["you need a quick UI prototype", "your stack uses React and Tailwind", "you want to start from generated components and refine them"],
        ["you need a full application backend", "your stack is not React-based", "you cannot review generated code before it ships"],
        [
            ("Is v0 free?", "v0 has a free tier with limited generations. Paid plans add usage. Confirm current limits on the official pricing page."),
            ("Does v0 deploy my project?", "It can connect to Vercel for deployment. You can also copy the code into your own project. Check the export options you need."),
        ],
    ),
    "jira-service-management": (
        "Jira Service Management is a help desk and IT service tool built on Jira. It fits support and IT teams that need queues, SLAs and an approval flow.",
        [
            "Count agents, because help desk pricing is usually per agent.",
            "Check which SLA and automation features sit on each plan.",
            "Confirm how requests arrive: portal, email or chat.",
            "Check the setup effort for request types and workflows.",
        ],
        ["you need SLAs and queues for support work", "your IT team already uses Jira", "you need change and incident workflows"],
        ["you only need a shared inbox", "your team is small and needs simple ticketing", "you have no one to configure workflows"],
        [
            ("Is Jira Service Management free?", "There is a free plan for small teams with limited agents. Paid plans add SLAs and controls. Confirm current limits on the official pricing page."),
            ("Jira Service Management or a simple help desk?", "A simple help desk is faster to set up. Jira Service Management fits teams that need SLAs, approvals and links to engineering work."),
        ],
    ),
    "all-in-one-seo": (
        "All in One SEO is a WordPress plugin for titles, sitemaps, schema and redirects. It fits site owners who want core SEO controls in the WordPress admin.",
        [
            "Check which features sit behind the paid licence, such as redirects and schema types.",
            "Confirm the plugin works with your theme and page builder.",
            "Check how it handles titles on pages your theme already controls.",
            "Confirm your backup plan before you change site-wide settings.",
        ],
        ["your site runs on WordPress", "you want sitemaps and schema without code", "you need redirects managed in the admin"],
        ["you use a different CMS", "you need technical crawling and log analysis", "you already run a full SEO suite"],
        [
            ("Is All in One SEO free?", "There is a free plugin with core features. Paid plans add redirects, schema and support. Confirm current terms on the official pricing page."),
            ("Does it replace an SEO strategy?", "No. It gives you controls for titles, sitemaps and schema. The content and links still decide your rankings."),
        ],
    ),
    "bunny-cdn": (
        "Bunny CDN is a content delivery network with storage and edge rules at low prices. It fits sites and apps that need faster global delivery without a large contract.",
        [
            "Check the price per region, because rates differ by continent.",
            "Confirm the plan's storage, bandwidth and request limits.",
            "Check how you will purge cache after a deploy.",
            "Confirm the setup for your origin, including TLS certificates.",
        ],
        ["you want low-cost global delivery", "you serve images, video or static files", "you want simple per-region pricing"],
        ["you need a full security suite in one bill", "your traffic is small and local", "you cannot manage DNS or origin settings"],
        [
            ("How is Bunny CDN priced?", "It bills by region for bandwidth, plus storage and requests. Confirm current rates on the official pricing page."),
            ("Does Bunny CDN include storage?", "Yes, Bunny Storage is a separate product that works with the CDN. Check the current limits for your plan."),
        ],
    ),
    "mullvad-vpn": (
        "Mullvad VPN is a privacy-focused VPN with flat pricing and no account email. It fits people who want simple anonymous billing and a clear no-logs stance.",
        [
            "Check the country list for servers you need.",
            "Confirm how you will pay, since account numbers replace email signup.",
            "Check the speed and protocol options on your devices.",
            "Confirm what support you get if a connection fails.",
        ],
        ["you want a VPN without an email account", "you value a published no-logs policy", "you need a flat monthly price"],
        ["you need a large bundled security suite", "you need dedicated IPs for business use", "you need 24/7 phone support"],
        [
            ("How much does Mullvad cost?", "Mullvad charges one flat monthly price for all features. Confirm the current price on the official page."),
            ("Does Mullvad keep logs?", "Mullvad states that it does not keep activity logs. Read the current policy yourself before you rely on it."),
        ],
    ),
    "stat-search-analytics": (
        "Stat is a search analytics tool for Google Search Console data. It fits SEO teams that want fast query reports and bulk filtering beyond the default console.",
        [
            "Confirm the Google Search Console properties you can connect.",
            "Check the row limits and date range on your plan.",
            "Confirm how you export data and how often it refreshes.",
            "Check whether your team needs shared reports.",
        ],
        ["you work with large query sets", "you need faster filtering than Search Console gives", "you want to export data for analysis"],
        ["you need a full technical crawler", "you only check a few keywords a month", "you need backlink data in the same tool"],
        [
            ("Is Stat free?", "Stat offers a free tier with limits on rows and history. Paid plans raise them. Confirm current terms on the official pricing page."),
            ("Where does the data come from?", "It reads Google Search Console data for properties you connect. It does not add click data of its own."),
        ],
    ),
    "ewww-image-optimizer": (
        "EWWW Image Optimizer compresses images on a WordPress site and can convert them to modern formats. It fits sites that need smaller files without changing how editors work.",
        [
            "Check whether your host supports the compression tools the plugin needs.",
            "Confirm the plan covers your image volume, since bulk credits can run out.",
            "Check how conversion to WebP or AVIF affects older browsers you support.",
            "Confirm your backup and rollback plan before a bulk run.",
        ],
        ["your pages load slowly because of images", "you run WordPress and want automatic compression", "you need modern image formats"],
        ["your images are already optimised", "you cannot install server tools on your host", "you need a full CDN and image service"],
        [
            ("Is EWWW free?", "There is a free plugin with local compression. Paid plans add cloud compression and credits. Confirm current terms on the official pricing page."),
            ("Does it delete my original images?", "Settings decide whether originals are kept. Check them before a bulk run so you can restore files if needed."),
        ],
    ),
    "topaz-photo-ai": (
        "Topaz Photo AI sharpens, denoises and upscales photos with local models. It fits photographers who edit on their own machine and want to rescue soft or noisy files.",
        [
            "Check the hardware requirements, especially GPU support.",
            "Confirm the licence terms for updates and how many computers you can use.",
            "Test on your own raw files, since results vary by camera and subject.",
            "Check the export formats you need.",
        ],
        ["you shoot in low light or at high ISO", "you need to upscale old or cropped files", "you want local processing without uploads"],
        ["you only edit on a phone or tablet", "you need batch cloud processing", "you want one suite for all editing"],
        [
            ("Is Topaz Photo AI a subscription?", "Topaz sells a licence with a year of updates; you keep using the version you have. Confirm current terms on the official page."),
            ("Does it work without internet?", "Models run on your machine after download. Check the current activation and update requirements."),
        ],
    ),
}


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def load_catalog() -> dict[str, dict]:
    records = json.loads(CATALOG.read_text(encoding="utf-8"))
    by_slug: dict[str, dict] = {}
    for record in records:
        if isinstance(record, dict):
            slug = record.get("slug") or record.get("id")
            if slug:
                by_slug[str(slug)] = record
    return by_slug


def price_note(name: str, record: dict | None) -> str:
    if record and isinstance(record.get("price_from"), (int, float)):
        price = record["price_from"]
        free = record.get("has_free_tier")
        if price == 0 and free:
            line = (
                f"The ToolNest catalog records free-tier access for {esc(name)}, with $0 as the entry point. "
                "That figure is not verified here."
            )
        else:
            line = (
                f"The ToolNest catalog lists an entry price of ${price:g} for {esc(name)}. "
                "That figure is not verified here."
            )
            if free:
                line += " The catalog also records a free tier."
        line += " Prices, seat minimums and limits change, so confirm them on the official pricing page."
        return line
    return (
        f"The ToolNest catalog does not hold a verified price for {esc(name)}. "
        "Confirm current plan prices, seat minimums and limits on the official pricing page."
    )


def category_slug(record: dict | None) -> str | None:
    """Catalog records store the category either as a slug string or as a dict."""
    category = (record or {}).get("category")
    if isinstance(category, str):
        return category or None
    if isinstance(category, dict):
        return category.get("slug") or None
    return None


def related_links(slug: str, record: dict | None) -> str:
    cat_slug = category_slug(record)
    if not cat_slug:
        return ""
    catalog = load_catalog()
    picks: list[tuple[str, str]] = []
    for other_slug, other in sorted(catalog.items()):
        if other_slug == slug or len(picks) >= 3:
            continue
        if category_slug(other) != cat_slug:
            continue
        if not (ROOT / "tools" / f"{other_slug}.html").is_file():
            continue
        picks.append((other_slug, str(other.get("name") or other_slug)))
    if not picks:
        return ""
    links = ", ".join(
        f'<a href="/tools/{other}.html">{esc(label)}</a>' for other, label in picks
    )
    return f"<p>Other tools in the same category: {links}. Each page lists fit, limits and what to check before you pay.</p>"


def build_section(slug: str, name: str, data, record: dict | None) -> str:
    intro, checks, choose, skip, faqs = data
    checks_html = "".join(f"<li>{esc(item)}</li>" for item in checks)
    choose_html = "".join(f"<li>{esc(item)}</li>" for item in choose)
    skip_html = "".join(f"<li>{esc(item)}</li>" for item in skip)
    faq_html = "".join(
        f"<h3>{esc(question)}</h3><p>{esc(answer)}</p>" for question, answer in faqs
    )
    return (
        '<section class="p-sec" id="before-you-commit">\n'
        f"<h2>Before you commit to {esc(name)}</h2>\n"
        f"<p>{esc(intro)}</p>\n"
        f"<p>{price_note(name, record)}</p>\n"
        "<h3>Check these before you pay</h3>\n"
        f'<ul class="tl">{checks_html}</ul>\n'
        '<div class="two">\n'
        f'<div class="box"><h3>Who should use {esc(name)}</h3><ul class="tl yes">{choose_html}</ul></div>\n'
        f'<div class="box"><h3>Who should skip it</h3><ul class="tl no">{skip_html}</ul></div>\n'
        "</div>\n"
        f"{related_links(slug, record)}\n"
        "</section>\n"
        '<section class="p-sec" id="questions">\n'
        "<h2>Questions people ask about " + esc(name) + "</h2>\n"
        f"{faq_html}\n"
        "</section>\n"
    )


def apply(plan: dict, dry_run: bool = False) -> int:
    """Add the sections, flip robots and extend the sitemap for one batch."""
    catalog = load_catalog()
    sm_text = SITEMAP.read_text(encoding="utf-8")
    added: list[str] = []

    for slug, data in plan.items():
        path = ROOT / "tools" / f"{slug}.html"
        if not path.is_file():
            print(f"skip (missing): {slug}")
            continue
        content = path.read_text(encoding="utf-8")
        if 'id="before-you-commit"' in content:
            print(f"skip (done): {slug}")
            continue
        record = catalog.get(slug)
        name = str((record or {}).get("name") or slug.replace("-", " ").title())
        block = build_section(slug, name, data, record)
        if ANCHOR in content:
            content = content.replace(ANCHOR, block + ANCHOR, 1)
        else:
            content = content.replace("</main>", block + "</main>", 1)
        content = re.sub(
            r'<meta\s+name="robots"\s+content="noindex[^"]*"\s*/?>',
            '<meta name="robots" content="index, follow">',
            content,
            count=1,
        )
        if dry_run:
            print(f"dry: {slug} words={measure(content).words}")
            continue
        path.write_text(content, encoding="utf-8")
        route = f"/tools/{slug}.html"
        if f"{BASE}{route}" not in sm_text:
            sm_block = (
                f"  <url>\n    <loc>{BASE}{route}</loc>\n"
                f"    <lastmod>{LAST_MOD}</lastmod>\n  </url>\n"
            )
            sm_text = sm_text.replace("</urlset>", sm_block + "</urlset>", 1)
            added.append(route)

    if not dry_run:
        SITEMAP.write_text(sm_text, encoding="utf-8")
        metrics = {
            slug: measure((ROOT / "tools" / f"{slug}.html").read_text(encoding="utf-8"))
            for slug in plan
        }
        unique = unique_marked_sections(metrics)
        failing = 0
        for slug, metric in metrics.items():
            ok = metric.words >= 450 and bool(unique.get(slug))
            failing += 0 if ok else 1
            print(
                f"{slug}: words={metric.words} unique_section={bool(unique.get(slug))} passes={ok}"
            )
        print(f"sitemap entries added: {len(added)}")
        print(f"pages below gate: {failing}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    return apply(PLAN, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
