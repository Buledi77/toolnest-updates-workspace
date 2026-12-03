#!/usr/bin/env python3
"""Fail validation when comparison-page CTA structures are malformed or inaccessible."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import re


ROOT = Path(__file__).resolve().parents[1]
COMPARE_DIR = ROOT / "compare"


class CTAParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.nested_anchors = 0
        self.anchor_in_button = 0
        self.button_in_anchor = 0
        self.buttons: list[dict[str, str | None]] = []
        self.anchors: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        values = dict(attrs)
        if tag == "a":
            if "a" in self.stack:
                self.nested_anchors += 1
            if "button" in self.stack:
                self.button_in_anchor += 1
            self.stack.append("a")
            self.anchors.append(values)
        elif tag == "button":
            if "a" in self.stack:
                self.anchor_in_button += 1
            self.stack.append("button")
            self.buttons.append(values)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("a", "button") and tag in self.stack:
            index = len(self.stack) - 1 - self.stack[::-1].index(tag)
            del self.stack[index:]


def main() -> int:
    failures: list[str] = []
    detail_pages = 0
    malformed_ctas = 0
    nested_anchors = 0
    invalid_button_structures = 0
    inaccessible_ctas = 0
    broken_compare_links = 0
    duplicate_visit_ctas = 0

    pages = sorted(COMPARE_DIR.glob("*.html"))
    for path in pages:
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(ROOT)
        parser = CTAParser()
        try:
            parser.feed(text)
            parser.close()
        except Exception as exc:
            failures.append(f"{rel}: parser error: {exc}")
            continue

        malformed = len(re.findall(r'target="_blank"\s*<', text, flags=re.IGNORECASE))
        malformed += len(re.findall(r">\s*span\s+class=\"sr\"", text, flags=re.IGNORECASE))
        malformed_ctas += malformed
        if malformed:
            failures.append(f"{rel}: {malformed} malformed CTA opening(s)")

        nested_anchors += parser.nested_anchors
        invalid_button_structures += parser.anchor_in_button + parser.button_in_anchor
        if parser.nested_anchors:
            failures.append(f"{rel}: nested anchor elements")
        if parser.anchor_in_button or parser.button_in_anchor:
            failures.append(f"{rel}: invalid anchor/button nesting")

        for attrs in parser.anchors:
            href = attrs.get("href") or ""
            if attrs.get("target") == "_blank":
                rel_values = set((attrs.get("rel") or "").lower().split())
                if "noopener" not in rel_values:
                    inaccessible_ctas += 1
                    failures.append(f"{rel}: target=_blank link missing noopener: {href}")
                if "nofollow" not in rel_values:
                    inaccessible_ctas += 1
                    failures.append(f"{rel}: outbound CTA missing nofollow: {href}")

        for match in re.finditer(r'<a\b[^>]*href="([^"]+/compare/[^"#?]+\.html)"[^>]*>', text, re.I):
            href = match.group(1)
            target = ROOT / href.lstrip("/")
            if not target.is_file():
                broken_compare_links += 1
                failures.append(f"{rel}: broken compare link: {href}")

        visit_matches = re.findall(
            r'<a\b(?=[^>]*target="_blank")(?=[^>]*class="[^"]*\b(?:btn|pp-btn|tn-b-cta)\b[^"]*")[^>]*href="([^"]+)"[^>]*>\s*Visit\s+',
            text,
            re.I,
        )
        counts = Counter(visit_matches)
        duplicates = sum(count - 1 for count in counts.values() if count > 1)
        duplicate_visit_ctas += duplicates
        if duplicates:
            failures.append(f"{rel}: {duplicates} duplicate Visit CTA(s)")

        if path.name != "index.html":
            detail_pages += 1
            if not re.search(r'<a\b[^>]*class="[^"]*\b(?:btn|pp-btn|tn-b-cta)\b[^"]*"[^>]*>', text, re.I):
                failures.append(f"{rel}: missing primary compare action")

        for attrs in parser.buttons:
            if attrs.get("type") is None and "cmp-cat-chip" in (attrs.get("class") or ""):
                invalid_button_structures += 1
                failures.append(f"{rel}: cmp category filter missing type=button")

    if not pages:
        failures.append("compare/: no comparison HTML pages found")

    if failures:
        print(f"FAILED: {len(failures)} comparison CTA issue(s)")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print(f"PASS: validated {len(pages)} comparison HTML pages")
    print(f"PASS: malformed CTA openings = {malformed_ctas}")
    print(f"PASS: nested anchors = {nested_anchors}")
    print(f"PASS: invalid button structures = {invalid_button_structures}")
    print(f"PASS: inaccessible CTA findings = {inaccessible_ctas}")
    print(f"PASS: broken compare links = {broken_compare_links}")
    print(f"PASS: duplicate Visit CTAs = {duplicate_visit_ctas}")
    print(f"PASS: detail pages with primary actions checked = {detail_pages}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
