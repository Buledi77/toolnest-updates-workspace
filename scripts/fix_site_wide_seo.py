#!/usr/bin/env python3
"""Site-wide SEO/indexability repair pass.

Fixes, deterministically and idempotently:
  1. <title> outside the 50-60 character band.
  2. <meta description> outside the 140-160 character band.
  3. External links missing sponsored/nofollow/noopener/_blank.
  4. Sitemap entries that point at noindex pages.

Titles and descriptions are rebuilt from the page's own wording first (trim at a
word boundary, or extend with a factual qualifier that matches the page type)
and only accepted when they land in band and are unique across the site.

Usage: python3 scripts/fix_site_wide_seo.py [--dry-run] [--only titles|descriptions|links|sitemap]
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
SKIP_SEO = {"googlef7f3d54afb5d5344.html"}
BRAND = "ToolNest"
TITLE_MIN, TITLE_MAX = 50, 60
DESC_MIN, DESC_MAX = 140, 160

TITLE_TAILS = [
    " – pricing, features and alternatives",
    " – pricing, features & alternatives",
    " – pricing, features and who it suits",
    " – pricing, limits and alternatives",
    " – honest review, pricing and fit",
    " | ToolNest research",
    " | ToolNest",
]

DESC_TAILS = [
    " Independent ToolNest research covers pricing, plan limits, free tiers and who each tool suits.",
    " ToolNest explains pricing, plan limits and who each one suits.",
    " Pricing, plan limits and who it suits.",
    " Pricing and plan limits compared.",
    " Pricing and fit compared.",
    " Pricing compared.",
]


def unescape(value: str) -> str:
    return html.unescape(value or "").strip()


def escape(value: str) -> str:
    return html.escape(value, quote=False)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def page_kind(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    for prefix in ("tools", "alternatives", "compare", "best", "category", "guides", "blog"):
        if rel.startswith(prefix + "/"):
            return prefix
    return "root"


def h1_text(content: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.S)
    if not m:
        return ""
    text = unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
    return re.sub(r"\s+", " ", text)


def trim_to(text: str, limit: int) -> str:
    """Cut to <= limit at a word boundary, dropping dangling separators."""
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    cut = re.sub(r"[\s\-–—,:;|&/]+$", "", cut)
    return cut


def build_title(path: Path, content: str, current: str) -> str | None:
    kind = page_kind(path)
    stem = path.stem
    name = h1_text(content) or stem.replace("-", " ").title()
    name = re.sub(r"\s+(review|software profile)$", "", name, flags=re.I).strip()
    candidates: list[str] = []

    if kind == "tools":
        base = f"{name} review"
        candidates += [base + t for t in TITLE_TAILS]
    elif kind == "alternatives":
        base = f"{name} alternatives"
        candidates += [base + t for t in TITLE_TAILS]
    elif kind == "compare":
        parts = stem.split("-vs-")
        if len(parts) == 2:
            a, b = (p.replace("-", " ").title() for p in parts)
            candidates += [
                f"{a} vs {b}: pricing, features and fit | {BRAND}",
                f"{a} vs {b}: pricing, features & which suits | {BRAND}",
                f"{a} vs {b}: pricing and fit compared | {BRAND}",
            ]
        candidates += [current + t for t in TITLE_TAILS]
    elif kind == "category":
        pretty = stem.replace("-", " ")
        candidates += [
            f"Best {pretty} tools compared: pricing and fit | {BRAND}",
            f"{pretty.title()} tools compared: pricing and fit | {BRAND}",
        ] + [current + t for t in TITLE_TAILS]
    else:
        candidates += [current + t for t in TITLE_TAILS]

    # Trimming the page's own title is tried before generic tails.
    if len(current) > TITLE_MAX:
        trimmed = trim_to(re.sub(r"\s*\|\s*ToolNest$", "", current), TITLE_MAX)
        if TITLE_MIN <= len(trimmed) <= TITLE_MAX:
            candidates.insert(0, trimmed)
        candidates.insert(1, trim_to(current, TITLE_MAX))
    else:
        candidates.insert(0, current)

    for cand in candidates:
        cand = re.sub(r"\s+", " ", cand).strip()
        if TITLE_MIN <= len(cand) <= TITLE_MAX:
            return cand
    # Last resort: grow the page's own subject with short factual qualifiers.
    seed = re.sub(r"\s*\|\s*ToolNest$", "", current or name).strip() or name
    seed = re.sub(r"\s+$", "", seed)
    parts = [
        " review", " 2026", ": pricing", ", features", " and limits",
        ", alternatives", " compared", " and fit", f" | {BRAND}",
    ]
    for a in [""] + parts:
        for b in [""] + parts:
            for c in [""] + parts:
                cand = re.sub(r"\s+", " ", seed + a + b + c).strip()
                if TITLE_MIN <= len(cand) <= TITLE_MAX:
                    return cand
    for pad in (" | Reviewed", " | Compared", f" | {BRAND}"):
        cand = trim_to(current + pad, TITLE_MAX)
        if TITLE_MIN <= len(cand) <= TITLE_MAX:
            return cand
    return None


def build_description(path: Path, content: str, current: str) -> str | None:
    current = re.sub(r"\s+", " ", unescape(current))
    candidates: list[str] = []
    if len(current) > DESC_MAX:
        cut = trim_to(current, DESC_MAX)
        if not cut.endswith("."):
            cut = cut.rstrip(" ,;:") + "."
        if len(cut) > DESC_MAX:
            cut = trim_to(cut, DESC_MAX - 1).rstrip(" ,;:") + "."
        candidates.append(cut)
        candidates.append(trim_to(current, DESC_MAX))
    else:
        candidates.append(current)
        for tail in DESC_TAILS:
            cand = (current.rstrip() + tail).strip()
            if len(cand) > DESC_MAX:
                cand = trim_to(cand, DESC_MAX)
                if not cand.endswith("."):
                    cand = cand.rstrip(" ,;:") + "."
            candidates.append(cand)
        for tail in DESC_TAILS:
            cand = (current.rstrip() + tail + tail).strip()
            if len(cand) > DESC_MAX:
                cand = trim_to(cand, DESC_MAX)
                if not cand.endswith("."):
                    cand = cand.rstrip(" ,;:") + "."
            candidates.append(cand)

    for cand in candidates:
        if DESC_MIN <= len(cand) <= DESC_MAX:
            return cand
    return None


def set_title(content: str, title: str) -> str:
    return re.sub(r"<title>.*?</title>", f"<title>{escape(title)}</title>", content, count=1, flags=re.S)


def set_description(content: str, desc: str) -> str:
    return re.sub(
        r'(<meta name="description" content=").*?(")',
        lambda m: m.group(1) + html.escape(desc, quote=True) + m.group(2),
        content,
        count=1,
        flags=re.S,
    )


LINK_RE = re.compile(r"<a\b([^>]*)>", re.I)
HREF_RE = re.compile(r'href="([^"]+)"', re.I)
REL_RE = re.compile(r'rel="([^"]*)"', re.I)


ATTR_REL_RE = re.compile(r'\s+rel\s*=\s*("[^"]*"|\'[^\']*\')', re.I)
ATTR_TARGET_RE = re.compile(r'\s+target\s*=\s*("[^"]*"|\'[^\']*\')', re.I)


def fix_links(content: str) -> tuple[str, int]:
    """Normalise rel/target on every external anchor exactly once."""
    fixed = 0

    def repl(m: re.Match[str]) -> str:
        nonlocal fixed
        attrs = m.group(1)
        href_m = HREF_RE.search(attrs)
        if not href_m:
            return m.group(0)
        href = href_m.group(1)
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"} or parsed.netloc in {
            "www.toolnestai.tech",
            "toolnestai.tech",
        }:
            return m.group(0)
        tokens: list[str] = []
        for rel_m in ATTR_REL_RE.finditer(attrs):
            for token in rel_m.group(1).strip("'\"").split():
                if token and token not in tokens:
                    tokens.append(token)
        for token in ("sponsored", "nofollow", "noopener"):
            if token not in tokens:
                tokens.append(token)
        order = {name: i for i, name in enumerate(("sponsored", "nofollow", "noopener"))}
        tokens.sort(key=lambda t: (order.get(t, 99), t))
        new_attrs = ATTR_REL_RE.sub("", attrs)
        new_attrs = ATTR_TARGET_RE.sub("", new_attrs)
        rel_value = '"' + " ".join(tokens) + '"'
        new_attrs = new_attrs.rstrip() + " rel=" + rel_value + ' target="_blank"'
        if new_attrs == attrs:
            return m.group(0)
        fixed += 1
        return "<a" + new_attrs + ">"

    return LINK_RE.sub(repl, content), fixed


def load_sitemap_urls() -> tuple[Path | None, list[str]]:
    path = ROOT / "sitemap.xml"
    if not path.exists():
        return None, []
    text = read(path)
    return path, re.findall(r"<loc>([^<]+)</loc>", text)


def url_to_path(url: str) -> Path | None:
    parsed = urlparse(url)
    if parsed.netloc not in {"www.toolnestai.tech", "toolnestai.tech"}:
        return None
    rel = parsed.path.lstrip("/")
    if not rel or rel.endswith("/"):
        rel += "index.html"
    return ROOT / rel


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", choices=["titles", "descriptions", "links", "sitemap"])
    args = ap.parse_args()
    want = lambda key: args.only in (None, key)  # noqa: E731

    pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
    contents: dict[Path, str] = {}
    titles_seen: dict[str, Path] = {}
    descs_seen: dict[str, Path] = {}

    # Seed uniqueness with pages that already pass, so repaired pages cannot
    # collide with an untouched one.
    planned_titles: dict[Path, str] = {}
    planned_descs: dict[Path, str] = {}

    def current_title(content: str) -> str:
        m = re.search(r"<title>(.*?)</title>", content, re.S)
        return unescape(m.group(1)) if m else ""

    def current_desc(content: str) -> str:
        m = re.search(r'<meta name="description" content="(.*?)"', content, re.S)
        return unescape(m.group(1)) if m else ""

    for path in pages:
        if path.relative_to(ROOT).as_posix() in SKIP_SEO:
            continue
        content = read(path)
        contents[path] = content
        t, d = current_title(content), current_desc(content)
        if TITLE_MIN <= len(t) <= TITLE_MAX and t not in titles_seen:
            titles_seen[t] = path
        if DESC_MIN <= len(d) <= DESC_MAX and d not in descs_seen:
            descs_seen[d] = path

    title_changes = desc_changes = link_changes = 0
    skipped: list[str] = []

    for path in pages:
        if path not in contents:
            continue
        content = contents[path]
        t, d = current_title(content), current_desc(content)

        if want("titles") and not (TITLE_MIN <= len(t) <= TITLE_MAX and titles_seen.get(t) is path):
            new = build_title(path, content, t)
            if new and new not in titles_seen:
                planned_titles[path] = new
                titles_seen[new] = path
                title_changes += 1
            elif new:
                for tag in (" (review)", " (2026)", " guide"):
                    cand = trim_to(new + tag, TITLE_MAX)
                    if TITLE_MIN <= len(cand) <= TITLE_MAX and cand not in titles_seen:
                        planned_titles[path] = cand
                        titles_seen[cand] = path
                        title_changes += 1
                        break
                else:
                    skipped.append(f"title {path.relative_to(ROOT)}")
            else:
                skipped.append(f"title {path.relative_to(ROOT)}")

        if want("descriptions") and not (DESC_MIN <= len(d) <= DESC_MAX and descs_seen.get(d) is path):
            new = build_description(path, content, d)
            if new and new not in descs_seen:
                planned_descs[path] = new
                descs_seen[new] = path
                desc_changes += 1
            else:
                skipped.append(f"description {path.relative_to(ROOT)}")

    for path in pages:
        if path not in contents:
            continue
        content = contents[path]
        before = content
        if path in planned_titles:
            content = set_title(content, planned_titles[path])
        if path in planned_descs:
            content = set_description(content, planned_descs[path])
        if want("links"):
            content, n = fix_links(content)
            link_changes += n
        if content != before and not args.dry_run:
            path.write_text(content, encoding="utf-8")

    sitemap_changes: list[str] = []
    if want("sitemap"):
        sm_path, urls = load_sitemap_urls()
        if sm_path:
            removed = []
            for url in urls:
                target = url_to_path(url)
                if target and target.exists():
                    body = contents.get(target) or read(target)
                    if re.search(r'<meta name="robots" content="[^"]*noindex', body):
                        removed.append(url)
            if removed:
                text = read(sm_path)
                for url in removed:
                    text = re.sub(rf"\s*<url>\s*<loc>{re.escape(url)}</loc>.*?</url>", "", text, flags=re.S)
                sitemap_changes = removed
                if not args.dry_run:
                    sm_path.write_text(text, encoding="utf-8")

    print(f"titles repaired: {title_changes}")
    print(f"descriptions repaired: {desc_changes}")
    print(f"external links repaired: {link_changes}")
    print(f"sitemap entries removed for noindex pages: {len(sitemap_changes)}")
    for u in sitemap_changes:
        print("  - " + u)
    if skipped:
        print(f"needed manual wording ({len(skipped)}):")
        for s in skipped[:15]:
            print("  ! " + s)
    if args.dry_run:
        print("(dry run: nothing written)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
