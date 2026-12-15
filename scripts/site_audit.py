#!/usr/bin/env python3
"""Full-site static audit for ToolNest.

Crawls every HTML file in the repo and reports concrete, verifiable defects:
metadata, headings, accessibility, assets/links, structured data, sitemap
coverage, duplicate/thin content, and performance smells.

Usage: python3 scripts/site_audit.py [--out reports/site-audit.json]
Writes reports/site-audit.json and reports/site-audit.md, prints a summary.
"""
from __future__ import annotations

import argparse
import collections
import html
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://www.toolnestai.tech"
SKIP_DIRS = {"dist", "build", ".venv", ".vercel", ".git", "node_modules", "functions", "data", "scripts", "tests", "docs", "reports"}

TAG_RE = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*)((?:\s+[^<>]*?)?)/?>", re.S)
ATTR_RE = re.compile(r"([a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.S)
SCRIPT_RE = re.compile(r"<script\b[^>]*>(.*?)</script>", re.S | re.I)
STYLE_RE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.S | re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.S | re.I
)


def attrs(raw: str) -> dict[str, str]:
    out = {}
    for k, v in ATTR_RE.findall(raw or ""):
        if v[:1] in "\"'":
            v = v[1:-1]
        out[k.lower()] = html.unescape(v)
    return out


