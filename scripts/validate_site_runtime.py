#!/usr/bin/env python3
"""Release gate: parse Python sources, executable JS, and HTML JSON data islands.

Parsing does not execute page code, fetch URLs or mutate files. Requires Node.js.
"""
import ast
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE_DIRS = ("tools", "compare", "alternatives", "category", "best", "goals", "authors", "assets")


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.current = None
        self.blocks = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            self.current = [dict(attrs), "", self.getpos()[0]]

    def handle_data(self, text):
        if self.current is not None:
            self.current[1] += text

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self.current is not None:
            self.blocks.append(self.current)
            self.current = None


def validate(root=ROOT):
    root = Path(root)
    errors, javascript = [], []
    pages = sorted(set(root.glob("*.html")) | {p for d in PAGE_DIRS for p in (root / d).rglob("*.html")})
    json_blocks = 0
    for page in pages:
        parser = Scripts()
        parser.feed(page.read_text(encoding="utf-8"))
        for attrs, source, line in parser.blocks:
            if attrs.get("src") or not source.strip():
                continue
            kind = attrs.get("type", "").lower()
            location = f"{page.relative_to(root)}:{line}"
            if kind in {"application/json", "application/ld+json", "importmap"}:
                json_blocks += 1
                try:
                    json.loads(source)
                except ValueError as exc:
                    errors.append(f"{location}: invalid JSON data island: {exc}")
            elif kind in {"", "text/javascript", "application/javascript", "module"}:
                javascript.append({"location": location, "source": source, "module": kind == "module"})
    for path in sorted((root / "assets").rglob("*.js")):
        source = path.read_text(encoding="utf-8")
        javascript.append({"location": str(path.relative_to(root)), "source": source,
                           "module": bool(re.search(r"^\s*(?:export|import)\s", source, re.M))})
    python_count = 0
    for path in sorted((root / "scripts").rglob("*.py")):
        python_count += 1
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path.relative_to(root)))
        except SyntaxError as exc:
            errors.append(f"{path.relative_to(root)}:{exc.lineno}: {exc.msg}")
    program = """
const fs = require('node:fs'), vm = require('node:vm');
const errors = [];
for (const block of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  try {
    if (block.module) new vm.SourceTextModule(block.source, {identifier: block.location});
    else new vm.Script(block.source, {filename: block.location});
  } catch (error) { errors.push(block.location + ': ' + error.message); }
}
process.stdout.write(JSON.stringify(errors));
"""
    try:
        result = subprocess.run(["node", "--experimental-vm-modules", "-e", program], input=json.dumps(javascript),
                                text=True, capture_output=True, check=True)
        errors.extend(json.loads(result.stdout))
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        errors.append(f"JavaScript parser unavailable or failed: {exc}")
    return {"html_pages": len(pages), "javascript_blocks_and_files": len(javascript),
            "json_data_islands": json_blocks, "python_sources": python_count, "errors": errors}


if __name__ == "__main__":
    report = validate()
    print(json.dumps(report, indent=2))
    sys.exit(bool(report["errors"]))
