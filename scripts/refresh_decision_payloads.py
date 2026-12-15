#!/usr/bin/env python3
"""Refresh known decision-tool data islands without rewriting surrounding markup.

Only serializes structured source data. Never run prose/list cleanup on scripts.
Does not fetch sources, verify claims, or change editorial approval status.
"""
import json
import re
from pathlib import Path

from build_seo_cost_calculator import ledger, plans_from_ledger, ssr_summary

ROOT = Path(__file__).resolve().parents[1]


def script_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def replace_once(text, pattern, replacement):
    result, count = re.subn(pattern, lambda _: replacement, text, flags=re.S)
    if count != 1:
        raise ValueError(f"Expected one known payload boundary; found {count}")
    return result


def refresh():
    workflow = ROOT / "tools/workflow-explorer.html"
    text = workflow.read_text(encoding="utf-8")
    payload = json.loads((ROOT / "data/workflows/workflow-explorer-v1.json").read_text())["workflows"]
    catalogue = json.loads((ROOT / "data/tools-v1.json").read_text())
    known = {row["id"] for row in catalogue if row.get("id")}
    for row in payload:
        if not set(row["candidate_tools"]) <= known:
            raise ValueError("Workflow refers to an unknown authoritative catalogue ID")
        for route in row["relevant_comparisons"] + row["relevant_alternatives"]:
            if not (ROOT / route.lstrip("/")).is_file():
                raise ValueError(f"Workflow target is missing: {route}")
    text = replace_once(text, r"var WORKFLOWS = .*?;\s*(?=var VALID_IDS)",
                        "var WORKFLOWS = " + script_json(payload) + ";\n\n ")
    workflow.write_text(text, encoding="utf-8")
    calculator = ROOT / "tools/seo-cost-calculator.html"
    text = calculator.read_text(encoding="utf-8")
    data = plans_from_ledger(ledger())
    payload = script_json(data)
    text = replace_once(text, r'<script id="ledger-data" type="application/json">.*?</script>',
                        '<script id="ledger-data" type="application/json">' + payload + '</script>')
    text = re.sub(r"(<tbody>).*?(</tbody>)", lambda m: m[1] + ssr_summary(data) + m[2], text, count=1, flags=re.S)
    calculator.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    refresh()
