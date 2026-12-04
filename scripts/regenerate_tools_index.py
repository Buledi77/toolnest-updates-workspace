#!/usr/bin/env python3
"""Rebuild the searchable 633-row directory from the mixed v1 catalog."""

import json
import re
from pathlib import Path

from profile_sections import catalog_only_trust_metadata, profile_trust_metadata
from regenerate_tool_profiles import legacy_official_url, valid_official_url
from tool_page_ux import profile_page_slug

ROOT = Path(__file__).resolve().parent.parent
CATALOG_JSON = ROOT / "data" / "tools-v1.json"
TOOLS_JSON = ROOT / "data" / "tools.json"
TOOLS_INDEX = ROOT / "tools" / "index.html"
SITE_URL = "https://www.toolnestai.tech"

CATEGORY_ALIASES = {
    "ai-tools": "AI Tools",
    "crm-sales": "CRM & Sales",
    "marketing-email": "Email Marketing",
    "productivity-design": "Productivity & Design",
    "seo": "SEO",
    "voice-video": "Voice & Video",
}


def load_catalogs():
    rows = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        rows = rows.get("tools", []) + rows.get("directory_listings", [])
    authoritative = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))["tools"]
    return rows, authoritative


def category_label(record, canonical_labels):
    category = record.get("category")
    if isinstance(category, dict):
        return category.get("label") or record.get("cat") or "Other"
    if record.get("cat"):
        return str(record["cat"])
    raw = str(category or "Other")
    return CATEGORY_ALIASES.get(raw.lower(), canonical_labels.get(raw, raw.replace("-", " ").title()))


def initials(name):
    words = [word for word in re.split(r"\s+", name.strip()) if word]
    return "".join(word[0] for word in words[:2]).upper() or "?"


def research_data_for_route(authoritative, route_slug):
    profile = next(
        (tool for tool in authoritative if profile_page_slug(tool) == route_slug),
        None,
    )
    if not profile:
        return None, None
    data_path = ROOT / "data" / "tools" / f"{profile['id']}.json"
    if not data_path.is_file():
        return profile, None
    return profile, json.loads(data_path.read_text(encoding="utf-8"))


def catalog_trust_metadata(record, route_slug, authoritative):
    profile, research = research_data_for_route(authoritative, route_slug)
    if research:
        trust = profile_trust_metadata(research, profile["id"])
        identity = research.get("identity", {})
        official_url = valid_official_url(
            identity.get("official_url") or record.get("site") or profile.get("site")
        )
        return {
            "researchStatus": trust["research_status"],
            "verificationStatus": trust["verification_status"],
            "lastChecked": trust["last_checked"],
            "sourceCount": trust["source_count"],
            "pricingStatus": trust["pricing_status"],
            "confidence": trust["confidence"],
            "officialSiteStatus": (
                "Confirmed source URL available"
                if official_url else "No confirmed official URL"
            ),
            "officialSiteUrl": official_url,
        }

    trust = catalog_only_trust_metadata(record)
    official_url = legacy_official_url(record, route_slug)
    return {
        "researchStatus": trust["research_status"],
        "verificationStatus": trust["verification_status"],
        "lastChecked": trust["last_checked"],
        "sourceCount": trust["source_count"],
        "pricingStatus": trust["pricing_status"],
        "confidence": trust["confidence"],
        "officialSiteStatus": (
            "Confirmed source URL available"
            if official_url else "No confirmed official URL"
        ),
        "officialSiteUrl": official_url,
    }


def sync_catalog_trust(rows, authoritative):
    changed = False
    for record in rows:
        route_slug = profile_page_slug(record)
        metadata = catalog_trust_metadata(record, route_slug, authoritative)
        if record.get("toolnestTrust") != metadata:
            record["toolnestTrust"] = metadata
            changed = True
    if changed:
        CATALOG_JSON.write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )


