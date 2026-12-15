# Catalogue identity and verification foundation

Checkpoint: 2026-12-14 · local only · not deployed

## Delivered

A non-destructive operations sidecar now assigns deterministic UUID5 record IDs to all 633 catalogue rows. The public source catalogue is unchanged. IDs are keyed by `primary:<explicit-id>` or `legacy:<slug>`; route overlap does not merge records or transfer evidence approval. These IDs survive row reordering and primary-record route changes. Legacy slug renames need an explicit future identity migration; they are not silently treated as the same product.

The sidecar contains 575 route groups, including 58 shared-route groups awaiting human identity decisions. This is **not** a count of independently verified distinct products. Missing source rows are retained, not declared discontinued.

Twenty required research fields and a separate optional hands-on field have independent review states. Missing entries explicitly mean `not_yet_reviewed`. Imported labels and claim references are provenance only, never new editorial approval. Initial accepted reviews: **0**; required field slots: **12,660**. Overall research completion remains **unknown**, not a measured zero.

## Roles and acceptance

- Engineering: deterministic reconciliation, guarded offline review CLI, schema, regression tests and CI drift gate implemented.
- Research/editorial: field-level evidence/date/expiry requirements implemented; actual independent research and approval are still pending.
- Product/design: read-only actual-count queue dashboard implemented; not a production admin UI.
- Security/operations: no write API, source fetching, credentials, accounts or production mutation introduced. Authenticated identities, RBAC and external audit retention remain future work.
- Growth: no public verification, SEO or monetization claims upgraded.

## Operations

```sh
python scripts/build_catalogue_verification.py --check --as-of 2026-12-14
python -m pytest -q tests/test_catalogue_verification.py
```

The builder writes generated local `reports/verification/summary.json` and `dashboard.html`. These are deliberately excluded from the public artifact. To reconcile a source update, run the builder without `--check`, inspect the registry diff and obtain repository review. Registry changes are small-batch operations; do not approve identity merges through direct JSON edits.

Review preparation (dry-run by default):

```sh
python scripts/manage_catalogue_review.py \
  --record-id <existing-record-id> --field <field> --review <evidence-file.json>
```

Only use `--write` after real evidence collection and independent editorial review. The write operation makes a digest-named backup under `reports/verification/backups/` before replacing the registry. Restore only after checking source drift and obtaining review. Never use synthetic test fixtures for real product approvals.

Evidence files require `status`, distinct `collector_id`/`reviewer_id`, `reviewed_at`, `rationale`, and, for accepted/vendor/unavailable claims, a value, expiry and exact HTTPS sources with collection dates, excerpts and source types. Pricing requires official pricing evidence. Hands-on requires a documented test artifact, procedure and outcome. These are structural controls: software cannot establish that a URL is official, an excerpt is truthful or a test really happened. Human review remains essential.

Source changes invalidate accepted reviews conservatively. Expiry changes effective status without rewriting historical evidence. Source disappearance is a catalogue lifecycle event, not proof of product shutdown.

## Evidence

- Targeted policy/identity tests: **40 passed**.
- Full suite: **595 passed + 11 subtests**, 45.14 seconds.
- Runtime validator: **853 HTML / 552 JavaScript blocks and files / 2,439 JSON islands / 197 Python sources; 0 errors**.
- JSON Schema and complete 633-record registry validated locally with jsonschema 4.23.0.
- Chromium dashboard checks at 390px and 1440px: 633 queue rows, no page errors.
- Registry drift check: pass; `git diff --check`: pass.
- CI configuration added, but hosted CI execution has not been observed.

## Limits and risks

Distinct actor strings are **not authenticated people**. The hash-linked log detects inconsistent state and ordinary edits but is **not externally tamperproof**: someone able to rewrite the repository can rewrite the chain. Imported metadata is reconciled from source; only source hashes, lifecycle and field-review state are replayed from the audit log. Assignment/conflict annotations are not an authenticated workflow. Review CLI is not safe to expose as an unauthenticated endpoint.

No network research, new factual approvals, identity merges, catalogue deletions, commits, pushes, merges or production deployments occurred. No overall Master Directive completion percentage is updated by this checkpoint.

## Next gate

Prepare the first bounded identity-conflict batch with source references and explicit proposed keep-separate/merge decisions, then conduct real independent field research. Actual merges, public claim upgrades and authenticated admin operations require separate reviewed changes. Existing audit gaps involving live database, deployment configuration, IAM and privacy remain unresolved.
