#!/usr/bin/env python3
"""Remove generator/template leakage from titles and headings.

Generated pages had the page title pasted into every section label, e.g.

    "The short answer for Ahrefs vs Semrush Comparison: Which Is Better"
    "Our pick for Launch a website: the tool: Tool Recommendations"

which reads like machine output and wastes the heading's keyword space. This
pass rewrites those labels to plain section names, fixes broken generated
titles (truncated tool names, duplicated descriptors, dangling colons), and
keeps og/twitter titles in sync. Facts, prices and claims are untouched.

Usage:
    python3 scripts/humanize_copy.py --check     # report leaks only
    python3 scripts/humanize_copy.py --dry-run   # show planned rewrites
    python3 scripts/humanize_copy.py             # apply
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "ToolNest"
HEADING_TAGS = ("h2", "h3", "h4")

# Section labels that the generator suffixed with the page title. Only these
# are rewritten, so ordinary headings like "Guides for SEO tools" stay intact.
LABELS = [
    "The short answer",
    "What each one costs",
    "Where they actually differ",
    "Which workflow fits you",
    "Scenario winners",
    "If neither is the right fit",
    "Frequently asked questions",
    "Sources and how this page was checked",
    "Which pick fits your situation",
    "The bottom line",
    "How we picked",
    "At a glance",
    "Our picks",
    "Related guides",
    "More best-tools lists",
    "How this page was made",
    "How this shortlist works",
    "What matters when choosing",
    "Best alternative by scenario",
    "What you give up when you switch",
    "How we compared",
    "Why people look for",
    "On this page",
    "More goals",
    "Tools that help turn research into content",
    "Related decisions",
    "Other categories",
    "How to get started",
    "Start with why you are switching",
    "Shortlist",
    "Switching checklist",
    "Keep researching",
    "Who should skip each option?",
]

# Headings whose meaning depends on the tail, so they need a full rewrite rather
# than the generic "drop the suffix" rule.
SPECIAL: list[tuple[str, str]] = [
    (r"^Tools that help alongside for .+$", "Tools that work well alongside it"),
    (r"^More goals for .+$", "More goals to explore"),
    (r"^Price and limits for .*: not verified$", "Pricing and limits (not verified)"),
    (r"^Why people look for (.+)$", r"Why people look for \1"),
    (r"^How to get started for (.+)$", "How to get started"),
    (r"^Our pick for (.+)$", "Our recommended tool for this goal"),
]

ACRONYMS = re.compile(r"\b(seo|ai|crm|api|saas|ppc|ui|ux|b2b|b2c|pdf|roi)\b", re.I)

TITLE_SUFFIX = re.compile(r"\s*\|\s*ToolNest\s*$")
CATALOG: dict[str, str] = {}


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def write(p: Path, s: str, dry: bool):
    if not dry:
        p.write_text(s, encoding="utf-8")


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def pick_title(candidates: list[str], limit=(50, 60), exclude: set[str] = None) -> str:
    """Return the first candidate inside the site's title-length band."""
    exclude = exclude or set()
    for c in candidates:
        c = re.sub(r"\s+", " ", c).strip()
        if not c:
            continue
        full = f"{c} | {SITE}" if not c.endswith(f"| {SITE}") else c
        if limit[0] <= len(full) <= limit[1] and full not in exclude:
            return full
    for c in candidates:
        c = re.sub(r"\s+", " ", c).strip()
        if c:
            full = f"{c} | {SITE}" if not c.endswith(f"| {SITE}") else c
            if full not in exclude:
                return full
    return candidates[0] if candidates else ""


