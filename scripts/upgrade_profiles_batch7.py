#!/usr/bin/env python3
"""Batch 7: upgrade and index productivity, design and AI-creation tool profiles.

Run: python3 scripts/upgrade_profiles_batch7.py [--dry-run]

Every statement is a buyer check or a general product description. Prices and
limits are never stated as fact here; pages point to the official pricing page.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from upgrade_tool_profiles import apply  # noqa: E402

PLAN: dict[str, tuple[str, list[str], list[str], list[str], list[tuple[str, str]]]] = {
    "adobe-indesign": (
        "Adobe InDesign is a page layout app for print and digital documents such as brochures, magazines and books. It fits designers who need precise typography and print-ready PDF output.",
        [
            "Confirm whether you need InDesign alone or the wider Creative Cloud bundle.",
            "Check the font licences for the typefaces in client work.",
            "Confirm the PDF preset your printer requires before you export.",
            "Check how long documents and linked images behave on your machine.",
        ],
        ["you lay out print or long-form documents", "you exchange files with other Adobe designers", "you need precise typography and print output"],
        ["you only make short social graphics", "you want a one-time purchase", "you need simple word-processor documents"],
        [
            ("Is InDesign subscription only?", "Adobe sells it as a subscription, alone or in a bundle. Confirm current plans on the official pricing page."),
            ("InDesign or Affinity Publisher?", "InDesign has the widest print and Adobe ecosystem support. Affinity Publisher is a one-time purchase. Compare the files you exchange with clients."),
        ],
    ),
    "affinity-designer": (
        "Affinity Designer is a vector and pixel design app for logos, icons, illustrations and print artwork, sold as a one-time purchase. It fits designers who want professional vector tools without a subscription.",
        [
            "Confirm the licence covers each platform you use.",
            "Check how it opens and saves Illustrator and other vector files you receive.",
            "Confirm the export formats your printer or developer needs.",
            "Check the update policy and what a future major version costs.",
        ],
        ["you want a one-time purchase", "you design logos, icons and packaging", "you work on both vector and pixel artwork"],
        ["you exchange native Illustrator files every day", "you rely on Adobe plug-ins", "you need a large template library"],
        [
            ("Is Affinity Designer a subscription?", "It is sold as a one-time purchase per platform. Major upgrades may be paid. Confirm current terms on the official page."),
            ("Affinity Designer or Illustrator?", "Illustrator has the widest client and print support. Affinity Designer is cheaper to own outright. Test your own files before you switch."),
        ],
    ),
    "bear": (
        "Bear is a notes app for Apple devices with Markdown writing, tags and clean export. It fits writers and students who want a simple, focused place for notes and drafts.",
        [
            "Confirm which devices you need and whether the sync set-up suits you.",
            "Check how tags and nested notes will map to your current system.",
            "Confirm the export formats you will need if you move later.",
            "Check the subscription features before you depend on them.",
        ],
        ["you write notes and drafts on Apple devices", "you like Markdown and tags", "you want a quiet, focused writing app"],
        ["you need Windows or Android support", "you need real-time team editing", "you rely on heavy database-style notes"],
        [
            ("Is Bear free?", "There is a free tier with limits on some features, and a paid plan adds sync and extras. Confirm current terms on the official site."),
            ("Bear or Obsidian?", "Bear is simpler and Apple-focused. Obsidian stores plain files and has a plug-in market. Choose by platform and how much control you want."),
        ],
    ),
    "capacities": (
        "Capacities is a knowledge app that organises notes, tasks and objects into linked spaces. It fits people who manage research, projects and personal knowledge in one place.",
        [
            "Check the storage and object limits on the free plan.",
            "Confirm how you will import and export your existing notes.",
            "Check the mobile and web apps for the features you use daily.",
            "Confirm how your data is stored and backed up.",
        ],
        ["you connect notes, tasks and research", "you want object-based notes", "you manage personal knowledge over years"],
        ["you need strong team permissions", "you need a plain-text file vault", "you only need a simple to-do list"],
        [
            ("Is Capacities free?", "There is a free plan with limits, and paid plans add storage and features. Confirm current terms on the official pricing page."),
            ("Capacities or Notion?", "Notion is stronger for team databases. Capacities focuses on linked objects and personal knowledge. Test both on a real project."),
        ],
    ),
    "capcut": (
        "CapCut is a video editor with templates, auto captions and effects, on mobile, desktop and web. It fits creators who make short-form video for social platforms.",
        [
            "Check which effects, music and export options need a paid plan.",
            "Confirm the commercial-use rules for the music and templates you add.",
            "Check how your uploaded footage is stored under the current terms.",
            "Confirm the export resolution and watermark rules on your plan.",
        ],
        ["you make short social videos", "you want captions and templates quickly", "you edit on your phone"],
        ["you need precise multi-track editing for long films", "you need strict control over licensed music", "you need offline-only editing"],
        [
            ("Is CapCut free?", "There is a free version with many features, and paid plans add more. Confirm current terms on the official site."),
            ("Can I use CapCut music in client work?", "Music rights depend on the track and the current terms. Check the licence before you use it commercially."),
        ],
    ),
    "craft": (
        "Craft is a document and notes app built around linked pages, with Apple and web versions. It fits people who write structured documents and want a clean, visual editor.",
        [
            "Check which features need a paid plan, such as sharing and advanced sync.",
            "Confirm how you will export documents in formats your team uses.",
            "Check the collaboration options for your team size.",
            "Confirm how your documents are stored and backed up.",
        ],
        ["you write structured documents on Apple devices", "you like a visual, clean editor", "you link pages into a personal wiki"],
        ["you need broad Windows and Android coverage", "you need heavy database views", "your team must edit in real time across many tools"],
        [
            ("Is Craft free?", "There is a free plan with limits, and paid plans add sharing and sync. Confirm current terms on the official pricing page."),
            ("Craft or Notion?", "Notion has larger team databases and integrations. Craft has a more focused, document-first feel. Test both with a real document."),
        ],
    ),
    "dashlane": (
        "Dashlane is a password manager with autofill, password generation and secure sharing across devices. It fits individuals and teams who want a managed vault with a simple setup.",
        [
            "Check which features need a paid plan, such as sync across all devices or team admin tools.",
            "Confirm the master password and recovery steps before you import old passwords.",
            "Check how the company handles security incidents and audits.",
            "Confirm how you will export your vault if you leave.",
        ],
        ["you want a polished password manager", "you need secure sharing with a small team", "you want autofill across browsers and phones"],
        ["you want an open-source tool you can self-host", "you cannot manage a master password safely", "you want a free tool with no limits"],
        [
            ("Is Dashlane free?", "There is a free plan with limits on passwords and devices. Paid plans add sync and features. Confirm current terms on the official pricing page."),
            ("Dashlane or Bitwarden?", "Bitwarden is open source and has a lower-cost option. Dashlane has a more polished interface. Compare the features you use daily."),
        ],
    ),
    "docker": (
        "Docker packages applications and their dependencies into containers that run the same way on any machine. It fits developers and operations teams who need repeatable builds and deployments.",
        [
            "Check the current licence terms for Docker Desktop before you use it at work.",
            "Confirm which image registries your team trusts and how you scan images.",
            "Check the resources your machine needs for containers.",
            "Confirm how you will handle secrets and image updates.",
        ],
        ["you need repeatable environments for apps", "you deploy services to servers or the cloud", "you run local test environments"],
        ["you only build static websites", "you cannot manage container security", "you need a graphical app with no command line"],
        [
            ("Is Docker free?", "The Docker Engine is open source. Docker Desktop has licence rules that depend on company size. Confirm current terms on the official site."),
            ("Docker or Podman?", "Podman runs containers without a root daemon and is often used on Linux. Docker has the larger ecosystem. Compare them on your platform."),
        ],
    ),
    "grafana": (
        "Grafana builds dashboards and alerts from metrics, logs and traces across many data sources. It fits engineering teams who want to see system health in one place.",
        [
            "Decide between the open-source version and the hosted cloud service.",
            "Confirm which data sources need plug-ins or paid tiers.",
            "Check the retention and cost of the metrics and logs you send.",
            "Confirm who can edit dashboards and receive alerts.",
        ],
        ["you run services and want shared dashboards", "you combine metrics, logs and traces", "you want alerts across several data sources"],
        ["you need a simple uptime ping only", "you have no one to maintain monitoring", "you need a full product-analytics tool"],
        [
            ("Is Grafana free?", "The open-source version is free to self-host, and the cloud service has a free tier with limits. Confirm current terms on the official pricing page."),
            ("Grafana or Datadog?", "Grafana is open source and flexible with many data sources. Datadog is a fully managed product with broad built-in coverage. Compare costs at your data volume."),
        ],
    ),
    "lastpass": (
        "LastPass is a password manager with a vault, autofill and shared folders for teams. It fits individuals and businesses who want managed password storage across browsers.",
        [
            "Check the current plan limits and which devices each plan covers.",
            "Confirm the account recovery steps before you rely on the vault.",
            "Check the security history and any incident reports you should review.",
            "Confirm how you will export your data if you leave.",
        ],
        ["you want a password manager with shared folders", "you need autofill across browsers", "you manage team access to shared accounts"],
        ["you want a tool with an open-source option", "you want to self-host your vault", "you have already had concerns about its security history"],
        [
            ("Is LastPass free?", "There has been a free tier with limits on device types, and paid plans add features. Confirm current terms on the official pricing page."),
            ("LastPass or Bitwarden?", "Bitwarden is open source and often lower cost for teams. LastPass has a long track record and wide browser support. Review the security history of both."),
        ],
    ),
    "ia-writer": (
        "iA Writer is a distraction-free Markdown editor for writing text, with focus modes and clean export. It fits writers who want a simple place for drafts and plain text.",
        [
            "Check which platforms your licence covers.",
            "Confirm how the syntax highlighting and Markdown export fit your publishing tools.",
            "Check how iCloud or other sync options work across your devices.",
            "Confirm your backup routine for your text files.",
        ],
        ["you write plain text and Markdown drafts", "you want a calm, focused editor", "you publish from Markdown files"],
        ["you need real-time team editing", "you need rich layout and page design", "you need a database for notes"],
        [
            ("Is iA Writer free?", "It is sold as a paid app with platform-specific licences. Check the current price and terms on the official site."),
            ("iA Writer or Obsidian?", "iA Writer focuses on writing text. Obsidian connects notes into a knowledge base. Choose by whether you write or organise."),
        ],
    ),
    "scrivener": (
        "Scrivener is a writing app for long projects, with research folders, corkboard outlining and compile options for books and manuscripts. It fits novelists, academics and long-form writers.",
        [
            "Check the platform licence and whether you need a mobile companion.",
            "Confirm the compile settings for the format your publisher wants.",
            "Check how it stores projects and how you will back them up.",
            "Test the outlining workflow on a real manuscript before you commit.",
        ],
        ["you write books or long academic work", "you need research and outlining in one place", "you compile manuscripts for publishers"],
        ["you only write short posts", "you need real-time team editing", "you want a browser-based tool"],
        [
            ("Is Scrivener a one-time purchase?", "It has been sold as a one-time licence per platform, with upgrade terms. Confirm current pricing on the official site."),
            ("Scrivener or Word?", "Word is simpler for shared review. Scrivener is built for managing many sections of a long project. Compare them on how you work."),
        ],
    ),
    "ulysses": (
        "Ulysses is a Markdown writing app for Apple devices, with a library of sheets, export and publishing options. It fits writers who want a clean editor and organised long documents.",
        [
            "Check whether you need a subscription or a one-time purchase on your platforms.",
            "Confirm the export and publishing targets you use.",
            "Check how sync works between your Apple devices.",
            "Confirm your backup plan for your library.",
        ],
        ["you write long Markdown documents on Apple devices", "you publish to blogs and books from one app", "you want an organised writing library"],
        ["you need Windows or Android support", "you need real-time team editing", "you want a free, open-source tool"],
        [
            ("Is Ulysses free?", "Ulysses is a paid app, with a trial. Check the current subscription and purchase options on the official site."),
            ("Ulysses or iA Writer?", "Ulysses organises a library of projects. iA Writer is a simpler single-file editor. Choose by how much structure you need."),
        ],
    ),
    "things-3": (
        "Things 3 is a task manager for Apple devices with areas, projects, deadlines and a calm interface. It fits individuals who want a focused personal planner without team features.",
        [
            "Check which platforms your one-time purchase covers.",
            "Confirm how you will move tasks in from your current app.",
            "Check how sync works across your Apple devices.",
            "Confirm how you will use areas and projects for your routine.",
        ],
        ["you plan personal work on Apple devices", "you want a calm, focused task app", "you prefer a one-time purchase"],
        ["you need team task management", "you need Windows or Android support", "you want a free tool with no purchase"],
        [
            ("Is Things 3 a one-time purchase?", "It has been sold as one-time purchases per platform. Check the current price and terms on the official site."),
            ("Things 3 or OmniFocus?", "Things is simpler and easier to learn. OmniFocus has more advanced review and perspective features. Choose by how complex your system is."),
        ],
    ),
    "omnifocus": (
        "OmniFocus is a task manager built around the GTD method, with projects, perspectives and review tools. It fits professionals who want a detailed system for many projects.",
        [
            "Check which platforms your purchase covers and whether a subscription applies.",
            "Confirm how you will set up projects and review routines.",
            "Check how sync works across your devices.",
            "Confirm the import route from your current task app.",
        ],
        ["you run many projects and need weekly reviews", "you follow the GTD method", "you want advanced filtering and perspectives"],
        ["you want a very simple to-do list", "you need team task management", "you do not want to learn a detailed system"],
        [
            ("Is OmniFocus free?", "It is a paid app with platform-specific options. Check the current price and terms on the official site."),
            ("OmniFocus or Things 3?", "OmniFocus is built for detailed project systems. Things 3 is simpler. Test both with a week of real tasks."),
        ],
    ),
    "roam-research": (
        "Roam Research is a note-taking tool built around bidirectional links and daily notes. It fits researchers and writers who want to connect ideas across a large personal graph.",
        [
            "Check the current plan and whether it includes the features you need.",
            "Confirm how you will export your graph in a readable format.",
            "Check the learning curve for the linking and block-reference style.",
            "Confirm how your data is stored and backed up.",
        ],
        ["you connect ideas across many notes", "you keep daily notes and research logs", "you want bidirectional links"],
        ["you need a simple checklist app", "you need strong team permissions", "you want a fully offline plain-text vault"],
        [
            ("Is Roam Research free?", "There has been a trial and paid plans. Confirm current pricing and any free options on the official site."),
            ("Roam or Obsidian?", "Roam is hosted and focused on the block-based graph. Obsidian stores plain files and has a larger plug-in market. Choose by where you want your data."),
        ],
    ),
    "tana": (
        "Tana is a workspace that uses supertags and nodes to organise notes, tasks and projects. It fits knowledge workers who want structured notes with AI assistance.",
        [
            "Check the current plan limits and which AI features are included.",
            "Confirm how you will import and export your nodes.",
            "Check the learning curve for supertags and fields.",
            "Confirm how your data is stored and who can access shared workspaces.",
        ],
        ["you want structured notes and tasks together", "you like supertags and custom fields", "you want AI help inside your notes"],
        ["you want a simple notes app", "you need a stable, long-established product", "you cannot move your data out easily"],
        [
            ("Is Tana free?", "There is an early or free access plan with limits. Confirm the current plans on the official site."),
            ("Tana or Notion?", "Notion is broader with team databases. Tana focuses on structured nodes and supertags. Test both with a real workflow."),
        ],
    ),
    "whimsical": (
        "Whimsical is a diagramming and whiteboard tool for flowcharts, mind maps, wireframes and docs. It fits product and marketing teams who want quick, clean visuals.",
        [
            "Check the free-plan limits on boards and collaborators.",
            "Confirm which diagram types and integrations your plan includes.",
            "Check how exports look for your presentation or docs.",
            "Confirm the sharing and permission options for your team.",
        ],
        ["you draw flowcharts and mind maps quickly", "you make wireframes for product work", "you want a clean, simple whiteboard"],
        ["you need very large technical architecture diagrams", "you need offline-only use", "you need heavy data-linked diagrams"],
        [
            ("Is Whimsical free?", "There is a free plan with limits. Paid plans add more boards and features. Confirm current terms on the official pricing page."),
            ("Whimsical or Lucidchart?", "Whimsical is faster and lighter for quick visuals. Lucidchart has more data features and large diagram support. Compare them on diagram size."),
        ],
    ),
    "sketch": (
        "Sketch is a design app for macOS used for interface design, prototyping and design systems. It fits Mac-based product designers who want a focused interface tool.",
        [
            "Check the subscription or licence terms for your team.",
            "Confirm how design files are shared with developers and reviewers.",
            "Check the plug-ins your workflow depends on.",
            "Confirm how you will move to another tool if you need to.",
        ],
        ["you design interfaces on a Mac", "you maintain design systems and symbols", "you need a mature plug-in ecosystem"],
        ["you need a browser-based tool for the whole team", "you work only on Windows", "you want a free tool with no licence cost"],
        [
            ("Is Sketch a subscription?", "Sketch has used subscription and licence options. Confirm the current pricing on the official site."),
            ("Sketch or Figma?", "Figma runs in the browser and suits mixed teams. Sketch is Mac-only with a long plug-in history. Compare them on team platform and workflow."),
        ],
    ),
    "mindmeister": (
        "MindMeister is an online mind mapping tool for brainstorming, planning and sharing ideas in real time. It fits teams and students who want shared mind maps.",
        [
            "Check the free-plan limits on maps and collaborators.",
            "Confirm the export formats you need for presentations.",
            "Check the integrations with your project and document tools.",
            "Confirm how map sharing and permissions work for your team.",
        ],
        ["you brainstorm and plan with others", "you need quick shared mind maps", "you want a simple structure for ideas"],
        ["you need technical flowcharts at scale", "you need offline editing", "you need advanced project scheduling"],
        [
            ("Is MindMeister free?", "There is a free plan with limits on maps. Paid plans add more. Confirm current terms on the official pricing page."),
            ("MindMeister or Miro?", "MindMeister is focused on mind maps. Miro is a broader whiteboard for workshops. Choose by how you brainstorm."),
        ],
    ),
    "kling-ai": (
        "Kling AI generates short videos from text and images, with motion controls and editing features. It fits creators who want quick AI video clips for social posts and concept work.",
        [
            "Check how credits are used per clip and how many clips your plan includes.",
            "Confirm the commercial-use terms for videos you generate.",
            "Test the output on your own prompts, since motion quality varies.",
            "Check the resolution and length limits on each plan.",
        ],
        ["you make short AI video clips", "you want to animate still images", "you prototype video concepts quickly"],
        ["you need consistent characters across long videos", "you need guaranteed rights without checking terms", "you need precise frame-level control"],
        [
            ("Is Kling AI free?", "There is a free tier with limited credits, and paid plans add more. Confirm current terms on the official pricing page."),
            ("Can I use Kling videos commercially?", "Rights depend on your plan and the current terms. Read them before you publish paid work."),
        ],
    ),
    "pika": (
        "Pika is an AI video generator for creating and editing short clips from prompts and images. It fits creators and marketers who want fast video drafts without a production team.",
        [
            "Check how many generations your plan includes and how credits reset.",
            "Confirm the commercial-use terms for clips you create.",
            "Test the motion and style on your own prompts.",
            "Check the length and resolution limits on each plan.",
        ],
        ["you want quick short video drafts", "you animate images for social posts", "you test video concepts before a shoot"],
        ["you need long, consistent scenes", "you need guaranteed rights without checking terms", "you need precise editing control"],
        [
            ("Is Pika free?", "There has been a free tier with limits, and paid plans add credits and features. Confirm current terms on the official pricing page."),
            ("Pika or Runway?", "Both generate video from prompts. Compare them on your style, length needs and credit costs, using the same prompt in each."),
        ],
    ),
    "dall-e-3": (
        "DALL-E 3 is OpenAI's image generation model, available inside ChatGPT and through the API. It fits users who want images from detailed text prompts within a familiar chat workflow.",
        [
            "Check which plan or API access you need, and how usage is counted.",
            "Confirm the commercial-use and content rules for images you create.",
            "Test prompts for text rendering and detail, since results vary.",
            "Check whether newer image models in the same product fit your need better.",
        ],
        ["you want images from detailed prompts in chat", "you need an API for image generation", "you make illustrations and concept art"],
        ["you need exact brand colours and fonts", "you need photo-accurate product images", "you need editable layered files"],
        [
            ("Is DALL-E 3 free?", "Access depends on the ChatGPT plan or the API. Check the current access and pricing on the official site."),
            ("DALL-E 3 or Midjourney?", "DALL-E 3 is easier inside chat and the API. Midjourney has a strong style focus. Compare them on your prompts and workflow."),
        ],
    ),
    "phind": (
        "Phind is an AI search engine for developers that answers coding questions with code and sources. It fits developers who want quick, technical answers with references.",
        [
            "Open the linked documentation and confirm that code examples match your version.",
            "Check which models and usage limits your plan includes.",
            "Confirm what is stored about your questions and any code you paste.",
            "Test answers on your own stack before you rely on them.",
        ],
        ["you search for coding answers often", "you want answers with documentation links", "you work with popular languages and frameworks"],
        ["you need answers for private internal code", "you need verified answers for regulated work", "you cannot check versions yourself"],
        [
            ("Is Phind free?", "There is a free tier with limits, and paid plans add more searches and models. Confirm current terms on the official site."),
            ("Phind or ChatGPT?", "Phind is focused on developer search with sources. ChatGPT is a general assistant. Compare them on the code tasks you do."),
        ],
    ),
    "you-com": (
        "You.com is an AI search and assistant that combines web search, apps and multiple models in one interface. It fits users who want a single place for research and quick answers with sources.",
        [
            "Open the sources for any answer you plan to rely on.",
            "Check which models and apps your plan includes.",
            "Confirm what is stored about your searches and uploads.",
            "Compare the results with a normal search on a topic you know.",
        ],
        ["you want search and assistant in one place", "you compare several AI models", "you research topics that need sources"],
        ["you need private handling of confidential files", "you need answers you cannot verify", "you want a single fixed-function tool"],
        [
            ("Is You.com free?", "There is a free tier with limits, and paid plans add more models and features. Confirm current terms on the official site."),
            ("You.com or Perplexity?", "Both combine search with AI answers. Compare them on sources, models and the features you use most."),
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
