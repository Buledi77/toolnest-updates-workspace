#!/usr/bin/env python3
"""Shared decision-summary and review enhancements for researched tool pages."""

from __future__ import annotations

import argparse
from functools import lru_cache
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "tools-v1.json"
TOOLS_DIR = ROOT / "tools"
STYLE_LINK = '<link rel="stylesheet" href="/assets/tool-experience.css">'
REVIEW_SCRIPTS = (
    '<script src="/assets/js/firebase-reviews.js" defer></script>'
    '<script src="/assets/js/tool-page-reviews.js" defer></script>'
)
PAGE_SLUG_ALIASES = {"moz-pro": "mozpro"}
ALTERNATIVE_SLUG_ALIASES = {
    "google-gemini": "gemini",
    "perplexity-ai": "perplexity",
    "replit": "replit-agent",
    "v0": "v0-by-vercel",
}


@lru_cache(maxsize=1)
def catalog_rows() -> list[dict]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("tools", [])


def profile_page_slug(record: dict) -> str:
    """Return the public profile route for a researched tool or a legacy listing."""
    identifier = record.get("id") or record.get("slug") or ""
    return PAGE_SLUG_ALIASES.get(str(identifier), str(identifier))


def catalog_profile_page_slugs() -> set[str]:
    return {
        profile_page_slug(row)
        for row in catalog_rows()
        if profile_page_slug(row)
    }


def researched_tool_ids() -> set[str]:
    return {
        row["id"]
        for row in catalog_rows()
        if isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"]
    }


def researched_tool_page_slugs() -> set[str]:
    return {PAGE_SLUG_ALIASES.get(slug, slug) for slug in researched_tool_ids()}


def pricing_is_source_checked(data: dict) -> bool:
    pricing = data.get("pricing", {})
    source_urls = [
        str(url).strip()
        for url in pricing.get("sourceUrls", [])
        if isinstance(url, str) and url.strip().lower().startswith("https://")
    ]
    plans = pricing.get("plans", [])
    if not pricing.get("checkedOn") or not source_urls or not plans:
        return False
    return not any(
        "v1-migration" in str(plan.get("sourceTier") or "").lower()
        or "reported" in str(plan.get("sourceTier") or "").lower()
        for plan in plans
        if isinstance(plan, dict)
    )


def tool_has_free_tier(page_slug: str) -> bool:
    data = _tool_page_data(page_slug)
    if not pricing_is_source_checked(data):
        return False
    pricing = data.get("pricing", {})
    if "freePlan" in pricing:
        free_plan = pricing.get("freePlan")
        if free_plan is not None:
            return (
                bool(free_plan.get("available"))
                if isinstance(free_plan, dict)
                else bool(free_plan)
            )
    return any(
        isinstance(plan, dict) and plan.get("priceMonthly") == 0
        for plan in pricing.get("plans", [])
    )


@lru_cache(maxsize=256)
def _tool_page_data(page_slug: str) -> dict:
    page_ids = [page_slug]
    page_ids.extend(
        tool_id for tool_id, slug in PAGE_SLUG_ALIASES.items()
        if slug == page_slug and tool_id not in page_ids
    )
    path = next(
        (
            ROOT / "data" / "tools" / f"{page_id}.json"
            for page_id in page_ids
            if (ROOT / "data" / "tools" / f"{page_id}.json").is_file()
        ),
        None,
    )
    if path is None:
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _tool_initials(name: str) -> str:
    return "".join(word[0] for word in name.split()[:2]).upper() or "?"


def _ensure_profile_header_logo(content: str, page_slug: str) -> str:
    identity = _tool_page_data(page_slug).get("identity", {})
    logo = identity.get("logo")
    name = str(identity.get("name") or page_slug.replace("-", " ").title())
    initials = _tool_initials(name)
    if not logo:
        fallback = f'<span aria-hidden="true">{html.escape(initials)}</span>'
        return re.sub(
            r'(<span class="pp-logo">)\s*<img\b[^>]*>(</span>)',
            lambda match: match.group(1) + fallback + match.group(2),
            content,
            count=1,
        )

    image = (
        f'<img src="{html.escape(str(logo), quote=True)}" '
        f'alt="{html.escape(name, quote=True)} logo" '
        'width="72" height="72" decoding="async" fetchpriority="high">'
    )
    fallback = re.compile(
        r'(<span class="pp-logo">)\s*'
        r'<span(?:\s+aria-hidden="true")?>[^<]*</span>(</span>)'
    )
    return fallback.sub(r"\1" + image + r"\2", content, count=1)


