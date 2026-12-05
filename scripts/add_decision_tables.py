#!/usr/bin/env python3
"""Add decision-support tables and clean raw data tokens.

Slice 3 of the quality programme:

1. Alternatives pages get an aligned comparison table (tool, category, recorded
   starting price, free tier, best-for) built only from catalog fields, with the
   pricing basis and verification caveat stated under the table.
2. Each alternatives page states how the list is ordered and that placement is
   not sold.
3. Visible text stops leaking snake_case data keys such as ``monthly_plan`` or
   ``per_user_monthly`` (they read like exported database rows). JSON payloads
   and attribute values are left untouched.

Usage: python3 scripts/add_decision_tables.py [--dry-run]
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = "<!-- tn-decision-table -->"

BILLING = {
    "monthly_plan": "monthly plan",
    "annual_license": "annual licence",
    "per_user_monthly": "per user, monthly",
    "per_seat_monthly": "per seat, monthly",
    "per_member_monthly": "per member, monthly",
    "usage_monthly": "usage-based, monthly",
    "freemium_monthly": "free tier, then monthly",
    "freemium_seat_monthly": "free tier, then per seat monthly",
    "freemium_user_monthly": "free tier, then per user monthly",
    "contact_tier_monthly": "contact-tier, monthly",
    "email_volume_monthly": "email-volume based, monthly",
    "flat_group_monthly": "flat group rate, monthly",
    "enterprise_quote": "enterprise quote",
    "one_time_or_plan": "one-off or plan",
    "free_tool": "free tool",
    "free_or_audit_plan": "free or audit plan",
    "open_source_or_freemium": "open source or freemium",
    "credit_or_plan": "credits or plan",
    "theme_or_app_fee": "theme or app fee",
    "seat_or_tier": "seat or tier",
    "custom_or_tier": "custom or tier",
    "custom_or_seat": "custom or seat",
    "custom_or_usage": "custom or usage-based",
    "per_event_booking": "per event booking",
    "per_contractor_monthly": "per contractor, monthly",
    "per_agent_monthly": "per agent, monthly",
    "license_or_tier": "licence or tier",
}


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def write(p: Path, s: str, dry: bool):
    if not dry:
        p.write_text(s, encoding="utf-8")


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def load_catalog() -> dict[str, dict]:
    m = re.search(
        r'<script[^>]+id="toolnest-inline-catalog"[^>]*>(.*?)</script>',
        read(ROOT / "tools/index.html"),
        re.S,
    )
    if not m:
        return {}
    try:
        items = json.loads(m.group(1))
    except json.JSONDecodeError:
        return {}
    out = {}
    for it in items:
        slug = it.get("id") or it.get("listingId")
        if slug:
            out.setdefault(slug, it)
    return out


def humanize_billing(text: str) -> tuple[str, int]:
    """Replace snake_case billing keys in text nodes only."""
    changed = 0

    def fix_chunk(m: re.Match) -> str:
        nonlocal changed
        chunk = m.group(1)
        original = chunk
        for key, label in BILLING.items():
            if key in chunk:
                chunk = chunk.replace(key, label)
        if chunk != original:
            changed += 1
        return ">" + chunk + "<"

    # Skip script/style/template blocks entirely.
    parts = re.split(r"(<(?:script|style|template)\b.*?</(?:script|style|template)>)", text, flags=re.S | re.I)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r">([^<]+)<", fix_chunk, parts[i])
    return "".join(parts), changed


def money(item: dict) -> str:
    price = item.get("price_from")
    if isinstance(price, (int, float)):
        if price == 0:
            return "Free" if item.get("has_free_tier") else "$0 recorded"
        return f"${price:g}"
    return "—"


def pairs_from(text: str) -> list[tuple[str, str]]:
    """(slug, display name) pairs for the tools a page recommends."""
    out: list[tuple[str, str]] = []
    seen = set()
    for art in re.findall(r'<article class="p-rank".*?</article>', text, re.S):
        m = re.search(r'data-logo="([^"]+)"', art)
        slug = m.group(1) if m else ""
        if not slug:
            lm = re.search(r'href="/tools/([a-z0-9-]+)\.html"', art)
            slug = lm.group(1) if lm else ""
        hm = re.search(r"<h2[^>]*>(.*?)</h2>", art, re.S)
        name = re.sub(r"<[^>]+>", "", hm.group(1)).strip() if hm else ""
        name = re.sub(r":\s*review and fit$", "", name, flags=re.I).strip()
        if slug and slug not in seen:
            seen.add(slug)
            out.append((slug, name))
    if len(out) >= 2:
        return out
    # Fallback: the shortlist section links straight to tool profiles. Site
    # utility pages are not alternatives, so they are never listed.
    UTILITY = {
        "index",
        "decision-engine",
        "overlap-checker",
        "stack-analyzer",
        "workflow-explorer",
        "price-and-limit-changes",
        "seo-cost-calculator",
    }
    out = []
    for slug in re.findall(r'href="/tools/([a-z0-9-]+)\.html"', text):
        if slug in UTILITY or slug in seen:
            continue
        seen.add(slug)
        out.append((slug, ""))
    return out


def table_for(path: Path, section: str, catalog: dict[str, dict]) -> str:
    rows = []
    seen = set()
    # The prose sometimes says a vendor's plans were not re-checked; the table
    # must not then quote a price for it.
    unconfirmed = {
        m.group(1).strip().lower()
        for m in re.finditer(
            r"([A-Z][\w .&+-]{1,40}?)(?:'s)? plans?\s+(?:was|were) not re-verified",
            re.sub(r"<[^>]+>", " ", section),
        )
    }
    for slug, discovered in pairs_from(section):
        item = catalog.get(slug, {})
        name = discovered or item.get("name") or slug.replace("-", " ").title()
        if not name or name in seen:
            continue
        cat = item.get("cat") or ""
        best = (item.get("best") or "").strip().rstrip(".")
        free = "Yes" if item.get("has_free_tier") else "No"
        price = money(item)
        verified = (item.get("pricingStatus") or "").lower().startswith("source-checked")
        if name.strip().lower() in unconfirmed:
            verified = False
        if price in {"—", "Free"} and name.strip().lower() not in unconfirmed:
            price_cell = price
        elif verified:
            price_cell = f'{price}<span class="tn-dt-note">source-checked</span>'
        else:
            price_cell = 'Not quoted<span class="tn-dt-note">price not checked</span>'
        link = f'/tools/{slug}.html' if slug and (ROOT / "tools" / f"{slug}.html").exists() else ""
        name_cell = f'<a href="{link}">{esc(name)}</a>' if link else esc(name)
        rows.append(
            {
                "name": name_cell,
                "cat": esc(cat) or "—",
                "price": price_cell,
                "free": free,
                "best": esc(best),
            }
        )
    if len(rows) < 2:
        return ""
    show_best = sum(1 for r in rows if r["best"]) >= 2
    out = [MARK, '<div class="tn-dt-wrap">']
    out.append('<table class="tn-dt">')
    out.append(
        "<caption>Recorded facts side by side. Prices are the entry-plan figure on file "
        "for each vendor, not a quote; only source-checked prices are shown.</caption>"
    )
    head = (
        '<thead><tr><th scope="col">Tool</th><th scope="col">Category</th>'
        '<th scope="col">From price</th><th scope="col">Free tier</th>'
    )
    head += '<th scope="col">Best known for</th>' if show_best else ""
    out.append(head + "</tr></thead>")
    body = []
    for r in rows:
        cells = (
            f'<th scope="row">{r["name"]}</th>'
            f'<td>{r["cat"]}</td><td>{r["price"]}</td><td>{r["free"]}</td>'
        )
        if show_best:
            cells += f'<td>{r["best"] or "Not recorded yet"}</td>'
        body.append(f"<tr>{cells}</tr>")
    out.append("<tbody>" + "".join(body) + "</tbody></table></div>")
    return "\n".join(out)


ORDERING_NOTE = (
    '<p class="tn-order-note" id="how-ordered">'
    "<strong>How this list is ordered.</strong> Options are ranked by fit for the "
    "job described above, then by how much of their pricing and capability data we "
    "could verify. Placement is not sold, and some outbound links are affiliate "
    "links. Where a figure could not be checked, the page says so instead of "
    "quoting it."
    "</p>"
)


REPAIR = False


def add_table(path: Path, catalog: dict[str, dict], dry: bool, stats: dict) -> None:
    text = read(path)
    if "No specific alternatives identified yet" in text:
        stats["empty-pages"] += 1
        if REPAIR and MARK in text:
            text = re.sub(
                r'\n?<!-- tn-decision-table -->\n<div class="tn-dt-wrap">.*?</table></div>\n?',
                "\n",
                text,
                flags=re.S,
            )
            text = re.sub(
                r'<p class="tn-order-note" id="how-ordered">.*?</p>\n?', "", text, flags=re.S
            )
            write(path, text, dry)
        return
    if REPAIR and MARK in text:
        text = re.sub(
            r'\n?<!-- tn-decision-table -->\n<div class="tn-dt-wrap">.*?</table></div>\n?',
            "\n",
            text,
            flags=re.S,
        )
        text = re.sub(
            r'<p class="tn-order-note" id="how-ordered">.*?</p>\n?', "", text, flags=re.S
        )
        write(path, text, dry)
    if MARK in text:
        return
    if len(pairs_from(text)) < 2:
        stats["no-ranks"] += 1
        return
    table = table_for(path, text, catalog)
    if not table:
        stats["no-rows"] += 1
        return
    first = text.find('<article class="p-rank"')
    if first == -1:
        # Plain-link pages: place the table after the shortlist heading.
        sm = re.search(r"<h2[^>]*>\s*(?:The )?[Ss]hortlist.*?</h2>", text, re.S)
        pos = sm.end() if sm else -1
        if pos == -1:
            stats["no-ranks"] += 1
            return
    else:
        wrap = text.rfind('<div class="p-ranks">', 0, first)
        pos = wrap if wrap != -1 else first
    text = text[:pos] + table + "\n" + ORDERING_NOTE + "\n" + text[pos:]
    write(path, text, dry)
    stats["tables"] += 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repair", action="store_true", help="rebuild previously inserted tables")
    args = ap.parse_args()
    global REPAIR
    REPAIR = args.repair
    catalog = load_catalog()
    stats = {
        "tables": 0,
        "no-shortlist": 0,
        "no-rows": 0,
        "no-ranks": 0,
        "billing_pages": 0,
        "empty-pages": 0,
    }

    for path in sorted((ROOT / "alternatives").glob("*.html")):
        add_table(path, catalog, args.dry_run, stats)

    for path in sorted(ROOT.glob("**/*.html")):
        if path.parts[0] in {"assets", "reports"}:
            continue
        text = read(path)
        new, n = humanize_billing(text)
        if n:
            write(path, new, args.dry_run)
            stats["billing_pages"] += 1

    print(json.dumps(stats, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
