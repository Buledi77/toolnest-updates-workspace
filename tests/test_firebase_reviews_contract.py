#!/usr/bin/env python3
"""Safety and integration contracts for browser-submitted reviews."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import tool_page_ux  # noqa: E402
import regenerate_tool_profiles  # noqa: E402
from stylesheet_contract import loads_stylesheet  # noqa: E402


class FirebaseReviewsContractTests(unittest.TestCase):
    def test_homepage_loads_review_module_and_explains_local_mode(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('/assets/js/firebase-reviews.js', html)
        self.assertIn("reviews stay in this browser", html)
        self.assertNotIn("Verified reader", html)

    def test_submissions_are_pending_and_public_reads_use_published_data(self):
        module = (ROOT / "assets" / "js" / "firebase-reviews.js").read_text(encoding="utf-8")
        rules = (ROOT / "firestore.rules").read_text(encoding="utf-8")
        self.assertIn('"reviewSubmissions"', module)
        self.assertIn('status: "pending"', module)
        self.assertIn('"publishedReviews"', module)
        self.assertIn("allow read: if resource.data.status == \"published\"", rules)
        self.assertIn("allow read, update, delete: if false", rules)

    def test_local_config_cannot_be_committed_by_default(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        module = (ROOT / "assets" / "js" / "firebase-reviews.js").read_text(encoding="utf-8")
        self.assertIn("assets/js/firebase-config.js", ignore)
        self.assertTrue((ROOT / "assets" / "js" / "firebase-config.example.js").is_file())
        self.assertIn('meta[name="toolnest-firebase-enabled"][content="true"]', module)

    def test_tool_pages_use_shared_review_module_instead_of_local_note_storage(self):
        source = """<html><head></head><body><main>
