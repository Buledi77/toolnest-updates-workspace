#!/usr/bin/env python3
"""Tests for the TinyFish staging-only enrichment client."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_default_budget_caps_profile_pilot_at_79_max_cost_runs(self):
        scheduled, deferred = tinyfish.budget_plan(
            tinyfish.load_authoritative_tools(), tinyfish.MAX_AGENT_STEPS, tinyfish.Decimal("0")
        )
        self.assertEqual(79, len(scheduled))
        self.assertEqual(74, len(deferred))
        self.assertEqual(
            tinyfish.Decimal("37.92"),
            tinyfish.PRICE_PER_STEP_USD * tinyfish.MAX_AGENT_STEPS * len(scheduled),
        )

    def test_worst_case_budget_reservations_cannot_exceed_38_dollars(self):
        with tempfile.TemporaryDirectory() as temporary:
            staging = Path(temporary)
            ledger = staging / "ledger.sqlite3"
            with patch.object(tinyfish, "STAGING_DIR", staging), patch.object(tinyfish, "LEDGER_PATH", ledger):
                for index in range(79):
                    self.assertIsNotNone(tinyfish.reserve_run_budget(str(index), 30))
                self.assertIsNone(tinyfish.reserve_run_budget("over-budget", 30))
                self.assertEqual(tinyfish.Decimal("37.92"), tinyfish.reserved_budget())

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
        self.assertEqual("38.00", report["budget_usd"])
        self.assertEqual(30, report["max_agent_steps"])


if __name__ == "__main__":
    unittest.main()
