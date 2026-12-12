#!/usr/bin/env python3
"""Batch pricing verification: Firecrawl scrape -> Groq extraction -> validation.

Anti-hallucination rules (enforced in code, not just in the prompt):
  * Every excerpt the model returns must appear verbatim in the scraped page text
    (whitespace and case normalised). Anything else is dropped.
  * A plan needs a price that appears inside its own excerpt.
  * Nothing is written for a tool unless at least one plan survives validation.

Publishing: validated results are written as ledger claims with status
"needs_review" unless AUTO_PUBLISH is set to "1". A needs_review claim does not
make a page indexable (build_clean_site.py only counts verified claims).

Env: FIRECRAWL_API_KEY, GROQ_API_KEY, BATCH_SIZE (default 50), AUTO_PUBLISH (0/1).
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "data/tools-v1.json"
LEDGER = ROOT / "data/evidence/evidence-ledger.json"
PROGRESS = ROOT / "data/verify-progress.json"
FIRECRAWL_URL = "https://api.firecrawl.dev/v1/scrape"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"
MAX_TEXT = 15000
TODAY = dt.date.today().isoformat()
STALE = (dt.date.today() + dt.timedelta(days=30)).isoformat()

SYSTEM = (
    "You extract pricing facts from SOURCE text for a software directory. "
    "Rules: 1) Use only SOURCE. Never use outside knowledge. 2) Every excerpt must be copied "
    "character for character from SOURCE (max 200 characters). 3) If a fact is not stated in "
    "SOURCE, use null. Never guess a price. 4) Prices must include the currency symbol shown "
    "in SOURCE. Reply with JSON only, using this shape: "
    '{"free_plan":{"available":true|false|null,"excerpt":string|null},'
    '"paid_plans":[{"name":string,"price":string,"billing":string|null,"excerpt":string}]}'
)


def http_json(url, payload, headers):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))


def scrape(url, key):
    res = http_json(FIRECRAWL_URL, {"url": url, "formats": ["markdown"], "onlyMainContent": True},
                    {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    return ((res.get("data") or {}).get("markdown") or "")[:MAX_TEXT]


def extract(source, key):
    res = http_json(GROQ_URL, {
        "model": GROQ_MODEL, "temperature": 0, "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": "SOURCE:\n" + source}],
    }, {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    return json.loads(res["choices"][0]["message"]["content"])


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip().lower()


def validate(result, source):
    src = norm(source)
    plans = []
    for p in result.get("paid_plans") or []:
        ex = p.get("excerpt") or ""
        price = (p.get("price") or "").strip()
        if not ex or norm(ex) not in src:
            continue
        if not price or price.lower() not in norm(ex):
            continue
        plans.append({"name": (p.get("name") or "").strip()[:80], "price": price[:60],
                      "billing": (p.get("billing") or None), "excerpt": ex[:200]})
    free = result.get("free_plan") or {}
    free_ex = free.get("excerpt") or ""
    free_ok = bool(free_ex) and norm(free_ex) in src
    return plans, ({"available": free.get("available"), "excerpt": free_ex[:200]} if free_ok else None)


def candidates(record):
    trust = record.get("toolnestTrust") or {}
    base = trust.get("officialSiteUrl") or record.get("site") or ""
    if not base.startswith("http"):
        return []
    base = base.rstrip("/")
    return [base + "/pricing", base]


def is_unverified(record):
    trust = record.get("toolnestTrust") or {}
    pricing = record.get("pricing") or {}
    return not pricing.get("lastChecked") and not str(trust.get("pricingStatus", "")).startswith("Source-checked")


def main():
    fkey, gkey = os.environ.get("FIRECRAWL_API_KEY"), os.environ.get("GROQ_API_KEY")
    if not fkey or not gkey:
        print("FIRECRAWL_API_KEY and GROQ_API_KEY must be set. Nothing done.")
        return 0
    batch = int(os.environ.get("BATCH_SIZE") or 50)
    publish = os.environ.get("AUTO_PUBLISH") == "1"
    raw = CATALOG.read_text(encoding="utf-8")
    data = json.loads(raw)
    recs = data if isinstance(data, list) else data.get("tools", data)
    progress = json.loads(PROGRESS.read_text(encoding="utf-8")) if PROGRESS.exists() else {}
    seen, todo = set(), []
    for r in recs:
        slug = r.get("slug") or r.get("id")
        if not slug or slug in seen or slug in progress or not is_unverified(r):
            continue
        seen.add(slug); todo.append((slug, r))
        if len(todo) >= batch:
            break
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    ok = fail = 0
    for slug, rec in todo:
        outcome = "no-valid-plans"
        for url in candidates(rec):
            try:
                source = scrape(url, fkey)
                if len(source) < 200:
                    continue
                plans, free = validate(extract(source, gkey), source)
                if not plans:
                    continue
                ledger["sources"].append({"source_id": f"{slug}-auto-{TODAY}", "url": url,
                    "source_type": "official_pricing", "publisher": rec.get("name", slug), "official": True,
                    "accessed_at": TODAY, "verified_at": TODAY, "region": "global", "currency": None,
                    "billing_term": None, "status": "active", "source_history": []})
                ledger["claims"].append({"claim_id": f"{slug}-auto-pricing-{TODAY}", "tool_id": slug,
                    "field_path": "factual_profile.pricing", "claim_type": "pricing",
                    "value": {"free_plan": free, "paid_plans": plans}, "source_ids": [f"{slug}-auto-{TODAY}"],
                    "region": None, "currency": None, "billing_term": None,
                    "supporting_excerpt": plans[0]["excerpt"], "evidence_note": "Auto-extracted from the official page and checked for verbatim excerpts. Human review required.",
                    "accessed_at": TODAY, "verified_at": TODAY, "stale_after": STALE,
                    "status": "verified" if publish else "needs_review", "disputed_by": None,
                    "replacement_claim_id": None, "last_check_result": "auto_verified_excerpts", "anomalies_detected": []})
                pricing = rec.setdefault("pricing", {})
                pricing["tiers"] = plans
                pricing["freePlan"] = {"available": (free or {}).get("available"), "limits": [], "notes": (free or {}).get("excerpt")}
                pricing["lastChecked"] = TODAY
                pricing["checkedOn"] = TODAY
                trust = rec.setdefault("toolnestTrust", {})
                trust["pricingStatus"] = f"Auto-extracted {TODAY}, pending review"
                trust["lastChecked"] = TODAY
                outcome = f"ok ({len(plans)} plans)"
                break
            except (urllib.error.URLError, KeyError, ValueError) as exc:
                outcome = f"error: {type(exc).__name__}"
            time.sleep(1)
        progress[slug] = {"date": TODAY, "result": outcome}
        ok += outcome.startswith("ok"); fail += not outcome.startswith("ok")
        print(f"{slug}: {outcome}")
    CATALOG.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    LEDGER.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    PROGRESS.write_text(json.dumps(progress, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"batch done: {ok} verified, {fail} without valid plans, {len(todo)} processed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
