# CTO / Principal Architect — current-state forensic review

Date: 2026-12-14. Audit-only deliverable. Responsibilities are specialist perspectives performed by one agent, not a claim of multiple independent human reviewers.

## 1. Actual architecture

ToolNest is primarily a checked-in static HTML publishing system with Python data/build/validation tooling and vanilla browser JavaScript. It is not currently a general full-stack SaaS application. A framework migration is not justified by this audit.

```text
Legacy catalogue: data/tools-v1.json (633 mixed-shape rows)
    ├── homepage embedded catalogue / tool directory embedded catalogue
    ├── browser Decision Engine (ID-bearing subset)
    └── cost/overlap/other decision-tool consumers

Structured records: data/tools/ (153), data/tools-v2/ (163)
    ├── schemas, taxonomy, publishing, aliases/migration mappings
    ├── Python search adapter / normalized search index (shadow integration)
    └── claim ledger + canonical facts + freshness/correction tooling

Python generators + multiple upgrade/postprocessing passes
    └── checked-in HTML, CSS bundles, sitemap, derived JSON
         └── Vercel static output (buildCommand: true; outputDirectory: .)

Browser Firebase adapter (optional config)
    ├── anonymous Firebase auth
    ├── pending review submissions
    ├── published review and aggregate subscriptions
    └── local-only browser fallback when not configured

Firebase Cloud Function: published review write trigger
    └── transactional count/sum/average updates with event deduplication
```

Repository data is not a verified live database export. Firestore records, production IAM, backups, billing, deployed function version, and effective production configuration were not accessible in this audit.

## 2. Source-directory examination map

Every tracked file is inventoried by path, size and SHA-256 in `repository-file-inventory.json`. All 537 tracked JSON files were parsed without syntax errors. That is not a semantic review of every JSON value or a line-by-line security certification.

| Area | Observed responsibility | Critical files / findings |
|---|---|---|
| Root HTML | Homepage, trust/legal/company pages, error/verification docs | `index.html`, `privacy.html`, `how-we-test.html`, `editorial-policy.html`; direct GA4 scripts coexist with inactive-hook documentation |
| `tools/` | Product profiles, directory, interactive apps/research reports | 584 files; core app syntax defects detailed in inline-script report |
| `category/` | Category hubs | 17 HTML files; route-specific metadata and dependencies inventoried |
| `compare/` | Comparison hubs/guides | 68 HTML files; 63 hub cards do not equal all files in directory |
| `alternatives/` | Alternatives pages | 139 files; some short/intentional noindex stubs must not be blindly expanded |
| `best/`, `goals/`, `authors/` | Buying guides, job-led guides, authorship | 22 / 10 / 1 HTML files; evidence-backed editorial standards needed |
| `assets/` | Multiple design layers, logos, browser logic, analytics, calculator embed | `site.css`, `site.min.css`, `toolnest-design-system.css`, `tool-experience.css`, bundles, `js/firebase-reviews.js`, `measure.js`; overlapping styling/generation risk |
| `data/tools*`, `catalog/`, `migrations/` | Legacy + structured identities/catalogues | Multiple incompatible scopes and reporting denominators; 58 duplicated route keys in public catalogue rows |
| `data/evidence`, `sources`, `changes`, `corrections`, `canonical-*`, `verified-pricing` | Claim provenance, source registry, change/correction history | 162 source records / 484 claims / 41 ledger audit entries; no new source verification performed |
| `data/publishing`, `taxonomy`, `intake`, `recommendations`, `stack`, `indexes` | Publishing intent, vocabularies, candidate intake, discovery and stack data | Only three explicit page-intent entries; normalized search remains shadow integration, not public semantic search |
| `data/analytics`, `monetization` | Event contracts and affiliate registry | Presence of taxonomy is not proof that all live events are sent or consent-compliant |
| `data/research`, `quality`, `leads`, pricing assets | Research/quality/supporting artifacts | Deployment exclusions exist; old reports must not be treated as fresh ground truth; no private content reproduced |
| `scripts/` | Generation, enrichment, auditing, migration, validators, reporting | `build_site.py`, `regenerate_tool_profiles.py`, `regenerate_tools_index.py`, `build_decision_engine_data.py`, `directory_adapter.py`, `decision_graph_common.py`, `qa_engine.py`; broad text rewriting needs executable/data-island protection |
| `functions/` | Firebase aggregate trigger | `index.js` syntax valid; dependency audit has one high-severity package finding; production exposure unproven |
| `tests/` | Python/contract/browser tests | Existing passing suite missed broken inline application scripts; counts are not sufficient release assurance |
| `.github/` | CI, source monitoring, pricing refresh, agent automation, catalogue mutation | Main CI unittest discovery misses pytest function tests; scheduled report mode differs from selected controls; branch-write workflows need governance review |
| `docs/`, `reports/` | Product/engineering documentation, ignored QA artifacts | Documentation includes intended capabilities not necessarily public integrations; keep execution evidence distinct from plans |

