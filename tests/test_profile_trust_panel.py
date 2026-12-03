import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from profile_sections import ensure_profile_header, render_trust_panel
from tool_page_ux import catalog_rows, profile_page_slug


class ProfileTrustPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile_data = sorted((ROOT / "data" / "tools").glob("*.json"))
        cls.catalog = catalog_rows()

    def test_every_catalog_route_has_trust_panel_and_cta_order(self):
        problems = []
        route_slugs = {profile_page_slug(record) for record in self.catalog}
        if len(self.catalog) != 633:
            problems.append(f"expected 633 catalog rows, found {len(self.catalog)}")
        for slug in sorted(route_slugs):
            page_path = ROOT / "tools" / f"{slug}.html"
            if not page_path.is_file():
                problems.append(f"{slug}: profile page is missing")
                continue
            page = page_path.read_text(encoding="utf-8")
            panel = re.search(
                r'<section class="pp-trust-panel(?: pp-trust-panel--catalog)?"[^>]*>.*?</section>',
                page,
                flags=re.DOTALL,
            )
            header_actions = re.search(
                r'<div class="pp-actions">(.*?)</div>',
                page,
                flags=re.DOTALL,
            )
            panel_count = len(re.findall(r'<section class="pp-trust-panel(?: pp-trust-panel--catalog)?"', page))
            if not panel or panel_count != 1:
                problems.append(f"{slug}: missing or duplicate trust panel")
                continue
            catalog_only = "pp-trust-panel--catalog" in panel.group(0)
            expected_fields = (
                "Research status",
                "Verification status",
                "Last catalog check" if catalog_only else "Pricing checked",
                "Evidence sources",
                "Affiliate disclosure",
                "Confidence level",
            )
            missing = [field for field in expected_fields if f"<dt>{field}</dt>" not in panel.group(0)]
            if missing:
                problems.append(f"{slug}: missing trust fields {missing}")
            if "Some ToolNest links may earn a commission, at no extra cost to you." not in panel.group(0):
                problems.append(f"{slug}: affiliate disclosure copy is missing")
            if not header_actions:
                problems.append(f"{slug}: missing hero CTA group")
                continue
            labels = re.findall(r"<a\b[^>]*>(.*?)</a>", header_actions.group(1))
            unavailable = re.search(
                r'<button\b[^>]*class="pp-btn pp-btn--primary pp-btn--unavailable"[^>]*>(.*?)</button>',
                header_actions.group(1),
            )
            primary_available = unavailable is None
            if unavailable:
                labels.insert(0, unavailable.group(1))
                if " disabled " not in unavailable.group(0) or "aria-label=" not in unavailable.group(0):
                    problems.append(f"{slug}: unavailable official-site action is not accessibly disabled")
            if labels != ["Visit Official Site", "Compare Alternatives", "Write Review"]:
                problems.append(f"{slug}: unexpected hero CTA hierarchy {labels}")
            if 'aria-label=' not in header_actions.group(1):
                problems.append(f"{slug}: primary CTA lacks a specific accessible name")
            targets = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>', header_actions.group(1))
            expected_targets = 3 if primary_available else 2
            if len(targets) != expected_targets:
                problems.append(
                    f"{slug}: expected {expected_targets} active profile CTA destinations"
                )
            else:
                compare_target = targets[1] if primary_available else targets[0]
                if compare_target.startswith("#"):
                    if f'id="{compare_target[1:]}"' not in page:
                        problems.append(f"{slug}: broken compare anchor ({compare_target})")
                elif not (ROOT / compare_target.lstrip("/")).is_file():
                    problems.append(f"{slug}: broken compare route ({compare_target})")
                review_target = targets[-1]
                if review_target != "#user-reviews" or 'id="user-reviews"' not in page:
                    problems.append(f"{slug}: broken review anchor")
            if not catalog_only:
                snapshot = re.search(
                    r'<div class="p-aside-panel pp-snap">.*?</dl>(.*?)</div>',
                    page,
                    flags=re.DOTALL,
                )
                if not snapshot or re.findall(r"<a\b[^>]*>(.*?)</a>", snapshot.group(1)) != [
                    "Visit Official Site",
                    "Compare Alternatives",
                    "Write Review",
                ]:
                    problems.append(f"{slug}: buyer snapshot CTA hierarchy is inconsistent")
            primary = re.search(
                r'<a\b[^>]*class="[^"]*pp-btn--primary[^"]*"[^>]*>',
                header_actions.group(1),
            )
            if primary and not all(
                attribute in primary.group(0)
                for attribute in ('target="_blank"', 'rel="sponsored nofollow noopener"')
            ):
                problems.append(f"{slug}: official-site CTA is missing safe outbound-link attributes")
            if catalog_only and "Not verified yet" not in panel.group(0):
                problems.append(f"{slug}: catalog-only verification status is not explicit")
            if catalog_only:
                title = re.search(r"<title>(.*?)</title>", page)
                if not title or "software profile | ToolNest" not in title.group(1):
                    problems.append(f"{slug}: catalog-only title implies researched review content")
                if "Research-based profile" in page:
                    problems.append(f"{slug}: catalog-only page has a false researched trust strip")
            elif "Not yet assessed" not in panel.group(0) and not re.search(
                r"<dt>Confidence level</dt><dd>\d+% decision-field evidence coverage</dd>",
                panel.group(0),
            ):
                problems.append(f"{slug}: researched confidence has no explicit evidence coverage")
        self.assertEqual([], problems, "\n".join(problems[:30]))

    def test_header_normalization_is_idempotent(self):
        page_path = ROOT / "tools" / "notion.html"
        original = page_path.read_text(encoding="utf-8")
        once = ensure_profile_header(original, "notion")
        twice = ensure_profile_header(once, "notion")
        self.assertEqual(once, twice)

        data = json.loads((ROOT / "data" / "tools" / "notion.json").read_text(encoding="utf-8"))
        panel = render_trust_panel(data, "notion")
        self.assertEqual(6, panel.count("<dt>"))
        self.assertIn('href="/affiliate-disclosure.html"', panel)


if __name__ == "__main__":
    unittest.main()
