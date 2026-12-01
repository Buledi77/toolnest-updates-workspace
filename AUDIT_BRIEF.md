# Phase 1: Mega Audit (Report First, No File Edits)
Audit ToolNest against G2 and Capterra across:
1. Mobile & desktop UX, layout cleanliness, contrast, and typography.
2. Search & discovery: instant live typeahead ("s" -> matching tools), hero results, category filtering, and side-by-side comparisons.
3. Brand mark, tool logos (reliable rendering + crisp fallbacks), pricing/free-tier clarity, and Best-Fit vs. Skip-If trade-offs.
4. Reviews architecture: star ratings, review submission flow, live per-tool review count & average rating updates on tool cards, and Firebase Firestore integration design.
5. TinyFish enrichment pipeline for `data/tools-v1.json` and existing `scripts/` + `tests/` setup.

## Phase 2: Execution After Approval
Implement the highest-impact upgrades cleanly across `index.html` and supporting scripts/modules, run existing/new verification tests locally, and leave ready for `git push` (no direct deploy).
