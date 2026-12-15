# ToolNest v3 — evidence-first workspace architecture

Status: proposed target architecture with one working, isolated discovery slice.
Date: 2026-12-14. Owner requested a substantial architecture/design/UI/UX change. This does not constitute production-release approval.

## 1. Product decision

ToolNest should behave like a software-buying research workspace, not a landing page that sends visitors into hundreds of identical SEO cards. Its central object is a **buyer decision**, supported by distinct catalogue records, evidence, comparisons and explicit unknowns.

This is a product/information-architecture change, not an unjustified framework migration. Keep static publishing and the existing backend where they work; separate their responsibilities so a later framework choice is replaceable. No technology should erase provenance, source identity or accessible navigation.

## 2. Target boundaries

```text
Repository sources / future approved intake
  ├─ Identity registry: stable source records → approved entity mappings (pending)
  ├─ Claim ledger: attributed statements, source snapshots, dates, contradictions
  └─ Editorial workflow: collection → independent review → approval/correction
             │
             ▼
Build-time publishing contracts (versioned, read-only, scope explicit)
  ├─ Discovery projection: record identity, category, recorded description
  ├─ Profile projection: field evidence, missing information, limitations
  ├─ Comparison projection: compatible fields + evidence references
  └─ Decision projection: requirements, fit rules, exclusions, uncertainty
             │
             ▼
Experience modules with one design system
  Discover → inspect → shortlist → compare → decide → monitor/revisit
             │
             └─ No browser writes to evidence, identity or editorial approval

Authenticated services (separate future boundary)
  Review submissions / moderation / editorial RBAC / audit / corrections
  Server-side authorization, schema validation, rate limits, retention and restore
```

### Contracts, not shared mutable globals

| Boundary | Current authority | New rule | Migration condition |
|---|---|---|---|
| Source identity | Mixed `data/tools-v1.json` rows + sidecar | Never join by name or shared route alone | Independently approved alias/entity mapping |
| Factual claims | Legacy ledger | Public label cannot exceed approved field scope/freshness | Excerpts, dates, source ownership and reviewer approval |
| Discovery | Multiple embedded catalogues | One versioned read projection with explicit row/product denominator | Parity and source-identity fixtures before replacing old consumers |
| Decision rules | Existing browser rules | Fit is not evidence; each result exposes its calculation | Judged buyer-task set, bias/challenger tests and methodology approval |
| Presentation | Overlapping CSS/templates | Scoped tokens, shared primitives, distinct page families | Representative desktop/mobile/keyboard baselines |
| Admin | Offline CLIs and optional Firebase features | No prototype becomes a write endpoint | Authenticated RBAC, emulator/adversarial/restore evidence |
| Deployment | Explicit public allowlist | Preview and internal research never enter public artifact | Clean artifact test, staged smoke and owner approval |

The current `ui/` prototype reads the existing public catalogue through a strict local adapter. It does **not** pretend that the proposed approved discovery/profile APIs already exist. It does not fetch the internal sidecar into a public experience. Its adapter is temporary until a versioned projection is accepted.

## 3. Information architecture / distinct page families

1. **Discover** — search, actual-data facets, record inspector, recoverable zero results, source-aware shortlist. No advertising-driven ranking.
2. **Product research dossier** — product identity first; fit/limitations, field-level evidence and pricing context next. Pricing, source verification and hands-on sections remain separate.
3. **Comparison workbench** — buyer-selected criteria with side-by-side evidence and unknowns, not generic star charts. Preserve product variants and billing context.
4. **Decision workspace** — requirements and trade-offs; rule-level explanations, uncertainty and exclusions. Scores are not scientific certainty.
5. **Stack review** — actual tool inventory, overlap and dependency assumptions; no invented savings.
6. **Research library** — original methods, dated research notes and corrections; not another catalogue template.
7. **Research operations** — authenticated assignments, evidence collection and independent editorial gates; separate from buyer UI.

Navigation connects these families, but each has its own layout and content density. An editorial guide must not use the same table or controls as a comparison workspace.

## 4. Engineering decisions

- **ADR-01: isolate before migration.** New UI lives in `ui/`; production routes and legacy styles are not overwritten. Preview source is excluded from Vercel upload and the public artifact.
- **ADR-02: no new framework by default.** Semantic HTML, scoped CSS and small browser modules are sufficient for this slice. Reconsider only against measured complexity and maintainability requirements.
- **ADR-03: source identity is visible.** Duplicate route rows remain separate; inspector shows the source key and marks shared routes. This may be less tidy than destructive deduplication but is more truthful.
- **ADR-04: no implicit approval.** Recorded source labels are displayed as recorded labels, never promoted to new verification badges. No pricing or user ratings are invented.
- **ADR-05: privacy by construction for prototype.** No analytics, account simulation, network AI call or persistent storage. Shortlist is in memory and resets on reload. Following a link to an existing production-style page is outside the prototype's no-tracking scope.
- **ADR-06: reversible filters.** Query, category, recorded-label filter, order and page are URL state. Unknown filter values recover safely. Unrelated URL parameters survive.
- **ADR-07: honest failure.** Network/data failure has retry and existing-directory fallback, not fabricated demo records. Empty and error states are distinct.

## 5. Software-house work packages

These are responsibilities represented by this agent's work, not claims that independent humans or multiple agents performed review.

| Responsibility | Deliverable now | Next dependency / acceptance |
|---|---|---|
| Product/research | Buyer-task IA and evidence boundaries | Real participant study; independent research still pending |
| Architecture | Boundaries, ADRs, migration sequence | Versioned read-projection contract and source parity |
| Design | Custom discovery layout, tokens, responsive states | Owner design direction review, additional page-family prototypes |
| Frontend | Real-data search/filter, inspector, tab-only shortlist | Mobile + keyboard tests, field-safe adapter |
| Backend/security | Explicit no-write boundary and preview isolation | Auth/RBAC design and emulator evidence before admin work |
| QA | Actual browser flows and screenshots | Cross-browser, manual screen reader and real usability study |

## 6. Migration sequence and release gates

1. **This checkpoint:** agree on architecture/direction using a working discovery preview. Existing pages remain available.
2. Introduce a reviewed, deterministic discovery projection and relevance fixtures; do not rename/merge products to make the UI cleaner.
3. Build distinct profile and comparison prototypes with actual field-level evidence and empty states.
4. Consolidate shared tokens/components after proving at least three different page families; do not mass-replace styles blindly.
5. Promote selected routes in a small reversible batch. Preserve URLs, canonicals, redirects, metadata, keyboard navigation and noindex decisions.
6. Run source/bundle parity tests, browser journeys, all-route smoke, accessibility and performance checks; document unresolved failures.
7. Obtain explicit release approval, deploy in stages, monitor and exercise rollback.

## 7. Risks still open

Legacy taxonomy and summaries contain inconsistent granularity and boilerplate; prototype displays that honestly rather than inventing richer product claims. Displaying imported labels may still confuse buyers, hence repeated recorded-label context and inspector disclaimer. Shared routes need independent entity review. Buyer task success, evidence quality, live IAM, production privacy, field performance and comparative advantage are not established by a new visual design.

**Not complete:** a site-wide redesign, approved entity architecture migration, authenticated admin, independent research or production launch. This document defines how those should proceed without losing the evidence controls already built.
