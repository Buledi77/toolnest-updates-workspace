# Architecture / design / UI / UX — workspace slice 01

Local checkpoint: 2026-12-14. New substantial-redesign direction requested by owner. Production promotion remains gated.

## Delivered, not just proposed

A new working software-research discovery workspace lives in `ui/`, separate from the production HTML and its existing CSS cascade. It uses the actual public catalogue, not mock product cards. The preview is running on port 8010, with `/` opening the new workspace and existing public links served from the built artifact.

The custom interface uses forest-green workspace navigation, warm paper surfaces, editorial typography, a research table on desktop and record layouts on mobile. No generated decorative images, template framework, external fonts, invented prices, ratings or fake verification activity were added. This implementation is AI-assisted; it is not claimed to be human-only work.

### Working journeys

- Search recorded names/categories/descriptions with explicit result counts.
- Filter by actual category and recorded source label; sort alphabetically.
- Preserve search/filter/order/page state in the URL and recover invalid values.
- Inspect a source record, its imported description/label and shared-route warning.
- Open the existing profile or recorded HTTPS website.
- Save/remove record-specific shortlist entries, in memory until reload.
- Paginate, clear zero results, recover a catalogue request failure without fake data.
- Use keyboard activation and native-dialog Escape/focus restoration.

All 633 listing records remain separate. Counts are not claims of 633 approved unique products. The public evidence sidecar is not exposed. Raw imported labels remain recorded labels, not new verification approvals.

## Architecture and design deliverables

- `docs/architecture/WORKSPACE-ARCHITECTURE-V3.md`: target boundaries, source/publishing/UI/admin contracts, distinct page families, ADRs, roles, staged migration and acceptance gates.
- `docs/design/WORKSPACE-DESIGN-SYSTEM-V3.md`: visual direction, tokens, components, state coverage, responsive behavior and next page-family slices.
- `scripts/preview_design.py`: local server exposing only the isolated UI and built public artifact, without repository-directory listings or source-root fallback.

The target architecture separates source identity, claims, editorial review, versioned read projections, buyer experience and authenticated write services. This slice implements the isolated experience and its temporary adapter; it does not pretend that approved read APIs, entity mappings or RBAC services already exist.

## Reproduce

```sh
python scripts/build_decision_engine_data.py
python scripts/build_public_artifact.py
python scripts/preview_design.py --port 8010
```

Open the live preview root `/`. The server binds `0.0.0.0` and the browser uses same-origin relative URLs, not sandbox localhost addresses. No analytics is included in the prototype. Following links into existing pages is outside that prototype-specific privacy scope.

## QA evidence

- New workspace browser tests: **8 passed**.
- New architecture/isolation checks: **4 passed**.
- Full suite including previous work: **668 passed + 11 subtests**, 49.21 seconds.
- Existing production runtime validator: **853 HTML / 554 JavaScript blocks and files / 2,439 JSON islands / 201 Python sources; 0 errors**.
- Prototype JavaScript parses in its own Node check; prototype browser flows run separately from the production-source validator.
- Screenshots inspected at **390px and 1440px**; no document-level overflow or page errors in those automated viewport checks. An initial mobile overflow was fixed before this checkpoint.
- Fresh public artifact build: pass. `dist/ui` absent: **preview isolation pass**.
- `ui/` excluded from Vercel input upload and CI paths/tests extended.
- `git diff --check`: pass.

Screenshots: `reports/design/workspace-390.png` and `reports/design/workspace-1440.png` (generated local outputs, not public artifacts).

## Deliberately not complete

This is not a completed site-wide redesign. Profile, comparison, decision, stack and editorial page families still need distinct implementations; prototype navigation currently connects to existing versions. No production routes were replaced en masse. Framework/backend migration, authenticated operations, independent research, real user studies, manual screen-reader review, full contrast/performance audit and all-route smoke on the eventual promoted design remain pending.

Legacy taxonomy and descriptions are visibly inconsistent. Do not hide this by inventing missing content or merging entities without evidence. The architecture specifies the reviewed projection/migration gate required before public promotion.

## Release / git boundary

No commit, push, PR merge or production deployment was performed for this redesign checkpoint. Prior uncommitted calculation-trace work is preserved. These new files and CI/config edits remain local for review. The last observed hosted Actions jobs were blocked by the repository account's billing issue, not validated as passing.

Next implementation slices: evidence-first product dossier and criteria-driven comparison workbench, followed by shared-component consolidation and staged migration. No guarantee of WCAG conformance, independent product verification or superiority over competitors is made.
