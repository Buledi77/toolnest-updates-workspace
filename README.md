# ToolNest AI (`toolnestai.tech`)

AI stack, workflow exploration, and software decision platform featuring 633 researched tools, Decision Engine (`/tools/decision-engine.html`), Workflow Explorer (`/tools/workflow-explorer.html`), and Stack Analyzer (`/tools/stack-analyzer.html`).

Contact: founder@toolnestai.tech

## Local QA

Create a virtual environment **outside the site tree** and install
`requirements-qa.txt`. Some legacy validators scan HTML recursively, so an
in-tree environment can cause dependency HTML fixtures to be audited as pages. Install the Playwright Chromium browser with
`python -m playwright install chromium`, then run `python -m pytest -q` from the
repository root. The Phase 3 tests generate their ignored reports before
checking them. If a compatible Chromium executable is already available,
`TOOLNEST_CHROMIUM_PATH` can point the browser QA runner to it.

The profile-header browser regression can also be run against a local server:
`BASE_URL=http://localhost:8000 CHROME_PATH=/path/to/chromium node tests/test_profile_header_browser.cjs`.

## Release artifact (local; does not deploy)

```sh
python scripts/validate_site_runtime.py
python scripts/build_decision_engine_data.py
python scripts/validate_bundle_freshness.py
python scripts/build_public_artifact.py
python scripts/smoke_public_artifact.py
```

The proposed Vercel build serves the allowlisted `dist/` artifact, not the repository
root. Only approved runtime JSON is copied; build inputs and research records stay
out of public output. The smoke runner checks every built HTML page at mobile and
desktop widths with external requests and writes blocked. Review the remaining
release blockers in `docs/releases/local-hardening-2026-12-14/RELEASE-REPORT.md`;
local checks are not production deployment or live Firebase certification.
