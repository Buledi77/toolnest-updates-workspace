#!/usr/bin/env python3
"""Align robots meta and sitemap.xml with the site's own indexability policy.

The policy is the one qa-check enforces: a page may be indexed when its route is
in data/index-allowlist.json, or when it has at least 450 words and at least one
unique marked section. Everything else must stay noindex and out of the sitemap.

Run after content changes so meta, sitemap and policy never disagree again.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://www.toolnestai.tech"


def load_qa_module():
    from importlib.machinery import SourceFileLoader

    loader = SourceFileLoader("qa_check_mod", str(ROOT / "scripts" / "qa-check"))
    spec = importlib.util.spec_from_loader("qa_check_mod", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def main() -> int:
    qa = load_qa_module()
    allowlist = set(
        json.loads((ROOT / "data" / "index-allowlist.json").read_text(encoding="utf-8")).get("paths", [])
    )

    pages = sorted(p for p in ROOT.rglob("*.html") if ".git" not in p.parts)
    metrics: dict[str, object] = {}
    robots: dict[str, str] = {}
    for path in pages:
        rel = path.relative_to(ROOT).as_posix()
        if rel in qa.SKIP_SEO:
            continue
        content = path.read_text(encoding="utf-8")
        if rel not in qa.CONTENT_EXCLUDED:
            metrics[rel] = qa.measure(content)
        robots[rel] = " ".join(qa.Parser().parse_robots(content)) if hasattr(qa.Parser, "parse_robots") else ""

    # robots meta straight from the markup; the qa parser helper above is optional.
    for path in pages:
        rel = path.relative_to(ROOT).as_posix()
        if rel in qa.SKIP_SEO:
            continue
        m = re.search(r'<meta name="robots" content="([^"]*)"', path.read_text(encoding="utf-8"))
        robots[rel] = m.group(1) if m else ""

    unique = qa.unique_marked_sections(metrics)
    expected = {
        rel: (qa.page_route(rel) in allowlist or (item.words >= 450 and bool(unique[rel])))
        for rel, item in metrics.items()
    }

    sm = ROOT / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    present = set(re.findall(r"<loc>([^<]+)</loc>", text))
    present_routes = {urlparse(u).path for u in present}

    added, removed, meta_fixed = [], [], []
    today = date.today().isoformat()

    for rel, should_index in expected.items():
        path = ROOT / rel
        content = path.read_text(encoding="utf-8")
        route = qa.page_route(rel)
        has_noindex = "noindex" in robots.get(rel, "").lower()
        if should_index and has_noindex:
            content = re.sub(r'<meta name="robots" content="[^"]*">\s*', "", content, count=1)
            path.write_text(content, encoding="utf-8")
            meta_fixed.append(f"index: {rel}")
        elif not should_index and not has_noindex:
            content = content.replace(
                "<head>", '<head>\n<meta name="robots" content="noindex, follow">', 1
            )
            path.write_text(content, encoding="utf-8")
            meta_fixed.append(f"noindex: {rel}")

        in_sitemap = route in present_routes
        if should_index and not in_sitemap:
            added.append((route, rel))
        elif not should_index and in_sitemap:
            removed.append(route)

    for route, rel in added:
        block = f"  <url>\n    <loc>{BASE}{route}</loc>\n    <lastmod>{today}</lastmod>\n  </url>\n"
        text = text.replace("</urlset>", block + "</urlset>", 1)
    for route in removed:
        text = re.sub(
            rf"\s*<url>\s*<loc>{re.escape(BASE + route)}</loc>.*?</url>", "", text, flags=re.S
        )
    if added or removed:
        sm.write_text(text, encoding="utf-8")

    print(f"meta aligned: {len(meta_fixed)}")
    for item in meta_fixed[:10]:
        print("  " + item)
    print(f"sitemap entries added: {len(added)}")
    for route, rel in added[:10]:
        print("  + " + rel)
    print(f"sitemap entries removed: {len(removed)}")
    for route in removed[:10]:
        print("  - " + route)
    return 0


if __name__ == "__main__":
    sys.exit(main())
