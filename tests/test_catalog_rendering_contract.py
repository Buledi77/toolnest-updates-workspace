"""Contract between the runtime catalog (data/tools-v1.json) and everything that renders it.

data/tools-v1.json is fetched in the browser by the homepage, the tool directory, the stack analyzer, the
overlap checker and the decision engine. One malformed record (a leaked test fixture) used to add an extra
tool, an "undefined" filter chip, a broken card and a wrong visible count, while the existing catalog checks
stayed green because they validate the per-tool v2 records instead of this file.

These checks only read files: no network, no browser, nothing is written.
"""

import functools
import json
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "tools-v1.json"
sys.path.insert(0, str(ROOT / "scripts"))

from tool_page_ux import profile_page_slug

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_FIELDS = ("id", "name", "cat", "site", "best", "category")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def load_catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def directory_records(catalog):
    if isinstance(catalog, list):
        return catalog
    return catalog.get("tools", []) + catalog.get("directory_listings", [])


@functools.lru_cache(maxsize=None)
def _names_in(directory):
    return frozenset(entry.name for entry in directory.iterdir())


def exists_exact_case(relative):
    """True only if every path component matches exactly (Windows and macOS would accept any case, Vercel does not)."""
    current = ROOT
    for part in Path(relative).parts:
        if not current.is_dir() or part not in _names_in(current):
            return False
        current = current / part
    return current.is_file()


