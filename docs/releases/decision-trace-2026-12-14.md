# Buyer-visible decision calculation trace

Local checkpoint: 2026-12-14. This change is separate from pushed commit `78d5d30`.

## Delivered

Each Decision Engine result now has an expandable **How this result was calculated** section with:

- Selected scoring rules and their recorded catalogue fields.
- Recorded match, recorded mismatch, or unknown/skipped state.
- Points earned and the rule's maximum.
- Separate counts of legacy verified, editorial, unknown/ineligible and conflicting claims.
- Explicit disclosure that fit points are not factual verification, calibrated probabilities or hands-on test results.

The trace renderer escapes all recorded values and provides a captioned table with column headers and a keyboard-focusable horizontal-scroll region. This is not a WCAG conformance claim.

## Correctness and scope

Internal fit trace states were renamed from `VERIFIED_MATCH`/`VERIFIED_MISMATCH` to `RECORDED_MATCH`/`RECORDED_MISMATCH`. Evidence scoring state names remain unchanged in the separate evidence policy. A catalogue tag's presence is not an approved factual claim.

Missing category data and recorded best-for nonmatches now have explicit trace entries instead of disappearing from the explanation. No scoring weights, thresholds, ranking order or entity/evidence records were intentionally changed. The existing fit methodology remains heuristic and still requires judged buyer-task evaluation.

The results footer no longer calls all explicit-ID records reviewed tools. It describes actual scope: catalogue records with explicit IDs. No new product/field approvals were granted.

## Evidence

- Focused trace and buyer-browser tests: **27 passed**.
- Full local suite: **656 passed + 11 subtests**, 46.28 seconds.
- Runtime validator: **853 HTML / 554 JavaScript blocks and files / 2,439 JSON islands / 200 Python sources; 0 errors**.
- Fresh public artifact build: pass.
- `git diff --check`: pass.
- Browser regression expands a real result's trace, checks category-only points remain 20/20, and confirms an injected expired test-only bundle yields zero supporting claims and three unknown/ineligible claims.
- Node tests cover HTML escaping, invalid evidence counts, unknown states, null inputs and separate evidence counts.

Full all-route artifact browser smoke was not rerun for this exact revision. Real participant research, screen-reader testing and independent relevance judgments remain pending.

## Git / release state

Prior identity dossiers, legacy evidence audit and viewing-time freshness changes were committed as `78d5d30` and pushed only to `arena/4594f80a-toolnest-updates-workspace`, updating PR #22 against main. Main was not directly pushed or merged.

The latest observed hosted browser check could not start; its annotation states that the GitHub account is locked due to a billing issue. This is an execution blocker, not a passing hosted test run. No billing configuration was changed.

This new trace checkpoint remains local until separately committed/pushed. No PR merge, production deployment, live database change or authenticated editorial approval was performed.
