#!/usr/bin/env python3
"""Batch 4: upgrade and index high-demand catalog tool profiles.

Run: python3 scripts/upgrade_profiles_batch4.py [--dry-run]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from upgrade_tool_profiles import apply  # noqa: E402

PLAN: dict[str, tuple[str, list[str], list[str], list[str], list[tuple[str, str]]]] = {
    "google-analytics": (
        "Google Analytics 4 is a web and app analytics service that reports traffic, events and conversions. It fits site owners who want free measurement tied to Google Ads and Search Console.",
        [
            "Check your consent setup. Analytics needs a lawful basis for the regions you serve.",
            "Confirm that your key events are marked as conversions, not just page views.",
            "Check data retention settings, because the default window is limited.",
            "Confirm how you will export data if you need long-term reporting.",
        ],
        ["you want free traffic and event reporting", "you run Google Ads and want one measurement view", "you need funnel and retention reports"],
        ["you cannot collect consent in the regions you serve", "you need a simple page view counter", "you need raw event data at high volume"],
        [
            ("Is Google Analytics free?", "The standard version is free with limits on data and retention. Analytics 360 is a paid enterprise product. Confirm current terms on the official page."),
            ("Does Google Analytics show every user?", "No. Consent choices, ad blockers and thresholding can hide data. Treat the numbers as a trend, not a full count."),
        ],
    ),
    "google-search-console": (
        "Google Search Console shows how Google crawls and ranks your site, with query, page and indexing reports. It fits every site owner who wants first-party search data for free.",
        [
            "Verify the property as a domain property if you need all subdomains and protocols.",
            "Check the coverage and page indexing reports for excluded URLs.",
            "Confirm who on your team needs access, and use the right permission level.",
            "Check the 16-month history limit before you rely on old data.",
        ],
        ["you want query and click data for your own site", "you need to submit a sitemap and check indexing", "you need to confirm a manual action or security issue"],
        ["you need competitor keyword data", "you need rank tracking for many markets", "you need crawl data beyond Google's sample"],
        [
            ("Is Search Console free?", "Yes, it is free for site owners and verified users. There is no paid tier."),
            ("Why is my query data incomplete?", "Google reports a sample and hides rare queries for privacy. Use the data for direction, not exact totals."),
        ],
    ),
    "google-tag-manager": (
        "Google Tag Manager loads and manages marketing and analytics tags without code deploys. It fits teams that run several tags and need versioned changes.",
        [
            "Plan your container structure before you add tags. One messy container is hard to audit.",
            "Check who can publish. Use two-step approval for production containers.",
            "Confirm consent settings for each tag, not just for the container.",
            "Check the cost of server-side tagging if you need it, because hosting is separate.",
        ],
        ["you run several marketing and analytics tags", "you want versioned tag changes without a developer", "you need triggers and variables in one place"],
        ["you have one simple tag that a developer can add", "you have no one to own tag quality", "you cannot test changes before publishing"],
        [
            ("Is Tag Manager free?", "The web container is free. Server-side containers need your own hosting, which has a cost. Confirm current terms on the official page."),
            ("Does Tag Manager slow my site?", "It adds a script and can add requests. Load it after consent and keep the container small."),
        ],
    ),
    "google-gemini": (
        "Gemini is Google's AI assistant, available on the web, in mobile apps and inside Workspace. It fits users who want AI help next to Gmail, Docs and Drive.",
        [
            "Check which model and context window each plan gives you.",
            "Confirm where your prompts and files are stored, and who can review them.",
            "Check whether your organisation needs the Workspace add-on for in-app use.",
            "Confirm the language and country support you need.",
        ],
        ["your team already works in Google Workspace", "you want AI help with long documents and files", "you need image and video understanding in one tool"],
        ["you need strict on-premise data control", "you need an assistant built into Microsoft 365", "you want a free tool with no usage limits"],
        [
            ("Is Gemini free?", "There is a free tier with limited access to advanced models. Paid plans add models, limits and Workspace features. Confirm current terms on the official page."),
            ("Does Gemini use my data for training?", "Consumer and business terms differ. Check the current privacy terms for the account type you use before you upload work files."),
        ],
    ),
    "adobe-illustrator": (
        "Adobe Illustrator is a vector design tool for logos, icons, packaging and print artwork. It fits designers who need clean scalable shapes and print-ready files.",
        [
            "Confirm whether you need one app or the full Creative Cloud bundle.",
            "Check the font licensing for the typefaces you use in client work.",
            "Confirm the export formats your printer or developer needs.",
            "Check the file size and complexity limits you hit on large artwork.",
        ],
        ["you design logos, icons or packaging", "you need scalable artwork for print", "your team already shares Adobe files"],
        ["you only need photo editing", "you need simple social posts with templates", "you want a one-time purchase"],
        [
            ("Is Illustrator subscription only?", "Adobe sells it as a subscription, alone or in a bundle. Confirm current plans on the official pricing page."),
            ("Illustrator or Affinity Designer?", "Illustrator has the widest print and Adobe ecosystem support. Affinity Designer is a one-time purchase. Compare the files you exchange with clients."),
        ],
    ),
    "adobe-after-effects": (
        "Adobe After Effects is a motion graphics and compositing tool for titles, animation and visual effects. It fits editors and designers who need frame-level control.",
        [
            "Check the render workflow. Long comps need a fast machine and planned output.",
            "Confirm whether you need Media Encoder or other apps in the plan.",
            "Check the plug-ins your projects depend on and what they cost.",
            "Confirm how you will hand off comps to an editor or client.",
        ],
        ["you animate titles and brand graphics", "you need compositing and tracking work", "your team already edits in Premiere Pro"],
        ["you only need simple motion presets", "you need real-time 3D scenes", "you want quick social edits in a browser"],
        [
            ("Is After Effects subscription only?", "Yes, Adobe sells it as a subscription, alone or in Creative Cloud. Confirm current terms on the official pricing page."),
            ("After Effects or Premiere Pro?", "Premiere Pro cuts footage. After Effects builds graphics, animation and effects. Many teams use both."),
        ],
    ),
    "adobe-xd": (
        "Adobe XD is a UI design tool for wireframes and clickable prototypes. Adobe has stopped active development, so check its current status before you start new work on it.",
        [
            "Confirm that Adobe still supports your account and file access needs.",
            "Check how you will export assets and specs to developers.",
            "Confirm the review and comment workflow your team needs.",
            "Plan how you would move files to another design tool if development stays paused.",
        ],
        ["you have existing XD files you still need to open", "you need a simple prototype for a small project", "your team already shares XD files"],
        ["you start new design systems", "you need active component libraries and updates", "you need a tool with a growing plugin market"],
        [
            ("Is Adobe XD still developed?", "Adobe has not shipped new features for some time. Confirm the current status on Adobe's official page before you plan new projects on it."),
            ("What can replace Adobe XD?", "Figma and Penpot cover UI design and prototyping. Check how you will import existing XD files, because conversion is rarely perfect."),
        ],
    ),
    "davinci-resolve": (
        "DaVinci Resolve is a video editor with colour grading, audio and visual effects in one application. It fits editors who want professional colour tools, with a free version and a paid Studio licence.",
        [
            "Check which features sit only in the paid Studio version, such as some effects and GPU options.",
            "Confirm your hardware, since colour and noise reduction need a strong GPU.",
            "Check the format support for your camera files.",
            "Confirm how you will share projects and media between editors.",
        ],
        ["you need strong colour grading tools", "you want one app for edit, audio and effects", "you want a free version for learning or small work"],
        ["you need the simplest possible editor", "you work on low-power hardware", "your team already standardises on another editor"],
        [
            ("Is DaVinci Resolve free?", "There is a free version with most editing and colour features. Studio is a one-time paid licence. Confirm current terms on the official page."),
            ("DaVinci Resolve or Premiere Pro?", "Resolve is strong on colour and bundles audio and effects. Premiere Pro links closely to Adobe apps. Compare your hardware and team workflow."),
        ],
    ),
    "affinity-photo": (
        "Affinity Photo is a photo editor for retouching, compositing and raw development, sold as a one-time purchase. It fits photographers who want professional tools without a subscription.",
        [
            "Confirm the licence covers the platforms you use, such as Mac, Windows and iPad.",
            "Check the raw file support for your camera.",
            "Confirm how you will exchange layered files with Adobe users.",
            "Check the update policy and what a future major version costs.",
        ],
        ["you want a one-time purchase", "you edit photos and composites in depth", "you need a fast editor on modest hardware"],
        ["you exchange layered PSD files daily with clients", "you need the Adobe ecosystem and plug-ins", "you need a tool for team asset libraries"],
        [
            ("Is Affinity Photo a subscription?", "No, it is sold as a one-time purchase per platform. Major upgrades may be paid. Confirm current terms on the official page."),
            ("Does Affinity Photo open PSD files?", "It opens PSD files with good but not perfect fidelity. Test your own layered files before a full switch."),
        ],
    ),
    "affinity-publisher": (
        "Affinity Publisher is a desktop publishing app for brochures, books and layouts, sold as a one-time purchase. It fits designers who produce long documents without a subscription.",
        [
            "Check the export options for print-ready PDF files.",
            "Confirm how master pages and long documents behave at your page count.",
            "Check the import support for Word and InDesign files you receive.",
            "Confirm the licence terms for the machines you use.",
        ],
        ["you lay out books, reports or brochures", "you want a one-time purchase", "you need a link to Affinity Photo and Designer"],
        ["you must exchange native InDesign files", "your team relies on Adobe libraries", "you only need simple documents"],
        [
            ("Is Affinity Publisher a subscription?", "No, it is a one-time purchase. Major upgrades may be paid. Confirm current terms on the official page."),
            ("Can it open InDesign files?", "Import support exists but complex files can shift. Test a real document before you move a project."),
        ],
    ),
    "veed-io": (
        "VEED is a browser video editor with subtitles, trimming and templates. It fits marketers and creators who need quick edits without installing software.",
        [
            "Check the export resolution and watermark on the free plan.",
            "Confirm the subtitle accuracy for your language and audio quality.",
            "Check the upload size and length limits on your plan.",
            "Confirm how your files are stored and who can see them.",
        ],
        ["you need fast subtitle and caption work", "you edit short social videos", "you work across devices in a browser"],
        ["you need frame-accurate multi-track editing", "you edit long-form footage", "you need offline editing"],
        [
            ("Is VEED free?", "There is a free plan with watermarks and limits. Paid plans add exports and features. Confirm current terms on the official page."),
            ("Are my uploads private?", "Check the current privacy terms for your plan before you upload client footage."),
        ],
    ),
    "descript-overdub": (
        "Descript edits audio and video by editing the transcript, and Overdub creates a synthetic voice from your recordings. It fits podcasters and course creators who work from scripts.",
        [
            "Check the transcription accuracy for your accent and audio quality.",
            "Confirm the Overdub limits on your plan, since voice training uses credits.",
            "Check how the published voice can be used and who owns it.",
            "Confirm the export formats for your podcast or video host.",
        ],
        ["you edit spoken-word audio and video", "you want to fix mistakes by editing text", "you need a consistent voice for small corrections"],
        ["you edit music-led or visual content", "you need frame-accurate colour work", "you cannot record the voice samples Overdub needs"],
        [
            ("Is Descript free?", "There is a free plan with limited transcription hours. Paid plans add features and Overdub. Confirm current terms on the official page."),
            ("Is a cloned voice safe to use?", "Use it only with consent from the voice owner, and check the current terms on commercial use and disclosure."),
        ],
    ),
    "otter-ai": (
        "Otter transcribes meetings and records notes with speaker labels and summaries. It fits teams that want searchable meeting records without manual note taking.",
        [
            "Check the transcription minutes each plan includes.",
            "Confirm how the bot joins your meeting platform.",
            "Check how recordings are stored and who can access them.",
            "Confirm the accuracy for technical terms and accents you use.",
        ],
        ["you record regular team or client meetings", "you need searchable transcripts", "you want summaries and action items"],
        ["you cannot record meetings for legal reasons", "you need human-level accuracy on specialist terms", "your meetings are mostly in a language it does not support well"],
        [
            ("Is Otter free?", "There is a free plan with limited minutes and features. Paid plans add minutes and admin controls. Confirm current terms on the official page."),
            ("Do I need consent to record?", "Laws differ by region. Tell participants and get consent before the bot joins."),
        ],
    ),
    "murf-ai": (
        "Murf turns text into studio-style voiceover with many voices and languages. It fits teams that need narration for videos, courses and ads without a recording session.",
        [
            "Check the voice licence and commercial rights on your plan.",
            "Confirm the character or minute limits, because long scripts use them fast.",
            "Check the language and accent coverage you need.",
            "Confirm the export quality and whether you can download without the editor.",
        ],
        ["you need narrated video or course content", "you need many voice options quickly", "you want to update scripts without re-recording"],
        ["you need a specific real person's voice", "you need emotional acting for drama", "you need live voice work"],
        [
            ("Is Murf free?", "There is a limited free trial. Paid plans add downloads and commercial use. Confirm current terms on the official page."),
            ("Can I use the audio commercially?", "Paid plans generally allow commercial use. Check the current licence terms before you publish."),
        ],
    ),
    "hunter-io": (
        "Hunter finds and verifies professional email addresses from company domains. It fits sales teams that need contact data for outreach without a full sales platform.",
        [
            "Check the search and verification credits on your plan.",
            "Confirm how the tool sources data and how you will meet privacy rules.",
            "Check the accuracy of the addresses you find before you send.",
            "Confirm the API limits if you connect it to your CRM.",
        ],
        ["you need company email addresses for outreach", "you want email verification before sending", "you need a simple API for your own tools"],
        ["you need phone numbers and firmographics", "you need a full outreach sequencer", "you cannot store contact data lawfully"],
        [
            ("Is Hunter free?", "There is a free plan with monthly credits. Paid plans add credits and features. Confirm current limits on the official pricing page."),
            ("Are the emails accurate?", "Coverage varies by domain and role. Verify addresses before sending, and follow the rules for cold email in your market."),
        ],
    ),
    "apollo-io": (
        "Apollo is a sales platform with a large contact database, email sequences and call tools. It fits outbound teams that want data and outreach in one place.",
        [
            "Check how credits are used for search, export and phone numbers.",
            "Confirm the data rules for the countries you contact.",
            "Check the deliverability setup, including your own domains and warm-up.",
            "Confirm the seat cost at your real team size.",
        ],
        ["you run outbound prospecting at volume", "you need contact data and sequences together", "you want call recording and coaching in one tool"],
        ["you only need a small contact list", "you need a CRM with deep customisation", "your market restricts this kind of data use"],
        [
            ("Is Apollo free?", "There is a free plan with limited credits and features. Paid plans add credits, seats and tools. Confirm current terms on the official page."),
            ("Is the data accurate?", "It is large but not always current. Verify before you send, and keep bounce rates low."),
        ],
    ),
    "capsule-crm": (
        "Capsule is a simple CRM for contacts, deals and tasks. It fits small teams that want a clean sales pipeline without a large setup project.",
        [
            "Check the contact and user limits on each plan.",
            "Confirm how you will import your existing contacts and history.",
            "Check the email and calendar integrations you need.",
            "Confirm the reporting you need for your pipeline.",
        ],
        ["your team is small and wants a simple pipeline", "you need contact history in one place", "you want low setup effort"],
        ["you need deep custom objects and automation", "you need a large sales engagement suite", "you need complex quoting and billing"],
        [
            ("Is Capsule free?", "There is a free plan for a very small team with limits. Paid plans add users and features. Confirm current terms on the official page."),
            ("Can I import my contacts?", "Yes, via CSV import. Check the field mapping and de-duplication before you import a large list."),
        ],
    ),
    "wp-rocket": (
        "WP Rocket is a paid caching and performance plugin for WordPress. It fits site owners who want faster pages without tuning server configuration by hand.",
        [
            "Confirm the licence covers your number of sites and renewals.",
            "Check that your host and page builder work with its cache and optimisations.",
            "Test the site after enabling file optimisation, since some themes break.",
            "Confirm how you will clear cache on deploys and content updates.",
        ],
        ["your WordPress site loads slowly", "you want caching without server changes", "you need control over CSS and JS delivery"],
        ["you need a free plugin only", "your site is hosted with built-in edge caching", "you cannot test changes on a staging site"],
        [
            ("Is WP Rocket free?", "No, it is a paid plugin with no free version. Confirm current plans on the official pricing page."),
            ("Does it replace a CDN?", "No. It speeds up page generation and delivery from your server. A CDN handles global delivery."),
        ],
    ),
    "better-stack": (
        "Better Stack combines log management, uptime monitoring and status pages. It fits engineering teams that want incident visibility without running their own stack.",
        [
            "Check the log volume and retention on each plan.",
            "Confirm the alert channels and on-call rules you need.",
            "Check the data region if your customers require it.",
            "Confirm the cost of extra sources and monitors.",
        ],
        ["you need logs and uptime checks in one place", "you want a public status page", "your team is small and has no on-call tool"],
        ["you need full application performance tracing", "you must keep all logs on your own servers", "you only need a simple ping check"],
        [
            ("Is Better Stack free?", "There is a free tier with limited logs and monitors. Paid plans add volume and seats. Confirm current limits on the official page."),
            ("Does it replace an APM tool?", "No. It covers logs and uptime. Use an APM tool for tracing and code-level performance."),
        ],
    ),
    "looker-studio": (
        "Looker Studio builds dashboards from data sources such as Google Analytics, Sheets and BigQuery. It fits teams that want free shared reports without a BI project.",
        [
            "Check the connector costs. Some data sources need paid partner connectors.",
            "Confirm the refresh rate for each data source.",
            "Check who can view and edit each report.",
            "Confirm how you will handle large data volumes, since browser dashboards slow down.",
        ],
        ["you need free shared marketing dashboards", "your data already sits in Google products", "you want quick reports without SQL"],
        ["you need heavy data modelling", "you need row-level security for many users", "you need very fast dashboards on large data"],
        [
            ("Is Looker Studio free?", "The core product is free. Looker Studio Pro adds team features, and some connectors are paid. Confirm current terms on the official page."),
            ("What is Looker Studio Pro?", "A paid version with team workspaces and management features. Compare it with the free product before you buy."),
        ],
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    return apply(PLAN, dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
