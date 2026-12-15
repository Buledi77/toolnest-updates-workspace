# ToolNest workspace — design specification, slice 01

Date: 2026-12-14. Working prototype: `/ui/index.html` via `scripts/preview_design.py`.

## Direction: a working field guide

Retain ToolNest's green identity but replace the generic centred marketing funnel with an editorial research workspace. Deep forest navigation, warm paper surfaces, a restrained pale-lime selection accent, serif section headings and a compact sans-serif interface create a deliberate visual hierarchy. No generated decorative imagery, gradients, fake charts, testimonials, star ratings or invented activity feed.

This is a custom implementation by an AI coding agent, not a claim of human-only design provenance. No image generation service, external font request or template package is used.

## Tokens

| Role | Token / value | Purpose |
|---|---|---|
| Canvas | `--paper: #f6f5ef` | Low-noise reading surface |
| Body ink | `--ink: #202c27` | Main reading contrast |
| Secondary ink | `--muted: #616b65` | Supporting context, not disabled controls |
| Navigation | `--rail: #183c30` | Stable workspace anchor |
| Action | `--green: #254c3d` | Primary actions |
| Selection | `--lime: #d9e6b4` | Active destination, not verification status |
| Divider | `--line: #dcded5` | Row/section structure without floating-card clutter |
| Editorial type | Georgia / Times New Roman | Headings, no external font dependency |
| Interface type | Local system sans stack | Controls and dense research data |

Spacing follows 4/8px increments with optical exceptions. Corners are mostly 3–7px, not oversized pills. Focus rings are explicit; browser-native dialogs handle modal focus and Escape. Motion is not essential to understanding the interface.

## Components implemented

- Persistent desktop research navigation; horizontally scrollable compact mobile navigation.
- Clear design-preview marker and link back to the current directory.
- Search with visible submit action; query also updates live without network AI calls.
- Real category and recorded-label facets, alphabetical sorting, reset and result count.
- Desktop research table with semantic headings; mobile record layout without a horizontally overflowing document.
- Source-aware record inspector with shared-route warning and existing-profile link.
- Star shortlist with pressed-state labels; in-memory only, resets on reload.
- URL-restored filters/pagination with explicit zero-result recovery.
- Data-error state with retry; no placeholder products substituted.

## UX decisions and limits

Alphabetical order is deterministic and commercially neutral in this prototype. It is not a new relevance algorithm. Category strings are not silently collapsed into a new taxonomy. Record initials are typographic markers, not fabricated vendor logos. An existing profile link may represent a shared route, which is explicitly disclosed.

The shortlist is not a completed comparison workbench. Navigation to decision/compare/stack connects to existing pages and is labelled as such in the footer; these page families have not yet been redesigned.

Imported descriptions and raw labels may contain historical/incomplete assertions; the inspector discloses this. The prototype does not publish new prices, certify vendors or imply hands-on testing.

## Validation required for promotion

Browser flows cover real counts, separate duplicated-route rows, query restoration, category filtering, zero results, invalid URL state, pagination, keyboard-open/close inspector, shortlist removal/reset, fetch-failure recovery and unsafe text/URL handling. Screenshots at 390px and 1440px are local review artifacts, not usability-study results.

Still required: real user task tests, manual screen-reader review, contrast audit across all interactive states, additional viewport/browser coverage and measured performance. Automated tests do not establish WCAG conformance or the absence of UX issues.

## Next design slices

1. Research dossier/profile: evidence beside each decision-relevant field, not a universal green badge.
2. Comparison: buyer criteria, precise billing context and explicit unknowns.
3. Decision workspace: explainable requirements and trade-off controls using validated data.

Only then consolidate shared primitives and migrate approved public routes in small batches. No blanket identical templates across the catalogue, editorial guides and tools.
