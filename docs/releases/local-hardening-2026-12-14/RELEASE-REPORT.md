# ToolNest local correctness and release-hardening batch

## Scope and authorization

The owner instructed continuation after receiving Master Directive v2's repository audit. This batch implements reversible local correctness and release safeguards. It does **not** claim that the entire 12-stage platform project, production/database audit, research programme or market competition goal is complete. No deployment, merge, commit or push was performed.

The dated forensic baseline remains in `docs/audits/v2/`. This report records changes since that baseline rather than rewriting its historical findings.

## Delivered fixes

### Core buyer tools

- Restored executable arrays in Stack Analyzer and Automation Budget Estimator.
- Restored Workflow Explorer's structured data from the existing curated workflow map, now versioned under `data/workflows/workflow-explorer-v1.json` rather than relying on an ignored internal document. Refresh validates candidate IDs and linked guide files. No additional research or verification was awarded.
- Added deterministic, script-safe payload serialization and an idempotence regression test. `<` is escaped in data islands to avoid closing a script element accidentally.
- Corrected Workflow Explorer text escaping.
- Fixed Stack Analyzer initialization: empty-state/example controls now render without a URL selection. Unknown tool IDs in shared URLs are ignored instead of being counted as a stack. Selection uses a prototype-free map.
- Repaired the seven `Window.dataLayer` initializers and the directory back-to-top target.
- Restored the SEO calculator's malformed JSON island. Its embed now loads a working calculator without the original parse exception.

### Evidence safety

- SEO calculator logic is shared in `assets/js/seo-cost-calculator.js` and the generator emits that asset reference.
- Pricing that is unreviewed, expired, missing expiry/date, or conflicting is excluded from estimates. The calculator explains that no estimate is available rather than inventing a price.
- Zero is preserved as a valid sourced price; unknown annual terms are not replaced with guessed monthly/annual conversions.
- The server-rendered example uses the same eligibility policy as the interactive calculation.
- Decision-bundle generation now handles the real mixed catalogue shape and includes only explicit authoritative IDs, without deleting or merging any catalogue row.
- `needs_review` no longer gains editorial confidence automatically. Expired/malformed-date verified claims score as unknown; the source status is retained for provenance.
- Bundle freshness validation now supports the actual catalogue list shape.

### Generator and release safeguards

- Restored Python syntax in 16 previously unparsable scripts, mainly malformed list/dict compatibility expressions plus a Python 3.11 f-string issue. These are syntax repairs, **not** a claim that every historical enrichment/network/mutation script has been functionally certified.
- `validate_site_runtime.py` parses public classic/module JavaScript, external browser JS, JSON/JSON-LD data islands and Python scripts. Failure-injection tests prove it detects invalid code/data.
- Added the gate to the normal site build and the proposed Vercel build path.
- Retired the one-off base64 HTML rewrite/push workflow in favor of a manual read-only integrity check. Broad text rewriting inside scripts/data islands must not be reintroduced.
- Added a PR release workflow that builds an artifact, renders every built HTML page at mobile/desktop widths, runs targeted regressions and checks backend syntax/advisories. Coverage is uploaded as a CI artifact.
- Added a repeatable `smoke_public_artifact.py` runner. It blocks external requests and non-GET/HEAD methods, records each route/width, and fails on navigation errors, uncaught JS errors or initial horizontal overflow.

### Deployment isolation

- Proposed Vercel output is now `dist`, assembled by `build_public_artifact.py` from an explicit public allowlist.
- Build inputs include the required catalogue, decision config, evidence ledger and bundle builder; the public output contains only the three approved runtime JSON files, not the research ledger, backend source, tests or audit docs.
- A temporary clean-input build, using `.vercelignore`-style filtering, successfully parsed, generated, freshness-checked and assembled the site without relying on the pre-existing ignored bundle. This is local simulation, not a Vercel cloud deployment result.
- Generated artifacts are ignored by Git and source HTML enumeration. This avoids duplicate deploy copies contaminating SEO uniqueness/canonical checks and QA counts.
- Unfingerprinted `.min` assets no longer use year-long immutable caching in the proposed hosting configuration; the specific revalidation rule follows the general asset rule.

