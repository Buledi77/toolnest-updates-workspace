# Audit count dashboard — repository snapshot

Date: 2026-12-14. Derived from reconciliation-summary.json and catalogue-audit-records.json. Not a live database dashboard and not new verification.

| Measure | Count |
|---|---:|
| Catalogue rows | 633 |
| Unique current profile-route keys | 575 |
| Duplicate route keys (two rows each) | 58 |
| Rows with explicit catalogue ID | 153 |
| Rows without explicit catalogue ID | 480 |
| Unique catalogue profile routes in sitemap | 271 |
| Recorded hands-on flags true | 0 |
| New tool verifications performed | 0 |

## Existing display labels, deduplicated by route key

| Recorded label | Route keys |
|---|---:|
| Not verified yet | 448 |
| Partially verified | 86 |
| Decision-ready | 24 |
| Limited official data | 16 |
| Conflicting sources | 1 |

These labels do not map one-to-one to the requested A–H verification model. “Decision-ready” is not equivalent to hands-on tested, nor proof that every field is verified. Research completion percentage, A–H totals, discontinued-product totals and live-database counts are **not determinable reliably** until identity reconciliation, field-level mapping and independent review. All 153 structured `data/tools/` records say active; that is recorded data, not fresh availability verification.

262 unique route keys have no official website recorded in the inspected merged view. A recorded URL is not evidence that it was visited or ownership verified in this audit.

Do not divide 153 by 633 and call it research completion. Rows, products, evidence-backed fields and editorial approvals have different denominators.
