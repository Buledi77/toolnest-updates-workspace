"""Isolated design slice: actual catalogue, reversible URLs and honest states."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def workspace():
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, **({'executable_path': os.environ['TOOLNEST_CHROMIUM_PATH']} if os.environ.get('TOOLNEST_CHROMIUM_PATH') else {}))
            page = browser.new_page(); base = f'http://127.0.0.1:{server.server_port}'
            page.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
            yield page, base
            browser.close()
    finally:
        server.shutdown(); server.server_close(); thread.join()


def open_workspace(page, base, query=''):
    page.goto(base + '/ui/index.html' + query)
    page.wait_for_function("document.getElementById('result-status').textContent.includes('listing records')")


def test_real_counts_and_no_auto_dedup(workspace):
    page, base = workspace; open_workspace(page, base)
    total = len(json.loads((ROOT / 'data/tools-v1.json').read_text()))
    assert page.locator('#total-count').inner_text() == str(total)
    assert page.locator('#results tr').count() == 12
    page.locator('#query').fill('ChatGPT')
    assert page.locator('#results tr').count() == 2
    assert 'Shared profile route' in page.locator('#results').inner_text()
    assert page.locator('#result-status').inner_text() == f'2 of {total} listing records'


def test_search_url_filters_empty_and_restore(workspace):
    page, base = workspace; open_workspace(page, base, '?q=ChatGPT&sort=name-desc&campaign=preserve')
    assert page.locator('#query').input_value() == 'ChatGPT'
    assert page.locator('#sort').input_value() == 'name-desc'
    page.reload(); page.wait_for_selector('#results tr')
    assert page.locator('#results tr').count() == 2
    page.locator('#query').fill('no-such-record-984231')
    assert page.locator('#empty').is_visible()
    page.locator('#empty-reset').click()
    assert page.locator('#results tr').count() == 12
    assert 'campaign=preserve' in page.url
    assert 'q=' not in page.url
    page.locator('#category').select_option('Email Marketing')
    assert 'category=Email' in page.url
    assert all(value == 'Email Marketing' for value in page.locator('#results .category-text').all_inner_texts())


def test_keyboard_inspector_and_shortlist(workspace):
    page, base = workspace; open_workspace(page, base, '?q=ChatGPT')
    trigger = page.locator('.record-open').first
    trigger.focus(); page.keyboard.press('Enter')
    assert page.locator('#record-dialog').is_visible()
    assert 'Imported description' in page.locator('#record-dialog').inner_text()
    page.keyboard.press('Escape')
    assert not page.locator('#record-dialog').is_visible()
    assert trigger.evaluate('(el) => document.activeElement === el')
    page.locator('.save-button').first.click()
    assert page.locator('#saved-count').inner_text() == '1'
    page.locator('#open-shortlist').click()
    assert page.locator('.shortlist-item').count() == 1
    page.locator('#shortlist-content button').click()
    assert 'Nothing saved yet' in page.locator('#shortlist-content').inner_text()
    page.keyboard.press('Escape')
    page.locator('.save-button').first.click()
    page.reload(); page.wait_for_selector('#results tr')
    assert page.locator('#saved-count').inner_text() == '0'


def test_pagination_and_invalid_url_state(workspace):
    page, base = workspace; open_workspace(page, base, '?page=999999&sort=invalid&category=invalid')
    assert page.locator('#sort').input_value() == 'name'
    assert page.locator('#category').input_value() == ''
    assert page.locator('#next').is_disabled()
    page.locator('#previous').click()
    assert not page.locator('#next').is_disabled()


def test_fetch_failure_is_not_replaced_by_fake_data(workspace):
    page, base = workspace
    pattern = '**/data/tools-v1.json'
    page.route(pattern, lambda route: route.fulfill(status=503, body='Unavailable'))
    try:
        page.goto(base + '/ui/index.html')
        page.wait_for_selector('#error')
        assert page.locator('#results tr').count() == 0
        assert 'No sample results' in page.locator('#error').inner_text()
    finally:
        page.unroute(pattern)
    page.locator('#retry').click()
    page.wait_for_selector('#results tr')
    assert page.locator('#error').is_hidden()


@pytest.mark.parametrize('width', [390, 1440])
def test_responsive_page_has_no_document_overflow(workspace, width):
    page, base = workspace; page.set_viewport_size({'width': width, 'height': 1000})
    errors = []; page.on('pageerror', errors.append)
    try:
        open_workspace(page, base)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        output = ROOT / 'reports/design'; output.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(output / f'workspace-{width}.png'), full_page=True)
        assert not errors
    finally:
        page.remove_listener('pageerror', errors.append)


def test_unsafe_source_text_is_not_html(workspace):
    page, base = workspace
    data = [{'id':'fixture', 'name':'<img src=x onerror=alert(1)>', 'summary':'<script>bad()</script>', 'site':'javascript:alert(1)'}]
    pattern = '**/data/tools-v1.json'
    page.route(pattern, lambda route: route.fulfill(json=data))
    try:
        open_workspace(page, base)
        assert page.locator('#results img').count() == 0
        page.locator('.record-open').click()
        assert page.locator('#dialog-content a').count() == 1  # Profile only; unsafe website omitted.
        assert page.locator('#dialog-content img').count() == 0
        page.keyboard.press('Escape')
    finally:
        page.unroute(pattern)