def alternative_info(alt_id: str) -> tuple[str, str, str, str]:
    target_id = ALTERNATIVE_SLUG_ALIASES.get(alt_id, alt_id)
    target_page = PAGE_SLUG_ALIASES.get(target_id, target_id)
    record = next(
        (
            row for row in catalog_rows()
            if isinstance(row, dict)
            and (row.get("id") == target_id or row.get("slug") == target_id)
        ),
        None,
    )
    if (TOOLS_DIR / f"{target_page}.html").is_file():
        profile_data = _tool_page_data(target_page)
        identity = profile_data.get("identity", {})
        profile_status = (
            "Researched profile"
            if target_page in researched_tool_page_slugs()
            else "Not verified yet"
        )
        return (
            str(
                (record or {}).get("name")
                or identity.get("name")
                or alt_id.replace("-", " ").title()
            ),
            f"/tools/{target_page}.html",
            str((record or {}).get("logo") or identity.get("logo") or ""),
            profile_status,
        )

    record = next(
        (
            row for row in catalog_rows()
            if isinstance(row, dict)
            and (row.get("id") == target_id or row.get("slug") == target_id)
        ),
        None,
    )
    name = str(
        (record or {}).get("name") or alt_id.replace("-", " ").title()
    )
    return (
        name,
        "/tools/index.html?q=" + quote(name, safe=""),
        "",
        "Listing only",
    )


def render_related_alternatives(page_slug: str) -> str:
    relationships = _tool_page_data(page_slug).get("relationships", {})
    alternatives = relationships.get("alternatives", [])
    if not isinstance(alternatives, list) or not alternatives:
        return ""

    cards = []
    for alt_id in alternatives[:4]:
        if not isinstance(alt_id, str) or not alt_id.strip():
            continue
        name, href, logo, label = alternative_info(alt_id)
        safe_name = html.escape(name, quote=True)
        safe_href = html.escape(href, quote=True)
        safe_logo = html.escape(logo, quote=True)
        initials = "".join(word[0] for word in name.split()[:2]).upper() or "?"
        image = (
            f'<img src="{safe_logo}" alt="" loading="lazy" decoding="async">'
            if safe_logo else ""
        )
        cards.append(
            f'<a class="tn-pro-alt" href="{safe_href}">'
            f'<span class="tn-pro-mini">{image}<span>{html.escape(initials)}</span></span>'
            f'<span><strong>{safe_name}</strong><small>{label}</small></span></a>'
        )
    if not cards:
        return ""
    return (
        '<div style="margin-top:16px"><strong class="tn-related-label">'
        'Relevant alternatives</strong><div class="tn-pro-alts">'
        + "".join(cards)
        + "</div></div>"
    )


def _ensure_related_alternatives(content: str, page_slug: str) -> str:
    panel = render_related_alternatives(page_slug)
    pattern = (
        r'<div style="margin-top:16px"><strong[^>]*>'
        r'(?:Side-by-side alternatives|Relevant alternatives).*?</strong>'
        r'<div class="tn-pro-alts">.*?</div></div>'
    )
    if re.search(pattern, content, re.IGNORECASE | re.DOTALL):
        return re.sub(
            pattern,
            lambda _: panel,
            content,
            count=1,
            flags=re.IGNORECASE | re.DOTALL,
        )
    return content


