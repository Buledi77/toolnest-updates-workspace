# CEO / CPO / Research Director — controlled execution charter

Date: 2026-12-14. Master directive v2 governs new work. This document proposes stage deliverables; it is not implementation approval. One agent performed separate specialist perspectives; no independent human review is implied.

## Product strategy

Compete first on defensible, source-backed answers for selected software-buying tasks, not catalogue size, fabricated review volume or guaranteed search rankings. Preserve recognizable ToolNest identity and the static architecture where it works. Audit outcomes favor identity/evidence repair and functioning buyer journeys before another visual overhaul.

Use existing capabilities only when validated. “Research-backed”, “source verified”, “pricing verified” and “hands-on tested” must remain distinct. A URL in a record is not a verified website; a pricing source does not verify every feature; automated page fetching does not constitute product use.

## Verification design constraints for Stage 2

The requested A–H labels need two dimensions rather than one linear maturity score:

- Identity/availability: not reviewed, website verified, renamed/merged/discontinued/unavailable.
- Claim provenance: vendor claimed, independently source checked, pricing checked, documented hands-on test.
- Freshness overlay: needs reverification on a specific field/claim, not an indiscriminate tool-level downgrade.
- Editorial workflow: unassigned, researched, fact-checked, approval pending/approved/rejected; recorded separately from public evidence status.

Each promoted claim must retain exact source URL, collection date, checked date, scope, region/currency/billing context where relevant, collector/process ID and independent reviewer/approval record. Contradictions retain both sources and an explicit unresolved state. Missing data remains null/unknown, never $0 or a fabricated free plan. A marketing claim remains attributed even if accurately copied from the official site.

The 633-row audit file and queue proposal are inputs for reconciliation, not a new operational database or a completed 633-product research project. Do not assign new verified labels from this audit automatically.

## Proposed stage governance

| Stage | Accountable role | Deliverables | Dependencies / main risk | Acceptance and test evidence | Approval checkpoint |
|---|---|---|---|---|---|
| 1. Full audit | CTO + Head of Research | Route/file/catalogue inventories, browser coverage, risk register, architecture/security reports, access-gap log | Live database/analytics/hosting evidence unavailable; repository state differs from production | Every source/page/listing accounted for with explicit test scope; risks reproducible; untested areas not called complete | Owner accepts audit and resolves/waives remaining access gaps before implementation |
| 2. Reconciliation / verification infrastructure | Chief Data Officer | Immutable product IDs, alias/merge map, claim/field evidence schema, reviewed status transitions, real-count dashboard, durable research queue | 58 duplicated route keys, 480 missing explicit IDs; destructive deduplication risk | Reversible migrations; golden fixtures; no data loss, orphaned sources or review identity changes; no unsupported verified upgrade | Data and research sign-off |
| 3. Strategy / architecture | CTO + CPO | Target workflows, canonical consumers/contracts, ADRs, service boundaries, roadmap | New framework/AI cost without user value | Legacy parity tests and documented measurable decision advantage | Product/architecture approval |
| 4. Design system / UX | Principal Designer + Accessibility | Audited tokens/components, distinct page templates, navigation, documented keyboard/responsive patterns | Overlapping CSS and blanket template replacement | Representative visual baselines, keyboard/screen-reader review and accessible mobile flows; no one-template-for-all change | Design approval with accessible prototypes |
| 5. Search / discovery | Search Engineer + User Research | Catalogue-backed retrieval, typo/synonym evaluation, useful facets, explanations and zero-result recovery | Incomplete structured fields and analytics | Representative query relevance set; no fake results; stable filter URLs; pre/post task metrics | Search relevance acceptance |
| 6. Profiles / reviews / comparisons | Research + Backend + Editorial | Source-backed content model, non-universal comparisons, authentic moderated reviews, public verification definitions | False trust badges, stale prices, fraud and moderation cost | Field-source tests, emulator authorization/abuse tests, no fabricated testimonials, neutral calculations | Research and security approval |
| 7. Decision intelligence | Recommendation Engineer + Product | Rule/model explanations, requirements, exclusions, uncertainty, refinement and stack assumptions | Arbitrary confidence scores or unsupported savings | Golden buyer scenarios, conflict/unknown handling, evidence traces, challenged recommendation cases | Methodology approval |
| 8. Backend / database / security | Backend Lead + CISO | Auth/RBAC contracts, validation/rate limits, monitoring, indexes, backups/recovery | Privileged access, dependency risk, data loss | Emulator/integration/adversarial tests, restore drill, scoped security review; deployed parity | Security/reliability gate |
| 9. SEO / content systems | SEO Director + Editorial | Route-level intent, canonical/index map, original evidence-led guides, freshness scheduling | Thin mass publication, artificial freshness, misleading schema | Crawl/redirect/schema tests, editorial scorecard and approved indexability; source-date integrity | Editorial/SEO approval |
| 10. Admin / analytics / monetization | Operations + Analytics + CPO | Audited assignments/evidence/approvals/moderation, privacy-reviewed events, disclosed monetization | Excess permissions, tracking leakage and commercial bias | RBAC/audit trail tests; event validation/consent checks; ranking invariant under affiliate changes | Operations/privacy/commercial approval |
| 11. Regression | Independent QA responsibility | Unit/API/data/rules/browser/content/SEO/accessibility/security/performance evidence; route coverage | Passing counts hiding app failures | Release suite includes inline syntax/data islands, all critical interactions, clean deployment artifact; failures block release | QA go/no-go with outstanding issues |
| 12. Release | CTO + Owner | Versioned artifact, migration backups, rollback plan, monitoring, staged release checklist | Unsafe deployment or untested restore | Staging smoke and production-readiness evidence, accountable approval and rollback rehearsal | Explicit production approval; no automatic major deployment |

