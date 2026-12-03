#!/usr/bin/env python3
"""Validate footer landmarks and closing tags across generated HTML pages."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
EXEMPT_FILES = {
    Path("googlef7f3d54afb5d5344.html"),
    Path("assets/price-and-limit-changes/embed/seo-calculator.html"),
    Path("data/price-and-limit-changes/embed/seo-calculator.html"),
}


class FooterParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.footer_depth = 0
        self.footer_count = 0
        self.nested_footer = False
        self.orphan_closing = False
        self.open_at_end = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "footer":
            self.footer_count += 1
            if self.footer_depth:
                self.nested_footer = True
            self.footer_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() != "footer":
            return
        if self.footer_depth == 0:
            self.orphan_closing = True
        else:
            self.footer_depth -= 1


def main() -> int:
    failures: list[str] = []
    parsed = 0

    for path in sorted(ROOT.rglob("*.html")):
        if ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(ROOT)
        if rel in EXEMPT_FILES:
            continue
        parser = FooterParser()
        try:
            parser.feed(text)
            parser.close()
        except Exception as exc:
            failures.append(f"{path.relative_to(ROOT)}: parser error: {exc}")
            continue

        parsed += 1
        rel = path.relative_to(ROOT)
        if parser.footer_count != 1:
            failures.append(
                f"{rel}: expected 1 footer landmark, found {parser.footer_count}"
            )
        if parser.nested_footer:
            failures.append(f"{rel}: nested footer detected")
        if parser.orphan_closing:
            failures.append(f"{rel}: orphan </footer> closing tag")
        if parser.footer_depth:
            failures.append(f"{rel}: footer left open")

        malformed = re.findall(r"<footer(?![\s/>])", text, flags=re.IGNORECASE)
        if malformed:
            failures.append(f"{rel}: malformed footer opening tag")

        if re.search(r"</footer>\s*</footer>", text, flags=re.IGNORECASE):
            failures.append(f"{rel}: repeated footer closing tags")

    if failures:
        print(f"FAILED: {len(failures)} footer validation issue(s)")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print(f"PASS: validated {parsed} HTML files")
    print("PASS: exactly 1 footer landmark per page")
    print("PASS: all footer opening and closing tags are paired")
    print("PASS: no nested footers")
    print("PASS: no orphan closing tags")
    print("PASS: no malformed footer opening tags")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