def load_catalog_names() -> dict[str, str]:
    """slug -> display name, taken from the catalog embedded in the directory."""
    p = ROOT / "tools/index.html"
    if not p.exists():
        return {}
    m = re.search(
        r'<script[^>]+id="toolnest-inline-catalog"[^>]*>(.*?)</script>', read(p), re.S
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
        if slug and it.get("name"):
            out.setdefault(slug, it["name"])
    return out


def title_case_topic(slug: str) -> str:
    small = {"for", "and", "the", "a", "an", "to", "of", "in", "on", "vs", "with", "your"}
    keep_upper = {"ai", "seo", "crm", "api", "b2b", "b2c", "saas", "pdf", "ppc"}
    words = slug.replace("_", "-").split("-")
    out = []
    for i, w in enumerate(words):
        if w.lower() in keep_upper:
            out.append(w.upper())
        elif w.lower() in small and i > 0:
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return " ".join(out)


def fix_headings(text: str, page_title: str, page_h1: str = "") -> tuple[str, int]:
    changed = 0

    def rewrite(m: re.Match) -> str:
        nonlocal changed
        tag, attrs_, inner = m.group(1), m.group(2), m.group(3)
        plain = text_of(inner)
        # Pattern A: "<Name>: review and fit for <page title>"
        m_a = re.match(r"^(?P<name>[^:]{2,60}):\s*review and fit for .+$", plain, re.I)
        if m_a:
            changed += 1
            new_inner = f"{esc(m_a.group('name'))}: review and fit"
            return f"<{tag}{attrs_}>{new_inner}</{tag}>"
        # Category pages repeated their H1 as an H2 directly below it.
        if plain.lower() == (page_h1 or "\0").lower():
            changed += 1
            return f"<{tag}{attrs_}>Browse {esc(plain)}</{tag}>"
        for pattern, repl in SPECIAL:
            if re.match(pattern, plain, re.I):
                new_inner = re.sub(pattern, repl, plain, flags=re.I)
                if new_inner != plain:
                    changed += 1
                    return f"<{tag}{attrs_}>{esc(new_inner)}</{tag}>"
        # Pattern B: "<Label> for <page title>" for known labels only.
        for label in sorted(LABELS, key=len, reverse=True):
            m_b = re.match(re.escape(label) + r"\s+for\s+.+$", plain, re.I)
            if m_b:
                # Title-cased label keeps the original casing of its first word.
                cleaned = re.sub(r"\s*for\s+.+$", "", plain, flags=re.I)
                changed += 1
                return f"<{tag}{attrs_}>{esc(cleaned)}</{tag}>"
        # Pattern C2: lowercased acronyms inside plain-text headings.
        if "<" not in inner:
            fixed_acronyms = ACRONYMS.sub(lambda x: x.group(1).upper(), plain)
            if fixed_acronyms != plain:
                changed += 1
                return f"<{tag}{attrs_}>{esc(fixed_acronyms)}</{tag}>"
        # Pattern C: trailing ": not verified" duplication after a colon chain
        if plain.count(":") >= 2 and plain.lower().endswith("not verified"):
            cleaned = re.sub(r":\s*[^:]+:\s*not verified$", ": not verified", plain, flags=re.I)
            if cleaned != plain:
                changed += 1
                return f"<{tag}{attrs_}>{esc(cleaned)}</{tag}>"
        return m.group(0)

    text = re.sub(
        r"<(h[2-4])([^>]*)>(.*?)</\1>",
        rewrite,
        text,
        flags=re.S,
    )
    return text, changed


def set_title(text: str, new_title: str) -> str:
    out = re.sub(r"<title>.*?</title>", f"<title>{esc(new_title)}</title>", text, count=1, flags=re.S)
    out = re.sub(
        r'(<meta property="og:title" content=")[^"]*(")',
        lambda m: m.group(1) + esc(new_title) + m.group(2),
        out,
        count=1,
    )
    out = re.sub(
        r'(<meta name="twitter:title" content=")[^"]*(")',
        lambda m: m.group(1) + esc(new_title) + m.group(2),
        out,
        count=1,
    )
    return out


def derive_title(kind: str, path: Path, h1: str, current: str, used: set[str]) -> str | None:
    base = TITLE_SUFFIX.sub("", current).strip()
    if kind == "compare":
        a, b = re.split(r"\s+vs\.?\s+", h1, maxsplit=1) if re.search(r"\s+vs\.?\s+", h1) else (h1, "")
        if a and b:
            return pick_title(
                [
                    f"{a} vs {b}: which is better?",
                    f"{a} vs {b}: which should you pick?",
                    f"{a} vs {b}: pricing, features and fit",
                    f"{a} vs {b}: compared",
                ],
                exclude=used,
            )
    if kind == "alternatives":
        slug = path.stem.replace("-alternatives", "")
        name = CATALOG.get(slug) or title_case_topic(slug)
        name = re.sub(r"\bAi\b", "AI", name)
        return pick_title(
            [
                f"{name} alternatives: options, prices and fit",
                f"{name} alternatives: options and prices",
                f"Best {name} alternatives to consider",
                f"{name} alternatives compared",
                f"{name} alternatives",
            ],
            exclude=used,
        )
    if kind == "best":
        topic = h1.strip()
        if not topic or len(topic) < 18:
            topic = title_case_topic(path.stem)
            topic = re.sub(r"^Best\s+", "Best ", topic)
        return pick_title(
            [
                topic,
                f"{topic}: 2026 shortlist",
                f"{topic}: picks by use case",
                f"{topic}, reviewed and compared",
                f"{topic} (2026)",
            ],
            exclude=used,
        )
    if kind == "goals":
        goal = h1.split(":")[0].strip() if ":" in h1 else title_case_topic(path.stem)
        if goal[:1].isupper() and not goal[:2].isupper():
            goal = goal[0].lower() + goal[1:]
        return pick_title(
            [
                f"How to {goal}: tools, steps and costs",
                f"How to {goal}: tools and first steps",
                f"{goal}: tools and steps",
            ],
            exclude=used,
        )
    if kind == "category":
        cat = re.sub(r"\s+tools?$", "", h1, flags=re.I).strip() or title_case_topic(path.stem)
        return pick_title(
            [
                f"{cat} tools: pricing, comparisons and reviews",
                f"{cat} tools: pricing and comparisons",
                f"{cat} tools directory",
            ],
            exclude=used,
        )
    return None


def classify(path: Path) -> str:
    top = path.parts[0]
    return {"compare": "compare", "alternatives": "alternatives", "best": "best", "goals": "goals", "category": "category"}.get(top, "")


def collect_used() -> set[str]:
    used = set()
    for p in ROOT.glob("**/*.html"):
        if p.parts[0] in {"assets", "reports"}:
            continue
        m = re.search(r"<title>(.*?)</title>", read(p), re.S)
        if m:
            used.add(text_of(m.group(1)))
    return used


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    global CATALOG
    CATALOG = load_catalog_names()
    used = collect_used()
    stats = collections.Counter()
    samples = []

    for path in sorted(ROOT.glob("**/*.html")):
        if path.parts[0] in {"assets", "reports"}:
            continue
        kind = classify(path.relative_to(ROOT))
        if not kind:
            continue
        text = read(path)
        rel = path.relative_to(ROOT).as_posix()

        if args.check:
            hm = re.search(r"<h[2-4][^>]*>(.*?)</h[2-4]>", text, re.S)
            plain = text_of(hm.group(1)) if hm else ""
            if re.search(r"\bfor (Best |[A-Z][\w.]+ vs|\w+ comparison)", plain):
                stats["leaks"] += 1
            continue

        h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        h1 = text_of(h1_m.group(1)) if h1_m else ""
        title_m = re.search(r"<title>(.*?)</title>", text, re.S)
        current = text_of(title_m.group(1)) if title_m else ""

        used.discard(current)
        new_title = derive_title(kind, path, h1, current, used)
        before_title = current
        if new_title and new_title != current:
            text = set_title(text, new_title)
            used.add(new_title)
            stats[f"title:{kind}"] += 1
            if len(samples) < 6:
                samples.append(f"{rel}\n  title: {before_title}\n      -> {new_title}")

        # Repair polluted H1s such as "Best <product review title> alternatives".
        if kind == "alternatives" and h1_m:
            m_h1 = re.match(r"Best (.+?) alternatives", h1, re.I)
            if m_h1 and (len(m_h1.group(1)) > 40 or " review" in m_h1.group(1).lower()):
                slug = path.stem.replace("-alternatives", "")
                name = CATALOG.get(slug) or title_case_topic(slug)
                name = re.sub(r"\bAi\b", "AI", name)
                pretty = f"Best {name} alternatives, and when each one makes sense"
                text = re.sub(
                    r"<h1([^>]*)>.*?</h1>",
                    lambda m: f"<h1{m.group(1)}>{esc(pretty)}</h1>",
                    text,
                    count=1,
                    flags=re.S,
                )
                h1 = pretty
                stats["h1:repaired"] += 1

        text, n = fix_headings(text, new_title or current, h1)
        if n:
            stats[f"headings:{kind}"] += n
            stats["pages_with_heading_fix"] += 1
        write(path, text, args.dry_run)

    print(json.dumps(dict(stats), indent=1))
    for s in samples:
        print("\n" + s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