def directory_rows(rows, authoritative):
    profiles = {
        profile_page_slug(tool): tool
        for tool in authoritative
    }
    canonical_labels = {
        tool["category"]["slug"]: tool["category"]["label"]
        for tool in authoritative
        if isinstance(tool.get("category"), dict)
    }
    output = []
    for record in rows:
        tool_id = record.get("id")
        slug = str(tool_id or record.get("slug") or "").strip()
        name = str(record.get("name") or "").strip()
        if not slug or not name:
            raise ValueError(f"Directory row is missing a slug or name: {record!r}")

        profile_id = profile_page_slug(record)
        profile = profiles.get(profile_id)
        trust = record.get("toolnestTrust") or catalog_trust_metadata(
            record, profile_id, authoritative
        )
        is_profile = bool(tool_id and profile)
        research_backed = bool(profile is not None and trust.get("sourceCount"))
        legacy = not is_profile
        category = category_label(record, canonical_labels)
        if profile:
            category = category_label(profile, canonical_labels)
        summary = str(record.get("summary") or "").strip()
        research_data_path = (
            ROOT / "data" / "tools" / f"{profile['id']}.json" if profile else None
        )
        research_data = (
            json.loads(research_data_path.read_text(encoding="utf-8"))
            if research_data_path and research_data_path.is_file()
            else {}
        )
        best = ""
        skip_if = str(record.get("skip_if") or record.get("skipIf") or "")
        if profile and research_data:
            profile_best = research_data.get("editorial", {}).get("best_for", [])
            if profile_best:
                best = str(profile_best[0])
            profile_skip = research_data.get("editorial", {}).get("not_recommended_for", [])
            if profile_skip:
                skip_if = str(profile_skip[0])
        elif profile and research_backed:
            best = str(profile.get("best") or "")
        if not research_backed:
            best = ""
        output.append({
            "listingId": slug if is_profile else "legacy-" + slug,
            "id": slug,
            "name": name,
            "cat": category,
            "authoritative": is_profile,
            "researchBacked": research_backed,
            "profileId": profile_id,
            "verificationStatus": trust["verificationStatus"],
            "lastChecked": trust["lastChecked"],
            "sourceCount": trust["sourceCount"],
            "pricingStatus": trust["pricingStatus"],
            "officialSiteStatus": trust["officialSiteStatus"],
            "officialSiteUrl": trust["officialSiteUrl"],
            "confidence": trust["confidence"],
            "best": best,
            "summary": summary,
            "skipIf": skip_if,
            "price_from": record.get("price_from"),
            "billing_basis": record.get("billing_basis") or "",
            "has_free_tier": record.get("has_free_tier") is True,
            "site": trust["officialSiteUrl"],
            "affiliateUrl": str(record.get("affiliateUrl") or "") if is_profile else "",
            "logo": str(record.get("logo") or "").strip(),
            "initials": initials(name),
            "legacy": legacy,
        })
    return output


def replace_script(html, script_id, value):
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    pattern = rf'(<script id="{re.escape(script_id)}" type="application/json">).*?(</script>)'
    updated, count = re.subn(pattern, lambda match: match.group(1) + payload + match.group(2), html, count=1, flags=re.DOTALL)
    if count != 1:
        raise ValueError(f"Could not find script block {script_id!r} in {TOOLS_INDEX}")
    return updated


def replace_jsonld_itemlist(html, rows):
    itemlist = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "ToolNest software directory",
        "numberOfItems": len(rows),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": position,
                "name": row["name"],
                **(
                    {"url": f"{SITE_URL}/tools/{row['profileId']}.html"}
                    if row["profileId"] else {}
                ),
            }
            for position, row in enumerate(rows, start=1)
        ],
    }
    tag = '<script id="tn-tools-itemlist" type="application/ld+json">'
    payload = json.dumps(itemlist, ensure_ascii=False, separators=(",", ":"))
    if 'id="tn-tools-itemlist"' in html:
        pattern = r'<script id="tn-tools-itemlist" type="application/ld\+json">.*?</script>'
        return re.sub(pattern, tag + payload + "</script>", html, count=1, flags=re.DOTALL)
    return html.replace("</head>", tag + payload + "</script>\n</head>", 1)


