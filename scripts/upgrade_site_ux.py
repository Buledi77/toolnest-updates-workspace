#!/usr/bin/env python3
"""Post-build UX/SEO upgrades applied across the generated static site.

1. tools/index.html gains a crawlable, static A-Z directory of every listing
   (the interactive grid is JS-rendered, so search engines and no-JS users
   previously had no links into 400+ tool profiles).
2. Catalog-only tool profiles gain a factual "At a glance" module (category,
   recorded price basis, free tier, official site, verification status) and a
   related-options module, so thin pages become useful without inventing
   unverified claims.
3. Tool profiles missing structured data gain BreadcrumbList +
   SoftwareApplication JSON-LD (no price/rating claims for unverified records).
4. Sticky profile tabs get scroll-spy state via assets/js/profile-tabs.js.
5. Small metadata fixes: truncated category descriptions, homepage skip link.

Idempotent: every insertion is guarded by a marker comment.
Usage: python3 scripts/upgrade_site_ux.py [--dry-run]
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.toolnestai.tech"
MARK = "<!-- tn-ux-upgrade -->"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def write(p: Path, s: str, dry: bool):
    if not dry:
        p.write_text(s, encoding="utf-8")


def esc(s: str) -> str:
    return html.escape(s or "", quote=True)


CAT_ALIASES = {
    "productivity & design": "productivity",
    "crm & sales": "sales",
    "voice & video": "voice-video",
    "website builder": "website-builders",
    "image generation": "image-generation",
    "ai tools": "ai-assistants",
    "ai assistants": "ai-assistants",
    "developer tools": "developer-tools",
    "email marketing": "email-marketing",
    "customer support": "customer-support",
}


def category_path(cat: str) -> str:
    """Return the existing category page path for a catalog category, or ''."""
    if not cat:
        return ""
    key = re.sub(r"\s+", " ", cat.strip().lower())
    slug = CAT_ALIASES.get(key)
    if not slug:
        slugified = re.sub(r"[^a-z0-9]+", "-", key.replace("&", "and")).strip("-")
        slugified = CAT_ALIASES.get(slugified, slugified)
        slug = slugified
    path = f"category/{slug}.html"
    return f"/{path}" if (ROOT / path).exists() else ""


def slugify_cat(cat: str) -> str:
    s = cat.lower().replace("&", "and")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


class Catalog:
    def __init__(self):
        self.items = []
        self.by_slug = {}
        text = read(ROOT / "tools/index.html")
        m = re.search(
            r'<script[^>]+id="toolnest-inline-catalog"[^>]*>(.*?)</script>', text, re.S
        )
        if m:
            try:
                self.items = json.loads(m.group(1))
            except json.JSONDecodeError:
                self.items = []
        for it in self.items:
            slug = it.get("id") or it.get("listingId")
            if slug and slug not in self.by_slug:
                self.by_slug[slug] = it

    @property
    def loaded(self):
        return bool(self.items)


def price_label(item: dict) -> str:
    price = item.get("price_from")
    basis = (item.get("billing_basis") or "").replace("_", " ")
    if price in (None, "", 0):
        if item.get("has_free_tier"):
            return "Free tier available"
        if isinstance(price, (int, float)) and price == 0:
            return "Starts at $0"
        return "Price not recorded"
    money = f"${price:g}" if isinstance(price, (int, float)) else f"${price}"
    return f"From {money}" + (f" · {basis}" if basis else "")


def price_is_verified(item: dict) -> bool:
    status = (item.get("pricingStatus") or "").lower()
    return status.startswith("source-checked") or status.startswith("verified")


def build_directory(catalog: Catalog) -> str:
    names = []
    for item in catalog.items:
        slug = item.get("id") or item.get("listingId")
        if not slug:
            continue
        names.append((item.get("name") or slug, slug, item.get("cat") or ""))
    if not names:
        return ""
    seen, rows = set(), []
    for n, slug, cat in names:
        if slug in seen:
            continue
        seen.add(slug)
        rows.append((n, slug, cat))
    rows.sort(key=lambda r: r[0].lower())

    groups: dict[str, list[tuple[str, str, str]]] = {}
    for r in rows:
        key = r[0][0].upper()
        if not key.isalpha():
            key = "#"
        groups.setdefault(key, []).append(r)

    letters = [k for k in sorted(groups) if k != "#"] + (["#"] if "#" in groups else [])
    out = [MARK, '<section class="tn-az" aria-labelledby="tn-az-title">']
    out.append('<div class="wrap">')
    out.append('<h2 id="tn-az-title">All 633 listings A–Z</h2>')
    out.append(
        "<p class=\"tn-az-sub\">Every tool we track, grouped alphabetically. "
        "Profiles marked <span class=\"tn-az-badge\">researched</span> include independent "
        "fit notes; the rest are catalog records with the fields we can verify.</p>"
    )
    out.append('<nav class="tn-az-letters" aria-label="Jump to letter">')
    for letter in letters:
        out.append(f'<a href="#az-{letter if letter != "#" else "num"}">{letter}</a>')
    out.append("</nav>")
    for letter in letters:
        anchor = f"az-{letter if letter != '#' else 'num'}"
        out.append(f'<section class="tn-az-group" id="{anchor}">')
        out.append(f"<h3>{letter}</h3><ul>")
        for name, slug, cat in groups[letter]:
            out.append(
                f'<li><a href="/tools/{slug}.html">{esc(name)}</a>'
                f'<span class="tn-az-cat">{esc(cat)}</span></li>'
            )
        out.append("</ul></section>")
    out.append("</div></section>")
    out.append(
        "<style>"
        ".tn-az{padding:40px 0;border-top:1px solid var(--line,#e2e8f0);background:#fff}"
        ".tn-az h2{font-size:1.35rem;margin:0 0 6px;letter-spacing:-.02em}"
        ".tn-az-sub{max-width:70ch;color:var(--muted,#475569);font-size:.92rem;margin:0 0 18px}"
        ".tn-az-badge{font-size:.72rem;font-weight:700;padding:2px 8px;border-radius:999px;"
        "background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46}"
        ".tn-az-letters{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:22px}"
        ".tn-az-letters a{min-width:32px;text-align:center;padding:5px 9px;border-radius:8px;"
        "border:1px solid #e2e8f0;font-weight:700;font-size:.82rem;color:#0f172a;text-decoration:none}"
        ".tn-az-letters a:hover{background:#065f46;border-color:#065f46;color:#fff}"
        ".tn-az-group{margin:0 0 22px;scroll-margin-top:90px}"
        ".tn-az-group h3{font-size:.8rem;text-transform:uppercase;letter-spacing:.14em;"
        "color:#64748b;margin:0 0 8px;border-bottom:1px solid #e2e8f0;padding-bottom:6px}"
        ".tn-az-group ul{list-style:none;margin:0;padding:0;display:grid;"
        "grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:4px 18px}"
        ".tn-az-group li{display:flex;justify-content:space-between;gap:10px;"
        "padding:6px 0;border-bottom:1px dashed #eef2f7;font-size:.9rem}"
        ".tn-az-group li a{color:#0f172a;text-decoration:none;font-weight:600}"
        ".tn-az-group li a:hover{color:#065f46;text-decoration:underline}"
        ".tn-az-cat{color:#64748b;font-size:.78rem;white-space:nowrap}"
        "@media(max-width:640px){.tn-az-cat{display:none}}"
        "</style>"
    )
    return "\n".join(out)


def upgrade_directory(catalog: Catalog, dry: bool) -> str:
    p = ROOT / "tools/index.html"
    text = read(p)
    if MARK in text:
        return "directory: already upgraded"
    block = build_directory(catalog)
    if not block:
        return "directory: catalog JSON not found (skipped)"
    # Insert before the footer so the interactive grid stays first for JS users.
    footer_idx = text.rfind("<footer")
    if footer_idx == -1:
        return "directory: footer anchor not found (skipped)"
    text = text[:footer_idx] + block + "\n" + text[footer_idx:]
    write(p, text, dry)
    return "directory: inserted A-Z index"


def breadcrumb_ld(slug: str, name: str, cat: str) -> list[dict]:
    cat_slug = slugify_cat(cat) if cat else ""
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE}/"}]
    pos = 2
    cat_path = category_path(cat)
    if cat_path:
        crumbs.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": cat,
                "item": f"{BASE}{cat_path}",
            }
        )
        pos += 1
    crumbs.append(
        {"@type": "ListItem", "position": pos, "name": name, "item": f"{BASE}/tools/{slug}.html"}
    )
    return [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}]


def related_block(slug: str, item: dict, catalog: Catalog, all_slugs: set[str]) -> str:
    name = item.get("name") or slug
    cat = item.get("cat") or ""
    candidates = []
    for other in catalog.items:
        oslug = other.get("id") or other.get("listingId")
        if not oslug or oslug == slug or oslug not in all_slugs:
            continue
        if cat and other.get("cat") == cat:
            candidates.append((other.get("name") or oslug, oslug, other.get("best") or ""))
    seen, rows = set(), []
    for r in candidates:
        if r[1] in seen:
            continue
        seen.add(r[1])
        rows.append(r)
    rows.sort(key=lambda r: r[0].lower())
    rows = rows[:6]

    out = [MARK, '<section class="p-sec tn-related" id="related">']
    out.append(f"<h2>Alternatives and comparisons for {esc(name)}</h2>")
    if rows:
        out.append(
            f"<p>Other {esc(cat)} tools in the ToolNest catalog, listed alphabetically "
            "so nothing is ranked by commercial relationship.</p>"
        )
        out.append('<ul class="tn-related-list">')
        for rname, rslug, rbest in rows:
            note = f" — {esc(rbest)}" if rbest else ""
            out.append(f'<li><a href="/tools/{rslug}.html">{esc(rname)}</a>{note}</li>')
        out.append("</ul>")
    else:
        out.append("<p>No same-category alternatives are recorded in the catalog yet.</p>")

    links = []
    alt = ROOT / "alternatives" / f"{slug}-alternatives.html"
    if alt.exists():
        links.append(f'<a href="/alternatives/{slug}-alternatives.html">{esc(name)} alternatives guide</a>')
    for cmp_file in sorted((ROOT / "compare").glob("*.html")):
        stem = cmp_file.stem
        parts = stem.split("-vs-")
        if len(parts) == 2 and slug in parts:
            other = parts[1] if parts[0] == slug else parts[0]
            links.append(f'<a href="/compare/{stem}.html">{esc(name)} vs {esc(other.replace("-", " ").title())}</a>')
    cat_path = category_path(cat)
    if cat_path:
        links.append(f'<a href="{cat_path}">All {esc(cat)} tools</a>')
    links.append('<a href="/#picker">Find a tool for my workflow</a>')
    links.append('<a href="/how-we-test.html">How we assess tools</a>')
    out.append('<p class="tn-related-links">' + " · ".join(dict.fromkeys(links)) + "</p>")
    out.append("</section>")
    return "\n".join(out)


def glance_block(slug: str, item: dict) -> str:
    name = item.get("name") or slug
    cat = item.get("cat") or "Not recorded"
    cat_path = category_path(cat)
    verified = price_is_verified(item)
    price = price_label(item)
    price_note = (
        "source-checked vendor pricing record"
        if verified
        else "catalog record, price not source-checked yet"
    )
    free = (
        "Free tier recorded"
        if item.get("has_free_tier")
        else "No free tier recorded"
    )
    status = item.get("verificationStatus") or "Not verified yet"
    checked = item.get("lastChecked") or "Not recorded"
    sources = item.get("sourceCount")
    sources_txt = f"{sources} source{'s' if sources != 1 else ''} recorded" if isinstance(sources, int) else "Sources not recorded"
    site = item.get("officialSiteUrl") or item.get("site") or ""
    best = (item.get("best") or "").strip()

    out = [MARK, '<section class="p-sec tn-glance" id="at-a-glance">']
    out.append(f"<h2>{esc(name)} at a glance</h2>")
    if best:
        out.append(f"<p><strong>Catalog fit note:</strong> {esc(best)}.</p>")
    out.append('<dl class="tn-glance-grid">')
    if cat_path:
        out.append(
            f'<div><dt>Category</dt><dd><a href="{cat_path}">{esc(cat)}</a></dd></div>'
        )
    else:
        out.append(f"<div><dt>Category</dt><dd>{esc(cat)}</dd></div>")
    out.append(f"<div><dt>Starting price</dt><dd>{esc(price)} <span class=\"tn-glance-note\">({price_note})</span></dd></div>")
    out.append(f"<div><dt>Free tier</dt><dd>{esc(free)}</dd></div>")
    out.append(f"<div><dt>Verification</dt><dd>{esc(status)}</dd></div>")
    out.append(f"<div><dt>Last catalog check</dt><dd>{esc(checked)}</dd></div>")
    out.append(f"<div><dt>Evidence</dt><dd>{esc(sources_txt)}</dd></div>")
    if site:
        host = re.sub(r"^https?://(www\.)?", "", site).rstrip("/")
        out.append(
            f'<div><dt>Official site</dt><dd><a href="{esc(site)}" target="_blank" '
            f'rel="nofollow noopener">{esc(host)}</a></dd></div>'
        )
    out.append("</dl>")
    out.append(
        "<p class=\"tn-glance-note\">Fields above are the catalog record, not an independent review. "
        "Confirm current pricing and plan limits on the vendor site before you buy.</p>"
    )
    out.append("</section>")
    return "\n".join(out)


TABS_JS = """/* ToolNest profile scroll-spy: keeps the sticky section tabs in sync. */
(function () {
  var navs = document.querySelectorAll('.pp-tabs');
  if (!navs.length || !('IntersectionObserver' in window)) return;
  navs.forEach(function (nav) {
    var links = Array.prototype.slice.call(nav.querySelectorAll('a[href^="#"]'));
    if (links.length < 2) return;
    var sections = links.map(function (a) {
      return document.getElementById(a.getAttribute('href').slice(1));
    });
    function setActive(id) {
      links.forEach(function (a) {
        var on = a.getAttribute('href') === '#' + id;
        if (on) { a.setAttribute('aria-current', 'true'); }
        else { a.removeAttribute('aria-current'); }
      });
    }
    var observer = new IntersectionObserver(function (entries) {
      var visible = entries.filter(function (e) { return e.isIntersecting; });
      if (!visible.length) return;
      visible.sort(function (a, b) { return a.boundingClientRect.top - b.boundingClientRect.top; });
      setActive(visible[0].target.id);
    }, { rootMargin: '-30% 0px -60% 0px', threshold: 0 });
    sections.forEach(function (s) { if (s) observer.observe(s); });
    links.forEach(function (a) {
      a.addEventListener('click', function () { setActive(a.getAttribute('href').slice(1)); });
    });
  });
})();
"""


def upgrade_profile(
    path: Path,
    slug: str,
    item: dict,
    catalog: Catalog,
    slugs: set[str],
    dry: bool,
    repair: bool = False,
) -> list[str]:
    text = read(path)
    changes = []
    if repair:
        text = re.sub(
            r'\n?<!-- tn-ux-upgrade -->\n?<section class="p-sec tn-related" id="related">.*?</section>',
            "",
            text,
            flags=re.S,
        )
    if item is None:
        item = {}

    # 1. Structured data (only add types the page does not already declare)
    if "tn-ux-upgrade-ld" not in text:
        name = item.get("name") or slug
        cat = item.get("cat") or ""
        existing_types = set(re.findall(r'"@type"\s*:\s*"([^"]+)"', text))
        blocks = [
            b
            for b in breadcrumb_ld(slug, name, cat)
            if b["@type"] not in existing_types
        ]
        app = {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": name,
            "url": f"{BASE}/tools/{slug}.html",
            "isPartOf": {"@type": "WebSite", "name": "ToolNest", "url": f"{BASE}/"},
        }
        if cat:
            app["applicationCategory"] = cat
        if price_is_verified(item) and isinstance(item.get("price_from"), (int, float)):
            app["offers"] = {
                "@type": "Offer",
                "price": f"{item['price_from']:g}",
                "priceCurrency": "USD",
                "url": item.get("officialSiteUrl") or item.get("site") or f"{BASE}/tools/{slug}.html",
            }
        blocks.append(app) if ("SoftwareApplication" not in existing_types and "Product" not in existing_types) else None
        payload = "\n".join(
            '<script type="application/ld+json" data-tn-ux-upgrade-ld>'
            + json.dumps(b, separators=(",", ":"))
            + "</script>"
            for b in blocks
        )
        payload = f"<!-- tn-ux-upgrade-ld -->\n{payload}\n"
        if blocks and "</head>" in text:
            text = text.replace("</head>", payload + "</head>", 1)
            changes.append("jsonld")

    # 2. At-a-glance + related for catalog-only profiles
    placeholders = len(re.findall(r"not recorded|not verified yet|no product-specific", text, re.I))
    if placeholders >= 3 and 'id="at-a-glance"' not in text:
        glance = glance_block(slug, item)
        anchor = '<section class="p-sec" id="overview">'
        if anchor in text:
            text = text.replace(anchor, glance + "\n" + anchor, 1)
            # add tab link
            text = re.sub(
                r'(<nav class="pp-tabs"[^>]*><div class="wrap">)',
                r'\1<a href="#at-a-glance">At a glance</a>',
                text,
                count=1,
            )
            changes.append("glance")

    if 'id="related"' not in text:
        block = related_block(slug, item, catalog, slugs)
        idx = text.rfind("</main>")
        if idx != -1:
            text = text[:idx] + block + "\n" + text[idx:]
            changes.append("related")

    # 3. Scroll-spy script
    if 'class="pp-tabs"' in text and "profile-tabs.js" not in text:
        text = text.replace(
            "</body>", '<script src="/assets/js/profile-tabs.js" defer></script>\n</body>', 1
        )
        changes.append("tabs-js")

    if changes:
        write(path, text, dry)
    return changes


REVIEW_FIELDS = {
    "rating": ("tn-review-rating", "Rating"),
    "verdict": ("tn-review-verdict", "Fit summary"),
    "note": ("tn-review-note", "Your experience"),
    "author": ("tn-review-author", "Name or role"),
}


def wire_review_labels(path: Path, dry: bool) -> bool:
    """Give review-form controls explicit id/for pairs (wrapped labels alone are weaker)."""
    text = read(path)
    if 'class="tn-review-form"' not in text or 'id="tn-review-rating"' in text:
        return False
    original = text
    for name, (fid, label) in REVIEW_FIELDS.items():
        text = re.sub(
            r'(<label>\s*' + re.escape(label) + r'\b)',
            f'<label for="{fid}">' + label,
            text,
            count=1,
        )
        text = re.sub(
            r'(<(?:select|input|textarea)\b(?:(?!>)[\s\S])*?name="' + name + r'")',
            r'\1 id="' + fid + '"',
            text,
            count=1,
        )
    if text != original:
        write(path, text, dry)
        return True
    return False


def enforce_index_policy(dry: bool) -> dict[str, int]:
    """Keep robots meta in sync with data/index-allowlist.json.

    Catalog-only profiles are not approved for indexing yet (Tier C policy), so
    they ship as ``noindex,follow`` until they have researched content.
    """
    allow_path = ROOT / "data/index-allowlist.json"
    if not allow_path.exists():
        return {"skipped": 1}
    allowlist = set(json.loads(read(allow_path)).get("paths", []))
    sitemap_text = read(ROOT / "sitemap.xml") if (ROOT / "sitemap.xml").exists() else ""
    indexed_routes = allowlist | {
        "/" + u.replace(BASE + "/", "").lstrip("/") for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", sitemap_text)
    }
    changed, already = 0, 0
    for path in sorted((ROOT / "tools").glob("*.html")):
        if path.name == "index.html":
            continue
        route = f"/tools/{path.name}"
        if route in indexed_routes:
            continue
        text = read(path)
        if "noindex" in text:
            already += 1
            continue
        new = re.sub(
            r'<meta name="robots" content="[^"]*"\s*/?>',
            '<meta name="robots" content="noindex,follow,max-image-preview:large">',
            text,
            count=1,
        )
        if new != text:
            write(path, new, dry)
            changed += 1
    return {"noindexed": changed, "already_noindex": already}


def fix_category_meta(dry: bool) -> list[str]:
    fixed = []
    for path in sorted((ROOT / "category").glob("*.html")):
        text = read(path)
        m = re.search(
            r'<meta name="description" content="([^"]*)"([^>]*)>', text
        )
        if not m:
            continue
        old = html.unescape(m.group(1))
        if not re.search(r"\. Find$", old):
            continue
        cat_title = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        name = re.sub(r"<[^>]+>", "", cat_title.group(1)).strip() if cat_title else "software"
        name = re.sub(r"\s+", " ", name)
        new = (
            f"Browse {name} tools reviewed by ToolNest: pricing, fit notes, "
            "alternatives and side-by-side comparisons to pick the right option."
        )
        new = new[:158]
        text = text.replace(m.group(1), esc(new), 1)
        text = re.sub(
            r'(<meta property="og:description" content=")[^"]*(")',
            lambda mm: mm.group(1) + esc(new) + mm.group(2),
            text,
            count=1,
        )
        text = re.sub(
            r'(<meta name="twitter:description" content=")[^"]*(")',
            lambda mm: mm.group(1) + esc(new) + mm.group(2),
            text,
            count=1,
        )
        write(path, text, dry)
        fixed.append(path.name)
    return fixed


def fix_homepage(dry: bool) -> list[str]:
    path = ROOT / "index.html"
    text = read(path)
    out = []
    if 'class="skip"' not in text and "<body" in text:
        text = re.sub(
            r"(<body[^>]*>)",
            r'\1\n<a class="skip" href="#picker">Skip to main content</a>',
            text,
            count=1,
        )
        if ".skip{" not in text and "<style>" in text:
            text = text.replace(
                "<style>", "<style>\n .skip{position:absolute;left:-9999px;top:0;background:#065f46;color:#fff;padding:10px 16px;border-radius:0 0 8px 0;z-index:200}\n .skip:focus{left:0}", 1
            )
        out.append("index.html skip link")
    write(path, text, dry)
    return out


def fix_heading_skip(dry: bool) -> list[str]:
    path = ROOT / "tools/stack-analyzer.html"
    text = read(path)
    if "<h4" not in text:
        return []
    new = re.sub(r"<h4(\b[^>]*)>", r"<h3\1>", text)
    new = new.replace("</h4>", "</h3>")
    write(path, new, dry)
    return ["stack-analyzer h4 -> h3"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repair", action="store_true", help="regenerate previously inserted related modules")
    args = ap.parse_args()
    dry = args.dry_run

    catalog = Catalog()
    print(f"catalog entries: {len(catalog.items)}")
    print(upgrade_directory(catalog, dry))

    slugs = {p.stem for p in (ROOT / "tools").glob("*.html") if p.name != "index.html"}
    totals: dict[str, int] = {}
    for path in sorted((ROOT / "tools").glob("*.html")):
        if path.name == "index.html":
            continue
        slug = path.stem
        item = catalog.by_slug.get(slug)
        changes = upgrade_profile(path, slug, item, catalog, slugs, dry, repair=args.repair)
        for c in changes:
            totals[c] = totals.get(c, 0) + 1
    print("profile changes:", totals)

    js_path = ROOT / "assets/js/profile-tabs.js"
    if not js_path.exists():
        write(js_path, TABS_JS, dry)
        print("wrote assets/js/profile-tabs.js")

    wired = sum(
        1
        for p in sorted((ROOT / "tools").glob("*.html"))
        if p.name != "index.html" and wire_review_labels(p, dry)
    )
    print("review forms with explicit labels:", wired)
    print("index policy:", enforce_index_policy(dry))
    print("category meta fixed:", fix_category_meta(dry))
    print("homepage:", fix_homepage(dry))
    print("headings:", fix_heading_skip(dry))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
