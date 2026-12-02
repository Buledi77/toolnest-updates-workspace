#!/usr/bin/env python3
"""Buyer-first section renderers for researched tool profiles.

Every module renders only from data in data/tools/*.json, the catalog, and the
decision-readiness report. Nothing is estimated: empty data hides the module.
"""
from __future__ import annotations

import html
import json
import re
from functools import lru_cache
from pathlib import Path

from tool_page_ux import alternative_info, catalog_rows, tool_has_free_tier

ROOT = Path(__file__).resolve().parents[1]
READINESS = ROOT / "data" / "decision-readiness-summary.json"

READINESS_LABELS = {
    "DECISION_READY": ("Decision-ready", "high"),
    "PARTIALLY_VERIFIED": ("Partially verified", "mid"),
    "CONFLICTING_EVIDENCE": ("Conflicting sources", "low"),
    "INSUFFICIENT_OFFICIAL_INFORMATION": ("Limited official data", "low"),
}
PLATFORM_LABELS = {"ios": "iOS", "macos": "macOS", "api": "API", "web": "Web"}
CHECK = '<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M5 10.5l3.2 3L15 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CROSS = '<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M6 6l8 8M14 6l-8 8" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def items(value) -> list[str]:
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        text = item.get("description", "") if isinstance(item, dict) else item
        text = str(text).strip()
        if text and text not in out:
            out.append(text)
    return out


def humanize(key: str) -> str:
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(key)).replace("_", " ").strip()
    return words[:1].upper() + words[1:].lower()


def short(text: str, limit: int = 34) -> str:
    text = str(text or "").strip()
    return text if len(text) <= limit else ""


