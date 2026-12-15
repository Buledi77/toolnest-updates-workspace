"""Buyer-facing discovery regressions using the same browser as existing QA."""
import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def browser_page():
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            executable = os.environ.get("TOOLNEST_CHROMIUM_PATH")
            browser = p.chromium.launch(headless=True, **({"executable_path": executable} if executable else {}))
            page = browser.new_page()
            base = f"http://127.0.0.1:{server.server_port}"
            # No analytics, fonts, or third-party requests needed for local QA.
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
            yield page, base
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_directory_research_filter_and_reload(browser_page):
    page, base = browser_page
    page.goto(base + "/tools/index.html")
    rows = page.locator('#toolnest-inline-catalog').text_content()
    import json
    expected = sum(bool(row.get("researchBacked")) for row in json.loads(rows))
    assert expected > 0
    page.locator('#researchOnly').check()
    assert 'research=1' in page.url
    assert f'of {expected} listings' in page.locator('#count').text_content()
    page.reload()
    assert page.locator('#researchOnly').is_checked()
    assert f'of {expected} listings' in page.locator('#count').text_content()
    page.locator('#clearBtn').click()
    assert not page.locator('#researchOnly').is_checked()
    assert 'research=' not in page.url


def test_empty_filter_and_invalid_sort(browser_page):
    page, base = browser_page
    page.goto(base + "/tools/index.html?sort=invalid&campaign=test")
    assert page.locator('#sort').input_value() == 'az'
    page.locator('#q').fill('no-such-tool-8675309')
    assert page.locator('#count').text_content() == '0 matching listings'
    assert 'q=no-such-tool-8675309' in page.url
    assert 'campaign=test' in page.url
    page.locator('#clearBtn').click()
    assert 'q=' not in page.url


def test_comparison_picker_both_directions(browser_page):
    page, base = browser_page
    page.goto(base + "/compare/index.html")
    assert page.locator('#comparison-picker').is_visible()
    assert page.locator('#compare-second').is_disabled()
    assert page.locator('#compare-open').is_hidden()
    for first, second in [('ChatGPT', 'Claude'), ('Claude', 'ChatGPT')]:
        page.locator('#compare-first').select_option(first)
        assert page.locator('#compare-open').is_hidden()
        page.locator('#compare-second').select_option(second)
        assert page.locator('#compare-open').get_attribute('href') == '/compare/chatgpt-vs-claude.html'
    page.locator('#compare-first').select_option('')
    assert page.locator('#compare-second').is_disabled()
    assert page.locator('#compare-open').get_attribute('href') is None


@pytest.mark.parametrize('width', [320, 390, 768, 1440])
def test_discovery_layout_and_keyboard(browser_page, width):
    page, base = browser_page
    page.set_viewport_size({'width': width, 'height': 900})
    for path in ['/tools/index.html', '/compare/index.html']:
        page.goto(base + path)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1')
    page.goto(base + '/tools/index.html')
    page.keyboard.press('Tab')
    assert page.locator('.directory-skip').evaluate('(el) => el === document.activeElement')
    page.keyboard.press('Enter')
    assert page.locator('#directory-search').evaluate('(el) => el === document.activeElement')


def test_comparison_guides_without_javascript(browser_page):
    page, base = browser_page
    context = page.context.browser.new_context(java_script_enabled=False)
    try:
        no_js = context.new_page()
        no_js.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
        no_js.goto(base + '/compare/index.html')
        assert no_js.locator('#comparison-picker').is_hidden()
        assert no_js.locator('.comparison-card').count() == 63
        assert no_js.locator('.comparison-card').first.is_visible()
    finally:
        context.close()


def test_workflow_explorer_selection_and_reset(browser_page):
    from playwright.sync_api import expect
    page, base = browser_page
    page.goto(base + '/tools/workflow-explorer.html')
    buttons = page.locator('#weWorkflows button')
    expect(buttons).to_have_count(9)
    buttons.first.click()
    expect(page.locator('#weResult')).to_contain_text('Identify requirements')
    assert 'workflow=' in page.url
    page.locator('#weReset').click()
    assert 'workflow=' not in page.url


