import json
import os
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(".")
OUT_DIR = ROOT / "data" / "catalog" / "tools"
REPORT_PATH = ROOT / "data" / "catalog" / "migration_report.json"


def load_json_safe(path: Path):
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"_error": str(e), "_path": str(path)}


def normalize_list(val):
    if not val:
        return []
    if isinstance(val, list):
        return val
    return [val]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tools_index = load_json_safe(ROOT / "data" / "tools.json")
    tools_v1 = load_json_safe(ROOT / "data" / "tools-v1.json")

    v1_dir = ROOT / "data" / "tools"
    v2_dir = ROOT / "tools-v2"

    discovered_ids = set()

    # Collect IDs from data/tools/*.json
    v1_map = {}
    if v1_dir.exists() and v1_dir.is_dir():
        for p in sorted(v1_dir.glob("*.json")):
            tool_id = p.stem
            discovered_ids.add(tool_id)
            v1_map[tool_id] = load_json_safe(p) or {}

    # Collect IDs from tools-v2/*.json (or nested)
    v2_map = {}
    if v2_dir.exists() and v2_dir.is_dir():
        for p in sorted(v2_dir.rglob("*.json")):
            tool_id = p.stem
            discovered_ids.add(tool_id)
            v2_map[tool_id] = load_json_safe(p) or {}

    # Also check tools.json if list or dict
    index_map = {}
    if isinstance(tools_index, list):
        for item in tools_index:
            if isinstance(item, dict) and item.get("id"):
                tid = str(item["id"])
                discovered_ids.add(tid)
                index_map[tid] = item
    elif isinstance(tools_index, dict):
        for k, v in tools_index.items():
            if isinstance(v, dict):
                tid = str(v.get("id") or k)
                discovered_ids.add(tid)
                index_map[tid] = v

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_discovered_ids": len(discovered_ids),
        "v1_file_count": len(v1_map),
        "v2_file_count": len(v2_map),
        "missing_fields_summary": {
            "missing_name": [],
            "missing_official_url": [],
            "missing_skip_if": [],
            "missing_limitations": [],
            "missing_pricing_checked_on": [],
            "missing_alternatives": [],
        },
        "tools_written": [],
    }

    for tid in sorted(discovered_ids):
        src_v1 = v1_map.get(tid, {})
        src_v2 = v2_map.get(tid, {})
        src_idx = index_map.get(tid, {})

        # Merge priority: v2 -> v1 -> index
        factual = src_v2.get("factual_profile", {}) if isinstance(src_v2, dict) else {}
        editorial = src_v2.get("editorial", {}) if isinstance(src_v2, dict) else {}
        evidence = src_v2.get("evidence", {}) if isinstance(src_v2, dict) else {}
        pricing_v2 = src_v2.get("pricing", {}) if isinstance(src_v2, dict) else {}
        pricing_v1 = src_v1.get("pricing", {}) if isinstance(src_v1, dict) else {}
        monetization = src_v2.get("monetization", {}) if isinstance(src_v2, dict) else {}

        name = (
            src_v2.get("name")
            or factual.get("name")
            or src_v1.get("name")
            or src_idx.get("name")
            or tid
        )
        official_url = (
            src_v2.get("official_url")
            or factual.get("official_url")
            or src_v1.get("official_url")
            or src_idx.get("url")
            or ""
        )

        skip_if = normalize_list(
            src_v2.get("skip_if")
            or editorial.get("not_recommended_for")
            or src_v1.get("skip_if")
        )
        limitations = normalize_list(
            src_v2.get("limitations")
            or factual.get("limitations")
            or src_v1.get("limitations")
        )
        alternatives = normalize_list(
            src_v2.get("alternatives")
            or src_v1.get("alternatives")
        )

        checked_on = (
            pricing_v2.get("checked_on")
            or pricing_v1.get("checked_on")
            or evidence.get("last_verified_at")
            or ""
        )

        canonical_record = {
            "id": tid,
            "slug": src_v2.get("slug") or src_v1.get("slug") or tid,
            "name": name,
            "aliases": normalize_list(src_v2.get("aliases") or factual.get("aliases") or src_v1.get("aliases")),
            "official_url": official_url,
            "logo": src_v2.get("logo") or src_v1.get("logo") or "",
            "status": src_v2.get("status") or src_v1.get("status") or "active",
            "categories": normalize_list(src_v2.get("categories") or src_v1.get("categories") or src_idx.get("category")),
            "summary": (src_v2.get("summary") or src_v1.get("summary") or "")[:160],
            "best_for": normalize_list(src_v2.get("best_for") or editorial.get("best_for") or src_v1.get("best_for")),
            "skip_if": skip_if,
            "limitations": limitations,
            "workflows": normalize_list(src_v2.get("workflows") or src_v1.get("workflows")),
            "capabilities": normalize_list(src_v2.get("capabilities") or factual.get("capabilities") or src_v1.get("capabilities")),
            "integrations": normalize_list(src_v2.get("integrations") or factual.get("integrations") or src_v1.get("integrations")),
            "learning_curve": src_v2.get("learning_curve") or src_v1.get("learning_curve") or "",
            "team_fit": normalize_list(src_v2.get("team_fit") or src_v1.get("team_fit")),
            "pricing": {
                "model": pricing_v2.get("model") or pricing_v1.get("model") or "unknown",
                "currency": pricing_v2.get("currency") or pricing_v1.get("currency") or "USD",
                "billing_basis": pricing_v2.get("billing_basis") or pricing_v1.get("billing_basis") or "",
                "regions": normalize_list(pricing_v2.get("regions") or pricing_v1.get("regions")),
                "free_plan": pricing_v2.get("free_plan") or pricing_v1.get("free_plan") or {"exists": None, "limits": ""},
                "trial": pricing_v2.get("trial") or pricing_v1.get("trial") or {"exists": None, "days": None},
                "plans": normalize_list(pricing_v2.get("plans") or pricing_v1.get("plans")),
                "checked_on": checked_on,
                "status": pricing_v2.get("status") or pricing_v1.get("status") or "unverified",
            },
            "alternatives": alternatives,
            "readiness": src_v2.get("readiness") or {"state": "UNVERIFIED", "verified_fields": 0, "total_fields": 0},
            "evidence": {
                "claim_refs": normalize_list(evidence.get("claim_refs")),
                "source_ids": normalize_list(evidence.get("source_ids")),
                "last_verified_at": evidence.get("last_verified_at") or checked_on or "",
                "next_review_at": evidence.get("next_review_at") or "",
            },
            "monetization": {
                "affiliate_status": monetization.get("affiliate_status") or "unknown",
                "affiliate_url": monetization.get("affiliate_url") or "",
                "official_non_affiliate_url": monetization.get("official_non_affiliate_url") or official_url,
                "disclosure_key": monetization.get("disclosure_key") or "standard_affiliate",
            },
            "publishing": {
                "indexable": False,
                "canonical_url": f"/tools/{tid}.html",
                "lastmod": evidence.get("last_verified_at") or checked_on or "",
            },
        }

        out_file = OUT_DIR / f"{tid}.json"
        with out_file.open("w", encoding="utf-8") as f:
            json.dump(canonical_record, f, indent=2, ensure_ascii=False)

        report["tools_written"].append(tid)

        if not name or name == tid:
            report["missing_fields_summary"]["missing_name"].append(tid)
        if not official_url:
            report["missing_fields_summary"]["missing_official_url"].append(tid)
        if not skip_if:
            report["missing_fields_summary"]["missing_skip_if"].append(tid)
        if not limitations:
            report["missing_fields_summary"]["missing_limitations"].append(tid)
        if not checked_on:
            report["missing_fields_summary"]["missing_pricing_checked_on"].append(tid)
        if not alternatives:
            report["missing_fields_summary"]["missing_alternatives"].append(tid)

    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print("Merged tools count:", len(report["tools_written"]))
    for k, v in report["missing_fields_summary"].items():
        print(f"  {k}: {len(v)}")


if __name__ == "__main__":
    main()