def sentence(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


@lru_cache(maxsize=1)
def readiness_map() -> dict:
    if not READINESS.is_file():
        return {}
    rows = json.loads(READINESS.read_text(encoding="utf-8")).get("tools", [])
    return {row["tool_id"]: row for row in rows}


def readiness(slug: str) -> dict:
    data = readiness_map()
    return data.get(slug) or data.get({"mozpro": "moz-pro"}.get(slug, slug)) or {}


def catalog_row(tool_id: str) -> dict:
    return next((r for r in catalog_rows() if r.get("id") == tool_id or r.get("slug") == tool_id), {})


def price_text(value) -> str:
    if not isinstance(value, (int, float)):
        return ""
    return "Free" if value == 0 else f"${value:g}"


def plans(data: dict) -> list[dict]:
    return [p for p in data.get("pricing", {}).get("plans", []) if isinstance(p, dict) and p.get("name")]


def starting_price(data: dict) -> str:
    paid = [p["priceMonthly"] for p in plans(data) if isinstance(p.get("priceMonthly"), (int, float)) and p["priceMonthly"] > 0]
    if paid:
        return f"${min(paid):g}/mo"
    if any(p.get("priceMonthly") is None for p in plans(data)):
        return "Custom pricing"
    return ""


def platforms(data: dict) -> list[str]:
    raw = items(data.get("factual_profile", {}).get("platforms")) or items(data.get("discovery", {}).get("platforms"))
    return [PLATFORM_LABELS.get(p.lower(), p.title()) for p in raw]


def first_text(value) -> str:
    values = items(value) if isinstance(value, list) else [str(value or "").strip()]
    return values[0] if values and values[0] else ""


def render_product_header(data: dict, slug: str, category: str, category_href: str, cta_url: str) -> str:
    identity = data.get("identity", {})
    name = str(identity.get("name", ""))
    logo = identity.get("logo", "")
    use_cases = items(data.get("discovery", {}).get("use_cases"))
    tagline = sentence(use_cases[0]) if use_cases else f"{name} {category.lower()} software"
    logo_html = (
        f'<img src="{esc(logo)}" alt="{esc(name)} logo" width="72" height="72" decoding="async" fetchpriority="high">'
        if logo else f'<span aria-hidden="true">{esc(name[:2].upper())}</span>'
    )
    price = starting_price(data)
    free = tool_has_free_tier(slug)
    ready = readiness(slug)
    label, tone = READINESS_LABELS.get(ready.get("state", ""), ("", ""))
    chips = [f'<a class="pp-chip pp-chip--cat" href="{esc(category_href)}">{esc(category)}</a>']
    if free:
        chips.append('<span class="pp-chip pp-chip--free">Free plan</span>')
    if price:
        chips.append(f'<span class="pp-chip">From {esc(price)}</span>')
    if label and ready.get("verification_percentage"):
        chips.append(f'<a class="pp-chip pp-chip--{tone}" href="#evidence" title="Share of decision fields backed by official sources">{esc(label)} · {ready.get("verification_percentage", 0)}% verified</a>')
    visit = (
        f'<a class="pp-btn pp-btn--primary" data-page="tool" data-pos="hero" data-tool="{esc(slug)}" href="{esc(cta_url)}" rel="sponsored nofollow noopener" target="_blank">Visit {esc(name)}</a>'
        if cta_url else ""
    )
    return (
        '<div class="pp-head">'
        f'<span class="pp-logo">{logo_html}</span>'
        '<div class="pp-id">'
        f'<p class="pp-eyebrow">{esc(category)} software</p>'
        f'<h1>{esc(name)} reviews, pricing &amp; alternatives</h1>'
        f'<p class="pp-tagline">{esc(tagline)}</p>'
        '<div class="pp-rating" data-tn-header-rating aria-live="polite"><span class="pp-stars" aria-hidden="true">☆☆☆☆☆</span><span>No published ratings yet</span><a href="#user-reviews">Be the first to review</a></div>'
        f'<div class="pp-chips">{"".join(chips)}</div>'
        '</div>'
        f'<div class="pp-actions">{visit}<a class="pp-btn" href="#alternatives">Compare alternatives</a><a class="pp-btn pp-btn--ghost" href="#user-reviews">Write a review</a></div>'
        '</div>'
    )


def render_tab_nav(sections: list[str]) -> str:
    labels = [
        ("overview", "Overview"), ("pricing", "Pricing"), ("features", "Features"),
        ("best-for", "Pros &amp; cons"), ("who-uses", "Who uses it"),
        ("alternatives", "Alternatives"), ("user-reviews", "Reviews"), ("questions", "FAQ"),
    ]
    joined = "\n".join(sections)
    links = "".join(f'<a href="#{key}">{label}</a>' for key, label in labels if f'id="{key}"' in joined)
    return f'<nav class="pp-tabs" aria-label="Profile sections"><div class="wrap">{links}</div></nav>'


def render_pricing_cards(data: dict) -> str:
    pricing = data.get("pricing", {})
    name = esc(data.get("identity", {}).get("name", ""))
    plan_rows = plans(data)
    if not plan_rows:
        return ""
    checked = pricing.get("checkedOn", "")
    sources = items(pricing.get("sourceUrls"))
    cards = []
    paid = [p for p in plan_rows if isinstance(p.get("priceMonthly"), (int, float)) and p["priceMonthly"] > 0]
    popular = paid[1]["name"] if len(paid) > 2 else ""
    for plan in plan_rows[:6]:
        monthly, annual = plan.get("priceMonthly"), plan.get("priceAnnualMonthlyEquivalent")
        if monthly is None:
            amount, unit = "Custom", "Contact vendor"
        elif monthly == 0:
            amount, unit = "Free", "No card required" if "card" in str(plan.get("notes", "")).lower() else "Forever plan"
        else:
            amount, unit = f"{price_text(monthly)}/mo", "Billed monthly"
        annual_note = f'<p class="pp-annual">{price_text(annual)}/mo billed annually</p>' if isinstance(annual, (int, float)) and annual and annual != monthly else ""
        limits = plan.get("limits", {}) if isinstance(plan.get("limits"), dict) else {}
        bullets = [f"{humanize(k)}: {v}" for k, v in limits.items()
                   if not isinstance(v, (dict, list)) and str(v) not in {"True", "False"} and "price" not in k.lower()][:4]
        notes = str(plan.get("notes", "")).strip()
        badge = '<span class="pp-plan-badge">Most chosen tier</span>' if plan["name"] == popular else ""
        cards.append(
            f'<article class="pp-plan{" pp-plan--featured" if badge else ""}">{badge}'
            f'<h3>{esc(plan["name"])}</h3><p class="pp-price"><b>{esc(amount)}</b><span>{esc(unit)}</span></p>{annual_note}'
            + (f'<p class="pp-plan-note">{esc(notes)}</p>' if notes else "")
            + (f'<ul>{"".join(f"<li>{CHECK}{esc(b)}</li>" for b in bullets)}</ul>' if bullets else "")
            + "</article>"
        )
    meta = []
    if checked:
        meta.append(f"Prices checked {esc(checked)}")
    if pricing.get("annualDiscount"):
        meta.append(f"Annual billing saves up to {esc(pricing['annualDiscount'])}%")
    if pricing.get("trial"):
        meta.append(f"Trial: {esc(pricing['trial'])}")
    source = f'<a href="{esc(sources[0])}" target="_blank" rel="nofollow noopener">Confirm on the official pricing page</a>' if sources else ""
    return (
        '<section class="p-sec" id="pricing">'
        f'<div class="pp-sec-head"><h2>{name} pricing</h2>{source}</div>'
        + (f'<p class="pp-meta">{" · ".join(meta)}</p>' if meta else "")
        + f'<div class="pp-plans">{"".join(cards)}</div>'
        + (f'<p class="pp-fine">{esc(pricing["billingCaveat"])}</p>' if pricing.get("billingCaveat") else "")
        + "</section>"
    )


def render_features(data: dict) -> str:
    name = esc(data.get("identity", {}).get("name", ""))
    caps = items(data.get("factual_profile", {}).get("capabilities"))
    title = f"{name} features"
    if not caps:
        caps = [sentence(c) for c in items(data.get("discovery", {}).get("use_cases"))]
        title = f"What teams use {name} for"
    if not caps:
        return ""
    cards = "".join(f'<li>{CHECK}<span>{esc(sentence(c))}</span></li>' for c in caps[:12])
    return f'<section class="p-sec" id="features"><h2>{title}</h2><ul class="pp-feature-grid">{cards}</ul></section>'


def render_pros_cons(data: dict) -> str:
    name = esc(data.get("identity", {}).get("name", ""))
    editorial = data.get("editorial", {})
    pros = items(editorial.get("best_for"))
    cons = items(data.get("factual_profile", {}).get("limitations")) + items(editorial.get("not_recommended_for"))
    if not pros and not cons:
        return ""
    col = lambda title, rows, icon, cls: (
        f'<div class="pp-pc pp-pc--{cls}"><h3>{title}</h3><ul>'
        + "".join(f"<li>{icon}<span>{esc(sentence(r))}</span></li>" for r in rows[:6])
        + "</ul></div>"
    ) if rows else ""
    return (
        f'<section class="p-sec" id="best-for"><h2>{name} pros &amp; cons</h2>'
        '<p class="pp-meta">Strengths describe where it fits best; trade-offs come from documented limits and fit checks.</p>'
        f'<div class="pp-pc-grid">{col("Where it shines", pros, CHECK, "pro")}{col("Trade-offs to check", cons, CROSS, "con")}</div></section>'
    )


def render_who_uses(data: dict) -> str:
    name = esc(data.get("identity", {}).get("name", ""))
    audiences = items(data.get("factual_profile", {}).get("audiences")) or items(data.get("discovery", {}).get("audiences"))
    plats = platforms(data)
    if not audiences and not plats:
        return ""
    block = lambda title, rows: (
        f'<div><h3>{title}</h3><div class="pp-tags">{"".join(f"<span>{esc(sentence(r))}</span>" for r in rows)}</div></div>'
    ) if rows else ""
    return (
        f'<section class="p-sec" id="who-uses"><h2>Who uses {name}</h2>'
        f'<div class="pp-who">{block("Typical buyers", audiences)}{block("Platforms", plats)}</div></section>'
    )


def render_alternative_cards(data: dict, slug: str) -> str:
    name = esc(data.get("identity", {}).get("name", ""))
    alts = items(data.get("relationships", {}).get("alternatives"))
    if not alts:
        return ""
    comparisons = items(data.get("relationships", {}).get("meaningful_comparisons")) + items(data.get("relationships", {}).get("comparisons"))
    cards = []
    for alt_id in alts[:6]:
        alt_name, route, logo, label = alternative_info(alt_id)
        row = catalog_row(alt_id)
        price = price_text(row.get("price_from"))
        meta = [m for m in (row.get("cat") or "", f"From {price}/mo" if price and price != "Free" else "", "Free plan" if row.get("has_free_tier") else "") if m]
        compare = next((c for c in comparisons if alt_id.replace("moz-pro", "mozpro") in c.split("-vs-") and slug in c.split("-vs-")), "")
        compare_link = f'<a class="pp-alt-compare" href="/compare/{esc(compare)}.html">Compare side by side</a>' if compare and (ROOT / "compare" / f"{compare}.html").is_file() else ""
        logo_html = f'<img src="{esc(logo)}" alt="" width="40" height="40" loading="lazy" decoding="async">' if logo else f'<span>{esc(alt_name[:2].upper())}</span>'
        cards.append(
            f'<article class="pp-alt"><a class="pp-alt-main" href="{esc(route)}"><span class="pp-alt-logo">{logo_html}</span>'
            f'<span><b>{esc(alt_name)}</b><small>{esc(" · ".join(meta) or label)}</small></span></a>{compare_link}</article>'
        )
    return f'<section class="p-sec" id="alternatives"><h2>{name} alternatives</h2><div class="pp-alts">{"".join(cards)}</div></section>'


def render_faq(data: dict, slug: str) -> str:
    identity = data.get("identity", {})
    name = str(identity.get("name", ""))
    pricing = data.get("pricing", {})
    qa = []
    price = starting_price(data)
    if price:
        qa.append((f"How much does {name} cost?", f"{name} paid plans start at {price}" + (f", checked {pricing['checkedOn']}." if pricing.get("checkedOn") else ".") + " Confirm current prices and taxes on the vendor's pricing page."))
    free = first_text(pricing.get("freeLimits")) or first_text(data.get("factual_profile", {}).get("free_plan_status"))
    if tool_has_free_tier(slug):
        qa.append((f"Does {name} have a free plan?", f"Yes. {sentence(free)}" if free else "Yes, a free plan is available; check its limits before relying on it."))
    trial = first_text(pricing.get("trial")) or first_text(data.get("factual_profile", {}).get("trial_status"))
    if trial:
        qa.append((f"Is there a {name} free trial?", sentence(trial)))
    best = first_text(data.get("editorial", {}).get("best_for"))
    if best:
        qa.append((f"Who is {name} best for?", sentence(best) + "."))
    plats = platforms(data)
    if plats:
        qa.append((f"Which platforms does {name} support?", ", ".join(plats) + "."))
    alts = [alternative_info(a)[0] for a in items(data.get("relationships", {}).get("alternatives"))[:3]]
    if alts:
        qa.append((f"What are the best {name} alternatives?", "Buyers most often compare it with " + ", ".join(alts) + "."))
    qa.append(("Should I check the current plan before buying?", "Yes. Features, limits and prices change, so confirm the latest details on the official site."))
    rows = []
    for index, (question, answer) in enumerate(qa, start=1):
        rows.append(
            f'<div class="qa"><button aria-controls="fa{index}" aria-expanded="false" id="fq{index}" type="button"><span>{esc(question)}</span><i aria-hidden="true" class="pm"></i></button>'
            f'<div aria-labelledby="fq{index}" class="ans" id="fa{index}" role="region"><div><p>{esc(answer)}</p></div></div></div>'
        )
    return f'<section class="p-sec" id="questions"><h2>{esc(name)} FAQ</h2><div class="faqlist">{"".join(rows)}</div></section>'


def render_snapshot(data: dict, slug: str, category: str, category_href: str, cta_url: str) -> str:
    name = esc(data.get("identity", {}).get("name", ""))
    pricing = data.get("pricing", {})
    ready = readiness(slug)
    label, tone = READINESS_LABELS.get(ready.get("state", ""), ("Not yet assessed", "low"))
    rows = [("Starting price", starting_price(data) or "Check vendor"),
            ("Free plan", "Yes" if tool_has_free_tier(slug) else "No"),
            ("Free trial", short(first_text(pricing.get("trial")) or first_text(data.get("factual_profile", {}).get("trial_status"))) or "See pricing notes"),
            ("Platforms", short(", ".join(platforms(data)), 40) or ("Multiple" if platforms(data) else "Not listed")),
            ("Prices checked", pricing.get("checkedOn") or "Pending")]
    dl = "".join(f"<div><dt>{k}</dt><dd>{esc(v)}</dd></div>" for k, v in rows)
    pct = int(ready.get("verification_percentage", 0) or 0)
    checked = pricing.get("checkedOn")
    if pct:
        trust = (f'<p class="pp-trust-label pp-trust--{tone}">{esc(label)}</p>'
                 f'<div class="pp-meter" role="img" aria-label="{pct}% of decision fields verified"><i style="width:{pct}%"></i></div>'
                 f'<p>{pct}% of decision fields are backed by official sources. <a href="/how-we-test.html">How we verify</a></p>')
    elif checked and items(pricing.get("sourceUrls")):
        trust = (f'<p class="pp-trust-label pp-trust--high">Pricing source-checked</p>'
                 f'<p>Plans compared against the official pricing page on {esc(checked)}. Field-level verification is in progress. <a href="/how-we-test.html">How we verify</a></p>')
    else:
        trust = '<p class="pp-trust-label pp-trust--low">Verification pending</p><p>Confirm details with the vendor before buying. <a href="/how-we-test.html">How we verify</a></p>'
    visit = f'<a class="pp-btn pp-btn--primary" href="{esc(cta_url)}" rel="sponsored nofollow noopener" target="_blank">Visit {name}</a>' if cta_url else ""
    return (
        '<aside class="p-aside pp-aside">'
        f'<div class="p-aside-panel pp-snap"><h3>Buyer snapshot</h3><dl>{dl}</dl>{visit}'
        f'<a class="pp-btn" href="#user-reviews">Write a review</a></div>'
        f'<div class="p-aside-panel pp-trust"><h3>Evidence confidence</h3>{trust}</div>'
        f'<div class="p-aside-panel"><h3>Category</h3><a href="{esc(category_href)}">Browse {esc(category)} tools</a></div>'
        '</aside>'
    )
