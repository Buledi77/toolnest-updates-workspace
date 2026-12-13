/* Run against a local server: BASE_URL=http://localhost:8000 CHROME_PATH=/path/to/chromium node tests/test_profile_header_browser.cjs */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const puppeteer = require('puppeteer');

// The original logo stylesheet contained no profile-layout import. Simulate a
// visitor retaining that cached CSS after the site is updated.
const oldLogoCss = fs.readFileSync(path.join(__dirname, '../assets/logo-frames.css'), 'utf8');

(async () => {
  const browser = await puppeteer.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    args: ['--no-sandbox'],
    headless: true,
  });
  try {
    for (const slug of ['ahrefs', 'adwisely', 'chatgpt', 'github-copilot', 'google-search-console', 'activecampaign']) {
      for (const width of [320, 360, 390, 620, 640, 768, 1440]) {
        const page = await browser.newPage();
        await page.setRequestInterception(true);
        page.on('request', request => {
          if (new URL(request.url()).pathname === '/assets/logo-frames.css') {
            request.respond({ status: 200, contentType: 'text/css', body: oldLogoCss });
          } else {
            request.continue();
          }
        });
        await page.setViewport({ width, height: 900 });
        await page.goto(`${process.env.BASE_URL || 'http://localhost:8000'}/tools/${slug}.html`, { waitUntil: 'load' });
        const result = await page.evaluate(() => {
          const logo = document.querySelector('.pp-logo').getBoundingClientRect();
          const title = document.querySelector('.pp-id h1').getBoundingClientRect();
          return {
            overlaps: logo.right > title.left + 1 && logo.left < title.right - 1 && logo.top < title.bottom - 1 && logo.bottom > title.top + 1,
            overflow: document.documentElement.scrollWidth > innerWidth + 1,
            actionOverflow: [...document.querySelectorAll('.pp-actions .pp-btn')].some(button => button.scrollWidth > button.clientWidth + 1),
          };
        });
        assert.deepEqual(result, { overlaps: false, overflow: false, actionOverflow: false }, `${slug} at ${width}px`);
        await page.close();
      }
    }
    console.log('Profile header checks passed for six profiles at seven widths.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
