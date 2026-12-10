#!/usr/bin/env python3
"""Upgrade and index the highest-demand tool pages that are still noindex.

Each page gets a "Before you choose" decision section, a fit/skip panel, a
related-tool comparison line and a short FAQ. Content is tool-specific and
based on published product information. Catalog prices stay labelled as
unverified. The page is then marked index and added to the sitemap.

Run: python3 scripts/upgrade_key_tools.py [--dry-run]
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
CATALOG = ROOT / "data" / "tools-v1.json"

# slug: (intro, checks[4], choose_if[3], elsewhere_if[3], related[(slug,name)...], faqs[(q,a)...])
PLAN: dict[str, tuple[str, list[str], list[str], list[str], list[tuple[str, str]], list[tuple[str, str]]]] = {
    "github": (
        "GitHub hosts Git repositories and adds pull requests, issues, reviews and automation on top of Git. Teams pick it when code review and CI should sit in one place.",
        [
            "Count seats and check what each plan adds for private repositories and review tools.",
            "Check the included CI minutes, storage and package limits for Actions and Packages.",
            "Confirm access controls for your team: organisation roles, SSO and audit logs.",
            "Check how issues and projects fit your planning process before you move work in.",
        ],
        ["your team already uses Git and wants review plus CI in one place", "you need a large ecosystem of integrations and actions", "you want public repositories and open-source collaboration"],
        ["you need a simple file host with no version control", "your organisation requires a self-hosted platform with full control", "you mainly need project boards without code repositories"],
        [("gitlab", "GitLab"), ("bitbucket", "Bitbucket"), ("jira", "Jira")],
        [
            ("Is GitHub free?", "GitHub offers a free tier for individuals and small teams. Paid plans add controls for larger organisations. Confirm the current limits on the official pricing page."),
            ("Is GitHub the same as Git?", "No. Git is the version control system. GitHub is a hosted service that stores Git repositories and adds review, issue tracking and automation."),
        ],
    ),
    "jira": (
        "Jira tracks issues, tasks and sprints for software and service teams. Teams pick it when work must follow a defined workflow with clear status and ownership.",
        [
            "Map your workflow stages and check how much configuration each plan allows.",
            "Count users and check the seat pricing at your real team size, not the entry plan.",
            "Check automation limits if you rely on rules to move or assign issues.",
            "Confirm the reports your team needs, such as sprint or delivery reports.",
        ],
        ["work must follow a defined workflow with approvals", "your team plans in sprints and tracks delivery", "you need issue history and audit-friendly tracking"],
        ["you only need simple task lists or boards", "your team is small and does not need workflow rules", "you want a lightweight personal to-do list"],
        [("trello", "Trello"), ("linear", "Linear"), ("monday-com", "monday.com")],
        [
            ("Is Jira free?", "Jira offers a free tier for small teams. Paid plans add users, automation and support. Confirm current limits on the official pricing page."),
            ("Jira or Trello?", "Trello is simpler and fits light boards. Jira fits teams that need workflow rules, sprints and detailed issue tracking."),
        ],
    ),
    "shopify": (
        "Shopify is a hosted ecommerce platform for online stores. It covers the storefront, checkout, payments and order management in one account.",
        [
            "Compare the plan price with the transaction fees that apply to your payment setup.",
            "Check app costs. Many stores need paid apps for reviews, email or subscriptions.",
            "Confirm theme limits if you plan deep design changes or a custom storefront.",
            "Check the product, variant and staff account limits on each plan.",
        ],
        ["you want a hosted store without server maintenance", "you sell physical or digital products and need checkout built in", "you want an app store for marketing and operations"],
        ["you need a fully custom platform with no monthly fee", "your catalogue needs deep custom logic on every page", "you only sell a single service with no cart"],
        [("woocommerce", "WooCommerce"), ("bigcommerce", "BigCommerce"), ("stripe", "Stripe")],
        [
            ("How much does Shopify cost?", "Shopify prices plans by feature set and support level. The catalog entry price is not verified here. Confirm current plan prices and transaction fees on the official pricing page."),
            ("Do I need a separate payment provider?", "Shopify has its own payment system in many countries. Third-party gateways can add extra fees. Check what is available in your country before you launch."),
        ],
    ),
    "stripe": (
        "Stripe handles online payments, subscriptions and payouts for developers and businesses. It is an API-first payment platform rather than a store builder.",
        [
            "Check the transaction fee for your country and payment method.",
            "Confirm payout timing and the reserve policy for your account type.",
            "Check dispute and chargeback fees before you set your prices.",
            "Confirm which payment methods and currencies you need are supported.",
        ],
        ["you want payment APIs and checkout you can embed in your product", "you sell subscriptions and need recurring billing", "you want one platform for cards, wallets and local methods"],
        ["you need a full storefront and checkout without development", "you only accept bank transfers from a few clients", "you need a marketplace payout model that Stripe does not support"],
        [("paypal", "PayPal"), ("paddle", "Paddle"), ("lemon-squeezy", "Lemon Squeezy")],
        [
            ("What does Stripe charge?", "Stripe charges a fee per successful transaction that varies by country and payment method. Confirm the current rate on the official pricing page."),
            ("Can I use Stripe without a developer?", "Yes, for simple cases. Payment links and hosted checkout work without code. Deeper setup, such as subscriptions and custom flows, usually needs development work."),
        ],
    ),
    "salesforce": (
        "Salesforce is a customer platform for sales, service and marketing. It fits organisations that need configurable processes and a wide partner ecosystem.",
        [
            "Count seats and add the cost of the add-ons you need, such as automation or support.",
            "Check setup effort. Complex processes often need an admin or a consultant.",
            "Confirm data storage and API limits for your integration plans.",
            "Plan the migration of accounts, contacts and history before you sign.",
        ],
        ["your sales or service process needs custom objects and rules", "you need a large partner and integration ecosystem", "your team can support an admin or implementation partner"],
        ["your team is small and needs a simple pipeline", "you have no one to run configuration and maintenance", "a spreadsheet or a light CRM already covers your process"],
        [("hubspot-crm", "HubSpot CRM"), ("zoho-crm", "Zoho CRM"), ("pipedrive", "Pipedrive")],
        [
            ("Is Salesforce good for small teams?", "Salesforce offers entry editions for small teams. Costs rise as you add users and features. Compare the total at your real seat count before you decide."),
            ("Do I need a consultant?", "Not always. Simple setups can be configured in-house. Complex processes, migrations and integrations usually need paid help."),
        ],
    ),
    "vercel": (
        "Vercel hosts front-end sites and apps with builds, previews and edge delivery. It fits teams that ship web projects often and want deployment tied to Git.",
        [
            "Check bandwidth and build-minute limits against your traffic and release pace.",
            "Confirm seat pricing if more than one person deploys.",
            "Check how serverless functions and cron jobs are billed.",
            "Confirm domain, redirect and environment variable handling for your setup.",
        ],
        ["you deploy a modern front-end or Next.js app", "you want a preview URL for every pull request", "you need fast global delivery without server management"],
        ["you need long-running servers or a full backend platform", "your traffic is high and bandwidth cost is the main concern", "you need a database and services managed in one place"],
        [("netlify", "Netlify"), ("render", "Render"), ("railway", "Railway")],
        [
            ("Is Vercel free?", "Vercel offers a free hobby tier for personal projects. Team use needs a paid plan. Confirm current limits on the official pricing page."),
            ("Vercel or Netlify?", "Both host front-end sites with Git-based deploys. Vercel is closely tied to Next.js. Netlify has a broader set of built-in forms and identity features."),
        ],
    ),
    "airtable": (
        "Airtable is a database and spreadsheet hybrid with views, forms and automations. Teams use it when a spreadsheet is too loose but a full database is too heavy.",
        [
            "Check record limits per base and the total storage on each plan.",
            "Count automation runs if you rely on triggers and scheduled jobs.",
            "Confirm seat and guest access for people outside the team.",
            "Check how much data you can export and how views are shared.",
        ],
        ["your data needs structure, links between tables and filtered views", "you want forms and automations without a developer", "you need a shared source of truth for operations work"],
        ["you need relational data at a large scale with strict governance", "you only need a simple list with no links between records", "you need offline-first spreadsheets with no cloud account"],
        [("smartsheet", "Smartsheet"), ("coda", "Coda"), ("notion", "Notion")],
        [
            ("Is Airtable free?", "Airtable offers a free tier with record and attachment limits. Paid plans raise those limits and add features. Confirm current limits on the official pricing page."),
            ("Airtable or a spreadsheet?", "A spreadsheet is faster for one-off analysis. Airtable fits repeatable processes where records link to each other and several people update the same data."),
        ],
    ),
    "monday-com": (
        "monday.com organises work in boards, timelines and dashboards. Teams use it to track projects, campaigns and recurring operations in one view.",
        [
            "Check the minimum seat count. Some plans charge for a set number of seats.",
            "Confirm automation and integration quotas on each plan.",
            "Check dashboard and reporting limits for the people who need updates.",
            "Confirm guest access for clients or contractors.",
        ],
        ["you want visual boards and timelines for several teams", "you need dashboards for status reporting", "you want automations without custom code"],
        ["you only need a simple personal task list", "your team needs deep software issue tracking", "you need a free board with no seat minimum"],
        [("trello", "Trello"), ("asana", "Asana"), ("jira", "Jira")],
        [
            ("Is monday.com free?", "monday.com offers a free plan for small teams. Paid plans add seats, automations and views. Confirm current limits on the official pricing page."),
            ("monday.com or Trello?", "Trello is simpler and board-first. monday.com adds timelines, dashboards and automations for larger teams."),
        ],
    ),
    "trello": (
        "Trello organises work in lists and cards on boards. It is one of the fastest ways to start a shared task board.",
        [
            "Check the automation limit on the free plan if you rely on rules.",
            "Confirm attachment size and storage limits.",
            "Check whether you need extra views such as timeline or calendar.",
            "Confirm guest access for people outside the team.",
        ],
        ["you want a simple board that a team can learn in minutes", "your work moves through clear stages", "you need a free board for a small group"],
        ["you need dependencies, sprints and workload planning", "your projects need detailed reporting", "you need a database rather than task cards"],
        [("asana", "Asana"), ("monday-com", "monday.com"), ("jira", "Jira")],
        [
            ("Is Trello free?", "Trello offers a free plan with board and automation limits. Paid plans add views, automation runs and admin controls. Confirm current limits on the official pricing page."),
            ("Trello or Asana?", "Trello fits light, board-based work. Asana adds project views, dependencies and reporting for larger projects."),
        ],
    ),
    "miro": (
        "Miro is an online whiteboard for workshops, mapping and planning. Distributed teams use it to think together in one shared space.",
        [
            "Check the board limit and editor limit on the free plan.",
            "Confirm who counts as an editor versus a viewer.",
            "Check export options if you need to keep records outside Miro.",
            "Confirm which integrations your team uses, such as Jira or Slack.",
        ],
        ["you run remote workshops or planning sessions", "you need a shared canvas for diagrams and sticky notes", "you want templates for common team exercises"],
        ["you need a formal diagramming tool with strict standards", "you need task tracking rather than a canvas", "your sessions are small and a simple document is enough"],
        [("figjam", "FigJam"), ("lucidchart", "Lucidchart"), ("whimsical", "Whimsical")],
        [
            ("Is Miro free?", "Miro offers a free plan with a limit on boards and editors. Paid plans raise those limits. Confirm current limits on the official pricing page."),
            ("Miro or FigJam?", "Miro is a general whiteboard for many team exercises. FigJam is tightly connected to Figma and design workflows."),
        ],
    ),
    "1password": (
        "1Password stores passwords, passkeys and secrets for people and teams. It adds sharing, access controls and audit tools on top of a personal vault.",
        [
            "Count seats and check the plan that adds admin controls and sharing.",
            "Confirm guest accounts for contractors and clients.",
            "Check which platforms and browsers your team uses.",
            "Confirm recovery options before you move a team onto it.",
        ],
        ["you need shared vaults with access controls", "your team wants passkeys and two-factor codes in one app", "you need admin visibility for a business"],
        ["you only need a free personal password manager", "your team already standardises on another paid manager", "you need secrets management for servers only"],
        [("bitwarden", "Bitwarden"), ("lastpass", "LastPass"), ("dashlane", "Dashlane")],
        [
            ("Is 1Password free?", "1Password does not offer a free plan for ongoing use. It offers a trial and paid personal and family plans. Confirm current terms on the official pricing page."),
            ("1Password or Bitwarden?", "1Password is known for a polished app and team controls. Bitwarden has a free tier and open-source options. Compare the features your team needs."),
        ],
    ),
    "adobe-photoshop": (
        "Adobe Photoshop is an image editor for photo retouching, compositing and digital art. It is a professional tool rather than a quick design app.",
        [
            "Confirm whether you need one Adobe app or the full app bundle.",
            "Check the storage and cloud document limits in the plan.",
            "Confirm the device limits for your subscription.",
            "Check whether your workflow needs Adobe fonts or other add-ons.",
        ],
        ["you need detailed photo retouching and compositing", "your team already works in Adobe files", "you need advanced selection, masking and layer control"],
        ["you only need simple social graphics", "you need vector design rather than photo editing", "you want a one-time purchase with no subscription"],
        [("affinity-photo", "Affinity Photo"), ("canva", "Canva"), ("adobe-illustrator", "Adobe Illustrator")],
        [
            ("Is Photoshop subscription only?", "Adobe sells Photoshop as a subscription. Plans differ by app access, storage and billing period. Confirm current terms on the official pricing page."),
            ("Photoshop or Affinity Photo?", "Photoshop has the widest ecosystem and Adobe integration. Affinity Photo is a one-time purchase with no subscription. Compare the tools you use daily."),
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


def build_section(name: str, data, record: dict | None) -> str:
    intro, checks, choose, elsewhere, related, faqs = data
    checks_html = "".join(f"<li>{esc(item)}</li>" for item in checks)
    choose_html = "".join(f"<li>{esc(item)}</li>" for item in choose)
    elsewhere_html = "".join(f"<li>{esc(item)}</li>" for item in elsewhere)
    links = "".join(
        f'<a href="/tools/{slug}.html">{esc(label)}</a>'
        for slug, label in related
        if (ROOT / "tools" / f"{slug}.html").is_file()
    )
    faq_html = "".join(
        f"<h3>{esc(question)}</h3><p>{esc(answer)}</p>" for question, answer in faqs
    )
    compare_line = (
        f"<p>Compare {esc(name)} with {links} before you commit. Each page lists the same facts: "
        "fit, limits and what to check before you pay.</p>" if links else ""
    )
    return (
        '<section class="p-sec" id="before-you-choose">\n'
        f"<h2>Before you choose {esc(name)}</h2>\n"
        f"<p>{esc(intro)}</p>\n"
        f"<p>{price_note(name, record)}</p>\n"
        "<h3>Check these before you commit</h3>\n"
        f'<ul class="tl">{checks_html}</ul>\n'
        '<div class="two">\n'
        f'<div class="box"><h3>Choose {esc(name)} if</h3><ul class="tl yes">{choose_html}</ul></div>\n'
        f'<div class="box"><h3>Look elsewhere if</h3><ul class="tl no">{elsewhere_html}</ul></div>\n'
        "</div>\n"
        f"{compare_line}\n"
        "</section>\n"
        '<section class="p-sec" id="questions">\n'
        "<h2>Frequently asked questions</h2>\n"
        f"{faq_html}\n"
        "</section>\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    catalog = load_catalog()
    sm_text = SITEMAP.read_text(encoding="utf-8")
    added: list[str] = []

    for slug, data in PLAN.items():
        path = ROOT / "tools" / f"{slug}.html"
        content = path.read_text(encoding="utf-8")
        if 'id="before-you-choose"' in content:
            continue
        record = catalog.get(slug)
        name = str((record or {}).get("name") or slug.replace("-", " ").title())
        block = build_section(name, data, record)
        content = content.replace(
            '<section class="p-sec tn-related" id="related">',
            block + '<section class="p-sec tn-related" id="related">',
            1,
        )
        if 'id="before-you-choose"' not in content:
            content = content.replace("</main>", block + "</main>", 1)
        content = re.sub(
            r'<meta\s+name="robots"\s+content="noindex[^"]*">',
            '<meta name="robots" content="index, follow">',
            content,
            count=1,
        )
        if args.dry_run:
            print(f"dry: {slug} words={measure(content).words}")
            continue
        path.write_text(content, encoding="utf-8")
        route = f"/tools/{slug}.html"
        if f"{BASE}{route}" not in sm_text:
            block_sm = f"  <url>\n    <loc>{BASE}{route}</loc>\n    <lastmod>{LAST_MOD}</lastmod>\n  </url>\n"
            sm_text = sm_text.replace("</urlset>", block_sm + "</urlset>", 1)
            added.append(route)

    if not args.dry_run:
        SITEMAP.write_text(sm_text, encoding="utf-8")
        metrics = {
            slug: measure((ROOT / "tools" / f"{slug}.html").read_text(encoding="utf-8"))
            for slug in PLAN
        }
        unique = unique_marked_sections(metrics)
        for slug, metric in metrics.items():
            print(
                f"{slug}: words={metric.words} unique_section={bool(unique[slug])} "
                f"passes={metric.words >= 450 and bool(unique[slug])}"
            )
        print(f"sitemap entries added: {len(added)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
