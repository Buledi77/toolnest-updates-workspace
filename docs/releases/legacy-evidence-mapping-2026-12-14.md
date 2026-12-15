# Legacy evidence mapping audit

Checkpoint: 2026-12-14 · repository-only · no factual approvals

## Delivered

`audit_legacy_evidence_mapping.py` checks legacy claims against active stable-ID records, exact field-path mapping hints, source references, dates, expiry, supporting excerpts and source URL structure. It writes a reproducible local report without modifying the ledger or registry. Existing `verified` labels are retained as historical metadata, never treated as new independent editorial approval.

Engineering delivered deterministic joins, duplicate-ID rejection, invalid-reference handling and CI policy tests. Research/editorial receives an actual-data issue inventory. No independent reviewer, authenticated identity, official-site research or source truth assessment is implied.

## Observed counts

| Metric | Count |
|---|---:|
| Legacy claims inspected | 484 |
| Source records inspected | 162 |
| Active explicit-ID join candidates | 424 |
| Claims without an active exact explicit-ID join | 60 |
| Exact field-path mapping candidates (not approvals) | 474 |
| Unresolved field paths | 10 |
| Claims missing supporting excerpts | 96 |
| Claims at/past their recorded reverification date | 6 |
| Claims with statuses other than legacy verified/verified_official | 100 |
| New approved mappings | 0 |

Issue counts overlap and must not be added into a total. All 484 claims still require independent editorial mapping review. URL/date checks are structural, not proof that sources are official, reachable or accurate. A claim without a current explicit-ID match is not automatically an orphan or false claim.

## Identity exceptions: 60 claims

| Recorded tool ID | Claims | Repository observation / required action |
|---|---:|---|
| `convertkit` | 8 | Only `legacy:convertkit` found; no legacy-to-primary promotion without identity review. |
| `klaviyo` | 8 | Only `legacy:klaviyo` found; retain claims separately pending review. |
| `moz-pro` | 3 | `primary:mozpro` exists; differing key is an alias candidate, not an approved join. |
| `phantombuster` | 8 | No matching key/name substring found in registry; investigate historical source ownership. |
| `salesforce` | 8 | `legacy:salesforce` and `primary:salesforce-smb` exist; brand/product scope needs evidence. |
| `screaming-frog` | 1 | `primary:screamingfrog` and legacy log-analyser record exist; do not conflate separate products. |
| `textmagic` | 8 | No matching key/name substring found; retain evidence pending investigation. |
| `wishpond` | 8 | No matching key/name substring found; retain evidence pending investigation. |
| `zohocrm` | 8 | `legacy:zoho-crm` exists; spelling alone is not an approved mapping. |

These observations are repository lookups, not external product-identity findings. Exact-ID-only joining intentionally prevents accidental inheritance through similar slugs or names.

## Reverification queue

Recorded deadlines are at or before 2026-12-14 for:

- `hostinger-billing-context`
- `hostinger-builder-features`
- `hostinger-capabilities`
- `hostinger-plan-examples`
- `moz-pro-ai-visibility`
- `semrush-workflow-coverage`

Five already have legacy `needs_review`; `moz-pro-ai-visibility` retains legacy `verified`. This audit does not rewrite that status or imply consumers have all been migrated to this new queue. Public consumers require their own freshness enforcement tests.

## Unresolved field-path decisions

The ten paths are `factual_profile.avatar_iv`, `factual_profile.cancellation`, `factual_profile.credit_rates`, `factual_profile.duration_caps`, `factual_profile.language_coverage`, `factual_profile.plan_credit_rules`, `factual_profile.pro_tiers`, `factual_profile.credit_rollover`, `factual_profile.scorm`, and `editorial.free_trial_and_free_account`.

Do not map by keyword alone. Several combine features, limits, pricing or editorial interpretation and may require claim splitting with preserved lineage. Field hints in the auditor are proposals, not evidence that a claim covers the whole destination field.

Three source records have no current claim reference: `replit-pricing`, `v0-pricing`, `windsurf-pricing`. They were retained, not deleted. They may have historical significance not established by this report.

## Reproduce

```sh
python scripts/audit_legacy_evidence_mapping.py --as-of 2026-12-14
python -m pytest -q tests/test_legacy_evidence_mapping.py
```

Generated output: `reports/verification/legacy-evidence-mapping.json` (ignored and excluded from public build). It records registry/ledger digests, candidate record IDs, claim digests, source metadata, issue reasons and explicit `may_promote_verification: false` for every claim.

## Validation

- New targeted tests: **19 passed**.
- Full local suite: **633 passed + 11 subtests**, 48.19 seconds. The test count coincidentally equals the catalogue row count; these are unrelated metrics.
- Runtime validator: **853 HTML, 552 JavaScript blocks/files, 2,439 JSON islands, 200 Python sources; zero errors**.
- `git diff --check`: pass.
- CI workflow extended to run the new policy tests. Hosted execution remains unverified; the last observed run was blocked by a GitHub billing lock before jobs started.

## Next gate and boundaries

Prioritize the six expired claims and nine identity-exception keys. Collect dated exact official sources and excerpts, preserve contradictions, and obtain accountable independent review before any entity mapping or public verification upgrade. External official-site collection remains blocked by this workspace's outbound-host restrictions; no research is fabricated to fill the gap.

No ledger/catalogue/registry mutation, merge, public badge change, live database update or production deployment occurred. This checkpoint and the preceding identity dossier changes remain local until separately committed/pushed.
