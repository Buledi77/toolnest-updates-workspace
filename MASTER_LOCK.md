# ToolNest Locked Product & Engineering Direction

1. **Design, Colors, UI & UX (Non-Negotiable):**
   - Never sacrifice visual craft, color harmony, spacing, contrast, or desktop + mobile usability.
   - Beat G2 and Capterra on clarity and speed: fast discovery, structured "Best fit" vs "Skip if", transparent pricing/free-tier cues, crisp logos/monograms, and effortless mobile ergonomics.

2. **Benchmarking Without Copying:**
   - Use G2 and Capterra as benchmarks for buyer utility (categories, comparisons, reviews, buyer insights), not visual clones.
   - Keep ToolNest sharper, cleaner, and less cluttered, with zero unsupported trust claims.

3. **Live Reviews & Firebase Automation:**
   - Connect reviews to Firebase Firestore (`firebase-reviews.js`) so submissions persist globally, sync counts and star ratings on tool cards, and support clean moderation without manual friction.

4. **Targeted TinyFish Enrichment ($38 Budget Discipline):**
   - Use TinyFish (`scripts/enrich_with_tinyfish.py`) strictly on the 153 researched profiles first (staged under `data/staging/tinyfish/`), verifying pricing, free tiers, and product facts with human review before merging.

5. **Credit & Deployment Discipline:**
   - Keep Copilot prompts short and batched to protect remaining credits.
   - Never run direct deploy commands; push to `main` for subdomain verification before locking homepage/pages.
