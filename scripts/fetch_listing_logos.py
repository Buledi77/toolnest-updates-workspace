#!/usr/bin/env python3
"""Resolve official domains for listing-only tools and download their site icons.

Only exact brand-name matches are accepted; icons smaller than 48px or the
generic placeholder globe are rejected. Provenance is written to
data/logos/listing-logo-sources.json so every logo can be audited.
"""
from __future__ import annotations
import io, json, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "tools-v1.json"
LOGOS = ROOT / "assets" / "logos"
SOURCES = ROOT / "data" / "logos" / "listing-logo-sources.json"
UA = {"User-Agent": "Mozilla/5.0 ToolNest logo audit"}

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("&", "and"))

def get(url: str, timeout=15) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()

def resolve_domain(name: str) -> str | None:
    variants = [name] + [re.sub(r"\s+(ai|crm|app|hq|io)$", "", name, flags=re.I)]
    for q in dict.fromkeys(v for v in variants if v):
        try:
            rows = json.loads(get("https://autocomplete.clearbit.com/v1/companies/suggest?query=" + urllib.parse.quote(q)))
        except Exception:
            continue
        for row in rows:
            if norm(row.get("name", "")) in {norm(name), norm(q)}:
                return row["domain"]
    return None

def fetch_icon(domain: str) -> Image.Image | None:
    for url in (f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
                f"https://icons.duckduckgo.com/ip3/{domain}.ico"):
        try:
            img = Image.open(io.BytesIO(get(url))).convert("RGBA")
        except Exception:
            continue
        if min(img.size) >= 48 and len(set(img.resize((16, 16)).getdata())) > 3:
            return img
    return None

def work(row: dict):
    slug, name = row["slug"], row["name"]
    domain = resolve_domain(name)
    if not domain:
        return slug, None, "no exact domain match"
    img = fetch_icon(domain)
    if not img:
        return slug, domain, "no usable icon"
    img.thumbnail((128, 128))
    img.save(LOGOS / f"{slug}.png", optimize=True)
    return slug, domain, "ok"

def main():
    rows = json.loads(CATALOG.read_text(encoding="utf-8"))
    todo = [r for r in rows if r.get("slug") and not r.get("id")
            and not (r.get("logo") and (ROOT / r["logo"].lstrip("/")).is_file())]
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(work, todo))
    sources = json.loads(SOURCES.read_text()) if SOURCES.is_file() else {}
    for slug, domain, status in results:
        sources[slug] = {"domain": domain, "status": status, "method": "exact-name domain match + site favicon"}
    by_slug = {s: st for s, _, st in results}
    for r in rows:
        if by_slug.get(r.get("slug")) == "ok":
            r["logo"] = f"/assets/logos/{r['slug']}.png"
    SOURCES.parent.mkdir(parents=True, exist_ok=True)
    SOURCES.write_text(json.dumps(dict(sorted(sources.items())), indent=2) + "\n", encoding="utf-8")
    CATALOG.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok = sum(st == "ok" for _, _, st in results)
    print(f"logos added: {ok}/{len(todo)}")

if __name__ == "__main__":
    main()
