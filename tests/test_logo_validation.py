#!/usr/bin/env python3
"""Tests for the logo asset validator."""

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_logos import validate  # noqa: E402
from qa_logo_audit import audit_html_pages  # noqa: E402
from tool_page_ux import ensure_tool_page_ux  # noqa: E402


def png_bytes(width: int, height: int) -> bytes:
    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">II", width, height) + b"\x08\x06\x00\x00\x00"
    return signature + struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr


def page(body: str) -> str:
    return f"<!doctype html><html><head><title>t</title></head><body>{body}</body></html>"


class LogoValidationTests(unittest.TestCase):
    def test_real_site_has_no_logo_errors(self):
        errors, _warnings = validate(ROOT)
        self.assertEqual(errors, [])

    def test_researched_profiles_render_their_catalog_logos(self):
        self.assertEqual(audit_html_pages(), [])

    def test_profile_header_uses_configured_logo_instead_of_initials(self):
        source = (
            '<span class="pp-logo"><span aria-hidden="true">BO</span></span>'
            '<div id="tn-decision-summary"><span class="tn-pro-logo"><span>BO</span></span></div>'
        )
        result = ensure_tool_page_ux(source, "bolt")
        self.assertEqual(result.count('src="/assets/logos/bolt.png"'), 2)
        self.assertNotIn(">BO</span>", result)

    def test_unverified_product_mark_uses_initials_fallback(self):
        source = (
            '<span class="pp-logo"><img src="/assets/logos/github-copilot.png"></span>'
            '<div id="tn-decision-summary"><span class="tn-pro-logo">'
            '<img src="/assets/logos/github-copilot.png"></span></div>'
        )
        result = ensure_tool_page_ux(source, "github-copilot")
        self.assertNotIn("github-copilot.png", result)
        self.assertEqual(result.count(">GC</span>"), 2)

    def test_missing_logo_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.html"
            path.write_text(page('<img src="/assets/logos/nope.png" alt="">'), encoding="utf-8")
            errors, _ = validate(tmp)
            self.assertTrue(any("missing logo asset" in e for e in errors), errors)

    def test_empty_tile_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            category = Path(tmp) / "category"
            category.mkdir()
            (category / "dev.html").write_text(
                page('<div class="tile" aria-hidden="true"></div>'), encoding="utf-8"
            )
            errors, _ = validate(tmp)
            self.assertTrue(any("empty logo tile" in e for e in errors), errors)

    def test_small_logo_is_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            logos = Path(tmp) / "assets" / "logos"
            logos.mkdir(parents=True)
            (logos / "small.png").write_bytes(png_bytes(48, 48))
            (Path(tmp) / "page.html").write_text(
                page('<img src="/assets/logos/small.png" alt="">'), encoding="utf-8"
            )
            errors, warnings = validate(tmp)
            self.assertEqual(errors, [])
            self.assertTrue(any("below the 96px guideline" in w for w in warnings), warnings)

    def test_comparison_without_logo_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            compare = Path(tmp) / "compare"
            compare.mkdir()
            (compare / "a-vs-b.html").write_text(page("<h1>A vs B</h1>"), encoding="utf-8")
            errors, _ = validate(tmp)
            self.assertTrue(any("no tool logos" in e for e in errors), errors)

    def test_noindex_comparison_may_omit_logos(self):
        with tempfile.TemporaryDirectory() as tmp:
            compare = Path(tmp) / "compare"
            compare.mkdir()
            (compare / "a-vs-b.html").write_text(
                page('<meta name="robots" content="noindex,follow"><h1>A vs B</h1>'),
                encoding="utf-8",
            )
            errors, _ = validate(tmp)
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
