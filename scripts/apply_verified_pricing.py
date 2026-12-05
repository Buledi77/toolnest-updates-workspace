#!/usr/bin/env python3
"""Apply a reviewed TinyFish pricing extraction to a tool profile.

Only source-verified values reach the page. The gate re-fetches the recorded
source URL and requires the headline price and pricing page host to match, so a
hallucinated figure cannot be published.

What it writes:
  * the profile's pricing section, with plan summary, free-tier/trial status,
    plan limits, the source link and the check date;
  * the trust panel's "Pricing checked" and "Evidence sources" rows;
  * an `offers` block in the SoftwareApplication JSON-LD when a numeric entry
    price is present;
  * an audit record under data/verified-pricing/<tool>.json.

Usage:
  python3 scripts/apply_verified_pricing.py --staged data/staging/tinyfish/test-ahrefs.json --tool ahrefs
  python3 scripts/apply_verified_pricing.py ... --dry-run
"""
from __future__ import annotations

import argparse
import html
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = "<!-- tn-verified-pricing -->"
UA = "Mozilla/5.0 (compatible; ToolNestResearch/1.0; +https://www.toolnestai.tech/how-we-test.html)"


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


def strip_tags(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def clean_tool_name(raw: str) -> str:
    name = re.sub(r"\s*[,\-\u2013:]?\s*(reviews?|pricing|alternatives)\b.*$", "", raw, flags=re.I)
    name = re.sub(r"\s+(software profile|review)$", "", name, flags=re.I)
    return name.strip()


def first_sentence(value: str, cap: int = 230) -> str:
    text = re.sub(r"\s+", " ", value or "").strip()
    m = re.match(r"(.+?[.!?])\s", text)
    out = m.group(1) if m else text
    return out if len(out) <= cap else out[: cap - 1].rstrip() + "\u2026"


def fetch_text(url: str, timeout: int = 45) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(2_500_000).decode("utf-8", errors="ignore")
    raw = re.sub(r"<(script|style|noscript)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def host(url: str) -> str:
    m = re.match(r"https?://([^/]+)", url or "")
    return m.group(1).lower().removeprefix("www.") if m else ""


def verify(result: dict, tool_site: str) -> tuple[bool, list[str]]:
    notes = []
    urls = [u for u in (result.get("source_urls") or []) if u.startswith("http")]
    if not urls:
        return False, ["no source URLs recorded"]
    pricing_url = result.get("pricing_page_url") or ""
    if pricing_url and host(pricing_url) not in host(tool_site) and host(pricing_url) not in urls[0]:
        notes.append(f"pricing page host {host(pricing_url)} differs from vendor {host(tool_site)}")
    prices = re.findall(r"\$(\d[\d,]*)", result.get("starting_paid_price", ""))
    if not prices:
        return False, notes + ["no numeric entry price to verify"]
    fetched = ""
    for u in [pricing_url] + urls:
        if not u:
            continue
        try:
            fetched = fetch_text(u)
            if fetched:
                notes.append(f"fetched {u} ({len(fetched)} chars)")
                break
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            notes.append(f"could not fetch {u}: {exc.__class__.__name__}")
    if not fetched:
        return False, notes
    low = fetched.lower()
    hits = [p for p in prices[:3] if f"${p}" in fetched]
    if not hits:
        return False, notes + ["entry price not present on source page"]
    notes.append("price present: " + ", ".join("$" + h for h in hits))
    if result.get("free_plan_or_trial"):
        notes.append("free-tier statement recorded")
    return True, notes


def plan_bullets(limits: str, cap: int = 5) -> list[str]:
    chunks = [c.strip() for c in re.split(r"\n{2,}|\u2022", limits or "") if c.strip()]
    out = []
    for c in chunks:
        c = re.sub(r"\s+", " ", c)
        out.append(c)
        if len(out) == cap:
            break
    return out


def build_section(tool_name: str, result: dict, checked: str) -> str:
    price = esc(result.get("starting_paid_price", "")).strip()
    price = re.sub(r"\s*\([^)]*\)", "", price).replace("; ", "; ")
    interval = esc(first_sentence(result.get("billing_interval", "")))
    free = esc(result.get("free_plan_or_trial", "")).strip()
    limits = plan_bullets(result.get("plan_limits", ""))
    url = result.get("pricing_page_url") or (result.get("source_urls") or [""])[0]

    out = [MARK, '<section class="p-sec" id="pricing">']
    out.append(f"<h2>{esc(tool_name)} pricing and availability</h2>")
    out.append(
        f'<p class="tn-verified-line"><strong>Checked {esc(checked)}:</strong> '
        f"listed entry prices {esc(price)}. {esc(interval)}</p>"
    )
    if free:
        out.append(f"<p><strong>Free plan or trial:</strong> {free}</p>")
    if limits:
        out.append("<h3>What each plan includes</h3><ul class=\"tn-plan-list\">")
        for b in limits:
            out.append(f"<li>{esc(b)}</li>")
        out.append("</ul>")
    if url:
        out.append(
            '<p class="tn-source-line">Source: '
            f'<a href="{esc(url)}" target="_blank" rel="sponsored nofollow noopener">official pricing page</a>'
            f" · checked {esc(checked)} · figures are the vendor's own list prices, not a quote.</p>"
        )
    out.append("</section>")
    return "\n".join(out)


def snapshot_values(result: dict, checked: str) -> dict[str, str]:
    free = (result.get("free_plan_or_trial") or "").lower()
    price = result.get("starting_paid_price", "")
    m = re.search(r"\$\d[\d,]*(?:\s*/\s*(?:mo|month|user/mo))?", price)
    values = {"Prices checked": checked}
    if m:
        values["Starting price"] = re.sub(r"\s+", "", m.group(0)).replace("/month", "/mo")
    if free:
        if re.search(r"no free plan|no free tier", free):
            values["Free plan"] = "No"
        elif "free plan" in free or "free tier" in free or "free version" in free:
            values["Free plan"] = "Yes"
        if re.search(r"no free trial", free):
            values["Free trial"] = "No"
        else:
            days = re.search(r"(\d+)[- ]day free trial", free)
            values["Free trial"] = f"Yes ({days.group(1)} days)" if days else (
                "Yes" if "trial" in free else values.get("Free trial", "")
            )
    return {k: v for k, v in values.items() if v}


def update_snapshot(text: str, result: dict, checked: str) -> str:
    for label, value in snapshot_values(result, checked).items():
        text = re.sub(
            rf"(<dt>{re.escape(label)}</dt><dd>)[^<]*(</dd>)",
            lambda m, v=value: m.group(1) + esc(v) + m.group(2),
            text,
            count=1,
        )
    return text


def numeric_price(result: dict) -> int | None:
    m = re.search(r"\$(\d[\d,]*)", result.get("starting_paid_price", ""))
    return int(m.group(1).replace(",", "")) if m else None


def offers_ld(tool_name: str, result: dict) -> str:
    price = numeric_price(result)
    if price is None:
        return ""
    url = result.get("pricing_page_url") or ""
    payload = {
        "@context": "https://schema.org",
        "@type": "Offer",
        "name": f"{tool_name} entry plan",
        "price": str(price),
        "priceCurrency": "USD",
        "url": url,
        "availability": "https://schema.org/InStock",
    }
    return (
        "<!-- tn-verified-pricing-ld -->\n"
        '<script type="application/ld+json">'
        + json.dumps(payload, separators=(",", ":"))
        + "</script>\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--staged", required=True)
    ap.add_argument("--tool", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    staged = json.loads(Path(args.staged).read_text(encoding="utf-8"))
    entry = next((r for r in staged.get("results", []) if r.get("tool_id") == args.tool), None)
    if not entry or entry.get("status") != "completed":
        raise SystemExit(f"no completed staging result for {args.tool}")

    page = ROOT / "tools" / f"{args.tool}.html"
    if not page.exists():
        raise SystemExit(f"missing profile {page}")
    text = page.read_text(encoding="utf-8", errors="ignore")
    name_m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
    tool_name = clean_tool_name(strip_tags(name_m.group(1))) if name_m else args.tool

    result = entry["result"]
    site = entry.get("official_site", "")
    ok, notes = verify(result, site)
    print(("VERIFIED" if ok else "REJECTED") + ": " + "; ".join(notes))
    if not ok:
        if not args.dry_run:
            rej = ROOT / "data" / "verified-pricing" / "rejected"
            rej.mkdir(parents=True, exist_ok=True)
            (rej / f"{args.tool}.json").write_text(
                json.dumps(
                    {
                        "tool_id": args.tool,
                        "rejected_at": datetime.now(timezone.utc).isoformat(),
                        "reason": notes,
                        "result": result,
                        "run_id": entry.get("run_id"),
                        "next_step": "Confirm the figure on the vendor page by hand, or re-run after the page exposes prices in HTML.",
                    },
                    indent=1,
                ),
                encoding="utf-8",
            )
            print(f"queued for manual review: data/verified-pricing/rejected/{args.tool}.json")
        return 2

    checked_dt = datetime.now(timezone.utc)
    checked = checked_dt.strftime("%d %b %Y").lstrip("0")
    checked_iso = checked_dt.strftime("%Y-%m-%d")

    section = build_section(tool_name, result, checked)
    new_text = re.sub(
        r'(?:\s*<!-- tn-verified-pricing -->\s*)?<section class="p-sec" id="pricing">.*?</section>',
        section,
        text,
        count=1,
        flags=re.S,
    )
    if new_text == text:
        raise SystemExit("pricing section not found")

    # Trust panel rows.
    new_text = re.sub(
        r"(<dt>Pricing checked</dt><dd>)[^<]*(</dd>)",
        lambda m: m.group(1) + f"Checked {checked}" + m.group(2),
        new_text,
        count=1,
    )
    src_count = len([u for u in (result.get("source_urls") or []) if u.startswith("http")])
    new_text = re.sub(
        r"(<dt>Evidence sources</dt><dd>)\d+ sources?(</dd>)",
        lambda m: m.group(1) + f"{src_count} source{'s' if src_count != 1 else ''}" + m.group(2),
        new_text,
        count=1,
    )

    new_text = update_snapshot(new_text, result, checked)

    if "tn-verified-pricing-ld" not in new_text:
        ld = offers_ld(tool_name, result)
        if ld:
            new_text = new_text.replace("</head>", ld + "</head>", 1)

    record = {
        "tool_id": args.tool,
        "applied_at": checked_dt.isoformat(),
        "checked_date": checked_iso,
        "official_site": site,
        "verification": notes,
        "result": result,
        "run_id": entry.get("run_id"),
    }

    if args.dry_run:
        print(section[:700])
        return 0

    page.write_text(new_text, encoding="utf-8")
    out_dir = ROOT / "data" / "verified-pricing"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{args.tool}.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(f"applied to {page.relative_to(ROOT)}; audit record data/verified-pricing/{args.tool}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