def _repair_missing_tool_links(content: str) -> str:
    pattern = re.compile(
        r'<a\b(?P<attrs>[^>]*?)href=(?P<quote>["\'])/tools/'
        r'(?P<slug>[a-z0-9-]+)\.html(?P=quote)(?P<tail>[^>]*)>'
        r'(?P<body>.*?)</a>',
        re.IGNORECASE | re.DOTALL,
    )
    def replace(match: re.Match[str]) -> str:
        slug = match.group("slug")
        page_slug = PAGE_SLUG_ALIASES.get(slug, slug)
        if (TOOLS_DIR / f"{page_slug}.html").is_file():
            if slug != page_slug:
                quote_char = match.group("quote")
                attrs = (
                    match.group("attrs")
                    + "href="
                    + quote_char
                    + f"/tools/{page_slug}.html"
                    + quote_char
                    + match.group("tail")
                )
                return "<a" + attrs + ">" + match.group("body") + "</a>"
            return match.group(0)
        _, href, _, _ = alternative_info(slug)
        quote_char = match.group("quote")
        attrs = match.group("attrs") + "href=" + quote_char + href + quote_char + match.group("tail")
        return "<a" + attrs + ">" + match.group("body") + "</a>"

    return pattern.sub(replace, content)


def _format_price(value: int | float) -> str:
    return f"{value:g}"


def _summary_pricing(data: dict, page_slug: str) -> str:
    pricing = data.get("pricing", {})
    if not pricing_is_source_checked(data):
        return "Not verified yet"
    plans = pricing.get("plans", [])
    paid_prices = [
        plan.get("priceMonthly")
        for plan in plans
        if isinstance(plan, dict)
        and isinstance(plan.get("priceMonthly"), (int, float))
        and plan.get("priceMonthly") > 0
    ]
    has_free_plan = tool_has_free_tier(page_slug)

    phrases = []
    if has_free_plan:
        phrases.append("Free plan available")
    if paid_prices:
        first_paid = min(paid_prices)
        first_plan = next(
            plan for plan in plans
            if isinstance(plan, dict) and plan.get("priceMonthly") == first_paid
        )
        price_text = f"Paid plans from ${_format_price(first_paid)}/mo"
        annual = first_plan.get("priceAnnualMonthlyEquivalent")
        if isinstance(annual, (int, float)) and annual > 0:
            price_text += f" (or ${_format_price(annual)}/mo billed annually)"
        phrases.append(price_text)
    if phrases:
        return "; ".join(phrases)
    if any(
        isinstance(plan, dict) and plan.get("priceMonthly") is None
        for plan in plans
    ):
        return "Custom pricing"
    return ""


def _refresh_decision_summary(content: str, page_slug: str) -> str:
    data = _tool_page_data(page_slug)
    if not data:
        return content
    if 'id="tn-decision-summary"' not in content:
        summary = render_decision_summary(page_slug)
        if summary:
            content = _insert_after_hero(content, summary)
    identity = data.get("identity", {})
    logo = identity.get("logo")
    name = str(identity.get("name") or page_slug.replace("-", " ").title())
    initials = _tool_initials(name)
    if logo:
        logo_markup = (
            f'<img src="{html.escape(str(logo), quote=True)}" alt="" '
            'width="32" height="32" loading="eager" decoding="async">'
        )
        content = re.sub(
            r'(<span class="tn-pro-logo">)\s*<span>[^<]*</span>(</span>)',
            lambda match: match.group(1) + logo_markup + match.group(2),
            content,
            count=1,
        )
    else:
        fallback_markup = f"<span>{html.escape(initials)}</span>"
        content = re.sub(
            r'(<span class="tn-pro-logo">)\s*<img\b[^>]*>(</span>)',
            lambda match: match.group(1) + fallback_markup + match.group(2),
            content,
            count=1,
        )
    discovery = data.get("discovery", {})
    categories = discovery.get("categories", [])
    category = categories[0] if categories else ""
    editorial = data.get("editorial", {})
    best_for = editorial.get("best_for", [])
    skip_if = editorial.get("not_recommended_for", [])
    pricing_copy = _summary_pricing(data, page_slug)

    if category:
        escaped_category = html.escape(str(category))
        content = re.sub(
            r'(<span class="tn-b-cat">).*?(</span>)',
            lambda match: match.group(1) + escaped_category + match.group(2),
            content,
            count=1,
            flags=re.DOTALL,
        )
        content = re.sub(
            r'<a class="tn-b-ghost" href="[^"]*">More in .*?</a>',
            '<a class="tn-b-ghost" href="/tools/index.html?cat='
            + quote(str(category), safe="")
            + '">More in '
            + escaped_category
            + "</a>",
            content,
            count=1,
            flags=re.DOTALL,
        )

    for box_class, items in (("fit", best_for), ("avoid", skip_if)):
        if not isinstance(items, list) or not items:
            continue
        value = next((str(item).strip() for item in items if str(item).strip()), "")
        if not value:
            continue
        pattern = (
            rf'(<div class="tn-pro-box {box_class}">.*?<p>).*?(</p>)'
        )
        content = re.sub(
            pattern,
            lambda match: match.group(1) + html.escape(value) + match.group(2),
            content,
            count=1,
            flags=re.DOTALL,
        )

    if pricing_copy:
        pricing_pattern = (
            r'(<div class="tn-pro-box">\s*<h3>Pricing &amp; Plan Check</h3>\s*<p>)'
            r".*?(</p>\s*</div>)"
        )
        content = re.sub(
            pricing_pattern,
            lambda match: (
                match.group(1)
                + "<strong>"
                + html.escape(pricing_copy)
                + "</strong> Check the plan limits and billing terms before buying."
                + match.group(2)
            ),
            content,
            count=1,
            flags=re.DOTALL,
        )
    return content


