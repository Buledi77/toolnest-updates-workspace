#!/usr/bin/env python3
"""Safety and integration contracts for browser-submitted reviews."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
        self.assertIn("assets/js/firebase-config.js", ignore)
        self.assertTrue((ROOT / "assets" / "js" / "firebase-config.example.js").is_file())


if __name__ == "__main__":
    unittest.main()
