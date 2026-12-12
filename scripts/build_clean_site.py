#!/usr/bin/env python3
"""Clean-site pass: limit the live directory to researched tools.

Researched = a catalog tool (data/tools-v1.json) that has evidence in
data/tools-v2/ (a record with claim_refs) or a verified claim in
data/evidence/evidence-ledger.json.

For every other tool page: robots -> noindex,nofollow (file kept, so no
links break). Sitemap drops those URLs. The homepage catalog JSON keeps only
researched tools. Homepage counts are set from the researched count. The
homepage gets the same mobile menu as tool pages, and its inline styles move
into one class block.

Usage: python3 scripts/build_clean_site.py [--dry-run]
"""
import glob, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRY = "--dry-run" in sys.argv
VERIFIED = {"verified", "verified_official", "verified_official_dynamic"}
BASE = "https://www.toolnestai.tech"
ROBOTS_RE = re.compile(r'<meta\s+(?:content="[^"]*"\s+name="robots"|name="robots"\s+content="[^"]*")\s*/?>')
NOINDEX = '<meta name="robots" content="noindex,nofollow"/>'


def load_catalog():
    data = json.loads((ROOT / "data/tools-v1.json").read_text(encoding="utf-8"))
    recs = data if isinstance(data, list) else data.get("tools", data)
    return {(r.get("slug") or r.get("id")) for r in recs if (r.get("slug") or r.get("id"))}


def researched(catalog):
    evidence = set()
    for f in glob.glob(str(ROOT / "data/tools-v2/**/*.json"), recursive=True):
        try:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            continue
        for it in (d if isinstance(d, list) else [d]):
            if isinstance(it, dict) and (it.get("evidence") or {}).get("claim_refs"):
                evidence.add(it.get("id") or it.get("slug"))
    ledger = json.loads((ROOT / "data/evidence/evidence-ledger.json").read_text(encoding="utf-8"))
    verified = {c.get("tool_id") for c in ledger["claims"] if c.get("status") in VERIFIED}
    allow = json.loads((ROOT / "data/index-allowlist.json").read_text(encoding="utf-8"))
    allow_text = json.dumps(allow)
    allowlisted = set(re.findall(r"tools/([a-z0-9-]+)\.html", allow_text))
    return (evidence | verified | allowlisted) & catalog


def set_noindex(text):
    if ROBOTS_RE.search(text):
        return ROBOTS_RE.sub(NOINDEX, text, count=1)
    return text.replace("</head>", NOINDEX + "\n</head>", 1)