def render_decision_summary(page_slug: str) -> str:
    data = _tool_page_data(page_slug)
    if not data:
        return ""
    identity = data.get("identity", {})
    discovery = data.get("discovery", {})
    editorial = data.get("editorial", {})
    monetization = data.get("monetization", {})
    name = str(identity.get("name") or page_slug.replace("-", " ").title())
    logo = str(identity.get("logo") or "")
    category = next(iter(discovery.get("categories", []) or []), "Software")
    best_for = next(
        (str(item).strip() for item in editorial.get("best_for", []) if str(item).strip()),
        "Teams that match the product's core workflow.",
    )
    skip_if = next(
        (
            str(item).strip()
            for item in editorial.get("not_recommended_for", [])
            if str(item).strip()
        ),
        "Buyers who need a different workflow or pricing model.",
    )
    pricing = _summary_pricing(data, page_slug) or "Pricing requires a current vendor check"
    cta_url = str(
        monetization.get("official_non_affiliate_url")
        or identity.get("official_url")
        or ""
    )
    safe_name = html.escape(name)
    logo_markup = (
        f'<img src="{html.escape(logo, quote=True)}" alt="" width="32" height="32" '
        'loading="eager" decoding="async">'
        if logo
        else f"<span>{html.escape(_tool_initials(name))}</span>"
    )
    free_badge = (
        '<span class="tn-b-free">Free tier</span>'
        if tool_has_free_tier(page_slug)
        else ""
    )
    cta = (
        f'<a aria-label="Visit {html.escape(name, quote=True)} official site (opens in a new tab)" class="tn-b-cta" href="{html.escape(cta_url, quote=True)}" '
        f'rel="sponsored nofollow noopener" target="_blank">Visit Official Site</a>'
        if cta_url
        else ""
    )
    return (
        '<div class="tn-pro-wrap" id="tn-decision-summary">'
        '<section class="tn-pro-panel" aria-labelledby="tn-decision-title">'
        '<div class="tn-pro-top"><div class="tn-pro-id">'
        f'<span class="tn-pro-logo">{logo_markup}</span>'
        '<div><p class="tn-pro-kicker">ToolNest decision brief</p>'
        f'<h2 id="tn-decision-title">{safe_name} at a glance</h2></div></div>'
        '<div class="tn-pro-badges">'
        f'<span class="tn-b-cat">{html.escape(str(category))}</span>{free_badge}{cta}</div></div>'
        '<div class="tn-pro-grid3">'
        '<div class="tn-pro-box fit"><h3>Best fit</h3>'
        f'<p>{html.escape(best_for)}</p></div>'
        '<div class="tn-pro-box avoid"><h3>Skip if</h3>'
        f'<p>{html.escape(skip_if)}</p></div>'
        '<div class="tn-pro-box"><h3>Pricing &amp; Plan Check</h3>'
        f'<p><strong>{html.escape(pricing)}</strong> Check the plan limits and billing terms before buying.</p></div>'
        '</div>'
        f'{render_related_alternatives(page_slug)}'
        '<div class="tn-pro-actions">'
        f'<a class="tn-b-ghost" href="/tools/index.html?cat={quote(str(category), safe="")}">'
        f'More in {html.escape(str(category))}</a></div>'
        '</section></div>'
    )