## 3. Important integration and contract findings

### Discovery

Public directory search is a case-insensitive substring filter across actual inline catalogue fields, with category, free-tier and sorting options. Earlier unmerged work added the evidence-backed filter and shareable URL state. It is not a semantic or typo-tolerant search system.

`scripts/directory_adapter.py` uses exact token matching/ranking and is explicitly documented as a shadow consumer in `docs/SEARCH-AND-RECOMMENDATION-V1.md`. The generated index is not proof of a public search-service deployment. Relevance benchmarks, synonym dictionaries and task-level evaluation must be designed in a later stage.

### Decision Engine

`tools/decision-engine.html` loads config, catalogue and an evidence bundle, using ID-bearing base records. Fit and evidence confidence are separate concepts, but presence of a tag is sometimes labelled `VERIFIED_MATCH`; data presence alone is not independent fact verification. Bundle generation maps `needs_review` to editorial assessment, which needs research-policy approval rather than silent confidence inflation.

`validate_bundle_freshness.py` expects `.get('tools')` on tools-v1 despite tools-v1 being a list. Static inspection identifies a schema-contract defect. Do not count this validator as an operational release gate until executed and repaired in an approved stage.

### Comparison and stack intelligence

The comparison hub exposes 63 published guide cards; other HTML comparison files exist and must be individually reconciled. Earlier work's pair picker only links existing guides. It is not yet an evidence-driven arbitrary-product matrix.

Stack Analyzer, Workflow Explorer and Automation Budget Estimator contain invalid executable JavaScript. SEO Cost Calculator and its embed throw JSON parsing exceptions. Their presence in navigation and descriptive HTML does not establish functional availability.

An unused legacy asset `assets/decision-engine.js` contains fabricated default amounts, an assumed annual discount and arbitrary seat scaling. No HTML script reference was found in this snapshot. This is dormant technical debt, not evidence that the active Decision Engine currently uses those exact defaults.

### Reviews

Firebase is optional and the live homepage text reports browser-local reviews until configured. The review adapter dynamically loads Firebase modules, signs in anonymously, submits pending records and listens for published records. Local fallback is disclosed and does not provide globally verified identity.

The aggregate trigger uses transactions and event IDs for deduplication, including published-review updates/deletions. This is a useful foundation, not a complete review-authenticity system. No vendor-response, usage-verification, revision-history, abuse-reporting or professional moderation UI was established in the route/code review.

## 4. Deployment and reliability

- `vercel.json` has 387 redirect entries, no repeated exact sources, explicit `.html` URL handling, root static output and a no-op build command.
- `redirect-inventory.json` records each configured redirect separately; patterns and host normalization are not expanded into a claimed exhaustive universe of HTTP URLs.
- `.vercelignore` excludes `data/*` except `data/tools-v1.json`. Browser code also references `/data/decision-engine-config.json` and `/data/decision-engine-bundle.json`; the bundle is ignored/untracked. A local workspace can therefore pass while a fresh deployment lacks required data.
- This is a configuration risk pending a clean production-artifact test. No claim is made that Vercel's effective artifact or every live endpoint was inspected.
- `_headers` is excluded from Vercel output; do not assume its CSP/HSTS is effective on Vercel. It also differs materially from `vercel.json`.
- `.min` assets without content hashes receive immutable one-year caching. New bytes at the same URL can remain stale in clients.
- No verified production SLO, monitored health check, alert policy, restore exercise or rollback runbook was available.

## 5. Architecture recommendation (proposal only)

Keep static publishing initially. First establish one canonical product identity layer and field/claim evidence contracts, with reversible mappings to legacy routes. Fix generator safety and release coverage before adding new frameworks or AI services. Introduce privileged admin workflows behind tested authorization only after data ownership, role model and audit-log requirements are approved. Research queue and verified-status transitions should become durable operational records; this audit's CSV is only a proposal snapshot.
