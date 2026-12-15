#!/usr/bin/env python3
"""Read-only Chromium smoke across every built HTML page at mobile/desktop sizes.

External requests and writes are blocked. This is initial-render QA, not a claim
of production integration, full accessibility, or real-user performance testing.
"""
import argparse
import asyncio
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass


async def inspect(directory):
    pages = sorted(directory.rglob('*.html'))
    if not pages:
        raise ValueError('Build artifact has no HTML pages')
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(QuietHandler, directory=str(directory)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    results = []
    try:
        async with async_playwright() as p:
            executable = os.environ.get('TOOLNEST_CHROMIUM_PATH')
            browser = await p.chromium.launch(headless=True, **({'executable_path': executable} if executable else {}))
            queue = asyncio.Queue()
            for path in pages:
                queue.put_nowait(path.relative_to(directory).as_posix())

            async def worker():
                context = await browser.new_context()
                await context.route('**/*', lambda route: route.continue_() if
                                    route.request.method in ['GET', 'HEAD'] and route.request.url.startswith(base + '/')
                                    else route.abort())
                page = await context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                while not queue.empty():
                    path = queue.get_nowait()
                    for width in [390, 1440]:
                        errors.clear()
                        row = {'path': path, 'width': width}
                        try:
                            await page.set_viewport_size({'width': width, 'height': 900})
                            response = await page.goto(base + '/' + path, wait_until='load', timeout=15000)
                            await page.wait_for_timeout(60)
                            row.update(status=response.status if response else None,
                                       overflow=await page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'),
                                       errors=list(errors))
                        except Exception as exc:
                            row['errors'] = [str(exc)[:500]]
                        results.append(row)
                    queue.task_done()
                await context.close()

            await asyncio.gather(*[worker() for _ in range(4)])
            await browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    failures = [row for row in results if row.get('status') != 200 or row.get('errors') or row.get('overflow')]
    return {'routes': len(pages), 'observations': len(results), 'failures': failures,
            'scope': 'local initial render; writes/external requests blocked; Chromium 390px/1440px',
            'results': sorted(results, key=lambda row: (row['path'], row['width']))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=ROOT / 'dist')
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/public-artifact-smoke.json')
    args = parser.parse_args()
    report = asyncio.run(inspect(args.directory.resolve()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(f"Routes: {report['routes']}; observations: {report['observations']}; failures: {len(report['failures'])}")
    return bool(report['failures'])


if __name__ == '__main__':
    raise SystemExit(main())
