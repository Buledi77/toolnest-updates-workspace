# ToolNest AI (`toolnestai.tech`)

AI stack, workflow exploration, and software decision platform featuring 633 researched tools, Decision Engine (`/tools/decision-engine.html`), Workflow Explorer (`/tools/workflow-explorer.html`), and Stack Analyzer (`/tools/stack-analyzer.html`).

Contact: founder@toolnestai.tech

## Local QA

Create a virtual environment outside the site tree (or in `.venv`) and install
`requirements-qa.txt`. Install the Playwright Chromium browser with
`python -m playwright install chromium`, then run `python -m pytest -q` from the
repository root. The Phase 3 tests generate their ignored reports before
checking them. If a compatible Chromium executable is already available,
`TOOLNEST_CHROMIUM_PATH` can point the browser QA runner to it.

The profile-header browser regression can also be run against a local server:
`BASE_URL=http://localhost:8000 CHROME_PATH=/path/to/chromium node tests/test_profile_header_browser.cjs`.
