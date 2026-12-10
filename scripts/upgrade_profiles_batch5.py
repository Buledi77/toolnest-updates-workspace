#!/usr/bin/env python3
"""Batch 5: upgrade and index high-demand catalog tool profiles.

Run: python3 scripts/upgrade_profiles_batch5.py [--dry-run]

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
    "deepseek": (
        "DeepSeek is an AI lab that offers a chat assistant, open-weight models and a paid API. It fits developers and researchers who want low-cost model access or models they can run themselves.",
        [
            "Read the current privacy policy to see where prompts are processed and stored, and whether your organisation allows that.",
            "Check whether you will use the hosted app, the API or the open weights on your own hardware.",
            "Confirm the API pricing model and rate limits before you build on it.",
            "Test the answers on your own language and task, because quality differs by use case.",
        ],
        ["you want low-cost API access to a capable model", "you want open weights you can host yourself", "you run experiments and can verify outputs"],
        ["your data rules block the hosted service", "you need enterprise support and contracts", "you cannot review outputs for accuracy"],
        [
            ("Is DeepSeek free?", "The chat app has had free access, and the API is billed by usage. Terms change, so confirm them on the official pricing page."),
            ("Can I run DeepSeek on my own servers?", "Open-weight models can be self-hosted if you have suitable hardware and accept the licence terms. Check the licence for your use."),
        ],
    ),
    "mistral-ai": (
        "Mistral AI is a European AI company that offers the Le Chat assistant, an API and a mix of open and commercial models. It fits teams that want a European vendor or flexible model hosting.",
        [
            "Check which models are open-weight and which are available only through the paid API.",
            "Confirm where your data is processed and what the retention terms are.",
            "Check the context window and rate limits for the model you plan to use.",
            "Confirm the licence terms of any open model before you use it commercially.",
        ],
        ["you prefer a European AI vendor", "you want a choice between hosted and self-hosted models", "you build products on an API with several model sizes"],
        ["you need the largest ecosystem of third-party plug-ins", "you need a consumer assistant with deep app integrations", "you cannot compare models on your own tasks"],
        [
            ("Is Mistral AI free?", "Le Chat has a free tier with limits, and the API is billed by usage. Confirm current plans on the official pricing page."),
            ("Does Mistral publish open models?", "It has released some models with open weights under stated licences. Check each model card, because licences differ."),
        ],
    ),
    "ollama": (
        "Ollama runs large language models on your own computer through a simple command line and local API. It fits developers who want private, offline experiments without a cloud bill.",
        [
            "Check your hardware. Memory and GPU decide which model sizes run at a usable speed.",
            "Confirm the licence of each model you download, since licences differ by model.",
            "Check how you will secure the local API if other machines can reach it.",
            "Confirm that local model quality is enough for your task before you build on it.",
        ],
        ["you want prompts to stay on your own machine", "you prototype apps against a local model API", "you want to compare open models quickly"],
        ["you need the strongest frontier models", "you have no suitable GPU or memory", "you need managed uptime and support"],
        [
            ("Is Ollama free?", "The core software is free and open source. Model licences and any optional cloud features have their own terms. Confirm them on the official site."),
            ("Does Ollama work offline?", "Models run locally after download, so inference does not need the internet. You need a connection to download models and updates."),
        ],
    ),
    "openrouter": (
        "OpenRouter gives one API and one billing account for many AI models from different providers. It fits developers who want to switch or compare models without separate vendor contracts.",
        [
            "Check how pricing works, including any fee added on top of the model provider's price.",
            "Confirm each provider's data and logging policy, because requests pass through to them.",
            "Check the rate limits and credit rules for the models you plan to use.",
            "Confirm how fallback and routing behave so cost and quality stay predictable.",
        ],
        ["you compare or switch between several models", "you want one invoice for many providers", "you prototype before you commit to a vendor"],
        ["you need a direct contract with one provider", "you must control exactly where data is processed", "you need the lowest possible latency to a single model"],
        [
            ("Is OpenRouter free?", "Creating an account is free, and some models are offered at no cost with limits. Most usage is paid with credits. Confirm current terms on the official site."),
            ("Does OpenRouter see my prompts?", "Requests are routed to the model provider. Read the current privacy and logging settings for both OpenRouter and the provider you pick."),
        ],
    ),
    "hugging-face": (
        "Hugging Face is a hub for machine learning models, datasets and demo apps, with paid compute and hosting. It fits developers and researchers who need to find, share and run open models.",
        [
            "Check the licence on every model and dataset before you use it in a product.",
            "Confirm whether you need hosted inference, dedicated endpoints or your own hardware.",
            "Check the cost of compute and storage on paid options.",
            "Confirm whether private repositories and access controls meet your team's needs.",
        ],
        ["you search for open models and datasets", "you publish and share your own models", "you want to try models in hosted demos"],
        ["you need a polished consumer AI assistant", "you cannot review model licences", "you need guaranteed uptime without a paid plan"],
        [
            ("Is Hugging Face free?", "Browsing and many public features are free. Paid plans and compute add private features and hosting. Confirm current terms on the official pricing page."),
            ("Can I use any model for work?", "No. Each model has its own licence, and some limit commercial use. Read the model card first."),
        ],
    ),
    "leonardo-ai": (
        "Leonardo.ai is an image generation platform with model choices, editing tools and a credit system. It fits designers and game artists who want controllable AI images and assets.",
        [
            "Check how credits or tokens work on your plan and how fast they run out.",
            "Confirm the commercial-use and ownership terms for images made on your plan.",
            "Check whether private generation is included or only on paid plans.",
            "Test your style on the free tier before you commit to a subscription.",
        ],
        ["you create concept art and game assets", "you want several image models in one place", "you need editing and upscaling tools next to generation"],
        ["you need guaranteed rights for brand work without checking terms", "you only need a few simple images", "you need photo-accurate product shots"],
        [
            ("Is Leonardo.ai free?", "There is a free tier with limited daily usage, and paid plans add credits and features. Confirm current terms on the official pricing page."),
            ("Can I sell images I make with Leonardo?", "Rights depend on your plan and the current terms. Read the licence before you use images in paid client work."),
        ],
    ),
    "windsurf": (
        "Windsurf is an AI-assisted code editor with agent features that edit across files. It fits developers who want an editor built around an AI pair programmer.",
        [
            "Confirm who currently operates the product and what the current plan terms are, because AI coding tools change owners and plans quickly.",
            "Check how code and prompts are stored, and whether your employer allows it.",
            "Check the model access and usage limits on each plan.",
            "Test the agent on a real repository before you move your whole team.",
        ],
        ["you want an editor with built-in agent workflows", "you work across many files in one task", "you want to try an AI editor beside your current one"],
        ["your company restricts which AI tools can see code", "you prefer to keep your current editor", "you need fixed, predictable usage costs"],
        [
            ("Is Windsurf free?", "There has been a free tier with limits and paid plans for heavier use. Confirm current plans on the official pricing page."),
            ("Windsurf or Cursor?", "Both are AI editors. Compare them on your own repository, your language and the usage limits you will hit, not on feature lists."),
        ],
    ),
    "fireflies-ai": (
        "Fireflies.ai records, transcribes and summarises meetings, with search and action items. It fits teams that want a searchable record of calls without manual notes.",
        [
            "Check how the recorder joins meetings and whether participants are told.",
            "Confirm the consent rules for the countries your attendees are in.",
            "Check the storage and transcription limits on each plan.",
            "Confirm how transcripts are stored, shared and deleted.",
        ],
        ["you run many sales or client calls", "you want searchable transcripts and action items", "you need to share meeting notes with a team"],
        ["your meetings cover highly confidential topics", "attendees object to recording", "you need on-premise storage"],
        [
            ("Is Fireflies.ai free?", "There is a free plan with limited storage and AI features. Paid plans add more. Confirm current limits on the official pricing page."),
            ("Do I need consent to record?", "Recording rules vary by country and by company policy. Tell attendees and check local law before you record."),
        ],
    ),
    "krisp": (
        "Krisp removes background noise and echo from calls and also offers meeting notes and transcripts. It fits remote workers and call centres who need clear audio in any app.",
        [
            "Check the free-plan limits on noise removal and meeting notes.",
            "Confirm that it works with the call apps your team uses.",
            "Check the performance on your computer, since audio processing uses CPU.",
            "Confirm what audio or transcripts are stored and for how long.",
        ],
        ["you work from noisy places", "your team takes many calls", "you want one tool across several call apps"],
        ["you already record in a quiet studio", "you need advanced audio mixing", "you cannot install audio drivers on your device"],
        [
            ("Is Krisp free?", "There is a free tier with limited use, and paid plans add more minutes and features. Confirm current limits on the official pricing page."),
            ("Does Krisp work with every call app?", "It works at the audio device level, so it supports many apps. Test it with the app your team uses before you roll it out."),
        ],
    ),
    "calendly": (
        "Calendly is a scheduling tool that lets people book time from your availability. It fits professionals and teams who want fewer back-and-forth emails to set meetings.",
        [
            "Check which features sit on paid plans, such as routing, team scheduling and integrations.",
            "Confirm the calendar and video tools you need are supported.",
            "Check how many event types and connected calendars your plan allows.",
            "Confirm how booking data and personal details are stored and shared.",
        ],
        ["you book many external meetings", "you want a simple booking link", "you need team round-robin scheduling"],
        ["you only need a one-off invite", "you want a one-time purchase", "you need heavy custom workflows"],
        [
            ("Is Calendly free?", "There is a free plan with limited event types. Paid plans add team and routing features. Confirm current terms on the official pricing page."),
            ("What are the alternatives to Calendly?", "Cal.com, TidyCal and SavvyCal cover scheduling with different pricing and control. Compare them on the features you actually use."),
        ],
    ),
    "zoho-crm": (
        "Zoho CRM manages leads, deals and contacts, with automation and links to other Zoho apps. It fits small and mid-size teams that want a flexible CRM at a modest price.",
        [
            "Check which edition holds the automation, analytics and customisation you need.",
            "Confirm the user limit on any free edition and what happens when you outgrow it.",
            "Check the integrations you need and whether they are native or paid add-ons.",
            "Confirm the data export options if you may move later.",
        ],
        ["you want a flexible CRM at a modest price", "you already use other Zoho apps", "you need pipeline and automation for a small sales team"],
        ["you want the simplest possible setup with no configuration", "you need deep native Microsoft or Salesforce ecosystems", "you have no one to set up and maintain it"],
        [
            ("Is Zoho CRM free?", "Zoho has offered a free edition for a small number of users, plus paid editions. Confirm the current edition limits on the official pricing page."),
            ("Zoho CRM or HubSpot CRM?", "HubSpot is easier to start with. Zoho is more configurable and often cheaper per seat. Compare them on the features you need now and in a year."),
        ],
    ),
    "hubspot-crm": (
        "HubSpot CRM tracks contacts, companies and deals, with free core tools and paid Hubs for marketing, sales and service. It fits teams that want an easy start and a path to a wider platform.",
        [
            "Check which features stay free and which need a paid Hub or seat.",
            "Confirm how pricing grows as you add users, contacts and Hubs.",
            "Check the contract terms and the cost to remove features you no longer need.",
            "Confirm the data export options before you build workflows on it.",
        ],
        ["you want a free CRM to start with", "you may add marketing and service tools later", "you want easy setup with limited admin work"],
        ["you need heavy customisation at a low price", "you want fixed costs as you grow", "you do not plan to use other HubSpot tools"],
        [
            ("Is HubSpot CRM free?", "The core CRM has a free tier with limits. Paid Hubs add automation, reporting and seats. Confirm current plans on the official pricing page."),
            ("Why does HubSpot get expensive?", "Costs rise as you add paid Hubs, seats and contacts. Model your expected team size and contact list before you commit."),
        ],
    ),
    "help-scout": (
        "Help Scout is a shared inbox and help desk with a knowledge base and live chat. It fits small support teams that want a simple, human-feeling tool for customer email.",
        [
            "Check the pricing model, which is usually per user, and how it scales with your team.",
            "Confirm which plan includes the knowledge base, workflows and reporting you need.",
            "Check the integrations with your CRM and billing tools.",
            "Confirm the data export options and retention rules.",
        ],
        ["you run a small support team on email", "you want a simple shared inbox", "you need a knowledge base next to support"],
        ["you need a very large ticketing system with deep custom workflows", "you need phone support built in", "you want a free tool with unlimited users"],
        [
            ("Is Help Scout free?", "Help Scout has offered a free trial and, for some plans, limited free options. Confirm current plans on the official pricing page."),
            ("Help Scout or Zoho Desk?", "Help Scout is simpler and email-first. Zoho Desk is broader and cheaper at scale. Compare them on your ticket volume and channels."),
        ],
    ),
    "clockify": (
        "Clockify is a time tracker for teams, with timesheets, projects and reports. It fits freelancers and small teams who want to track hours and billable time without much cost.",
        [
            "Check which features sit on paid plans, such as time-off, approvals and invoicing.",
            "Confirm the reporting and export options you need for billing.",
            "Check how to handle privacy if you use screenshots or activity tracking.",
            "Confirm the integrations with your project and billing tools.",
        ],
        ["you track billable hours", "you want a low-cost time tracker for a team", "you need simple reports for clients"],
        ["you need full project management", "you need advanced payroll features", "you do not want any monitoring features present"],
        [
            ("Is Clockify free?", "Clockify has a free plan for time tracking with limits on advanced features. Confirm current limits on the official pricing page."),
            ("Can Clockify monitor employees?", "Some plans include optional activity features. Tell your team what is tracked and check the local rules on employee monitoring."),
        ],
    ),
    "obsidian": (
        "Obsidian is a note-taking app that stores plain Markdown files on your device and links notes into a graph. It fits people who want a private, long-lived knowledge base they fully own.",
        [
            "Check the licence terms for work use before you roll it out to a team.",
            "Confirm how you will sync between devices, since paid Sync is optional.",
            "Check the plug-ins you rely on, because community plug-ins are not made by the core team.",
            "Confirm your backup plan for the vault folder.",
        ],
        ["you want notes in plain files you control", "you build a personal knowledge base", "you like to customise with plug-ins"],
        ["you need real-time team collaboration", "you want a hosted app with no setup", "you do not want to manage sync or backups"],
        [
            ("Is Obsidian free?", "The core app is free for personal use. Sync and Publish are paid options. Confirm the current licence terms on the official site."),
            ("Can teams use Obsidian together?", "It is built for personal vaults. Teams can share a folder, but real-time co-editing is limited. Compare it with a hosted tool if you need collaboration."),
        ],
    ),
    "bitwarden": (
        "Bitwarden is an open-source password manager with browser extensions, apps and an optional self-hosted server. It fits individuals and teams who want a secure vault at a low cost.",
        [
            "Check which features need a paid plan, such as advanced two-step login and reporting.",
            "Confirm whether you want the hosted cloud or to self-host.",
            "Check the admin controls and policies your team needs.",
            "Confirm your emergency access and recovery plan for the master password.",
        ],
        ["you want an open-source password manager", "you want a low-cost option for a team", "you want the choice to self-host"],
        ["you want the most polished consumer experience", "you cannot manage a master password safely", "you need heavy enterprise tooling with no setup"],
        [
            ("Is Bitwarden free?", "There is a free plan for personal use, and paid plans add features for individuals and teams. Confirm current terms on the official pricing page."),
            ("Is open source safer?", "Open source allows public review, but safety still depends on your master password and settings. Read the published audits and use two-step login."),
        ],
    ),
    "postman": (
        "Postman is an API platform for designing, testing and documenting APIs, with team workspaces. It fits developers and QA teams who work with many endpoints.",
        [
            "Check which collaboration and storage features sit on paid plans.",
            "Confirm where collections and secrets are stored and who can see them.",
            "Check the limits on collections, runs and monitors.",
            "Confirm whether a lighter client is enough for your needs.",
        ],
        ["you test and document APIs as a team", "you need shared collections and environments", "you run automated API checks"],
        ["you only send occasional requests", "your security rules forbid cloud-stored secrets", "you want a lightweight local-only client"],
        [
            ("Is Postman free?", "There is a free tier with limits, and paid plans add collaboration and scale. Confirm current limits on the official pricing page."),
            ("What are alternatives to Postman?", "Insomnia and Hoppscotch cover API testing with different storage and pricing. Compare them on how your team shares and stores data."),
        ],
    ),
    "gitlab": (
        "GitLab is a DevOps platform that combines source control, code review, CI/CD and security tools. It fits teams that want one platform from code to deployment, in the cloud or self-managed.",
        [
            "Check which features sit in each tier, such as security scanning and compliance tools.",
            "Confirm the CI/CD minutes and storage on your plan.",
            "Decide between GitLab.com and self-managed, and plan the upkeep if you self-host.",
            "Confirm the per-seat cost as your team grows.",
        ],
        ["you want source control and CI/CD in one platform", "you need to self-host for control or compliance", "you want built-in security scanning"],
        ["you only need simple code hosting", "you have no one to maintain a self-managed install", "your team is deeply tied to another ecosystem"],
        [
            ("Is GitLab free?", "GitLab has a free tier with limits and paid tiers with more features and compute. Confirm current terms on the official pricing page."),
            ("GitLab or GitHub?", "Both host code and run pipelines. GitLab is stronger as a single DevOps platform and for self-hosting. GitHub has the larger community. Compare your workflow needs."),
        ],
    ),
    "mailerlite": (
        "MailerLite is an email marketing tool with a drag-and-drop editor, automation, landing pages and forms. It fits small businesses and creators who want a simple and affordable newsletter tool.",
        [
            "Check the free-plan limits on subscribers and monthly sends.",
            "Confirm which features need a paid plan, such as automation and custom domains.",
            "Check the sending reputation steps, such as domain authentication.",
            "Confirm the data export options and the cost as your list grows.",
        ],
        ["you send newsletters and simple automations", "you want a clean editor and landing pages", "you want low cost while your list is small"],
        ["you need advanced ecommerce automation", "you need deep segmentation across large data", "you need a built-in CRM"],
        [
            ("Is MailerLite free?", "There is a free plan with limits on subscribers and features. Paid plans add volume and tools. Confirm current limits on the official pricing page."),
            ("MailerLite or Mailchimp?", "MailerLite is simpler and often cheaper for small lists. Mailchimp has a wider app ecosystem. Compare them on list size and the features you need."),
        ],
    ),
    "hotjar": (
        "Hotjar shows how visitors use a site through heatmaps, session recordings and surveys. It fits marketers and product teams who want to see where users get stuck.",
        [
            "Check the session and heatmap limits on each plan, since they cap what you can study.",
            "Confirm your consent setup, because recordings involve personal data in some regions.",
            "Check how sensitive fields are masked in recordings.",
            "Confirm the effect on page speed and how you will load it.",
        ],
        ["you want to see how visitors use key pages", "you need quick feedback surveys", "you run conversion optimisation tests"],
        ["you cannot collect consent in your regions", "you need deep product analytics with event queries", "your pages hold highly sensitive data"],
        [
            ("Is Hotjar free?", "There is a free plan with limited sessions. Paid plans add volume and features. Confirm current limits on the official pricing page."),
            ("Hotjar or Microsoft Clarity?", "Both offer heatmaps and recordings. Clarity is free, while Hotjar adds surveys and feedback tools. Compare them on features and data rules."),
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
