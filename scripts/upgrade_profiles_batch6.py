#!/usr/bin/env python3
"""Batch 6: upgrade and index more high-demand catalog tool profiles.

Run: python3 scripts/upgrade_profiles_batch6.py [--dry-run]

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
    "perplexity-pro": (
        "Perplexity Pro is the paid tier of an AI answer engine that searches the web and shows sources next to each answer. It fits researchers and professionals who want cited answers faster than a manual search.",
        [
            "Open the cited sources for any answer you plan to rely on, because a citation does not prove the claim.",
            "Check which models and usage limits your plan includes.",
            "Confirm what is stored about your searches and uploaded files.",
            "Compare the answers with a normal search on a topic you know well.",
        ],
        ["you research topics that need cited sources", "you want a faster first pass than manual searching", "you want several models in one subscription"],
        ["you need answers you cannot verify", "you need a private assistant for confidential files", "you only want a free occasional search tool"],
        [
            ("Is Perplexity Pro worth paying for?", "It helps if you search and read sources every day and want a faster first pass. Test the free tier on your real questions before you pay."),
            ("Can I trust Perplexity's citations?", "Treat them as leads. Open the source and confirm that it says what the answer claims."),
        ],
    ),
    "cohere": (
        "Cohere builds language models for business use, with an API for text generation, embeddings and reranking. It fits enterprise teams that build search and assistant features and care about deployment options.",
        [
            "Check which models and deployment options your plan covers, such as cloud, private cloud or on-premise.",
            "Confirm the trial key limits and what changes in production.",
            "Check the data handling and retention terms for your region.",
            "Test the embedding and reranking quality on your own documents.",
        ],
        ["you build search or retrieval features for a business", "you need private deployment options", "you want embeddings and reranking from the same vendor"],
        ["you want a consumer chat assistant", "you need the largest community of tutorials", "you cannot test quality on your own data"],
        [
            ("Is Cohere free?", "Cohere has offered a trial key with limits for testing and paid use for production. Confirm current terms on the official pricing page."),
            ("What is reranking?", "Reranking reorders search results by relevance to a query. It often improves retrieval quality without replacing your search system."),
        ],
    ),
    "groq": (
        "Groq runs open AI models on its own inference hardware and sells fast API access. It fits developers who need low response times for chat, voice or agent features. It is not the same product as xAI's Grok.",
        [
            "Check which models are hosted and how long each stays available.",
            "Confirm the rate limits and token limits on your plan.",
            "Check the pricing per token against your expected volume.",
            "Test response quality on your task, since speed does not change model quality.",
        ],
        ["you need very fast model responses", "you build voice or real-time features", "you want to run open models through an API"],
        ["you need the strongest closed frontier models", "you need long fine-tuning workflows", "you need your own dedicated hardware"],
        [
            ("Is Groq free?", "There has been a free tier with rate limits, plus paid usage for higher volume. Confirm current limits on the official pricing page."),
            ("Is Groq the same as Grok?", "No. Groq is an inference company. Grok is a model family from xAI."),
        ],
    ),
    "together-ai": (
        "Together AI is a cloud platform for running, fine-tuning and training open-source AI models through an API. It fits developers who want open models without managing GPUs.",
        [
            "Check the model list, pricing per token and any minimums.",
            "Confirm the fine-tuning options and what data you can upload.",
            "Check the rate limits and the options for dedicated capacity.",
            "Confirm the data retention and privacy terms.",
        ],
        ["you build on open-source models", "you want to fine-tune without owning GPUs", "you want to compare several open models by API"],
        ["you need a closed model from one specific lab", "you want a simple chat app, not an API", "you must keep all data on your own servers"],
        [
            ("Is Together AI free?", "New accounts have sometimes received trial credit, and usage is billed afterwards. Confirm current terms on the official pricing page."),
            ("Does Together AI train on my data?", "Policies can differ by product and plan. Read the current data terms before you upload anything sensitive."),
        ],
    ),
    "lm-studio": (
        "LM Studio is a desktop app for downloading and chatting with large language models on your own computer. It fits users who want a graphical way to run local models without a command line.",
        [
            "Check your hardware, since memory and GPU decide which models are usable.",
            "Confirm the licence of each model you download.",
            "Check the licence terms of the app itself if you use it for work.",
            "Confirm how you will use its local server if other apps need to connect.",
        ],
        ["you want local models with a graphical interface", "you want prompts to stay on your machine", "you test several open models quickly"],
        ["you need frontier-level quality", "you have a low-memory computer", "you need a managed cloud service"],
        [
            ("Is LM Studio free?", "The app has been free to download, and model licences vary. Confirm the current terms on the official site, especially for work use."),
            ("LM Studio or Ollama?", "LM Studio has a graphical app. Ollama is command-line first and popular with developers. Choose by how you prefer to work."),
        ],
    ),
    "suno": (
        "Suno generates songs with vocals and instruments from a text prompt. It fits creators who want quick demos, backing tracks or personal music.",
        [
            "Read the commercial-use terms for your plan before you publish or sell any track.",
            "Check how credits are used and how many songs each plan allows.",
            "Confirm the current legal and platform rules for AI-generated music where you publish.",
            "Check whether you can download stems or only finished audio.",
        ],
        ["you want fast song ideas and demos", "you make music for personal or social use", "you need placeholder tracks for a project"],
        ["you need clear ownership for commercial releases without checking terms", "you need precise control over every part", "your distributor bans AI-generated tracks"],
        [
            ("Is Suno free?", "There is a free tier with limited credits, and paid plans add more songs and rights. Confirm current terms on the official pricing page."),
            ("Can I release Suno songs on streaming services?", "Rules depend on your plan and on each service's policy. Read both before you release."),
        ],
    ),
    "elicit": (
        "Elicit is an AI research assistant that finds academic papers and extracts findings into tables. It fits students and researchers who run literature reviews.",
        [
            "Open the cited papers and confirm that the extracted claims match them.",
            "Check how many papers and extractions your plan allows.",
            "Confirm the paper sources it searches and any gaps in your field.",
            "Check how your uploaded files are stored.",
        ],
        ["you run literature reviews", "you want structured tables from many papers", "you need a faster first pass over a research area"],
        ["you need a full systematic review with audit trails", "you cannot check the sources yourself", "your field is poorly covered by the databases it searches"],
        [
            ("Is Elicit free?", "There is a free tier with limits and paid plans for more use. Confirm current terms on the official pricing page."),
            ("Can I cite Elicit's summaries?", "Cite the original papers, not the summary. Verify each claim in the source."),
        ],
    ),
    "languagetool": (
        "LanguageTool checks grammar, spelling and style in many languages, in browsers, apps and Word. It fits writers and teams who work in more than one language.",
        [
            "Check which languages and checks need a paid plan.",
            "Confirm how your text is processed and whether it is stored.",
            "Check the limits on text length in the free version.",
            "Test it on your own writing, since style suggestions are not always right.",
        ],
        ["you write in several languages", "you want a grammar check in your browser and apps", "you want a privacy-conscious option"],
        ["you need deep AI rewriting", "you need strict domain terminology control", "you never write outside English"],
        [
            ("Is LanguageTool free?", "There is a free plan with limits, and premium plans add more checks. Confirm current terms on the official pricing page."),
            ("LanguageTool or Grammarly?", "LanguageTool covers many languages. Grammarly has deeper English writing tools. Compare them on your languages and privacy needs."),
        ],
    ),
    "speechify": (
        "Speechify reads text aloud in natural-sounding voices, from web pages, documents and books. It fits students and busy readers who want to listen instead of read.",
        [
            "Check which voices and reading speeds sit on the paid plan.",
            "Confirm the file types and apps it supports on your devices.",
            "Check the licence if you use the audio for anything public.",
            "Test the voice quality on your own documents.",
        ],
        ["you prefer listening to reading", "you study from long documents", "you want a reader across phone and browser"],
        ["you need studio voice-overs for publishing", "you need offline-only use without checking", "you only read short texts"],
        [
            ("Is Speechify free?", "There is a free tier with limited voices, and paid plans add premium voices and features. Confirm current terms on the official pricing page."),
            ("Can I publish audio made with Speechify?", "Check the current terms, because personal reading and public publishing can be treated differently."),
        ],
    ),
    "fathom": (
        "Fathom records, transcribes and summarises video meetings, with highlights and action items. It fits individuals and teams who want meeting notes without typing them.",
        [
            "Check the current plan limits for recording, storage and AI summaries.",
            "Confirm the consent notices shown to meeting participants.",
            "Check the video platforms it supports.",
            "Confirm how recordings are stored, shared and deleted.",
        ],
        ["you attend many calls and want notes", "you want searchable meeting highlights", "you share summaries with your team"],
        ["your meetings are highly confidential", "attendees refuse recording", "you need on-premise storage"],
        [
            ("Is Fathom free?", "Fathom has offered a free plan with limits and paid plans for teams. Confirm current terms on the official pricing page."),
            ("Do I need permission to record a call?", "Rules differ by country and employer. Tell attendees and follow local law and company policy."),
        ],
    ),
    "tl-dv": (
        "tl;dv records and transcribes meetings on Google Meet, Zoom and Teams, with timestamps and AI notes. It fits teams who want meeting notes shared in one place.",
        [
            "Check the free-plan limits on recordings and AI notes.",
            "Confirm the video platforms and languages you need.",
            "Check how the recorder joins and how participants are told.",
            "Confirm the storage, sharing and deletion options.",
        ],
        ["you run many calls and need shareable notes", "you want timestamped highlights", "you want a recorder across several meeting apps"],
        ["your meetings are highly confidential", "you need strict data residency", "you do not want any recording tool in calls"],
        [
            ("Is tl;dv free?", "There is a free plan with limits, and paid plans add AI features and integrations. Confirm current terms on the official pricing page."),
            ("Does tl;dv work with Zoom and Teams?", "It supports several platforms. Check the current list on the official site for your set-up."),
        ],
    ),
    "tactiq": (
        "Tactiq captures live transcripts from meetings in the browser and adds AI summaries, without a bot joining the call. It fits people who want notes while keeping the meeting free of recording bots.",
        [
            "Check which meeting platforms it supports and whether it runs only in the browser.",
            "Confirm the free-plan limits on transcripts and AI features.",
            "Check how consent is handled with other attendees.",
            "Confirm where transcripts are stored and for how long.",
        ],
        ["you want transcripts without a bot in the call", "you take many browser-based meetings", "you want quick summaries and action items"],
        ["you use only desktop apps that it cannot capture", "you need full video recordings", "your policy forbids browser extensions"],
        [
            ("Is Tactiq free?", "There is a free plan with limited transcripts and paid plans with more AI features. Confirm current terms on the official pricing page."),
            ("Does Tactiq record video?", "It focuses on transcripts rather than video. Check the current features if you need recordings."),
        ],
    ),
    "remove-bg": (
        "Remove.bg removes the background from a photo in seconds, in the browser, apps and through an API. It fits sellers, designers and developers who handle many product images.",
        [
            "Check the free preview size and what resolution costs credits.",
            "Confirm the credit or subscription model for your volume.",
            "Test hair, glass and fine edges on your real photos.",
            "Check the API limits if you will automate it.",
        ],
        ["you prepare product photos", "you need quick cut-outs without design skills", "you want to automate background removal by API"],
        ["you need perfect edges on complex subjects", "you edit thousands of images with a tight budget", "you need a full photo editor"],
        [
            ("Is Remove.bg free?", "You can preview in low resolution for free, and high resolution uses credits or a plan. Confirm current terms on the official pricing page."),
            ("Does it handle hair and glass well?", "Results vary by image. Test your own photos before you pay for volume."),
        ],
    ),
    "photoroom": (
        "Photoroom edits product photos with background removal, AI backgrounds and templates, in an app and by API. It fits online sellers who need clean product images fast.",
        [
            "Check the free-plan limits, including watermarks and export size.",
            "Confirm the batch editing and API options you need.",
            "Check the licence for the AI backgrounds you create.",
            "Test the results on your own product photos.",
        ],
        ["you sell products online", "you need many clean product images", "you edit on your phone"],
        ["you need advanced retouching", "you need exact colour accuracy for print", "you edit only a few images a year"],
        [
            ("Is Photoroom free?", "There is a free plan with limits, and paid plans remove watermarks and add features. Confirm current terms on the official pricing page."),
            ("Can I use Photoroom images on a marketplace?", "Check the marketplace's image rules and the current Photoroom terms."),
        ],
    ),
    "adobe-firefly": (
        "Adobe Firefly is Adobe's generative AI for images, text effects and editing, built into Creative Cloud apps. It fits designers who want AI inside tools they already use.",
        [
            "Check how generative credits work and what happens when they run out.",
            "Confirm the commercial-use and indemnity terms for your plan.",
            "Check which Adobe apps include Firefly features in your subscription.",
            "Test the output quality on your own brand style.",
        ],
        ["you already use Adobe apps", "you want AI inside design workflows", "you want clear commercial terms to review"],
        ["you do not use Adobe tools", "you need unlimited generation at a fixed cost", "you need a style the model cannot match"],
        [
            ("Is Adobe Firefly free?", "There are free limited credits, and paid plans add credits. Confirm current terms on the official pricing page."),
            ("Is Firefly safe for commercial work?", "Adobe describes its training and usage terms. Read the current terms and any indemnity for your plan before client work."),
        ],
    ),
    "bolt-new": (
        "Bolt.new builds web apps from a text prompt in the browser and can deploy them. It fits founders and designers who want a quick working prototype without setting up a dev environment.",
        [
            "Check how tokens or credits are used, since large changes can use a lot.",
            "Confirm how you will export the code and move it to your own repository.",
            "Check the hosting and domain options before launch.",
            "Review the generated code for security before real users touch it.",
        ],
        ["you want a quick prototype from a prompt", "you are not a full-time developer", "you want to test an idea before hiring"],
        ["you need production-grade security without review", "you need a large existing codebase edited", "you want fixed, predictable costs"],
        [
            ("Is Bolt.new free?", "There is a free tier with limited usage and paid plans for more. Confirm current terms on the official pricing page."),
            ("Can I take the code with me?", "You can usually export the project. Check the current export options and licence."),
        ],
    ),
    "aider": (
        "Aider is an open-source AI pair programmer that runs in your terminal and edits code in your git repository. It fits developers who like the command line and want to choose their own model.",
        [
            "Check that you have an API key for a model you trust, since model usage is billed separately.",
            "Confirm which model gives you good results on your language.",
            "Review each commit it makes, since it changes files directly.",
            "Check your repository is clean and backed up before you start.",
        ],
        ["you work in the terminal", "you want to pick your own model", "you want edits saved as git commits"],
        ["you want a graphical editor", "you cannot review code changes", "you want a flat monthly price with no API bills"],
        [
            ("Is Aider free?", "The software is free and open source. You pay the model provider for usage, unless you run a local model."),
            ("Does Aider send my code to a cloud?", "It sends the relevant code to the model you choose. Use a local model if code must stay on your machine."),
        ],
    ),
    "cline": (
        "Cline is an open-source coding agent for VS Code that can read files, edit code and run commands with your approval. It fits developers who want an agent in their editor and control over the model.",
        [
            "Check that you approve file edits and commands, and keep approvals on for risky steps.",
            "Confirm which model and API key you use and the cost per task.",
            "Check how it handles large repositories and long tasks.",
            "Review all changes in version control before you merge.",
        ],
        ["you use VS Code", "you want an agent that asks before it acts", "you want to choose your own model provider"],
        ["you cannot review agent changes", "you want a flat price with no usage costs", "your company bans external AI tools"],
        [
            ("Is Cline free?", "The extension is free and open source. You pay the model provider for usage. Confirm current terms on the official site."),
            ("Is it safe to let Cline run commands?", "Keep manual approval on and work in a branch. Never give it access to secrets or production systems."),
        ],
    ),
    "tabnine": (
        "Tabnine is an AI coding assistant that suggests code in many editors and offers private and on-premise deployment. It fits teams that care about code privacy and control.",
        [
            "Check which models and deployment options your plan includes.",
            "Confirm the data and retention terms for your code.",
            "Check how it trains on or uses your own repositories.",
            "Test the suggestions on your main languages.",
        ],
        ["your company needs code privacy options", "you want on-premise or private deployment", "you work across many editors"],
        ["you want the newest agent features first", "you code only occasionally", "you need the lowest possible price"],
        [
            ("Is Tabnine free?", "Tabnine has offered limited free use and paid plans for teams. Confirm current terms on the official pricing page."),
            ("Can Tabnine run on my own servers?", "It offers private deployment options on some plans. Check the current options for your team size."),
        ],
    ),
    "replit-agent": (
        "Replit Agent builds and edits apps from a prompt inside Replit's browser workspace, with hosting built in. It fits beginners and founders who want an idea running quickly.",
        [
            "Check how agent usage is billed, since long tasks can cost more than you expect.",
            "Confirm the hosting and deployment costs after the build.",
            "Check how you can export the code if you leave.",
            "Review the generated app for security and data handling.",
        ],
        ["you want an app from an idea fast", "you want building and hosting in one place", "you are learning to build software"],
        ["you need predictable costs at scale", "you need strict security reviews", "you work inside a large existing codebase"],
        [
            ("Is Replit Agent free?", "There is limited free access and paid plans for more use. Confirm current terms on the official pricing page."),
            ("Can I move my Replit app elsewhere?", "You can usually download or sync the code. Check the current export and hosting options."),
        ],
    ),
    "figjam": (
        "FigJam is an online whiteboard from Figma for brainstorming, workshops and diagrams. It fits teams that already use Figma and want a light collaborative whiteboard.",
        [
            "Check which limits apply on the free plan, such as files and collaborators.",
            "Confirm how seats work if you also use Figma.",
            "Check the templates and integrations your team needs.",
            "Confirm who can view and edit boards.",
        ],
        ["your team uses Figma", "you run workshops and brainstorms", "you want a simple shared whiteboard"],
        ["you need complex technical diagrams", "you need heavy project planning", "you do not want another seat to manage"],
        [
            ("Is FigJam free?", "There is a free plan with limits, and paid seats add more. Confirm current terms on the official pricing page."),
            ("FigJam or Miro?", "FigJam is lighter and close to Figma. Miro has a larger feature set for big workshops. Compare them on your team size."),
        ],
    ),
    "lucidchart": (
        "Lucidchart is a diagramming tool for flowcharts, org charts and technical diagrams, with team sharing. It fits teams that draw many process and system diagrams.",
        [
            "Check the free-plan limits on documents and objects.",
            "Confirm the data-linking and import features on paid plans.",
            "Check the integrations with your docs and project tools.",
            "Confirm how you will export diagrams if you leave.",
        ],
        ["you draw many process or system diagrams", "your team needs shared editing", "you import data into diagrams"],
        ["you need only a few simple diagrams", "you want a free unlimited tool", "you need heavy whiteboard workshops"],
        [
            ("Is Lucidchart free?", "There is a free plan with limits on documents and features. Confirm current terms on the official pricing page."),
            ("Lucidchart or Draw.io?", "Lucidchart has more collaboration and data features. Draw.io is free and works with your own storage. Compare them on team needs and cost."),
        ],
    ),
    "draw-io": (
        "Draw.io, also known as diagrams.net, is a free diagramming tool that saves to your device or to cloud storage you choose. It fits anyone who wants a free, flexible diagram tool without an account.",
        [
            "Decide where you will save files, such as device, Drive or a repository.",
            "Check how you will share and review diagrams with a team.",
            "Confirm the export formats you need.",
            "Check how you will keep diagrams in version control if you need history.",
        ],
        ["you want a free diagram tool", "you want to keep files in your own storage", "you draw technical and process diagrams"],
        ["you need built-in real-time team collaboration at scale", "you want managed templates and data linking", "you need vendor support"],
        [
            ("Is Draw.io free?", "The tool has been free to use. Check the current terms on the official site, including any paid hosted options."),
            ("Do I need an account for Draw.io?", "You can use it without an account and save files where you choose. Check the current set-up on the official site."),
        ],
    ),
    "ticktick": (
        "TickTick is a task manager with lists, calendar views, reminders, habits and a focus timer. It fits individuals who want one app for tasks, planning and habits.",
        [
            "Check which features need Premium, such as calendar views and more lists.",
            "Confirm the platforms you use and whether syncing works across them.",
            "Check how reminders and repeating tasks behave in your time zone.",
            "Confirm the export options if you leave.",
        ],
        ["you want tasks, calendar and habits together", "you use several devices", "you want a low-cost personal planner"],
        ["you need project management for a large team", "you need heavy collaboration features", "you want a minimal one-list app"],
        [
            ("Is TickTick free?", "There is a free plan with limits, and Premium adds features. Confirm current terms on the official pricing page."),
            ("TickTick or Todoist?", "Both manage tasks. TickTick bundles calendar, habits and a timer. Todoist focuses on task capture and integrations. Try both on your routine."),
        ],
    ),
    "logseq": (
        "Logseq is an open-source outliner that stores your notes as local files and links them into a graph. It fits people who like daily notes and want to own their data.",
        [
            "Check the current version and storage format, since the app has been changing how it stores graphs.",
            "Confirm how you will sync between devices and back up your graph.",
            "Check the plug-ins you rely on and who maintains them.",
            "Confirm that the outliner style fits how you think before you migrate notes.",
        ],
        ["you like daily notes and outlines", "you want local files you own", "you want an open-source option"],
        ["you need real-time team editing", "you want a polished hosted app", "you do not want to manage sync and backups"],
        [
            ("Is Logseq free?", "The app is open source and free to use. Paid sync options may exist. Confirm current terms on the official site."),
            ("Logseq or Obsidian?", "Logseq is outline-first. Obsidian is page-first with a large plug-in market. Try both on a week of real notes."),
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
