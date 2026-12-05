#!/usr/bin/env python3
"""Bundle per-page local stylesheets into one request without changing cascade.

Pages load site.min.css plus two to four component stylesheets in slightly
different orders. For every distinct order this script writes one combined file
under assets/bundles/ (content concatenated in that exact order) and replaces
those link tags with a single link to it. site.min.css and the font stylesheet
stay where they are, so the rendered cascade is unchanged.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUNDLE_DIR = ROOT / "assets" / "bundles"
KEEP = {"/assets/site.min.css"}

LINK_RE = re.compile(r'<link\b[^>]*rel="stylesheet"[^>]*>', re.I)
HREF_RE = re.compile(r'href="([^"]+)"')


def main() -> int:
    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    bundles: dict[tuple[str, ...], str] = {}
    written: dict[str, Path] = {}
    pages = 0
    removed = 0

    for page in sorted(ROOT.rglob("*.html")):
        if ".git" in page.parts:
            continue
        content = page.read_text(encoding="utf-8")
        tags = list(LINK_RE.finditer(content))
        local = []
        for tag in tags:
            href = HREF_RE.search(tag.group(0))
            if not href:
                continue
            url = href.group(1)
            if url.startswith("/assets/") and url.endswith(".css") and url not in KEEP:
                local.append(url)
        if len(local) < 2:
            continue
        order = tuple(local)
        bundle_url = bundles.get(order)
        if bundle_url is None:
            digest = hashlib.sha1("|".join(order).encode()).hexdigest()[:10]
            bundle_url = f"/assets/bundles/tn-{digest}.css"
            target = ROOT / bundle_url.lstrip("/")
            parts = []
            for url in order:
                source = ROOT / url.lstrip("/")
                parts.append(f"/* {url} */\n" + source.read_text(encoding="utf-8"))
            target.write_text("\n".join(parts), encoding="utf-8")
            bundles[order] = bundle_url
            written[bundle_url] = target

        new = content
        inserted = False
        for url in order:
            for tag in list(LINK_RE.finditer(new)):
                href = HREF_RE.search(tag.group(0))
                if href and href.group(1) == url:
                    if not inserted:
                        new = new[: tag.start()] + (
                            '<link rel="stylesheet" href="' + bundle_url + '">'
                        ) + new[tag.end():]
                        inserted = True
                    else:
                        new = new[: tag.start()] + new[tag.end():]
                        removed += 1
                    break
        if new != content:
            page.write_text(new, encoding="utf-8")
            pages += 1

    print(f"pages bundled: {pages}")
    print(f"distinct bundles: {len(written)}")
    print(f"stylesheet tags removed: {removed}")
    for url, path in written.items():
        kb = path.stat().st_size / 1024
        print(f"  {url}  {kb:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