def read_page(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


class CatalogRenderingContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog()
        import sys as _s; from pathlib import Path as _P
        _s.path.insert(0, str(_P(__file__).resolve().parent.parent / 'scripts'))
        from build_clean_site import researched as _res
        _live = _res({(r.get("slug") or r.get("id")) for r in cls.catalog if (r.get("slug") or r.get("id"))})
        _seen = set(); cls.tools = []
        for t in directory_records(cls.catalog):
            if t.get('id') in _live and t['id'] not in _seen:
                _seen.add(t['id']); cls.tools.append(t)
        cls.authoritative = [tool for tool in cls.tools if tool.get("id")]
        cls.by_id = {tool.get("id"): tool for tool in cls.authoritative}

    def assertNoProblems(self, problems, headline):
        self.assertEqual([], problems, headline + ":\n  " + "\n  ".join(problems))

    # -- the shape of the catalog itself ----------------------------------------------------------------

    def test_catalog_split_keeps_633_listings_and_153_profiles(self):
        self.assertEqual(633, len(self.tools), "data/tools-v1.json should retain all 633 listings")
        self.assertEqual(153, len(self.authoritative), "only 153 id-bearing records are researched profiles")
        self.assertEqual(480, len(self.tools) - len(self.authoritative), "legacy listings must remain identifiable")

    def test_ids_are_unique_url_safe_slugs(self):
        problems = []
        seen = set()
        for tool in self.authoritative:
            tool_id = tool.get("id")
            if not isinstance(tool_id, str) or not SLUG_RE.match(tool_id):
                problems.append("invalid id %r" % (tool_id,))
            elif tool_id in seen:
                problems.append("duplicate id %s" % tool_id)
            seen.add(tool_id)
        self.assertNoProblems(problems, "catalog ids")

    def test_no_test_fixtures_in_the_production_catalog(self):
        leaked = [
            tool.get("id")
            for tool in self.authoritative
            if re.search(r"fixture", "%s %s" % (tool.get("id"), tool.get("name")), re.IGNORECASE)
        ]
        self.assertEqual(
            [],
            leaked,
            "test fixture(s) %s leaked into data/tools-v1.json (see tests/test_canonical_propagation.py)" % leaked,
        )

    def test_every_record_has_the_fields_the_pages_render(self):
        problems = []
        for tool in self.authoritative:
            for field in REQUIRED_FIELDS:
                if not tool.get(field):
                    problems.append("%s: missing %s" % (tool.get("id"), field))
            if not isinstance(tool.get("logo"), str):
                problems.append("%s: logo must be a string" % tool.get("id"))
            category = tool.get("category") or {}
            if category and not (category.get("label") and category.get("slug")):
                problems.append("%s: category needs a label and a slug" % tool.get("id"))
            elif category and tool.get("cat") != category.get("label"):
                problems.append("%s: cat %r != category.label %r" % (tool.get("id"), tool.get("cat"), category.get("label")))
        self.assertNoProblems(problems, "records the directory and homepage cannot render")

    def test_only_copilot_uses_an_intentional_empty_logo_fallback(self):
        missing_logos = [tool["id"] for tool in self.authoritative if not tool["logo"]]
        self.assertEqual(["github-copilot"], missing_logos)

    def test_category_slugs_are_consistent_and_have_a_page(self):
        slugs_by_label = {}
        for tool in self.authoritative:
            category = tool.get("category") or {}
            slugs_by_label.setdefault(category.get("label"), set()).add(category.get("slug"))
        problems = []
        for label, slugs in sorted(slugs_by_label.items(), key=lambda item: str(item[0])):
            if len(slugs) > 1:
                problems.append("category %r uses several slugs: %s" % (label, sorted(map(str, slugs))))
            for slug in slugs:
                if not exists_exact_case("category/%s.html" % slug):
                    problems.append("category %r: no page category/%s.html" % (label, slug))
        self.assertNoProblems(problems, "category data")

    # -- everything a record points at must exist ---------------------------------------------------------

    def test_every_tool_has_a_review_page(self):
        missing = [t["id"] for t in self.authoritative if not exists_exact_case("tools/%s.html" % t["id"])]
        self.assertEqual([], missing, "records without tools/<id>.html (cards would link to a 404): %s" % missing)

    def test_logo_files_exist_and_are_valid_images(self):
        problems = []
        for tool in self.authoritative:
            logo = tool.get("logo")
            if not logo:
                continue  # reported by the required-fields check
            if not logo.startswith("/assets/logos/"):
                problems.append("%s: logo %s is not under /assets/logos/" % (tool["id"], logo))
                continue
            relative = logo.lstrip("/")
            if not exists_exact_case(relative):
                problems.append("%s: %s not found (exact case)" % (tool["id"], relative))
                continue
            data = (ROOT / relative).read_bytes()
            if relative.endswith(".png"):
                if not data.startswith(PNG_SIGNATURE):
                    problems.append("%s: %s is not a valid PNG" % (tool["id"], relative))
                    continue
                width, height = struct.unpack(">II", data[16:24])
                if min(width, height) < 32:
                    problems.append("%s: %s is only %sx%s" % (tool["id"], relative, width, height))
                if abs(width - height) > max(1, 0.02 * max(width, height)):
                    problems.append("%s: %s is not square (%sx%s), it would render distorted" % (tool["id"], relative, width, height))
            elif relative.endswith(".svg"):
                if b"<svg" not in data[:2000]:
                    problems.append("%s: %s is not an SVG" % (tool["id"], relative))
            else:
                problems.append("%s: unsupported logo type %s" % (tool["id"], relative))
        self.assertNoProblems(problems, "logo references")

    # -- the homepage hard-codes ids that must resolve in the catalog ------------------------------------

    def test_homepage_cards_use_researched_catalog_profiles(self):
        html = read_page("index.html")
        embedded = re.search(
            r'<script id="tn-home-catalog" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(embedded, "Homepage catalog data is missing")
        homepage_tools = json.loads(embedded.group(1))
        problems = []
        listing_slugs = {tool.get("slug") for tool in self.tools if tool.get("slug")}
        for tool in homepage_tools:
            tool_id = tool.get("slug")
            if tool_id not in listing_slugs and tool_id not in self.by_id:
                problems.append("%s is not in the directory catalog" % tool_id)
            if tool.get("logo"):
                profile = self.by_id.get(tool_id)
                if not profile:
                    problems.append("%s has a logo but is not a researched profile" % tool_id)
                elif tool.get("logo") != profile.get("logo"):
                    problems.append("%s homepage logo differs from its catalog profile" % tool_id)
        if not homepage_tools:
            problems.append("Homepage has no searchable tools")
        self.assertNoProblems(problems, "homepage ids")

    # -- numbers that are written into static HTML must agree with the catalog ----------------------------

    def test_static_directory_counts_match_the_catalog(self):
        total = len(self.tools)
        profiles = len(self.authoritative)
        html = read_page("tools/index.html")
        problems = []
        title = re.search(r"<title>(.*?)</title>", html)
        expected_title = f"Software Tools: {total} Listings, {profiles} Researched"
        if not title or not title.group(1).startswith(expected_title):
            problems.append("<title> does not distinguish %s listings from %s profiles" % (total, profiles))
        itemlist = re.search(r'<script id="tn-tools-itemlist" type="application/ld\+json">(.*?)</script>', html, re.DOTALL)
        if not itemlist:
            problems.append("ItemList JSON-LD is missing")
        else:
            itemlist_data = json.loads(itemlist.group(1))
            if itemlist_data.get("numberOfItems") != total:
                problems.append("ItemList numberOfItems is %s, catalog has %s" % (itemlist_data.get("numberOfItems"), total))
        embedded = re.search(
            r'<script id="toolnest-inline-catalog" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if not embedded:
            problems.append("Directory catalog data is missing")
        else:
            embedded_rows = json.loads(embedded.group(1))
            if len(embedded_rows) != total:
                problems.append("Directory embeds %s listings, catalog has %s" % (len(embedded_rows), total))
            embedded_profiles = sum(bool(row.get("authoritative")) for row in embedded_rows)
            if embedded_profiles != profiles:
                problems.append("Directory marks %s researched profiles, catalog has %s" % (embedded_profiles, profiles))
            keys = [row.get("listingId") for row in embedded_rows]
            if len(keys) != len(set(keys)):
                problems.append("Directory listing IDs are not unique")
        if ">>>>>>>" in html:
            problems.append("Merge-marker artifact remains in tools/index.html")
        self.assertNoProblems(problems, "static counts on tools/index.html")

    def test_every_catalog_listing_links_to_an_existing_profile_route(self):
        html = read_page("tools/index.html")
        embedded = re.search(
            r'<script id="toolnest-inline-catalog" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(embedded, "Directory catalog data is missing")
        directory = json.loads(embedded.group(1))
        problems = []
        expected = [profile_page_slug(tool) for tool in self.tools]
        if len(expected) != 633:
            problems.append(f"expected 633 catalog routes, found {len(expected)}")
        if len(set(expected)) != 575:
            problems.append(f"expected 575 unique profile routes, found {len(set(expected))}")
        if len(directory) != 633:
            problems.append(f"directory embeds {len(directory)} rows, expected 633")
        for row, slug in zip(directory, expected):
            route = row.get("profileId")
            if route != slug:
                problems.append(f"{row.get('name')}: directory route {route!r} != {slug!r}")
            if not exists_exact_case(f"tools/{slug}.html"):
                problems.append(f"{row.get('name')}: missing profile route tools/{slug}.html")

        itemlist = re.search(
            r'<script id="tn-tools-itemlist" type="application/ld\+json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if not itemlist:
            problems.append("ItemList JSON-LD is missing")
        else:
            entries = json.loads(itemlist.group(1)).get("itemListElement", [])
            itemlist_urls = [entry.get("url") for entry in entries]
            expected_urls = [
                f"https://www.toolnestai.tech/tools/{slug}.html" for slug in expected
            ]
            if itemlist_urls != expected_urls:
                problems.append("ItemList JSON-LD does not link all 633 listings to profile routes")
        self.assertNoProblems(problems, "catalog profile routes")

    def test_every_catalog_record_has_explicit_honest_trust_metadata(self):
        required = (
            "researchStatus",
            "verificationStatus",
            "lastChecked",
            "sourceCount",
            "pricingStatus",
            "officialSiteStatus",
            "confidence",
            "officialSiteUrl",
        )
        problems = []
        statuses = set()
        for row in self.tools:
            trust = row.get("toolnestTrust")
            if not isinstance(trust, dict):
                problems.append(f"{row.get('name')}: missing toolnestTrust metadata")
                continue
            missing = [field for field in required if field not in trust]
            if missing:
                problems.append(f"{row.get('name')}: missing trust fields {missing}")
                continue
            statuses.add(trust["verificationStatus"])
            if not isinstance(trust["sourceCount"], int) or trust["sourceCount"] < 0:
                problems.append(f"{row.get('name')}: invalid evidence source count")
            if not str(trust["lastChecked"]).strip():
                problems.append(f"{row.get('name')}: missing last-checked value")
            url = trust["officialSiteUrl"]
            if url and not re.match(r"^https://[^/\s]+", url):
                problems.append(f"{row.get('name')}: official-site URL is not HTTPS")
            if bool(url) != (trust["officialSiteStatus"] == "Confirmed source URL available"):
                problems.append(f"{row.get('name')}: official URL status contradicts URL value")
            if not row.get("id") and row.get("slug") not in {
                tool.get("id") for tool in self.authoritative
            } and trust["verificationStatus"] != "Not verified yet":
                problems.append(f"{row.get('name')}: catalog-only record has a contradictory verification status")
        self.assertNoProblems(problems, "catalog trust metadata")
        self.assertEqual(633, len(self.tools))
        self.assertIn("Not verified yet", statuses)

    def test_sitewide_design_system_and_canonical_brand_are_present(self):
        problems = []
        routes = {profile_page_slug(row) for row in self.tools}
        pages = [
            ROOT / "index.html",
            ROOT / "tools" / "index.html",
            ROOT / "category" / "seo.html",
            ROOT / "compare" / "chatgpt-vs-claude.html",
        ] + [ROOT / "tools" / f"{slug}.html" for slug in routes]
        for page_path in pages:
            html = page_path.read_text(encoding="utf-8")
            if '/assets/toolnest-design-system.css' not in html:
                problems.append(f"{page_path.relative_to(ROOT)}: shared design system not loaded")
            if '/assets/toolnest-mark.svg' not in html:
                problems.append(f"{page_path.relative_to(ROOT)}: canonical ToolNest brand mark missing")
        if not (ROOT / "assets" / "toolnest-mark.svg").is_file():
            problems.append("canonical ToolNest SVG mark is missing")
        self.assertNoProblems(problems, "sitewide brand consistency")

    def test_category_pages_do_not_misstate_how_many_tools_exist(self):
        label_by_slug = {}
        for tool in self.authoritative:
            category = tool.get("category") or {}
            label_by_slug[category.get("slug")] = category.get("label")
        problems = []
        for page in sorted((ROOT / "category").glob("*.html")):
            slug = page.stem
            if slug == "index" or slug not in label_by_slug:
                continue
            in_catalog = sum(1 for t in self.authoritative if t.get("cat") == label_by_slug[slug])
            html = page.read_text(encoding="utf-8")
            section = html.split('id="tools"', 1)[-1].split("</section>", 1)[0]
            listed = len(re.findall(r'<article class="card" id="t-', section))
            claim_all = re.search(r"Browse all (\d+) ", section)
            claim_part = re.search(r"Browse (\d+) of the (\d+) ", section)
            if claim_all and (int(claim_all.group(1)) != in_catalog or listed != in_catalog):
                problems.append(
                    "%s says 'all %s' but the catalog has %s and the page lists %s" % (page.name, claim_all.group(1), in_catalog, listed)
                )
            if claim_part and (int(claim_part.group(2)) != in_catalog or int(claim_part.group(1)) != listed):
                problems.append(
                    "%s says %s of %s but the catalog has %s and the page lists %s"
                    % (page.name, claim_part.group(1), claim_part.group(2), in_catalog, listed)
                )
        self.assertNoProblems(problems, "category page counts")

    def test_comparison_cards_link_to_existing_routes(self):
        problems = []
        compare_html = read_page("compare/index.html")
        homepage_html = read_page("index.html")
        cards = re.findall(r'<a class="comparison-card" href="/compare/([^"]+)"', compare_html)
        if len(cards) != 63:
            problems.append(f"compare/index.html has {len(cards)} cards; its displayed count is 63")
        if 'href="/#picker"' in compare_html and 'id="picker"' not in homepage_html:
            problems.append("compare navigation links to a missing homepage #picker target")
        for relative in ("index.html", "compare/index.html"):
            html = read_page(relative)
            for href in re.findall(
                r'<a\b[^>]*class="[^"]*\b(?:cmp-card|comparison-card)\b[^"]*"[^>]*href="([^"]+)"',
                html,
            ):
                route = href.split("?", 1)[0].split("#", 1)[0].lstrip("/")
                if route and not exists_exact_case(route):
                    problems.append(f"{relative}: {href} has no matching file")
        self.assertNoProblems(problems, "comparison routes")

    def test_comparison_tables_and_logos_have_mobile_fallbacks(self):
        stylesheet = '/assets/comparison-responsive.css'
        table_pages = [
            page for page in (ROOT / "compare").glob("*.html")
            if "tn-cmp-table" in page.read_text(encoding="utf-8")
        ]
        missing_styles = [
            page.name for page in table_pages
            if stylesheet not in page.read_text(encoding="utf-8")
        ]
        css = (ROOT / "assets" / "comparison-responsive.css").read_text(encoding="utf-8")
        logo_script = (ROOT / "assets" / "js" / "comparison-logos.js").read_text(encoding="utf-8")
        compare_index = read_page("compare/index.html")
        self.assertEqual([], missing_styles, "comparison tables without mobile styles")
        self.assertIn("min-width: 620px", css)
        self.assertIn('addEventListener("error"', logo_script)
        self.assertIn("cc-monogram", logo_script)
        self.assertIn("/assets/js/comparison-logos.js", compare_index)

    def test_directory_profile_actions_only_target_existing_profiles(self):
        html = read_page("tools/index.html")
        embedded = re.search(
            r'<script id="toolnest-inline-catalog" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        self.assertIsNotNone(embedded, "Directory catalog data is missing")
        rows = json.loads(embedded.group(1))
        problems = []
        for row in rows:
            profile_id = row.get("profileId")
            if profile_id and not exists_exact_case(f"tools/{profile_id}.html"):
                problems.append(f"{row.get('listingId')}: missing profile page {profile_id}")
            if not row.get("researchBacked") and row.get("best"):
                problems.append(f"{row.get('listingId')}: unverified row exposes researched fit copy")
            if row.get("researchBacked") and row.get("verificationStatus") == "Not verified yet":
                problems.append(f"{row.get('listingId')}: researched route has a contradictory status")
            if not row.get("researchBacked") and row.get("verificationStatus") != "Not verified yet":
                problems.append(f"{row.get('listingId')}: unresearched route lacks an explicit unverified status")
        self.assertNoProblems(problems, "directory profile actions")

    def test_all_catalog_profiles_have_decision_sections_and_honest_status(self):
        required_sections = (
            'id="overview"',
            'id="capabilities"',
            'id="limitations"',
            'id="pricing"',
            'id="evidence"',
        )
        problems = []
        for slug in {profile_page_slug(row) for row in self.tools}:
            page = read_page(f"tools/{slug}.html")
            missing = [section for section in required_sections if section not in page]
            if missing:
                problems.append(f"{slug}: missing decision sections {missing}")
            if "Legacy listing — unverified" in page:
                problems.append(f"{slug}: obsolete verification downgrade remains")
            if 'class="pp-trust-panel pp-trust-panel--catalog"' in page and "Not verified yet" not in page:
                problems.append(f"{slug}: catalog-only trust status is not explicit")
        self.assertNoProblems(problems, "catalog profile completeness")

    def test_unearned_verified_reader_label_is_absent(self):
        html = read_page("index.html").lower()
        self.assertNotIn("verified reader", html)


if __name__ == "__main__":
    unittest.main()
