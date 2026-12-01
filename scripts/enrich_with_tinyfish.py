#!/usr/bin/env python3
"""Collect public pricing-page evidence with TinyFish into a review-only staging file."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "tools-v1.json"
STAGING_DIR = ROOT / "data" / "staging" / "tinyfish"
API_URL = "https://agent.tinyfish.ai/v1/automation/run-sse"


class TinyFishError(RuntimeError):
    """Raised when TinyFish returns an invalid or unsuccessful automation run."""


def load_authoritative_tools() -> list[dict[str, Any]]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    rows = data if isinstance(data, list) else data.get("tools", [])
    tools = [
        row for row in rows
        if isinstance(row, dict) and row.get("id") and row.get("site")
    ]
    if not tools:
        raise ValueError(f"No authoritative tools with official sites found in {CATALOG_PATH}")
    return tools


def make_payload(tool: dict[str, Any]) -> dict[str, Any]:
    name = str(tool["name"]).strip()
    site = str(tool["site"]).strip()
    return {
        "url": site,
        "goal": (
            f"On the official website for {name}, find its public pricing page and report "
            "the current starting paid price, billing interval, any permanent free plan "
            "or free trial, and notable plan limits. Use public pages only: do not sign in, "
            "submit forms, or use private data. Do not infer missing prices. For each fact, "
            "include the exact official source URL and a short supporting quote. Return "
            "unknown when a fact is not publicly stated."
        ),
        "browser_profile": "lite",
        "agent_config": {
            "mode": "strict",
            "max_steps": 30,
            "max_duration_seconds": 300
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "pricing_page_url": {"type": "string"},
                "starting_paid_price": {"type": "string"},
                "billing_interval": {"type": "string"},
                "free_plan_or_trial": {"type": "string"},
                "plan_limits": {"type": "string"},
                "evidence": {"type": "string"},
                "source_urls": {"type": "array", "items": {"type": "string"}}
            },
            "required": [
                "pricing_page_url",
                "starting_paid_price",
                "billing_interval",
                "free_plan_or_trial",
                "plan_limits",
                "evidence",
                "source_urls"
            ]
        }
    }


def parse_sse(response: Any) -> dict[str, Any]:
    data_lines: list[str] = []
    completed: dict[str, Any] | None = None

    def consume_event() -> None:
        nonlocal completed, data_lines
        if not data_lines:
            return
        payload = "\n".join(data_lines)
        data_lines = []
        if payload == "[DONE]":
            return
        try:
            event = json.loads(payload)
        except json.JSONDecodeError as error:
            raise TinyFishError("TinyFish returned malformed SSE event data.") from error
        if event.get("type") == "COMPLETE":
            completed = event

    for raw_line in response:
        line = raw_line.decode("utf-8").rstrip("\r\n")
        if not line:
            consume_event()
        elif line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
    consume_event()

    if completed is None:
        raise TinyFishError("TinyFish stream ended without a COMPLETE event.")
    if completed.get("status") != "COMPLETED":
        detail = completed.get("error") or completed.get("status") or "unknown status"
        raise TinyFishError(f"TinyFish automation did not complete: {detail}")
    result = completed.get("result")
    if not isinstance(result, dict):
        raise TinyFishError("TinyFish completed without a structured result.")
    return {
        "run_id": completed.get("run_id"),
        "result": result,
        "completed_at": completed.get("timestamp")
    }


def run_tinyfish(tool: dict[str, Any], api_key: str, timeout: int) -> dict[str, Any]:
    request_data = json.dumps(make_payload(tool)).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=request_data,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "X-API-Key": api_key
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return parse_sse(response)
    except urllib.error.HTTPError as error:
        raise TinyFishError(f"TinyFish returned HTTP {error.code}.") from error
    except urllib.error.URLError as error:
        raise TinyFishError(f"TinyFish request failed: {error.reason}") from error
    except TimeoutError as error:
        raise TinyFishError(f"TinyFish request timed out after {timeout} seconds.") from error


def staged_output_path(value: str | None) -> Path:
    if value:
        candidate = Path(value)
        if not candidate.is_absolute():
            candidate = ROOT / candidate
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidate = STAGING_DIR / f"enrichment-{stamp}.json"
    candidate = candidate.resolve()
    try:
        candidate.relative_to(STAGING_DIR.resolve())
    except ValueError as error:
        raise ValueError(f"Output must stay under {STAGING_DIR.relative_to(ROOT)}.") from error
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="Call TinyFish; default mode is a no-network dry run.")
    parser.add_argument("--tool-id", action="append", dest="tool_ids", help="Limit execution to this authoritative tool ID; repeatable.")
    parser.add_argument("--limit", type=int, help="Limit the selected tools, useful for a small paid pilot.")
    parser.add_argument("--timeout", type=int, default=330, help="Per-tool HTTP timeout in seconds (default: 330).")
    parser.add_argument("--output", help="Write results under data/staging/tinyfish/ (execution only).")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.limit is not None and args.limit < 1:
        raise SystemExit("--limit must be a positive integer.")
    if args.timeout < 1:
        raise SystemExit("--timeout must be a positive integer.")

    tools = load_authoritative_tools()
    by_id = {tool["id"]: tool for tool in tools}
    if args.tool_ids:
        unknown = sorted(set(args.tool_ids) - set(by_id))
        if unknown:
            raise SystemExit("Unknown or non-authoritative tool ID(s): " + ", ".join(unknown))
        tools = [by_id[tool_id] for tool_id in dict.fromkeys(args.tool_ids)]
    if args.limit is not None:
        tools = tools[:args.limit]

    if not args.execute:
        preview = {
            "mode": "dry-run",
            "api_calls": 0,
            "authoritative_tools_selected": len(tools),
            "tools": [
                {
                    "tool_id": tool["id"],
                    "name": tool["name"],
                    "official_site": tool["site"],
                    "request": make_payload(tool)
                }
                for tool in tools
            ],
            "output_policy": "Execution results are written only under data/staging/tinyfish/."
        }
        print(json.dumps(preview, indent=2, ensure_ascii=False))
        return 0

    api_key = os.environ.get("TINYFISH_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("--execute requires the TINYFISH_API_KEY environment variable.")
    output_path = staged_output_path(args.output)
    report: dict[str, Any] = {
        "pipeline": "tinyfish_pricing_enrichment",
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "mode": "execute",
        "catalog_policy": "153 authoritative id records only; no catalog files are modified",
        "results": []
    }
    failures = 0

    for tool in tools:
        try:
            result = run_tinyfish(tool, api_key, args.timeout)
            report["results"].append({
                "tool_id": tool["id"],
                "name": tool["name"],
                "official_site": tool["site"],
                "status": "completed",
                **result
            })
        except TinyFishError as error:
            failures += 1
            report["results"].append({
                "tool_id": tool["id"],
                "name": tool["name"],
                "official_site": tool["site"],
                "status": "error",
                "error": str(error)
            })
            print(f"{tool['id']}: {error}", file=sys.stderr)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Staged {len(report['results'])} result(s) in {output_path.relative_to(ROOT)}.")
    print(f"Failures: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