def test_stack_analyzer_example_and_search(browser_page):
    from playwright.sync_api import expect
    page, base = browser_page
    page.goto(base + '/tools/stack-analyzer.html')
    page.locator('#saExampleStackBtn').click()
    expect(page.locator('#saCountBadge')).to_have_text('4')
    page.locator('#saSearch').fill('no-such-tool-8675309')
    expect(page.locator('#saToolList')).to_contain_text('No tools match')


def test_automation_estimator_uses_user_inputs(browser_page):
    from playwright.sync_api import expect
    page, base = browser_page
    page.goto(base + '/tools/automation-budget-estimator.html')
    expect(page.locator('#pricing-inputs .pricing-row')).to_have_count(4)
    page.locator('#monthly-runs').fill('1000')
    page.locator('#steps-per-run').fill('2')
    page.locator('#price-zapier').fill('20')
    page.locator('#allowance-zapier').fill('3000')
    page.locator('#calc-btn').click()
    expect(page.locator('#results-container')).to_contain_text('Zapier')
    expect(page.locator('#results-container')).to_contain_text('20')


def test_calculator_hides_unreviewed_pricing(browser_page):
    from playwright.sync_api import expect
    page, base = browser_page
    page.goto(base + '/tools/seo-cost-calculator.html')
    expect(page.locator('#result')).to_contain_text('Semrush: pricing needs source review; no estimate available')
    page.locator('#sites').fill('100')
    page.locator('#billing').select_option('monthly')
    expect(page.locator('#result')).not_to_contain_text('Loading')


@pytest.mark.parametrize('path', [
    'tools/automation-budget-estimator.html', 'tools/stack-analyzer.html',
    'tools/workflow-explorer.html', 'tools/seo-cost-calculator.html',
    'assets/price-and-limit-changes/embed/seo-calculator.html',
    'alternatives/chatgpt-alternatives.html', 'best/best-writing-tools.html',
])
def test_repaired_routes_have_no_uncaught_errors(browser_page, path):
    page, base = browser_page
    errors = []
    def collect(error):
        errors.append(str(error))
    page.on('pageerror', collect)
    try:
        page.goto(base + '/' + path)
        page.wait_for_load_state('networkidle')
        assert errors == []
    finally:
        page.remove_listener('pageerror', collect)


def test_decision_badge_rechecks_stale_bundle_in_browser(browser_page):
    """Even a stale bundle advertising strong evidence must render limited."""
    import json
    page, base = browser_page
    bundle = json.loads((ROOT / 'data/decision-engine-bundle.json').read_text())
    for tool in bundle['tools']:
        tool['evidence_confidence'] = {'level': 'strong', 'verified_count': 3, 'editorial_count': 0}
        tool['evidence_claims'] = [{'claim_id': 'synthetic-expired-' + str(i), 'status': 'verified',
            'scoring_state': 'VERIFIED_MATCH', 'verified_at': '2000-01-01', 'stale_after': '2000-02-01'} for i in range(3)]
    pattern = '**/data/decision-engine-bundle.json'
    page.route(pattern, lambda route: route.fulfill(json=bundle))
    try:
        with page.expect_response(lambda response: response.url.endswith('/data/decision-engine-bundle.json')):
            page.goto(base + '/tools/decision-engine.html')
        page.wait_for_function('!!window.ToolNestDecisionEvidence')
        page.locator('#deCategories .de-chip').first.click()
        page.locator('#deRunBtn').click()
        page.wait_for_selector('.de-card')
        text = page.locator('#deResults').inner_text()
        assert 'Limited evidence' in text
        assert 'Strong evidence' not in text
        assert 'Moderate evidence' not in text
        assert '0 supporting claims' in text
        card = page.locator('.de-card').first
        card.locator('.de-calculation summary').click()
        trace = card.locator('.de-calculation')
        assert 'Recorded match' in trace.inner_text()
        assert 'unknown/ineligible claims: 3' in trace.inner_text()
        assert 'not independent verification' in trace.inner_text()
        rows = trace.locator('tbody tr')
        assert rows.count() == 1  # Category-only criteria, no hidden weighting changes.
        assert rows.first.locator('td').last.inner_text() == '20 / 20'
    finally:
        page.unroute(pattern)
