#!/usr/bin/env python3
"""Tests for the TinyFish staging-only enrichment client."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enrich_with_tinyfish as tinyfish  # noqa: E402


class TinyFishEnrichmentTests(unittest.TestCase):
    def test_only_authoritative_profiles_are_selected(self):
        tools = tinyfish.load_authoritative_tools()
        self.assertEqual(153, len(tools))
        self.assertTrue(all(tool.get("id") and tool.get("site") for tool in tools))

    def test_payload_requests_public_evidence_with_a_structured_result(self):
        payload = tinyfish.make_payload({"id": "sample", "name": "Sample", "site": "https://example.com"})
        self.assertEqual("https://example.com", payload["url"])
        self.assertIn("public pages only", payload["goal"])
        self.assertEqual("object", payload["output_schema"]["type"])
        self.assertIn("source_urls", payload["output_schema"]["properties"])

    def test_sse_parser_returns_only_completed_structured_results(self):
        response = iter([
            b'data: {"type":"STARTED","run_id":"run-1"}\n',
            b"\n",
            b'data: {"type":"COMPLETE","run_id":"run-1","status":"COMPLETED","timestamp":"2026-01-01","result":{"starting_paid_price":"$10"}}\n',
            b"\n",
        ])
        result = tinyfish.parse_sse(response)
        self.assertEqual("run-1", result["run_id"])
        self.assertEqual("$10", result["result"]["starting_paid_price"])

    def test_sse_parser_rejects_failed_runs(self):
        response = iter([
            b'data: {"type":"COMPLETE","run_id":"run-2","status":"FAILED","error":"blocked"}\n',
            b"\n",
        ])
        with self.assertRaises(tinyfish.TinyFishError):
            tinyfish.parse_sse(response)

    def test_output_path_cannot_escape_tinyfish_staging(self):
        with self.assertRaises(ValueError):
            tinyfish.staged_output_path("../outside.json")
        self.assertTrue(
            tinyfish.staged_output_path(None).is_relative_to(tinyfish.STAGING_DIR.resolve())
        )

    def test_dry_run_needs_no_key_and_makes_no_api_call(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "enrich_with_tinyfish.py"), "--tool-id", "semrush"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        report = json.loads(result.stdout)
        self.assertEqual("dry-run", report["mode"])
        self.assertEqual(0, report["api_calls"])
        self.assertEqual(["semrush"], [tool["tool_id"] for tool in report["tools"]])


if __name__ == "__main__":
    unittest.main()