def render_review_section(slug: str, name: str) -> str:
    safe_slug = html.escape(slug, quote=True)
    safe_name = html.escape(name, quote=True)
    return f"""<section class="p-sec tn-live-reviews" id="user-reviews"
  data-tn-live-reviews data-tool-slug="{safe_slug}" aria-labelledby="tn-reviews-title">
  <h2 id="tn-reviews-title">{safe_name} reviews and ratings</h2>
  <p>Published ratings include reviews approved by moderation. New submissions are reviewed before they can affect the public rating.</p>
  <div class="tn-review-summary" data-tn-review-summary role="status" aria-live="polite">Loading review summary…</div>
  <form class="tn-review-form" data-tn-review-form>
    <label>Rating
      <select name="rating" required>
        <option value="5">5 — Excellent fit</option>
        <option value="4">4 — Good fit</option>
        <option value="3">3 — Mixed</option>
        <option value="2">2 — Limited fit</option>
        <option value="1">1 — Poor fit</option>
      </select>
    </label>
    <label>Name or role <span>(optional)</span>
      <input name="author" type="text" maxlength="80" autocomplete="name">
    </label>
    <label>Fit summary
      <select name="verdict" required>
        <option value="Strong fit">Strong fit</option>
        <option value="Good with trade-offs">Good with trade-offs</option>
        <option value="Better suited for other teams">Better suited for other teams</option>
      </select>
    </label>
    <label class="tn-review-note">Your experience
      <textarea name="note" rows="4" maxlength="2000" required></textarea>
    </label>
    <button class="btn" type="submit">Submit review</button>
    <p class="tn-review-status" data-tn-review-status aria-live="polite"></p>
  </form>
  <div class="tn-review-feed" data-tn-review-feed aria-live="polite"></div>
</section>"""


def _remove_div_with_class(content: str, class_name: str) -> str:
    opening = re.search(
        rf'<div\b(?=[^>]*\bclass=["\'][^"\']*\b{re.escape(class_name)}\b[^"\']*["\'])[^>]*>',
        content,
        re.IGNORECASE,
    )
    if not opening:
        return content
    line_start = content.rfind("\n", 0, opening.start()) + 1
    remove_start = line_start if not content[line_start:opening.start()].strip() else opening.start()
    tokens = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
    depth = 0
    for token in tokens.finditer(content, opening.start()):
        if token.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return content[:remove_start] + content[token.end():]
        elif not token.group(0).rstrip().endswith("/>"):
            depth += 1
    return content


def remove_legacy_decision_clarity(content: str) -> str:
    """Remove the obsolete decision section that duplicates current page guidance."""
    opening = re.compile(
        r'<section\b(?=[^>]*\bid=["\']tn-decision-clarity["\'])[^>]*>',
        re.IGNORECASE,
    )
    tokens = re.compile(r"</?section\b[^>]*>", re.IGNORECASE)
    while match := opening.search(content):
        line_start = content.rfind("\n", 0, match.start()) + 1
        remove_start = (
            line_start if not content[line_start:match.start()].strip() else match.start()
        )
        depth = 0
        for token in tokens.finditer(content, match.start()):
            if token.group(0).startswith("</"):
                depth -= 1
                if depth == 0:
                    content = content[:remove_start] + content[token.end():]
                    break
            elif not token.group(0).rstrip().endswith("/>"):
                depth += 1
        else:
            raise ValueError("Unclosed section with id='tn-decision-clarity'")
    return content


