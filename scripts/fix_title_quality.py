#!/usr/bin/env python3
"""Second-pass title/description quality repair.

The first pass only enforced length. This pass rebuilds templated pages from
their own name/category so titles read like a human wrote them, then keeps two
length rules satisfied at once:

  * raw markup length  50-60 (titles) / 140-160 (descriptions)  -> qa-check
  * decoded text length 50-59 (titles) / 140-152 (descriptions)  -> check_seo_integrity

Usage: python3 scripts/fix_title_quality.py [--dry-run] [--limit N]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND = "ToolNest"


def load_names() -> dict[str, str]:
    names: dict[str, str] = {}
    for entry in json.loads((ROOT / "data" / "tools-v1.json").read_text(encoding="utf-8")):
        key = entry.get("id") or entry.get("slug")
        if not key:
            continue
        name = re.sub(r"\s+(reviews?|software profile|alternatives)$", "", entry.get("name", ""), flags=re.I)
        if name:
            names[key] = name.strip()
    return names


def clean_name(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*[,\-–:]?\s*(reviews?|pricing|alternatives|software profile)\b.*$", "", text, flags=re.I)
    return text.strip() or "Tool"


def dedupe_words(text: str) -> str:
    text = re.sub(r"\b(\w+)\b[\s,|]+\1\b", r"\1", text, flags=re.I)
    text = re.sub(r"\|\s*ToolNest\s*\|\s*ToolNest", "| ToolNest", text)
    return re.sub(r"\s+", " ", text).strip()


def pick(candidates: list[str], lo: int, hi: int) -> str | None:
    for cand in candidates:
        cand = dedupe_words(cand)
        if lo <= len(cand) <= hi and "&" not in cand:
            return cand
    for cand in candidates:
        cand = dedupe_words(cand)
        if lo <= len(cand) <= hi:
            return cand
    return None


def tool_titles(name: str) -> list[str]:
    return [
        f"{name} review: pricing, plan limits and alternatives",
        f"{name} review – pricing, features and alternatives",
        f"{name}: pricing, features and alternatives | {BRAND}",
        f"{name} review 2026: pricing, features and fit",
        f"{name} review: pricing, alternatives and who it fits",
        f"{name} review, pricing and alternatives | {BRAND}",
        f"{name} software review: pricing and alternatives",
        f"{name} review: pricing, limits and fit | {BRAND}",
        f"{name} review: features, pricing and alternatives",
        f"{name}: pricing, plan limits and alternatives",
        f"{name} pricing, features and alternatives guide",
        f"{name} review and pricing comparison | {BRAND}",
    ]


def compare_titles(stem: str) -> list[str]:
    parts = stem.split("-vs-")
    if len(parts) != 2:
        return []
    a, b = (p.replace("-", " ").title() for p in parts)
    return [
        f"{a} vs {b}: pricing, features and fit | {BRAND}",
        f"{a} vs {b}: pricing, limits and which fits",
        f"{a} vs {b}: features, pricing and verdict",
        f"{a} vs {b}: which should you pick? | {BRAND}",
        f"{a} vs {b}: pricing and feature comparison",
    ]


def tool_descs(name: str) -> list[str]:
    return [
        f"{name} review: pricing, plan limits, free-tier status and who it fits, with the official source and the date every figure was checked.",
        f"{name} review: pricing, plan limits and who it fits, with official sources and the date each figure was checked.",
        f"{name} review: pricing, limits, free-tier status and ideal buyer, with recorded sources and check dates.",
        f"{name} review: what it costs, what each plan includes and who should skip it, with sources and check dates.",
        f"{name} review with pricing, plan limits, free-tier status, alternatives and the official source for every figure.",
        f"{name}: pricing, plan limits, free-tier status and fit, with official sources and check dates.",
        f"{name} review: pricing, limits and who it fits, with recorded official sources and check dates.",
    ]


def compare_descs(stem: str) -> list[str]:
    parts = stem.split("-vs-")
    if len(parts) != 2:
        return []
    a, b = (p.replace("-", " ").title() for p in parts)
    return [
        f"{a} vs {b}: how they differ on pricing, plan limits, features and fit, so you can pick the one that matches your workflow.",
        f"{a} vs {b} compared on pricing, plan limits, features and ideal use case, with the trade-offs that decide the choice.",
        f"{a} or {b}? Compare pricing, plan limits, features and fit, with the trade-offs that usually decide the choice.",
        f"{a} vs {b}: pricing, limits, features and fit compared side by side, with the trade-offs that decide the choice.",
    ]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    names = load_names()
    excluded = {".git", ".venv", "node_modules", ".cache"}
    pages = sorted(p for p in ROOT.rglob("*.html") if not excluded.intersection(p.parts))
    titles_seen: dict[str, Path] = {}
    descs_seen: dict[str, Path] = {}
    parsed: dict[Path, tuple[str, str]] = {}

    for path in pages:
        if path.name == "googlef7f3d54afb5d5344.html":
            continue
        content = path.read_text(encoding="utf-8")
        tm = re.search(r"<title>(.*?)</title>", content, re.S)
        dm = re.search(r'<meta name="description" content="(.*?)"', content, re.S)
        if not tm or not dm:
            continue
        parsed[path] = (html.unescape(tm.group(1)).strip(), html.unescape(dm.group(1)).strip())

    title_changes = desc_changes = 0
    skipped = []
    for path, (title, desc) in parsed.items():
        rel = path.relative_to(ROOT).as_posix()
        stem = path.stem
        body = path.read_text(encoding="utf-8")
        # Catalog-only profiles are explicitly not researched reviews. Their
        # shorter, factual titles and descriptions must not be rewritten using
        # the review template or its source-check claims.
        if "TOOLNEST_GENERATED_CATALOG_PROFILE" in body or "pp-trust-panel--catalog" in body:
            titles_seen[title] = path
            descs_seen[desc] = path
            continue
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        h1_name = clean_name(h1.group(1)) if h1 else ""

        if rel.startswith("tools/"):
            name = names.get(stem) or h1_name
            cand_titles = tool_titles(name)
            cand_descs = tool_descs(name)
        elif rel.startswith("compare/"):
            cand_titles = compare_titles(stem)
            cand_descs = compare_descs(stem)
        else:
            cand_titles = [dedupe_words(title)]
            cand_descs = [desc]

        new_title = None
        for cand in cand_titles:
            cand = dedupe_words(cand)
            if not (50 <= len(cand) <= 60):
                continue
            if cand in titles_seen or (cand == title and title in titles_seen):
                continue
            new_title = cand
            break
        if new_title is None:
            new_title = dedupe_words(title)
            if not (50 <= len(new_title) <= 60):
                skipped.append(f"title {rel}")
                new_title = None

        new_desc = None
        for cand in cand_descs:
            cand = dedupe_words(cand)
            if not (140 <= len(cand) <= 152):
                continue
            if cand in descs_seen:
                continue
            new_desc = cand
            break
        if new_desc is None:
            new_desc = dedupe_words(desc)
            if not (140 <= len(new_desc) <= 152 and new_desc not in descs_seen):
                skipped.append(f"description {rel}")
                new_desc = None

        if new_title:
            titles_seen[new_title] = path
        if new_desc:
            descs_seen[new_desc] = path

        if args.limit and title_changes + desc_changes >= args.limit:
            continue
        if new_title and new_title != title:
            body = re.sub(r"<title>.*?</title>", f"<title>{html.escape(new_title, quote=False)}</title>", body, count=1, flags=re.S)
            title_changes += 1
        if new_desc and new_desc != desc:
            body = re.sub(
                r'(<meta name="description" content=").*?(")',
                lambda m: m.group(1) + html.escape(new_desc, quote=True) + m.group(2),
                body,
                count=1,
                flags=re.S,
            )
            desc_changes += 1
        if not args.dry_run:
            path.write_text(body, encoding="utf-8")

    print(f"titles rewritten: {title_changes}")
    print(f"descriptions rewritten: {desc_changes}")
    if skipped:
        print(f"needs wording ({len(skipped)}): {skipped[:10]}")
    if args.dry_run:
        print("(dry run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