### Dependency maintenance

- Updated only `websocket-driver` in the functions lockfile from 0.8.2 to 0.8.3. The follow-up known-advisory scan reports zero findings, including zero high/critical findings.
- **Open compatibility warning:** existing Firebase database dependencies declare Node >=24.12.0 while `functions/package.json` targets Node 22. No unsupported cloud-runtime migration was guessed. Backend release still requires a supported-runtime/dependency compatibility review and emulator/integration evidence.

## Verification evidence

| Check | Result | Scope / limit |
|---|---|---|
| Full Python suite | 555 passed + 11 passing subtests | Local compatible Chromium; not proof of production integrations |
| Public HTML runtime parse | 853 pages | One data fixture intentionally outside public roots |
| JS blocks/assets parsed | 552 | Parse-only, not exhaustive behavior |
| JSON data islands parsed | 2,439 | Includes JSON-LD; syntax does not establish factual correctness |
| Python sources parsed | 194 | Historical tools may still need runtime/API/data-contract tests |
| Built artifact render smoke | 853 routes, 1,706 observations, zero detected failures | Chromium 390px and 1440px; initial render; external services/writes blocked |
| Critical interaction tests | Workflow selection/reset, stack example/search, budget estimation, calculator unknown-price behavior, directory/filter reload and comparison selection pass | Not all possible buyer journeys |
| Source refresh | Idempotence regression passes | Versioned inputs, known payload boundaries |
| Bundle | 153 authoritative profiles; input freshness hashes pass | Does not convert 633 mixed rows into independently verified products |
| Dependency advisory scan | Zero known functions lockfile findings at scan time | Installed/deployed tree and runtime reachability not certified |
| Catalogue data | `data/tools-v1.json` hash unchanged from audit input | No destructive deduplication or pricing-status rewrite |
| Git whitespace check | Pass | No commit/push/merge/deploy |

Machine evidence: `verification-summary.json`, `artifact-smoke-final.json`, `functions-dependency-audit.json`. Baseline before/after comparison: 12 exception-producing routes in the forensic scan versus zero detected failures in the final artifact smoke.

## Commands

Use an external QA virtual environment with `requirements-qa.txt`, compatible Chromium and its native libraries. `TOOLNEST_CHROMIUM_PATH` can select an existing browser.

```sh
python -m pytest -q
python scripts/refresh_decision_payloads.py
python scripts/validate_site_runtime.py
python scripts/build_decision_engine_data.py
python scripts/validate_bundle_freshness.py
python scripts/build_public_artifact.py
python scripts/smoke_public_artifact.py
npm audit --package-lock-only --audit-level=high --prefix functions
```

The artifact preview is served separately from the source tree. Local static serving does not emulate Vercel redirects, response headers, Firebase rules or production 404 semantics.

## Work still outstanding — not concealed as complete

1. Reconcile the 58 duplicated route identities and 480 missing persisted IDs with approved alias/merge mappings and review attribution; never mass-delete rows just to reduce counts.
2. Replace overloaded raw `verified_manual` flags with a reviewed field-level verification/status migration. Existing raw catalogue values were intentionally not rewritten by this batch.
3. Perform actual primary-source research in manageable product batches, including pricing/limits/security/integrations/availability, and independent editorial approval. No new source verification or hands-on test occurred here.
4. Complete live Firebase/IAM/rules verification, accountable moderation, reviewer identity/usage checks, abuse controls and safe authenticated admin operations.
5. Review Node/Firebase runtime compatibility, effective hosting headers/CSP, consent/retention, backups/restores and production monitoring.
6. Finish the remaining search/relevance, comparison intelligence, recommendation, editorial, design/accessibility, SEO, analytics and monetization stages with their documented gates.

**Go/no-go:** local frontend correctness and artifact safeguards substantially improved. **No broad production/platform-completion sign-off.** Actual live-environment evidence, data/research approvals and the remaining stage deliverables are still required.