def remove_unverified_editorial_date(content: str) -> str:
    """Remove trust-strip review dates that are derived from file history."""
    return re.sub(
        r'(<p\b(?=[^>]*\bclass=["\'][^"\']*\btn-research-line\b[^"\']*["\'])[^>]*>[^<]*)'
        r'\s*&middot;\s*Editorial review\s+\d{4}-\d{2}-\d{2}\s*&middot;\s*',
        r'\1 &middot; ',
        content,
        flags=re.IGNORECASE,
    )


def _move_decision_summary_after_hero(content: str) -> str:
    opening = re.search(
        r'<div\b(?=[^>]*\bid=["\']tn-decision-summary["\'])[^>]*>',
        content,
        re.IGNORECASE,
    )
    hero = re.search(
        r'<section\b(?=[^>]*\bclass=["\'][^"\']*\bhero\b[^"\']*\bphero\b[^"\']*["\'])[^>]*>.*?</section>',
        content,
        re.IGNORECASE | re.DOTALL,
    )
    if not opening or not hero or opening.start() > hero.start():
        return content

    tokens = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
    depth = 0
    for token in tokens.finditer(content, opening.start()):
        if token.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                block = content[opening.start():token.end()]
                line_start = content.rfind("\n", 0, opening.start()) + 1
                remove_start = line_start if not content[line_start:opening.start()].strip() else opening.start()
                content = content[:remove_start] + content[token.end():]
                hero = re.search(
                    r'<section\b(?=[^>]*\bclass=["\'][^"\']*\bhero\b[^"\']*\bphero\b[^"\']*["\'])[^>]*>.*?</section>',
                    content,
                    re.IGNORECASE | re.DOTALL,
                )
                if hero:
                    return content[:hero.end()] + "\n" + block + content[hero.end():]
                return content
        elif not token.group(0).rstrip().endswith("/>"):
            depth += 1
    return content


def _insert_after_hero(content: str, block: str) -> str:
    hero = re.search(
        r'<section\b(?=[^>]*\bclass=["\'][^"\']*\bhero\b[^"\']*\bphero\b[^"\']*["\'])[^>]*>.*?</section>',
        content,
        re.IGNORECASE | re.DOTALL,
    )
    if not hero:
        return content
    return content[:hero.end()] + "\n" + block + content[hero.end():]


def _insert_before_div_close(content: str, class_name: str, block: str) -> str:
    opening = re.search(
        rf'<div\b(?=[^>]*\bclass=["\'][^"\']*\b{re.escape(class_name)}\b[^"\']*["\'])[^>]*>',
        content,
        re.IGNORECASE,
    )
    if not opening:
        return content
    tokens = re.compile(r"</?div\b[^>]*>", re.IGNORECASE)
    depth = 0
    for token in tokens.finditer(content, opening.start()):
        if token.group(0).startswith("</"):
            depth -= 1
            if depth == 0:
                return content[:token.start()] + "\n" + block + "\n" + content[token.start():]
        elif not token.group(0).rstrip().endswith("/>"):
            depth += 1
    return content


