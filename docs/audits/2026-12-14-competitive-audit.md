# ToolNest: full-site baseline and competitive improvement plan

Audit date: 2026-12-14. Status: baseline audit + first implementation batch, **not** a claim of market leadership or a finished site-wide redesign.

## Scope and reproducibility

- Repository contains 854 HTML files: 584 tools, 139 alternatives, 68 comparisons, 22 best-of, 17 categories, 11 root files, 10 goals, one author page, one embed and one data fixture.
- Static audit covers 851 full-page HTML documents. Exclusions: the data fixture, Google ownership-verification document and calculator embed. Those last two are not normal SEO landing pages and must not receive boilerplate metadata just to satisfy a crawler.
- Every audited page is recorded in `2026-12-14-page-inventory.csv`, including title, bytes, visible word count, noindex state and findings. These are machine checks, not 851 individual editorial or visual reviews.
- Run `python scripts/site_audit.py` for detailed local JSON and Markdown under ignored `reports/`.
- Baseline full test suite after installing QA dependencies and a usable browser: 525 passing tests, 11 passing subtests. Initial browser failures were environmental, not asserted website failures.
- Final full-suite result after changes: **533 passed, 11 subtests passed**.
- Eight new browser tests cover research filtering and reload, URL preservation/reset, invalid sort, zero results, comparison pair reversal/reset, layouts at 320/390/768/1440px, keyboard skip navigation and no-JavaScript guide access.
- Browser QA is local, with third-party requests blocked in the new discovery tests. Live production, actual Firebase persistence, real-user performance and search rankings have **not** been verified.

## What the static audit actually found

| Signal | Count | Interpretation / action |
|---|---:|---|
| Explicit research coverage gaps | 473 pages | Source evidence is missing in several fields. Keep honest uncertainty; prioritize research rather than replacing it with unsupported claims. |
| More than five stylesheet tags | 154 pages | Performance investigation candidates, not measured slowness. Count includes font/noscript tags; measure requests before bundling. |
| Low visible word count | 14 pages | Eight short alternatives pages and six interactive/report pages. Word count alone is not a quality verdict; dynamic tools need functional QA, not filler. |
| Indexable but absent from sitemap | 2 pages | `tools/beautifulai.html`, `tools/pipedrive.html`. Check publishing eligibility and alias policy before indexing. |
| No inbound HTML link | 1 page | `404.html`: expected for an error page, not a navigation defect. |

The original audit incorrectly treated repeated honest “not verified yet” disclosures and review-loading states as high-severity placeholder copy. It now separates evidence-coverage gaps from actual TODO/TBD/template placeholders. This is a classification correction, **not** a claim that source coverage improved.

No broken local link/asset, duplicate title, missing normal-page canonical, invalid JSON-LD, unlabeled input or missing normal-page skip link was reported after this batch by this audit. These checks are heuristic and do not prove production redirect correctness or external-link health.

## Competitor research: evidence, not assumptions

Official sources inspected on the audit date:

