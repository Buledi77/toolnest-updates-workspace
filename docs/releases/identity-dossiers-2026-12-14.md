# Shared-route identity dossiers — repository checkpoint

Date: 2026-12-14 · local evidence only · no identity approvals

## Scope and findings

- All **58 shared-route groups / 116 source rows** have reproducible raw field comparisons.
- **853 public-source HTML pages** were scanned. Generated reports, dist, docs and dependency fixtures are excluded.
- All **58 profile HTML files exist**. Existence is not evidence that a profile represents both source records correctly.
- Name comparison identifies one different-name group (`keap`); matching names in the other groups do not prove product identity.
- No source row, review status, route, redirect or canonical was changed.
- The complete dossier JSON is a generated local output, not a public artifact or an approved research dataset.

## First bounded review batch

| Route group | Raw differing top-level fields | Inbound anchor pages | Current disposition |
|---|---:|---:|---|
| `keap` | 28 | 3 | Retain separate; external evidence pending |
| `activecampaign` | 27 | 104 | Retain separate; external evidence pending |
| `amplitude` | 27 | 29 | Retain separate; external evidence pending |
| `asana` | 27 | 37 | Retain separate; external evidence pending |
| `beehiiv` | 28 | 93 | Retain separate; external evidence pending |
| `brevo` | 27 | 17 | Retain separate; external evidence pending |
| `canva` | 27 | 29 | Retain separate; external evidence pending |
| `chatgpt` | 27 | 15 | Retain separate; external evidence pending |
| `circle` | 27 | 25 | Retain separate; external evidence pending |
| `claude` | 27 | 14 | Retain separate; external evidence pending |

A raw difference includes absent fields, null values, different types and schema-only differences. It is **not automatically a factual conflict**. For example, Keap versus Keap (formerly Infusionsoft) is a naming difference requiring evidence; it is not a proven separate-product finding.

## Reproduce and inspect

```sh
python scripts/build_identity_dossiers.py --limit 58
python -m pytest -q tests/test_catalogue_verification.py tests/test_identity_review_batch.py tests/test_identity_dossiers.py
```

Output: `reports/verification/identity-dossiers.json` (generated, ignored). Every group includes exact differing source values with presence flags, stable record/source keys, source hashes, recorded canonical/robots values, sitemap locations and exact same-site anchor references. The input manifest binds the output to catalogue, registry, scanned HTML and sitemap content.

Registry digest: `d3b01fd55e1319ca33506ce11c2017c1199d2fd8e88ae3d88ebe34a4f66b99dc`.
Catalogue digest: `e22596a7e02e98d93f2ca953387ae9cf3f9a9b9a92fa81f56a0cf006269856d0`.

The dossier builder fails closed on duplicate identities, source membership changes or source content drift. It does not rely on source row positions for joins. Base-tag documents are explicitly excluded from inbound URL resolution rather than guessed.

## Evidence and acceptance

- Targeted identity/verification tests: **59 passed**.
- Full suite: **614 passed + 11 subtests**, 48.79 seconds.
- Runtime validator: **853 HTML / 552 JavaScript blocks and files / 2,439 JSON islands / 199 Python sources; 0 errors**.
- `git diff --check`: pass.
- Hosted CI remains unvalidated: the last observed GitHub check annotation reported an account billing lock before jobs started. No billing setting was changed.

## Explicit limits and next gate

No external product websites were fetched for this checkpoint. Network access in this workspace is restricted to development/package hosts, so independent official-site collection remains pending. Do not replace that step with remembered or inferred claims.

HTML anchor impact is only part of migration analysis: JavaScript navigation, JSON consumers, redirect configuration, live analytics, inbound external links and live search indexing require separate checks. Canonical and robots strings are observations, not a live indexability verdict.

Before any merge: obtain dated official identity/ownership evidence, reconcile contradictory fields, independently review the proposed entity mapping, inventory runtime consumers, approve canonical/redirect behavior, and prepare a reversible migration. Until then all 116 records remain separate.

No production deploy, identity merge, new verified claim, authenticated review or live database update was performed.