## Proposed research batches

1. Reconcile identities first; human approval for ambiguous duplicates and renamed products.
2. Prioritize known conflict/review and stale claims from the queue. Scores use repository gaps only; traffic/popularity fields stay unknown until actual analytics are supplied.
3. Select manageable 5–10-product batches. Research official identity, functionality, pricing/limits, integrations/API/platforms, security/privacy, deployment/support, target buyers and availability.
4. Fact-check independently before upgrading statuses. Single-agent collection is not independent editorial approval; retain approval pending until an accountable reviewer signs off.
5. Update facts once in canonical evidence and propagate through profile, category, comparison, alternatives and cost consumers; validate consistency.
6. Store source failures, disagreements and unknowns. Do not mark a product discontinued merely because an automated fetch failed.

## Measurable product targets (proposals, not observed results)

- Identity: one immutable ID per approved product entity; aliases preserve historical routes, review attribution and backlinks.
- Evidence: 100% of prioritized published commercial claims have an official/attributed source, date and review scope; stale/conflicting facts cannot appear as freshly verified.
- Buyer tasks: representative task completion and time-to-shortlist measured against a recorded baseline. Initial goal: 80% successful completion within two minutes; requires real participants.
- Search: maintain judged queries spanning names, typos, tasks, categories and constraints; track ranked relevance, zero-result recovery and unsupported matches separately.
- Reliability: zero parse/runtime errors on critical buyer routes, complete critical journeys and clean-checkout build/deploy dependency validation.
- Accessibility: aim for WCAG 2.2 AA, with automated checks plus manual keyboard/screen-reader testing; current smoke checks do not establish compliance.
- Performance: field p75 LCP <= 2.5s, INP <= 200ms, CLS <= 0.1 where sufficient real-user data exists. No field performance result is currently claimed.
- Reviews: zero synthetic users/testimonials; badge assignment only with completed verification. Track moderation throughput, abuse and corrections, not just star average.
- Commercial independence: changes to sponsorship/affiliate fields must not change organic rank, editorial verdict or user rating in invariance tests.
- Growth/revenue: establish actual Search Console, analytics and revenue baselines before numerical growth targets. No promise of beating G2/Capterra in traffic or reputation on a fixed timeline.

## Current checkpoint

**Repository forensic package delivered; overall Stage 1 remains open for live-environment evidence and owner review. No Stage 2 implementation authorized by this document.** The earlier feature batch predates master directive v2 and remains unmerged; it is not an exemption from these gates. Do not deploy, merge, migrate or award verification merely because the inventory and test suite exist.