1. [G2 research scoring methodology](https://documentation.g2.com/docs/research-scoring-methodologies). G2 combines satisfaction and market presence; satisfaction weights review volume, recency, quality and source. It distinguishes review-derived signals from broader market signals.
2. [G2 generative-AI category](https://www.g2.com/categories/generative-ai). The inspected page groups products into specialized subcategories, surfaces product rankings, ratings, review counts and recent-review counts, and links methodology.
3. [Capterra proprietary data and research methodology](https://www.capterra.com/resources/proprietary-data-research/). Capterra describes independent editorial research separately from sponsorship-sensitive marketplace listings. Its Shortlist combines user ratings and popularity.
4. [Capterra review verification](https://www.capterra.com/resources/how-we-verify-reviews/). Capterra describes reviewer identity and content checks, conflict screening, moderation, and incentive disclosure independent of review sentiment.

Research is based on retrieved public page content, not authenticated competitor accounts, usability studies, or a visual/performance benchmark. No competitor reviews were copied. Do not infer that either competitor lacks a capability just because it was absent from the inspected pages.

### Competitive decisions

| Buyer need | Benchmark lesson | ToolNest execution direction |
|---|---|---|
| Trust | Methodology and review provenance matter more than decorative stars. | Keep editorial fit, evidence confidence and user ratings distinct. Do not label catalog notes as hands-on testing. |
| Fast discovery | Buyers need useful categories and a clear route into relevant products. | Research-backed filter now lets buyers avoid listing-only records; validate relevance using real buyer tasks next. |
| Comparison | Surface differences for a buyer's particular choice. | New two-tool picker links directly to existing guides; never invent a comparison for unsupported pairs. |
| Pricing confidence | Fresh, sourced facts are more useful than universal starting-price claims. | Preserve source-checked free-tier gating and uncertainty. Next research should record billing basis, seats, credits and annual-commitment conditions. |
| Independence | Paid placement and editorial decisions need explicit separation. | Preserve existing affiliate separation checks; audit new monetization against them. |
| Differentiation | Review scale is expensive to replicate. | Compete on a narrow set of AI workflows, cost/limits and “skip if” clarity; do not attempt a mass thin-page race. |

## Implemented in this batch

### Directory

- Added **Research-backed only** using the existing `researchBacked` evidence signal, not a new marketing designation. It does not mean all facts are current or hands-on tested.
- Clarified free-tier filter as **Source-checked free tier**; existing evidence gating retained.
- Search, category, sort, free tier, research status and pagination now update the URL, making a filtered directory reloadable and shareable. Unrelated query parameters are preserved. Reset clears owned filters only.
- Invalid sort values normalize to A–Z.
- Added a keyboard-first skip link that focuses search/filter controls rather than jumping past them.

### Comparison hub

- Added a progressive two-tool picker using names and links already published in the 63 guide cards. Both pair directions work; second choices are restricted to actual available guides.
- Changing the first tool removes stale destinations. There is no synthetic verdict, request to an AI service, or fabricated pricing.
- Without JavaScript, all existing editorial guide links remain accessible and the inactive picker stays hidden.
- Added responsive native selects, explicit labels and live status; corrected picker eyebrow contrast and stopped mobile hero copy from being clamped.
- Removed duplicate `aria-pressed` markup on the All filter.

### Engineering

- Browser QA collection now excludes nested dependency/virtual-environment HTML, not just immediate parent names.
- Added eight browser regression cases and a targeted pull-request CI workflow.
- Existing directory regeneration reads and updates the checked-in page; it preserves these controls and script enhancements. No generated catalog data or prices changed.

## Prioritized next work (not yet completed)

### Days 1–7: a defensible narrow launch

1. Pick 3 workflow clusters already represented by real guides: AI assistants, coding assistants and automation. Use Search Console data if supplied; these are proposed clusters, not analytics-proven winners.
2. For the top 10 product profiles across those clusters, research official pricing/limits sources and record source URL, checked date, confidence and plan conditions. Use the existing evidence model, not disconnected static claims.
3. Manually check the corresponding category, comparison, alternatives and best-of pages against the same facts. Remove repetitive cross-links where they are irrelevant; do not mass-delete useful discovery links.
4. Review the two sitemap exclusions against publishing/alias policy. Keep intentional noindex pages out.
5. Run representative mobile/desktop functional journeys across every template family, including actual Firebase moderation in a safe environment. Automated static coverage is not a substitute.

### Days 8–14: decision utility

1. Add a source-backed comparison matrix for the prioritized guides: ideal buyer, avoid-if condition, free-plan limits, billable unit, minimum seats, integrations and unknowns.
2. Add a team/usage cost model only where the verified billing model supports it. Unknown cost stays unknown, not $0.
3. Validate discovery with five real buyer tasks; record time to a useful shortlist and decision confidence before/after.
4. Audit styles with actual request traces and Core Web Vitals. Consolidate CSS only with screenshot regression coverage; the repository has many overlapping overrides.

### Days 15–30: evidence and distribution

1. Recruit genuine first-hand reviews with consent and neutral moderation; disclose incentives/conflicts. Never import competitor reviews or generate testimonials.
2. Expand verified coverage only when research is complete; do not turn every catalog record into an indexed “review.”
3. Publish small original research assets from verified facts (pricing changes, credit limits, workflow overlap) and link relevant guides.
4. Use Search Console and consent-appropriate analytics to identify queries, failed searches and worthwhile comparison gaps.

## Definition of improvement

Targets below are acceptance goals, not measured results:

- Zero critical broken buyer journeys in prioritized clusters and 320–1440px regression checks.
- Every prioritized commercial fact has an official source, billing context and review date; no expired fact presented as current verification.
- A buyer can reach a relevant existing comparison in two selections.
- At least 80% of participants finish the five agreed shortlist tasks within two minutes (requires a real usability study).
- Track search-to-profile, comparison opens, empty searches and corrections separately from raw page count.
- Assess field p75 LCP <= 2.5s, INP <= 200ms and CLS <= 0.1 only when enough real-user data exists; local tests cannot establish these values.
- Organic clicks, ranking gains and revenue require real baseline and follow-up data. No short-term promise of beating G2/Capterra's traffic or reputation.

## Running QA

Install `requirements-qa.txt` in a virtual environment **outside the site tree**. Several legacy validators scan HTML recursively and can otherwise include dependency fixtures.

```sh
python -m playwright install chromium
python -m pytest -q
python scripts/site_audit.py
```

A compatible preinstalled browser can be selected with `TOOLNEST_CHROMIUM_PATH`. Native browser libraries must also be installed. Use the live preview to review `/tools/index.html` and `/compare/index.html` before merging. Changes remain on the working branch; this batch does not deploy or merge to main.
