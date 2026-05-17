# Reeden Public Capabilities

Use this reference for questions about what Reeden supports, setup guidance, and boundaries. Facts here are based on the official docs and GitHub README inspected on 2026-05-17.

## Product Shape

- Reeden is a local-first ebook reader for Windows, macOS, Linux, iOS, and Android.
- Supported book formats documented by Reeden include TXT, EPUB, MOBI, AZW, AZW3, PDF, MD, and HTML.
- The public GitHub repository `reeden-org/reeden-app` is for issue tracking, not the full open-source application code.
- No documented public Reeden cloud API or Agent Gateway was found. Do not model it after WeRead's remote gateway.

Sources:
- Official feature intro: https://docs.reeden.app/
- Official sync guide: https://docs.reeden.app/sync
- Official AI guide: https://docs.reeden.app/ai
- GitHub README: https://github.com/reeden-org/reeden-app

## Main Features

Reeden documents these relevant capabilities:

- Bookshelf management with multiple views, Wi-Fi transfer, tags, and local/imported books.
- Reading statistics: overview, reading-time distributions, book rankings, annual heatmap, and multiple time granularities.
- Notes: highlights, underlines, remarks, export to text/clipboard, and note poster sharing.
- Privacy protection for private books.
- Cross-platform sync for metadata, notes, progress, book text, fonts, dictionaries, backgrounds, cover assets, and related reading resources.
- AI assistant: supports third-party model providers and OpenAI-compatible custom endpoints. With "local tools" enabled, AI can use current reading context and local library data.
- TTS/listening: system TTS, Azure, and custom HTTP voice synthesis rules.
- Translation and custom CSS/theming features.

## Sync Model

Reeden's sync feature does not provide cloud storage itself. Users configure WebDAV, S3-compatible storage, iCloud, OneDrive, Dropbox, Google Drive, Baidu Netdisk, or local storage depending on platform and needs.

Sync content includes:

- Book metadata, tags, categories, progress, notes, and reading-theme settings.
- Optional file resources such as book files, fonts, backgrounds, dictionaries, cover thumbnails, and cover-gallery images.

Conflict handling is timestamp/merge oriented:

- Newer edits commonly win for the same metadata/progress item.
- Notes added on different devices are generally retained.
- Deletes participate in sync, so do not edit or remove sync files casually.

## AI Assistant Notes

The AI guide says Reeden can use configured model providers and, when local tools are enabled, combine current reading state and local library data. Documented local-tool style capabilities include:

- Read current reading position and nearby page content.
- Get current book information, chapter catalog, and chapter text.
- Search within the current book.
- Query books, categories, tags, and recent notes.
- Search note content or book text.
- Produce preview plans for library organization; changes require confirmation in Reeden.

For Codex tasks, this means:

- If the user is inside Reeden and asks for current-book analysis, prefer Reeden's AI local tools if exposed in that environment, or operate the visible app carefully with Computer Use.
- Outside the app, rely on exported notes, copied text, sync folders, or user-provided book files.

## Boundaries

- Do not claim support for public social reviews, cloud bookstore search, WeRead-style friend data, or a remote recommendation API unless the user provides an integration endpoint or updated docs.
- Do not request or store cloud-sync credentials. Ask the user to mount or export a copy of the relevant folder instead.
- Do not mutate Reeden sync files by default. For organization tasks, generate a preview plan and ask for confirmation.
