# Logo provenance

Where replaced or unresolved tool logos come from, so brand accuracy can be re-audited.

Rule: a logo may only come from the vendor's own domain (its declared favicon, web-app manifest icon or
vendor-declared Organization `logo`). Never from image searches, screenshots, or a redrawn or approximated mark.
Files keep their existing paths (`/assets/logos/<id>.png`), so the catalog, `data/tools/*.json` and every page that
references them pick up the change without any HTML edits.

## Replaced on 2026-11-27 (generated single-letter placeholder tiles -> official marks)

The previous files were generated letter tiles (commits `0bede64`, `57585a3`, `3c38e37`).

| Tool | File | Official source | Processing |
|---|---|---|---|
| Cursor | `assets/logos/cursor.png` | https://cursor.com/marketing-static/favicon.svg (declared as `<link rel="icon" type="image/svg+xml">` on https://cursor.com/) | SVG rasterized to 128x128 PNG, transparent background |
| Ideogram | `assets/logos/ideogram.png` | https://ideogram.ai/favicon.svg?v=new-brand-20261020 (declared `<link rel="icon">` on https://ideogram.ai/). Same mark as the Organization `logo` in its JSON-LD: https://storage.googleapis.com/ideogram-static/website/images/fd1c0ced12b70513.png | SVG rasterized to 128x128 PNG |
| Bolt.new | `assets/logos/bolt.png` | https://bolt.new/static/pwa-icon-512.png (icon from the web-app manifest linked on https://bolt.new/) | 512x512 PNG resampled to 128x128 (Lanczos) |
| Lovable | `assets/logos/lovable.png` | https://lovable.dev/favicon.svg. The homepage answered 403 to automated requests, so the icon was taken from the conventional path on the same origin; it matches https://lovable.dev/apple-touch-icon.png | SVG rasterized to 128x128 PNG |
| HeyGen | `assets/logos/heygen.png` | https://www.heygen.com/favicon.ico (declared `<link rel="icon">` on https://www.heygen.com/), 48x48 frame | Native 48x48 frame, **not upscaled**. It is the largest official square asset found; the site publishes no apple-touch-icon or SVG |

SVG sources were rasterized in a browser canvas from an inert data-URL image (no script or external loading), after
checking they contain no `<script>`, `foreignObject`, event handlers or external references.

## Intentional initials fallback

| Tool | File | Status |
|---|---|---|
| GitHub Copilot | No verified standalone product mark | The generated placeholder is no longer rendered; tool cards and profile pages use “GC” initials instead. |

GitHub's brand guidelines (https://brand.github.com/foundations/logo) state: "Beginning in 2025, GitHub Copilot no
longer has a standalone logo that heros the Copilot icon." Copilot is branded through GitHub product lockups, and
https://github.com/features/copilot publishes only the GitHub (Octocat) mark as its favicon and app icons, which is
another product's mark. The existing generated placeholder is retained as an unused asset, not shown as a vendor logo.

## Spot-checked against the vendor's own icons on 2026-11-27 (visual comparison, no change needed)

These looked like they might be the wrong mark, so each was compared with what the vendor publishes.

| Tool | Result |
|---|---|
| Semrush | `semrush.png` shows the same purple-comet mark on a dark tile as the apple-touch and manifest icons published at https://www.semrush.com/. Correct. |
| n8n | `n8n.png` is the favicon published at https://n8n.io/favicon.ico (a small pink glyph). Correct but small; a larger official icon exists at https://n8n.io/apple-touch-icon.png (180x180) if a sharper mark is wanted. |
| Adobe Express | `adobeexpress.png` is the Adobe corporate mark, the same icon https://www.adobe.com/apple-touch-icon.png serves for the Express page. The page declares no Express-specific icon, so none could be verified. An Express-specific mark would have to come from Adobe's brand resources. |
| Freshdesk | `freshdesk.png` is the Freshworks corporate mark, the same as the apple-touch icon on https://www.freshworks.com/freshdesk/ (Freshdesk's official page). No Freshdesk-specific icon is published there. |
| QuillBot | https://quillbot.com answers 403 to automated requests, so its icon could not be verified. Left unchanged. |

## Known limitations (not changed here)

- Eleven logos are low resolution (48-64 px, shown up to 88 px): asana, chatgpt, grammarly, hemingway, hostinger,
  n8n, quillbot, replyio, surferseo, systeme, todoist. They are square and undistorted, only soft.
- The existing logo audit (`scripts/qa_logo_audit.py`) checks that a file exists and is a valid PNG/SVG. It cannot tell
  whether the artwork is the right brand, which is how generated placeholders previously passed it.

## Directory coverage checked on 2026-12-02

- 152 of 153 researched tools have valid logo assets. GitHub Copilot intentionally uses a “GC” initials fallback
  because no standalone product mark is published. Profile pages are checked for a rendered logo or this fallback.
- 611 of 633 directory entries have a logo asset. The other 22 are two GitHub Copilot catalog entries, which use “GC”
  because no standalone product mark is published, and 20 legacy listings without a verified vendor domain. Those
  legacy entries use initials rather than an invented brand mark: aider, byword, chronicle, cognitiveseo, flux-ai,
  grafana, gsc-guardian, hailuo-ai, indexmenow, looker-studio, omega-indexer, outranking, phind, render,
  seo-powersuite, seoptimer, speedyindex, stackpath, wingman, and xovi.
- Bolt's profile now uses its existing official local logo instead of a text-only initials tile.