def update_metadata(html, count, profile_count):
    title = f"Software Tools: {count} Listings, {profile_count} Researched | ToolNest"
    description = (
        f"Browse {count} software listings, including {profile_count} researched ToolNest profiles. "
        "Legacy listings are identified separately and may need vendor verification."
    )
    html = re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1, flags=re.DOTALL)
    html = re.sub(
        r'(<meta name="description" content=")[^"]*(")',
        lambda match: match.group(1) + description + match.group(2),
        html,
        count=1,
    )
    for meta in ("og:title", "twitter:title"):
        html = re.sub(
            rf'(<meta property="{meta}" content="|<meta name="{meta}" content=")[^"]*(")',
            lambda match: match.group(1) + title + match.group(2),
            html,
            count=1,
        )
    for meta in ("og:description", "twitter:description"):
        html = re.sub(
            rf'(<meta property="{meta}" content="|<meta name="{meta}" content=")[^"]*(")',
            lambda match: match.group(1) + description + match.group(2),
            html,
            count=1,
        )
    html = html.replace("633 tools", f"{count} listings")
    html = html.replace(
        "Software tools directory (633 researched tools)",
        f"Software tools directory ({count} listings, {profile_count} researched profiles)",
    )
    html = html.replace(
        "Software Tools Directory: 633 Researched Tools | ToolNest",
        title,
    )
    html = html.replace(
        "Software tools directory (633 researched tools): editorial review covering strengths, trade-offs, pricing, and who should choose or skip this tool",
        description,
    )
    html = html.replace(
        "Software tools directory (633 researched tools)",
        f"Software tools directory ({count} listings, {profile_count} researched profiles)",
    )
    html = html.replace(
        "Filter by name, workflow, category, or free-tier availability. Every entry highlights practical fit, pricing status, and when to skip.",
        "Search by name, workflow, category, or free-tier signal. The 153 researched profiles include ToolNest fit notes; legacy listings are clearly marked.",
    )
    html = html.replace("All categories (633)", f"All categories ({count} listings)")
    html = html.replace("Showing 24 of 633 tools", f"Showing 1-24 of {count} listings")
    html = html.replace(
        '<main><nav aria-label="Breadcrumb" class="crumbs"><ol><li><a href="/">Home</a></li><li><a href="/tools/index.html">Tools</a></li><li aria-current="page">',
        '<main><nav aria-label="Breadcrumb" class="crumbs"><ol><li><a href="/">Home</a></li><li><a href="/tools/index.html">Tools</a></li><li aria-current="page">',
    )
    html = html.replace("<body>", '<body class="tn-directory">', 1)
    if '/assets/tool-experience.css' not in html:
        html = html.replace(
            "</head>",
            '<link rel="stylesheet" href="/assets/tool-experience.css">\n</head>',
            1,
        )
    return html.replace(">>>>>>>", "")


def regenerate_directory():
    rows, authoritative = load_catalogs()
    sync_catalog_trust(rows, authoritative)
    directory = directory_rows(rows, authoritative)
    count = len(directory)
    profile_count = sum(row["authoritative"] for row in directory)
    if (count, profile_count) != (633, 153):
        raise ValueError(
            f"Expected 633 directory listings and 153 authoritative profiles; found {count} and {profile_count}."
        )

    html = TOOLS_INDEX.read_text(encoding="utf-8")
    html = replace_script(html, "toolnest-inline-catalog", directory)
    categories = sorted({row["cat"] for row in directory}, key=str.casefold)
    html = replace_script(html, "toolnest-cats", categories)
    html = html.replace("var PROFILE_COUNT = 153;", f"var PROFILE_COUNT = {profile_count};")
    html = update_metadata(html, count, profile_count)
    html = replace_jsonld_itemlist(html, directory)
    TOOLS_INDEX.write_text(html, encoding="utf-8")
    return count, profile_count


def main():
    count, profile_count = regenerate_directory()
    print(f"Updated {TOOLS_INDEX.relative_to(ROOT)}: {count} listings, {profile_count} researched profiles.")


if __name__ == "__main__":
    main()