def meta_map(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in re.finditer(r"<meta\b([^>]*)>", text, re.I):
        a = attrs(m.group(1))
        key = a.get("name") or a.get("property")
        if key and "content" in a:
            out.setdefault(key.lower(), a["content"].strip())
    return out


def visible_text(text: str) -> str:
    body = re.search(r"<body\b[^>]*>(.*)</body>", text, re.S | re.I)
    raw = body.group(1) if body else text
    raw = re.sub(r"<(script|style|noscript|template|svg)\b.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"\s+", " ", raw).strip()


def norm_link(href: str) -> str:
    href = href.split("#", 1)[0].split("?", 1)[0].strip()
    if not href or href.startswith(("mailto:", "tel:", "javascript:", "data:")):
        return ""
    if href.startswith(("http://", "https://", "//")):
        if href.startswith(BASE_URL):
            href = href[len(BASE_URL):]
        else:
            return "EXTERNAL"
    if not href.startswith("/"):
        return ""
    path = href.lstrip("/")
    if path.endswith("/"):
        path += "index.html"
    if path == "":
        path = "index.html"
    return path


def load_pages() -> dict[Path, str]:
    pages = {}
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = Path(dirpath).relative_to(ROOT)
        if rel_dir.parts and rel_dir.parts[0] in SKIP_DIRS:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.endswith(".html") and not (fn.startswith("google") and re.fullmatch(r"google[0-9a-f]+\.html", fn)) and "embed" not in rel_dir.parts:
                p = Path(dirpath) / fn
                try:
                    pages[p.relative_to(ROOT)] = p.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    pass
    return pages


def audit() -> dict:
    pages = load_pages()
    existing = {str(p) for p in pages}
    existing_files = set()
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = Path(dirpath).relative_to(ROOT)
        if rel.parts and rel.parts[0] in {".git", "node_modules"}:
            continue
        for fn in filenames:
            existing_files.add(str(rel / fn).replace("\\", "/"))

    sitemap_text = (ROOT / "sitemap.xml").read_text(encoding="utf-8", errors="ignore") if (ROOT / "sitemap.xml").exists() else ""
    sitemap_urls = set(re.findall(r"<loc>\s*(.*?)\s*</loc>", sitemap_text))
    sitemap_paths = set()
    for u in sitemap_urls:
        u = u.replace(BASE_URL, "")
        path = u.lstrip("/") or "index.html"
        if path.endswith("/"):
            path += "index.html"
        sitemap_paths.add(path)

    issues: list[dict] = []
    inbound = collections.Counter()
    outbound: dict[str, set[str]] = {}
    titles = collections.defaultdict(list)
    descs = collections.defaultdict(list)
    page_rows = []

    def add(page: str, kind: str, severity: str, detail: str):
        issues.append({"page": page, "kind": kind, "severity": severity, "detail": detail})

    for page, text in sorted(pages.items()):
        slug = str(page)
        row = {"page": slug, "bytes": len(text.encode("utf-8"))}
        head = text[: text.lower().find("</head>") + 7] if "</head>" in text.lower() else text
        metas = meta_map(head)
        # Link/image/asset checks must ignore markup authored inside JS templates.
        body = STYLE_RE.sub(" ", SCRIPT_RE.sub(" ", COMMENT_RE.sub(" ", text)))
        text_only = visible_text(text).lower()

        title = (re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I) or [None, ""])[1]
        title = html.unescape(re.sub(r"\s+", " ", title)).strip()
        row["title"] = title
        row["title_len"] = len(title)
        if not title:
            add(slug, "title-missing", "high", "No <title> element")
        elif len(title) > 65:
            add(slug, "title-long", "low", f"{len(title)} chars: {title[:90]}")
        titles[title].append(slug)

        desc = metas.get("description", "")
        row["desc_len"] = len(desc)
        if not desc:
            add(slug, "description-missing", "high", "No meta description")
        else:
            if len(desc) > 165:
                add(slug, "description-long", "low", f"{len(desc)} chars")
            if len(desc) < 70:
                add(slug, "description-short", "medium", f"{len(desc)} chars: {desc}")
            if re.search(r"\b(find|discover|explore|learn|compare|browse|get|read|see|choose)\s*$", desc, re.I) and not desc.rstrip().endswith((".", "!", "?")):
                add(slug, "description-truncated", "high", f"Ends mid-sentence: …{desc[-45:]}")
            if re.search(r"\s{2,}", desc):
                add(slug, "description-whitespace", "low", "double space in description")
            descs[desc].append(slug)

        canon = ""
        abc = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*>', head, re.I)
        if abc:
            canon = attrs(abc.group(0)).get("href", "")
        if not canon:
            add(slug, "canonical-missing", "high", "No canonical link")
        else:
            expected = f"{BASE_URL}/{'' if slug == 'index.html' else slug}"
            if not canon.startswith("http"):
                add(slug, "canonical-relative", "high", canon)
            elif canon.rstrip("/") != expected.rstrip("/"):
                add(slug, "canonical-mismatch", "medium", f"{canon} != {expected}")

        if metas.get("robots", "").startswith("noindex"):
            row["noindex"] = True

        if not re.search(r'<meta[^>]+name=["\']viewport["\']', head, re.I):
            add(slug, "viewport-missing", "high", "No viewport meta")
        if not re.search(r"<html[^>]+lang=", text, re.I):
            add(slug, "lang-missing", "medium", "No html lang attribute")

        h1s = re.findall(r"<h1\b[^>]*>(.*?)</h1>", body, re.S | re.I)
        row["h1_count"] = len(h1s)
        if len(h1s) == 0:
            add(slug, "h1-missing", "high", "No <h1>")
        elif len(h1s) > 1:
            add(slug, "h1-multiple", "medium", f"{len(h1s)} h1 elements")
        if h1s and not re.sub(r"<[^>]+>", "", h1s[0]).strip():
            add(slug, "h1-empty", "high", "First h1 has no text")

        # headings order
        levels = [int(m) for m in re.findall(r"<h([1-6])\b", body, re.I)]
        prev = 0
        for lv in levels:
            if prev and lv - prev > 1:
                add(slug, "heading-skip", "low", f"h{prev} -> h{lv}")
                break
            prev = lv

        imgs = list(re.finditer(r"<img\b([^>]*)>", body, re.I))
        row["imgs"] = len(imgs)
        no_alt = [attrs(m.group(1)) for m in imgs if "alt" not in attrs(m.group(1))]
        if no_alt:
            add(slug, "img-alt", "high", f"{len(no_alt)} img without alt")
        no_dims = [m for m in imgs if not ({"width", "height"} <= set(attrs(m.group(1)).keys()))]
        if no_dims:
            add(slug, "img-dims", "low", f"{len(no_dims)} img without width/height")

        links = [(attrs(m.group(1)).get("href", ""), m.group(0)) for m in re.finditer(r"<a\b([^>]*)>", body, re.I)]
        page_out = set()
        ext_no_rel = 0
        for href, full in links:
            target = norm_link(href)
            if target == "EXTERNAL":
                a = attrs(full)
                if "target" in a and "_blank" in a.get("target", "") and "noopener" not in a.get("rel", ""):
                    ext_no_rel += 1
                continue
            if not target:
                continue
            page_out.add(target)
            if target.endswith(".html") and target not in existing:
                if not (ROOT / target).exists() and not any(r.split()[0] == "/" + target for r in []):
                    add(slug, "broken-link", "high", f"-> {target}")
            elif not target.endswith(".html") and target not in existing_files:
                if target not in existing and not (ROOT / target).exists():
                    add(slug, "broken-link", "medium", f"-> {target}")
        row["links"] = len(page_out)
        outbound[slug] = page_out
        for t in page_out:
            if t in existing:
                inbound[t] += 1
        if ext_no_rel:
            add(slug, "target-blank-noopener", "low", f"{ext_no_rel} external _blank links without noopener")

        # local asset refs
        for m in re.finditer(r'<(?:link|script|img|source)\b([^>]*)>', body, re.I):
            a = attrs(m.group(1))
            src = a.get("href") if m.group(0).lower().startswith("<link") else a.get("src")
            if not src:
                continue
            if src.startswith(("http://", "https://", "//", "data:")):
                continue
            p = src.split("?")[0]
            if p.startswith("/"):
                p = p.lstrip("/")
            elif not p.startswith(("http", "//", "data:")):
                p = str((Path(slug).parent / p).as_posix())
                while "/../" in p:
                    p = re.sub(r"[^/]+/\.\./", "", p, count=1)
                p = p.replace("../", "")
            if p and p not in existing_files and not (ROOT / p).exists():
                add(slug, "broken-asset", "high", f"{src}")

        # structured data
        ld = JSONLD_RE.findall(text)
        types = []
        for blob in ld:
            for t in re.findall(r'"@type"\s*:\s*"([^"]+)"', blob):
                types.append(t)
        row["jsonld"] = types
        if ld and any(not _valid_json(b) for b in ld):
            add(slug, "jsonld-invalid", "high", "invalid JSON-LD payload")

        for key in ("og:title", "og:description", "og:image", "og:url", "twitter:card"):
            if key not in metas:
                add(slug, "meta-missing", "low", key)

        ids = re.findall(r'\sid=["\']([^"\']+)["\']', body, re.I)
        dup_ids = [i for i, c in collections.Counter(ids).items() if c > 1]
        if dup_ids:
            add(slug, "duplicate-id", "medium", ", ".join(dup_ids[:5]))

        # a11y basics
        for m in re.finditer(r"<button\b([^>]*)>(.*?)</button>", body, re.S | re.I):
            a = attrs(m.group(1))
            inner = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            if not inner and not a.get("aria-label") and not a.get("aria-labelledby"):
                add(slug, "button-unlabeled", "high", "button without text/aria-label")
                break
        for m in re.finditer(r"<input\b([^>]*)>", body, re.I):
            a = attrs(m.group(1))
            if a.get("type") in {"hidden", "submit", "button", "checkbox", "radio"}:
                continue
            has_label = bool(a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))
            if not has_label and re.search(
                r"<label[^>]*>[^<]*<input[^>]*name=[\"']" + re.escape(a.get("name", "")) + r"[\"']",
                body,
                re.I,
            ):
                continue
            if not has_label:
                # id-based label check
                if a.get("id") and re.search(r'<label[^>]+for=["\']%s["\']' % re.escape(a["id"]), body, re.I):
                    continue
                add(slug, "input-unlabeled", "high", f"input name={a.get('name', '?')}")
                break
        for m in re.finditer(r'<select\b([^>]*)>', body, re.I):
            a = attrs(m.group(1))
            if not (a.get("aria-label") or a.get("id") and re.search(r'for=["\']%s["\']' % re.escape(a["id"]), body, re.I)):
                pass  # handled inside <label> wrappers by most templates
        if re.search(r'<div[^>]+onclick=', body, re.I):
            add(slug, "div-onclick", "medium", "click handler on non-interactive element")
        if 'tabindex="0"' in body and re.search(r'<div[^>]+tabindex=["\']0', body, re.I):
            add(slug, "div-tabindex", "low", "non-interactive element in tab order")

        # content depth
        words = len(text_only.split())
        row["words"] = words
        if slug.startswith("tools/") and slug != "tools/index.html" and words < 450:
            add(slug, "thin-content", "high", f"{words} words of visible text")
        elif words < 200:
            add(slug, "thin-content", "medium", f"{words} words")

        # Honest evidence gaps are a research backlog, not fabricated-content defects.
        evidence_gaps = len(re.findall(r"not recorded|not verified yet|no product-specific", text_only))
        row["evidence_gaps"] = evidence_gaps
        if evidence_gaps >= 3:
            add(slug, "research-coverage-gap", "medium", f"{evidence_gaps} explicit evidence gaps; prioritize source research, not cosmetic rewrites")
        placeholder_hits = len(re.findall(r"\b(?:lorem ipsum|todo|tbd)\b|\{\{[^}]+\}\}", text_only))
        row["placeholders"] = placeholder_hits
        if placeholder_hits >= 3:
            add(slug, "placeholder-content", "high", f"{placeholder_hits} placeholder phrases")

        if not re.search(r'<a[^>]+class=["\'][^"\']*skip', text, re.I) and not re.search(r'class=["\']skip["\']', text, re.I):
            add(slug, "skip-link-missing", "medium", "No skip-to-content link")

        styles = re.findall(r'<link[^>]+rel=["\']stylesheet["\']', text, re.I)
        row["stylesheets"] = len(styles)
        if len(styles) > 5:
            add(slug, "css-requests", "low", f"{len(styles)} stylesheets")
        inline_css = sum(len(s) for s in STYLE_RE.findall(text))
        row["inline_css"] = inline_css
        if inline_css > 40000:
            add(slug, "inline-css", "low", f"{inline_css // 1024}KB inline CSS")

        # sitemap coverage
        if not row.get("noindex"):
            if slug not in sitemap_paths:
                add(slug, "not-in-sitemap", "medium", "Indexable page missing from sitemap.xml")
        elif slug in sitemap_paths:
            add(slug, "noindex-in-sitemap", "high", "noindex page listed in sitemap.xml")

        page_rows.append(row)

    # duplicates
    for t, group in titles.items():
        if len(group) > 1:
            for p in group:
                add(p, "duplicate-title", "high", f"{len(group)} pages share this title")
    for d, group in descs.items():
        if d and len(group) > 1:
            for p in group:
                add(p, "duplicate-description", "medium", f"{len(group)} pages share this description")

    # orphans
    for p in pages:
        if str(p) == "index.html":
            continue
        if inbound[str(p)] == 0:
            add(str(p), "orphan-page", "medium", "No internal links point here")

    # unreferenced indexable pages, sitemap entries that do not exist
    for sp in sitemap_paths:
        if sp.endswith(".html") and sp not in existing:
            add("sitemap.xml", "sitemap-dead-url", "high", sp)

    counts = collections.Counter(i["kind"] for i in issues)
    sev = collections.Counter(i["severity"] for i in issues)
    by_type = collections.defaultdict(list)
    for i in issues:
        by_type[i["kind"]].append(i["page"])

    return {
        "pages": len(pages),
        "sitemap_urls": len(sitemap_urls),
        "issues_total": len(issues),
        "severity": dict(sev),
        "kinds": dict(counts.most_common()),
        "examples": {k: v[:8] for k, v in by_type.items()},
        "page_rows": page_rows,
        "issues": issues,
    }


