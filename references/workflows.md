# Reeden Workflows

Use this reference to handle Reeden tasks that mirror the WeRead skill, adapted to Reeden's local-first model.

## Capability Map

| WeRead-like request | Reeden workflow |
| --- | --- |
| Search books | Search a provided Reeden book folder/sync metadata, or use Reeden UI search. |
| Bookshelf overview | Scan supported book files and structured metadata; report counts by format/tag/category when available. |
| Book detail | Read explicit metadata from structured files or ebook metadata if available; otherwise use filename and folder context with low confidence. |
| Reading progress | Use sync metadata, exported progress/statistics, or Reeden UI. Do not infer progress from book files. |
| Reading stats | Use Reeden statistics export/sync/UI. If only notes/books exist, state that true reading-time stats are unavailable. |
| Notes/highlights | Use Reeden exported text/Markdown/clipboard content or sync metadata. |
| Public reviews | Not documented as a Reeden public API. Offer to analyze the user's notes or use web research for public book reviews when requested. |
| Recommendations | Use local bookshelf/tags/notes to recommend next reads; browse the web only when current external recommendations are requested. |
| Sync setup | Follow official sync docs; do not handle credentials unless unavoidable. |
| AI setup | Follow official AI docs; explain local tools and provider setup. |

## Bookshelf Search

1. Run `scripts/reeden_scan.py` without arguments to auto-scan the current user's default Reeden data directory; on macOS this is usually `~/Library/Application Support/app.reeden`. If the user provides extra locations, pass them as positional paths or `--source`.
2. Match query terms against file stems, explicit metadata fields, and parent folders.
3. Display numbered results with title/file, author if known, format, and source path.
4. If there are multiple close matches, ask the user to choose by number.

## Notes And Highlights

1. Prefer exported note text/Markdown.
2. If no export is provided, auto-scan the default Reeden app data directory, or scan the user-provided sync folder for note-like JSON/text/SQLite data, then inspect candidate files.
3. Separate:
   - Highlight/quote text from the book.
   - User remarks or comments.
   - Chapter/book metadata.
4. For exports, preserve the user's original wording. Summaries should be clearly labeled as summaries.
5. When generating a note export, use a readable Markdown structure: book, chapter, date, highlight, remark, source path.

## Reading Statistics

1. Use explicit Reeden stats data or UI values.
2. Convert durations into hours/minutes and dates into local-readable dates.
3. If the source exposes period buckets, state the period and bucket granularity.
4. If the source only contains notes/books, provide note/book analytics instead of reading-time analytics.

## Manual Source Addition

Use manual sources when the user keeps Reeden data outside the default app directory, uses cloud sync, or exports notes/books to a separate folder.

```bash
python3 scripts/reeden_scan.py --source "/path/to/Reeden Export"
python3 scripts/reeden_scan.py --source "/path/to/Reeden Sync" --source "/path/to/Books"
python3 scripts/reeden_scan.py --auto --source "/path/to/Extra Books"
```

If a user says "手动添加目录", interpret that as adding the path to the scan command for this task. Do not persist a directory list in the skill unless the user explicitly asks to edit the skill or create a local wrapper/config.

## Hermes And OpenClaw Notes

This skill is intended to work when installed in Hermes, OpenClaw, or Codex-like skill runners. In those environments:

- Avoid hard-coded personal paths. Use `Path.home()` defaults, `REEDEN_DATA_DIR`, or explicit `--source` paths.
- If default auto-detection misses the host app data, ask the user to provide the Reeden data directory, sync directory, or exported notes folder.
- Expect Reeden storage to include `.hive` binary files and `.db` files that are not standard SQLite. Continue scanning instead of failing.
- When `sync/restore/metadata.zip` exists, inspect it as a likely structured metadata source.

## Library Organization

Reeden's AI docs say library organization should generate a preview plan before applying. Follow the same pattern:

1. Analyze titles, authors, tags, categories, and notes.
2. Produce a proposed plan for tags/categories/metadata cleanup.
3. Ask for confirmation before any file or sync-data mutation.
4. Prefer instructions the user can apply in Reeden UI unless they explicitly ask for file-level changes.

## Recommendations

For local recommendations:

1. Use categories, tags, authors, filenames, and note themes from the user's data.
2. Explain the basis for each recommendation briefly.
3. Do not imply Reeden produced the recommendation unless it came from Reeden UI or data.

For public/current recommendations, browse the web and cite sources.

## Setup Guidance

For sync:

- Explain that Reeden supports WebDAV, S3-compatible storage, iCloud, OneDrive, Dropbox, Google Drive, Baidu Netdisk, and local storage.
- Recommend local storage or mounted sync copies for Codex analysis.
- Warn that deletes participate in sync.

For AI:

- Explain that Reeden requires a user-provided model provider/API key.
- Mention that local tools should be enabled for reading-context and library-data tasks.
- For custom OpenAI-compatible providers, use the provider's chat-completions URL and model name as documented by that provider.

For custom HTTP TTS:

- Use the official JSON-rule pattern with `url`, `name`, `voice`, `sex`, `locale`, `group`, `tags`, and `params`.
- Preserve `{{text}}` as the placeholder when building rules.