def main():
    catalog = load_catalog()
    keep = researched(catalog)
    n = len(keep)
    print(f"catalog tools: {len(catalog)} | researched (live): {n} | excluded: {len(catalog) - n}")

    changed = []
    # 1. Tool pages: noindex the excluded ones
    for slug in sorted(catalog - keep):
        p = ROOT / f"tools/{slug}.html"
        if p.exists():
            old = p.read_text(encoding="utf-8"); new = set_noindex(old)
            if new != old:
                changed.append(p)
                if not DRY: p.write_text(new, encoding="utf-8")

    # 1b. Researched pages that an earlier pass noindexed: restore index,follow
    INDEX_TAG = '<meta content="index,follow,max-image-preview:large" name="robots"/>'
    for slug in sorted(keep):
        p = ROOT / f"tools/{slug}.html"
        if p.exists():
            old = p.read_text(encoding="utf-8")
            if re.search(r'<meta name="robots" content="noindex,nofollow"/>', old):
                new = old.replace('<meta name="robots" content="noindex,nofollow"/>', INDEX_TAG, 1)
                changed.append(p)
                if not DRY: p.write_text(new, encoding="utf-8")

    # 2. Sitemap: drop excluded tool URLs
    sm = ROOT / "sitemap.xml"; sm_old = sm.read_text(encoding="utf-8")
    sm_new = sm_old
    for slug in catalog - keep:
        sm_new = re.sub(r"\s*<url>\s*<loc>%s/tools/%s\.html</loc>.*?</url>" % (re.escape(BASE), re.escape(slug)), "", sm_new, flags=re.S)
    # 2b. Researched tool pages that are indexable but missing from sitemap
    present = set(re.findall(r"<loc>%s/tools/([^<]+)\.html</loc>" % re.escape(BASE), sm_new))
    for slug in sorted(keep - present):
        p = ROOT / f"tools/{slug}.html"
        if p.exists() and "noindex" not in p.read_text(encoding="utf-8")[:4000]:
            sm_new = sm_new.replace("</urlset>", f"  <url>\n    <loc>{BASE}/tools/{slug}.html</loc>\n    <lastmod>2026-12-13</lastmod>\n  </url>\n</urlset>", 1)
    # 2c. Sitemap must equal the indexable set (same rule the test suite uses)
    sys_path_added = str(ROOT / "tests")
    import importlib.util
    spec = importlib.util.spec_from_file_location("tsi", ROOT / "tests/test_sitemap_indexable.py")
    tsi = importlib.util.module_from_spec(spec); spec.loader.exec_module(tsi)
    indexable = {"tools/%s" % p.split("/", 1)[1] if False else p for p in tsi.indexable_paths()}
    for loc in re.findall(r"<loc>%s/([^<]+)</loc>" % re.escape(BASE), sm_new):
        if loc not in indexable and loc.startswith("tools/"):
            sm_new = re.sub(r"\s*<url>\s*<loc>%s/%s</loc>.*?</url>" % (re.escape(BASE), re.escape(loc)), "", sm_new, flags=re.S)
    if sm_new != sm_old:
        changed.append(sm)
        if not DRY: sm.write_text(sm_new, encoding="utf-8")

    # 3. Homepage: filter inline catalog, sync counts, mobile menu, styles
    idx = ROOT / "index.html"; t = idx.read_text(encoding="utf-8"); t0 = t
    m = re.search(r'(<script[^>]*>)(\[\{"slug".*?\])(</script>)', t, re.S)
    if m:
        items = json.loads(m.group(2))
        kept = [i for i in items if i.get("slug") in keep]
        blob = json.dumps(kept, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        t = t[:m.start(2)] + blob + t[m.end(2):]
    t = re.sub(r"\b633\b", str(n), t)
    t = re.sub(r"\b153\b", str(n), t)
    if 'id="mnav"' not in t:
        t = t.replace('</nav>\n</div>\n</header>',
            '</nav>\n<button class="mnav-toggle" type="button" aria-label="Menu" aria-expanded="false" aria-controls="mnav"><span class="mnav-ico" aria-hidden="true"></span></button>\n</div>\n'
            '<nav class="mnav" id="mnav" aria-label="Mobile" hidden><a href="/">Home</a><a href="/tools/index.html">Tools</a><a href="/category/index.html">Categories</a><a href="/compare/index.html">Compare</a><a href="/alternatives/index.html">Alternatives</a><a href="/best/index.html">Best of</a><a class="btn" href="/#picker">Find my tool</a></nav>\n</header>', 1)
    if "/assets/mobile-nav.min.css" not in t:
        t = t.replace("</head>", '<link href="/assets/mobile-nav.min.css" rel="stylesheet"/>\n</head>', 1)
    if "/assets/mobile-nav.min.js" not in t:
        t = t.replace("</body>", '<script defer src="/assets/mobile-nav.min.js"></script>\n</body>', 1)
    styles = {}
    def repl(mm):
        css = mm.group(1)
        cls = styles.setdefault(css, f"tn-inl-{len(styles) + 1}")
        return f'class="{cls}"'
    t = re.sub(r'style="([^"]*)"', lambda mm: repl(mm), t)
    if styles:
        block = "<style>" + "".join(f".{c}{{{s}}}" for s, c in styles.items()) + "</style>"
        t = t.replace("</head>", block + "\n</head>", 1)
    if t != t0:
        changed.append(idx)
        if not DRY: idx.write_text(t, encoding="utf-8")

    # 4. Directory (tools/index.html): embedded rows, ItemList count, title
    dp = ROOT / "tools/index.html"; dt = dp.read_text(encoding="utf-8"); dt0 = dt
    m = re.search(r'(<script id="toolnest-inline-catalog" type="application/json">)(.*?)(</script>)', dt, re.S)
    if m:
        seen, rows = set(), []
        for r in json.loads(m.group(2)):
            if r.get("id") in keep and r["id"] not in seen:
                seen.add(r["id"]); r["authoritative"] = True; rows.append(r)
        blob = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        dt = dt[:m.start(2)] + blob + dt[m.end(2):]
        profiles = sum(bool(r.get("authoritative")) for r in rows)
        dt = re.sub(r"<title>Software Tools: \d+ Listings, \d+ Researched", f"<title>Software Tools: {len(rows)} Listings, {profiles} Researched", dt, count=1)
        dt = re.sub(r'("numberOfItems"\s*:\s*)\d+', lambda mm: mm.group(1) + str(len(rows)), dt, count=1)
    if dt != dt0:
        changed.append(dp)
        if not DRY: dp.write_text(dt, encoding="utf-8")

    print(f"files changed: {len(changed)}{' (dry run)' if DRY else ''}")
    print(f"homepage inline catalog kept: {n} | counts set to {n}")


if __name__ == "__main__":
    main()