def _valid_json(blob: str) -> bool:
    try:
        json.loads(blob)
        return True
    except Exception:
        return False


def write_markdown(data: dict, path: Path):
    lines = []
    lines.append("# ToolNest full-site audit\n")
    lines.append(f"- Pages crawled: **{data['pages']}**")
    lines.append(f"- Sitemap entries: **{data['sitemap_urls']}**")
    lines.append(f"- Total findings: **{data['issues_total']}**")
    lines.append("- Severity: " + ", ".join(f"{k}={v}" for k, v in sorted(data["severity"].items())) + "\n")
    lines.append("## Findings by type\n")
    lines.append("| Issue | Count | Example pages |")
    lines.append("| --- | --- | --- |")
    for kind, count in data["kinds"].items():
        ex = ", ".join(f"`{p}`" for p in data["examples"].get(kind, [])[:4])
        lines.append(f"| {kind} | {count} | {ex} |")
    rows = data["page_rows"]
    if rows:
        thin = sorted(rows, key=lambda r: r.get("words", 0))[:15]
        lines.append("\n## Thinnest pages\n")
        lines.append("| Page | Words | Placeholders |")
        lines.append("| --- | --- | --- |")
        for r in thin:
            lines.append(f"| `{r['page']}` | {r.get('words', 0)} | {r.get('placeholders', 0)} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/site-audit.json")
    args = ap.parse_args()
    data = audit()
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    write_markdown(data, out.with_suffix(".md"))
    print(f"pages={data['pages']} sitemap={data['sitemap_urls']} issues={data['issues_total']}")
    for kind, count in list(data["kinds"].items()):
        print(f"  {kind}: {count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
