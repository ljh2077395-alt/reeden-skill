# Reeden Data Sources

Use this reference when the user asks about their Reeden bookshelf, notes, highlights, progress, or reading stats.

## Preferred Source Order

1. Default local app data for the current user. On macOS this is usually `~/Library/Application Support/app.reeden`. Use `scripts/reeden_scan.py` without arguments to auto-scan it.
2. User-provided export files: notes exported from Reeden to text/Markdown/clipboard are the safest source for notes and highlights.
3. User-provided local sync folder: Reeden can sync metadata, notes, progress, tags, categories, and resources. Treat this folder as read-only unless explicitly instructed otherwise.
4. User-provided book folder: useful for bookshelf inventory, file formats, and metadata extraction from filenames or ebook metadata when tools are available.
5. Reeden App UI: use Computer Use only when local files are unavailable and the task requires current UI state.
6. Official docs/GitHub: use for feature/setup questions, not for user-specific library data.

## Asking For Data

When no path is provided, first try the default app data directory. Ask one concise question only if that directory is missing or does not contain the needed data. Examples:

- "我没有找到默认 Reeden 数据目录，请给我 Reeden 导出的笔记文件、同步目录，或电子书文件夹路径。"
- "请给我 Reeden 导出的笔记文本/Markdown 文件，或一个包含 Reeden 同步数据的本地文件夹路径。"
- "如果只是盘点书架，请给我存放电子书的文件夹路径。"
- "如果要统计真实阅读时长，请导出或提供 Reeden 的统计/同步数据；仅书籍文件无法可靠推断阅读时长。"

## Scanner Workflow

Auto-scan the default local Reeden data directory:

```bash
python3 /path/to/reeden/scripts/reeden_scan.py
```

Manually add directories or files:

```bash
python3 /path/to/reeden/scripts/reeden_scan.py /path/to/source
python3 /path/to/reeden/scripts/reeden_scan.py --source /path/to/export --source /path/to/books
python3 /path/to/reeden/scripts/reeden_scan.py --auto --source /path/to/extra-source
```

Then:

1. Use the summary to identify likely book, note, JSON, SQLite, custom binary store, or archive files.
2. Inspect the relevant source files directly before finalizing counts or analysis.
3. Report confidence: exact when fields are explicit; approximate when inferred from filenames or note-like text.
4. Keep source paths in the answer.

Use `--list-defaults` to show auto-detection candidates. Use the `REEDEN_DATA_DIR` environment variable to override the default source list; separate multiple paths with the platform path separator.

## What Can Be Answered Reliably

From book folders:

- Supported-format inventory.
- Duplicate-looking titles by filename.
- Rough author/title hints when filenames contain author/title.
- Local availability of books.

From exported notes/highlights:

- Count of note/highlight-looking entries.
- Frequent books/chapters if the export includes titles.
- The note/highlight text itself.
- Thematic summaries, quote collections, review drafts, and study notes.

From sync metadata or structured exports:

- Book metadata, tags, categories, progress, note counts, timestamps, and possibly reading stats, depending on the actual schema.
- Read the schema from the files; do not assume field names.

From App UI/statistics screens:

- Visible reading statistics and rankings.
- Current reading position/context.
- This is slower and more fragile than files; use only when appropriate.

## What Not To Infer

- Do not infer actual reading time from file modified time.
- Do not infer completion status from file existence.
- Do not infer Reeden's private sync schema from WeRead field names.
- Do not assume every `.json` or `.db` inside a sync folder is safe to modify.

## Parsing Hints

- Search text for Chinese and English note markers: `划线`, `高亮`, `笔记`, `备注`, `书摘`, `摘录`, `想法`, `highlight`, `annotation`, `note`, `comment`, `quote`, `bookmark`.
- Search metadata for likely fields: `title`, `bookTitle`, `author`, `chapter`, `progress`, `readTime`, `readingTime`, `createTime`, `updateTime`, `tags`, `category`.
- If a timestamp is 13 digits, treat it as milliseconds; if 10 digits, treat it as seconds. Verify by checking that the resulting date is plausible.
- If a SQLite database is present, inspect table names and columns first; only run SELECTs, never UPDATE/DELETE/INSERT.
- Reeden data folders may contain `.hive` files or `.db` files that are not standard SQLite. Do not treat this as fatal; mark them as custom/binary stores and continue scanning nearby folders.
- Check `sync/restore/metadata.zip` when present. It can contain extractable metadata even when `.hive` or `reeden.db` are opaque.
