#!/usr/bin/env python3
"""Local-only design preview: isolated UI plus already-built public files."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Preview(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        path = unquote(urlsplit(path).path)
        if path == '/':
            path = '/ui/index.html'
        base = ROOT if path.startswith('/ui/') else ROOT / 'dist'
        candidate = (base / path.lstrip('/')).resolve()
        allowed = ROOT / 'ui' if path.startswith('/ui/') else ROOT / 'dist'
        if not candidate.is_relative_to(allowed.resolve()) or candidate.is_symlink():
            return str(ROOT / 'dist' / '__not_found__')
        return str(candidate)

    def list_directory(self, path):
        self.send_error(404)
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8010)
    args = parser.parse_args()
    if not (ROOT / 'dist/data/tools-v1.json').exists():
        raise SystemExit('Build the public artifact before starting the design preview')
    server = ThreadingHTTPServer(('0.0.0.0', args.port), Preview)
    print(f'Design workspace listening on 0.0.0.0:{args.port}', flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