def ensure_tool_page_ux(content: str, slug: str, name: str = "") -> str:
    """Apply the shared review module and remove the unsupported local-only widget."""
    content = _ensure_profile_header_logo(content, slug)
    content = remove_legacy_decision_clarity(content)
    content = remove_unverified_editorial_date(content)
    content = re.sub(
        r"G2\s*\+\s*Capterra Decision Summary",
        "ToolNest decision summary",
        content,
        flags=re.IGNORECASE,
    )
    content = re.sub(
        r'(?m)^[ \t]*<span class="tn-b-price">.*?</span>[ \t]*(?:\r?\n)?',
        "",
        content,
        flags=re.DOTALL,
    )
    content = _remove_div_with_class(content, "tn-pro-notes")
    content = re.sub(
        r'<script\b[^>]*>\s*\(function\s*\(\)\s*\{\s*var root = document\.getElementById\("tn-(?:g2-capterra-view|decision-summary)"\);.*?</script>',
        "",
        content,
        flags=re.DOTALL,
    )
    content = content.replace('id="tn-g2-capterra-view"', 'id="tn-decision-summary"')
    if 'id="tn-decision-summary"' not in content:
        summary = render_decision_summary(slug)
        if summary:
            content = _insert_after_hero(content, summary)
    content = _ensure_related_alternatives(content, slug)
    content = _refresh_decision_summary(content, slug)
    content = _repair_missing_tool_links(content)
    if tool_has_free_tier(slug):
        if 'class="tn-b-free"' not in content:
            content = re.sub(
                r'(<span class="tn-b-cat">[^<]*</span>)',
                r'\1<span class="tn-b-free">Free tier</span>',
                content,
                count=1,
            )
    else:
        content = re.sub(
            r'<span class="tn-b-free">.*?</span>',
            "",
            content,
            flags=re.DOTALL,
        )
    content = re.sub(
        r'(?m)^[ \t]*footer nav ul,\s*\.footer-links ul,\s*\[class\*="more-ways"\] ul\s*\{[^}]*\}[ \t]*(?:\r?\n)?',
        "",
        content,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    content = _move_decision_summary_after_hero(content)

    if "data-tn-live-reviews" not in content:
        section = render_review_section(slug, name or slug.replace("-", " ").title())
        if re.search(r'<div[^>]*class=["\x27][^"\x27]*\bp-main\b', content, re.IGNORECASE):
            content = _insert_before_div_close(content, "p-main", section)
        elif re.search(r"</main\s*>", content, re.IGNORECASE):
            content = re.sub(r"</main\s*>", section + "\n</main>", content, count=1, flags=re.IGNORECASE)
        else:
            content = re.sub(r"</body\s*>", section + "\n</body>", content, count=1, flags=re.IGNORECASE)

    if STYLE_LINK not in content:
        content = re.sub(r"</head\s*>", STYLE_LINK + "\n</head>", content, count=1, flags=re.IGNORECASE)
    if "/assets/js/tool-page-reviews.js" not in content:
        content = re.sub(r"</body\s*>", REVIEW_SCRIPTS + "\n</body>", content, count=1, flags=re.IGNORECASE)
    content = re.sub(r"(?m)^[ \t]+$", "", content)
    return content


def update_existing_pages(dry_run: bool = False) -> int:
    tool_ids = researched_tool_page_slugs()
    updated = 0
    for slug in sorted(tool_ids):
        page = TOOLS_DIR / f"{slug}.html"
        if not page.is_file():
            continue
        original = page.read_text(encoding="utf-8")
        enhanced = ensure_tool_page_ux(original, slug)
        if enhanced == original:
            continue
        if dry_run:
            print(f"Would update {page.relative_to(ROOT)}")
        else:
            page.write_text(enhanced, encoding="utf-8", newline="\n")
            print(f"Updated {page.relative_to(ROOT)}")
        updated += 1
    return updated


def cleanup_legacy_site_pages(dry_run: bool = False) -> int:
    """Remove obsolete decision sections and unsupported trust-strip dates."""
    updated = 0
    for directory in ("tools", "compare", "alternatives"):
        for page in sorted((ROOT / directory).glob("*.html")):
            original = page.read_text(encoding="utf-8")
            cleaned = remove_unverified_editorial_date(
                remove_legacy_decision_clarity(original)
            )
            if cleaned == original:
                continue
            if dry_run:
                print(f"Would clean {page.relative_to(ROOT)}")
            else:
                page.write_text(cleaned, encoding="utf-8", newline="\n")
                print(f"Cleaned {page.relative_to(ROOT)}")
            updated += 1
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List pages needing the shared enhancements.")
    parser.add_argument(
        "--cleanup-legacy-site-pages",
        action="store_true",
        help="Remove obsolete decision sections and unsupported review dates site-wide.",
    )
    args = parser.parse_args()
    if args.cleanup_legacy_site_pages:
        count = cleanup_legacy_site_pages(dry_run=args.dry_run)
        print(f"{'Would clean' if args.dry_run else 'Cleaned'} {count} site pages.")
    else:
        count = update_existing_pages(dry_run=args.dry_run)
        print(f"{'Would update' if args.dry_run else 'Updated'} {count} researched tool pages.")


if __name__ == "__main__":
    main()
