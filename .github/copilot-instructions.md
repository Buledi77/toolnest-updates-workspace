# ToolNest Standards
- Static directory + Python build scripts (`scripts/`, `data/tools-v1.json`, `index.html`, `tools/`, `compare/`, `best/`).
- Beat G2 and Capterra on clarity, speed, mobile + desktop UX, buyer decision trade-offs (Best fit, Skip if, pricing/free tier, side-by-side comparisons), and live user reviews.
- Use Firebase Firestore for persistent reviews + tool review counters/stars, with safe local fallback when keys are unconfigured.
- Support TinyFish enrichment (`scripts/enrich_with_tinyfish.py`) for data verification.
- Never run direct deploy commands; only edit/verify locally and leave clean changes for `git push`.