<div id="tn-g2-capterra-view"><h2>G2 + Capterra Decision Summary</h2><div class="tn-pro-notes"><div><form data-tn-pf></form></div></div></div>
<script>(function () {
 var root = document.getElementById("tn-g2-capterra-view");
 localStorage.setItem("old", "note");
})();</script>
<section class="hero phero"><h1>Ahrefs</h1></section>
</main></body></html>"""
        enhanced = tool_page_ux.ensure_tool_page_ux(source, "ahrefs", "Ahrefs")
        self.assertIn("ToolNest decision summary", enhanced)
        self.assertIn('id="tn-decision-summary"', enhanced)
        self.assertIn('data-tn-live-reviews data-tool-slug="ahrefs"', enhanced)
        self.assertIn("/assets/js/firebase-reviews.js", enhanced)
        self.assertIn("/assets/js/tool-page-reviews.js", enhanced)
        self.assertNotIn("data-tn-pf", enhanced)
        self.assertNotIn('localStorage.setItem("old"', enhanced)
        self.assertLess(enhanced.index('<section class="hero phero">'), enhanced.index('id="tn-decision-summary"'))
        self.assertEqual(enhanced, tool_page_ux.ensure_tool_page_ux(enhanced, "ahrefs", "Ahrefs"))

    def test_tool_page_review_queries_have_firestore_indexes(self):
        module = (ROOT / "assets" / "js" / "firebase-reviews.js").read_text(encoding="utf-8")
        indexes = (ROOT / "firestore.indexes.json").read_text(encoding="utf-8")
        self.assertIn("subscribeToolReviews", module)
        self.assertIn('where("toolSlug", "==", toolSlug)', module)
        self.assertIn('"fieldPath": "toolSlug"', indexes)
        self.assertIn('"fieldPath": "publishedAt"', indexes)

    def test_published_review_trigger_updates_aggregates_idempotently(self):
        function = (ROOT / "functions" / "index.js").read_text(encoding="utf-8")
        firebase_config = json.loads((ROOT / "firebase.json").read_text(encoding="utf-8"))
        self.assertIn('onDocumentWritten', function)
        self.assertIn('"reviewStatsEvents"', function)
        self.assertIn('transaction.create(eventRef', function)
        self.assertIn('averageRating: ratingSum / reviewCount', function)
        self.assertEqual("firestore.rules", firebase_config["firestore"]["rules"])
        self.assertEqual("firestore.indexes.json", firebase_config["firestore"]["indexes"])
        self.assertIn("functions", firebase_config)

    def test_all_researched_profiles_use_the_shared_review_experience(self):
        slugs = tool_page_ux.researched_tool_page_slugs()
        self.assertEqual(153, len(slugs))
        for slug in slugs:
            page = (ROOT / "tools" / (slug + ".html")).read_text(encoding="utf-8")
            self.assertIn("data-tn-live-reviews", page, slug)
            self.assertIn("/assets/js/firebase-reviews.js", page, slug)
            self.assertIn("/assets/js/tool-page-reviews.js", page, slug)
            self.assertNotIn("data-tn-pf", page, slug)

    def test_homepage_typeahead_is_keyboard_accessible_and_shared_styles_load(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertTrue(loads_stylesheet(html, '/assets/tool-experience.css'))
        self.assertIn('aria-autocomplete="list"', html)
        self.assertIn('aria-controls="tn-hero-sug"', html)
        self.assertIn("ArrowDown", html)
        self.assertIn("aria-activedescendant", html)

    def test_comparison_hub_distinguishes_profiles_from_directory_listings(self):
        html = (ROOT / "compare" / "index.html").read_text(encoding="utf-8")
        self.assertIn("63 use-case-led comparisons of researched profiles", html)
        self.assertIn("480 listing-only tools", html)

    def test_profile_free_tier_cue_comes_from_catalog_data(self):
        self.assertTrue(tool_page_ux.tool_has_free_tier("canva"))
        self.assertFalse(tool_page_ux.tool_has_free_tier("ahrefs"))
        source = '<div><span class="tn-b-cat">Design</span></div>'
        page = tool_page_ux.ensure_tool_page_ux(source, "canva")
        self.assertIn('class="tn-b-free">Free tier</span>', page)

    def test_related_alternatives_use_profile_relationships(self):
        panel = tool_page_ux.render_related_alternatives("heygen")
        self.assertIn("Synthesia", panel)
        self.assertIn('/tools/synthesia.html', panel)
        self.assertNotIn("ChatGPT", panel)

    def test_profile_generator_links_legacy_alternatives_to_unverified_profiles(self):
        cursor_data = json.loads((ROOT / "data" / "tools" / "cursor.json").read_text(encoding="utf-8"))
        section = regenerate_tool_profiles.render_alternatives_section(cursor_data)
        self.assertIn('href="/tools/windsurf.html"', section)
        self.assertIn("View catalog profile", section)
        self.assertNotIn('/tools/index.html?q=Windsurf', section)

    def test_profile_generator_emits_valid_routes_ctas_and_decision_summary(self):
        heygen_data = json.loads((ROOT / "data" / "tools" / "heygen.json").read_text(encoding="utf-8"))
        page = regenerate_tool_profiles.generate_page(heygen_data)
        self.assertIn('/category/voice-video.html', page)
        self.assertNotIn('/category/voice-and-video.html', page)
        self.assertIn('id="tn-decision-summary"', page)
        self.assertIn('data-tn-live-reviews data-tool-slug="heygen"', page)
        self.assertNotIn('<span class="sr">Visit HeyGen</a>', page)

    def test_missing_alternative_routes_are_repaired_or_searchable(self):
        source = '<a href="/tools/replit.html"><b>Replit</b></a>'
        repaired = tool_page_ux._repair_missing_tool_links(source)
        self.assertNotIn('/tools/replit.html', repaired)
        self.assertIn('/tools/replit-agent.html', repaired)

        alias = '<a href="/tools/moz-pro.html">Moz Pro</a>'
        self.assertIn(
            '/tools/mozpro.html',
            tool_page_ux._repair_missing_tool_links(alias),
        )
        self.assertEqual(
            "/assets/logos/mozpro.png",
            tool_page_ux.alternative_info("moz-pro")[2],
        )

    def test_decision_summary_uses_profile_category_fit_and_pricing(self):
        source = (ROOT / "tools" / "heygen.html").read_text(encoding="utf-8")
        summary = tool_page_ux._refresh_decision_summary(source, "heygen")
        self.assertIn('<span class="tn-b-cat">Voice &amp; Video</span>', summary)
        self.assertIn(
            "Solo creators and social teams producing avatar-led videos",
            summary,
        )
        self.assertIn(
            "Free plan available; Paid plans from $29/mo "
            "(or $24/mo billed annually)",
            summary,
        )

    def test_legacy_decision_sections_and_unverified_dates_are_removed(self):
        source = (
            '<main><section id="tn-decision-clarity"><section><p>'
            "legacy decision text</p></section></section><p>Keep this.</p>"
            '<p class="tn-research-line">ToolNest Research &middot; '
            'Editorial review 2026-12-01 &middot; <a href="/how-we-test.html">'
            "Research-based profile</a></p></main>"
        )
        cleaned = tool_page_ux.remove_unverified_editorial_date(
            tool_page_ux.remove_legacy_decision_clarity(source)
        )
        self.assertNotIn("tn-decision-clarity", cleaned)
        self.assertNotIn("legacy decision text", cleaned)
        self.assertNotIn("Editorial review 2026-12-01", cleaned)
        self.assertIn("<p>Keep this.</p>", cleaned)
        self.assertIn("Research-based profile", cleaned)

    def test_malformed_legacy_section_fails_explicitly(self):
        with self.assertRaisesRegex(ValueError, "Unclosed section"):
            tool_page_ux.remove_legacy_decision_clarity(
                '<section id="tn-decision-clarity">missing end tag'
            )


if __name__ == "__main__":
    unittest.main()
