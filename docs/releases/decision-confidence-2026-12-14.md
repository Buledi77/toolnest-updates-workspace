# Decision evidence confidence — viewing-time freshness gate

Local checkpoint: 2026-12-14. No production deployment.

## Finding and bounded repair

The bundle builder already downgraded expired verified claims at build time. However, the buyer-facing Decision Engine read `evidence_confidence` directly from the static bundle. A cached/older bundle could therefore retain a stronger badge beyond claim expiry without a rebuild.

The new `assets/js/decision-evidence.js` computes claim-count confidence at each recommendation render. The bundle now retains each summary's original `verified_at` so the browser can check both date boundaries. A claim counts as legacy verified only when its recorded status and scoring state permit it, its dates are valid calendar dates, its verification date is not in the future, and the viewing date is strictly before expiry. An old bundle without check dates degrades conservatively. Missing helper code falls back to limited confidence, not the stored badge.

Repeated claim IDs cannot inflate counts. Disputed/conflicting claims retain conflict signals even when expired. Editorial assessments remain separately counted as editorial; they are not incremented as verified claims. The existing confidence heuristic still allows two editorial assessments to produce moderate evidence, and methodology text now discloses this explicitly.

## Buyer-facing language

The methodology now distinguishes recorded catalogue-tag fit from evidence verification. The evidence badge counts supporting claims, not purported verified fields. Multiple claims may overlap fields. Strong/moderate/limited levels remain a heuristic, not calibrated scientific probabilities or hands-on testing credentials.

Fit scoring itself is not redesigned here: existing category/use-case/platform/best-for matches and their weights remain. Internal legacy fit-trace state names remain historical and should not be interpreted as new verification approvals. This change does not solve all recommendation-methodology or evidence quality gaps.

## Validation

- Node policy tests cover expiry boundaries without rebuilding, missing/invalid/future dates, duplicate claim IDs, review/vendor status, conflict downgrades and editorial separation.
- Browser regression injects a synthetic stale bundle advertising strong evidence, runs the actual buyer journey and checks that result cards show limited evidence and zero supporting claims. Synthetic evidence is test-only and never written to the catalogue or ledger.
- Full suite: **649 passed + 11 subtests**, 47.24 seconds.
- Runtime validator: **853 HTML / 553 JavaScript blocks and files / 2,439 JSON islands / 200 Python sources; 0 errors**.
- Bundle freshness validator: pass.
- Fresh public artifact build: pass.
- `git diff --check`: pass.
- Full all-route artifact browser smoke was not rerun in this checkpoint; earlier smoke evidence remains historical, not a measurement of this exact revision.

## Boundaries and follow-up

The browser uses its UTC clock and checks on recommendation render; it does not continuously change an already-rendered page at midnight. Re-running recommendations reevaluates deadlines. This is presentation correctness, not an authenticated security boundary.

Source authenticity, excerpt sufficiency, field coverage and true independent review cannot be established by this helper. Legacy records and statuses are unchanged. No new claim approval is implied. The legacy mapping report's 96 missing excerpts and other research gaps remain open.

Hosted CI was not observed for these local changes; the last observed hosted runs were blocked by a GitHub billing lock. No merge, push or production deployment occurred during this checkpoint. Changes remain local pending repository review.

## Overall programme status

Conservative overall Master Directive estimate communicated: **approximately 15%**, not a measured completion score. Local audit/runtime/data-foundation progress does not imply completion of independent research, authenticated operations, live security, product intelligence, design, SEO or production readiness.
