---
name: reeden
description: "Reeden 本地电子书阅读器助手。Use when Codex needs to work with Reeden library data, exported notes/highlights, reading progress/statistics, sync folders, AI/local-tool configuration, TTS/translation setup, or to answer WeRead-like reading-assistant requests for Reeden: search the bookshelf, summarize books/notes, analyze reading data, prepare sync/AI settings, or guide safe Reeden workflows."
---

# Reeden

Use this skill to help with Reeden, a local-first ebook reader. Reeden does not have a documented public cloud Agent Gateway like WeRead. Prefer local exports, sync folders, Reeden App UI, and official docs; do not invent Reeden API endpoints, API keys, URL schemes, or remote review/recommendation APIs.

## Quick Routing

1. For feature, setup, sync, AI, TTS, translation, or "how do I configure Reeden" questions, read `references/public-capabilities.md`.
2. For bookshelf, notes, highlights, reading progress, reading stats, or local data questions, read `references/data-sources.md`, then use `scripts/reeden_scan.py`. On macOS, the scanner auto-detects `~/Library/Application Support/app.reeden` when no source is provided.
3. For task-by-task flows analogous to the WeRead skill, read `references/workflows.md`.
4. If the task requires operating the Reeden desktop UI and the app is available, use Computer Use after checking the current app state. Avoid changing data unless the user explicitly asks and confirms the change.

## Data Source Rules

- First try the default local Reeden data directory for the current user. On macOS this is usually `~/Library/Application Support/app.reeden`.
- If the default directory is unavailable or insufficient, use a user-provided Reeden export, local sync folder, mounted cloud-sync copy, or selected book folder.
- If no usable source exists, ask for the smallest useful artifact: an exported notes text/Markdown file, a Reeden local-storage sync folder, or a folder containing the books.
- Treat sync folders as live user data. Read them by default; for edits, generate a preview plan and wait for explicit confirmation.
- Reeden can export notes to text/clipboard and can sync book metadata, notes, progress, tags, categories, and reading resources. Prefer those data paths over brittle guessing.
- If data is missing, say what can and cannot be answered from the available files. Do not present file modified time or book import time as actual reading time unless the source clearly says so.

## Local Scanner

Run the scanner without arguments to auto-scan this Mac's Reeden data directory:

```bash
python3 /path/to/reeden/scripts/reeden_scan.py
```

Manually add one or more sources when the user gives a Reeden export, sync folder, app data folder, or book folder:

```bash
python3 /path/to/reeden/scripts/reeden_scan.py /path/to/reeden-export-or-sync
python3 /path/to/reeden/scripts/reeden_scan.py --source /path/to/reeden-export --source /path/to/books
```

Useful options:

```bash
python3 /path/to/reeden/scripts/reeden_scan.py --list-defaults
python3 /path/to/reeden/scripts/reeden_scan.py --auto --source /path/to/extra-books
python3 /path/to/reeden/scripts/reeden_scan.py /path/to/data --json
python3 /path/to/reeden/scripts/reeden_scan.py /path/to/data --max-text-bytes 200000
```

The scanner is best-effort. It detects supported book files, note/highlight-looking text files, JSON/JSONL note-like records, SQLite databases, zip metadata archives, and custom binary stores such as `.hive`. Reeden may use non-SQLite `.db`/`.hive` files; treat them as opaque unless a readable export or `sync/restore/metadata.zip` gives structured metadata. Use scanner output as a discovery map, then inspect the relevant source files before making firm claims.

## Response Style

- Present lists with numbering so the user can choose a book, note, or next action.
- Include source file paths for conclusions drawn from local data.
- Convert timestamps to readable dates when the source gives real timestamps.
- Keep unsupported WeRead-like capabilities explicit: public social reviews and cloud recommendations are not documented Reeden APIs; offer local-note analysis, bookshelf-based recommendations, or official setup guidance instead.
