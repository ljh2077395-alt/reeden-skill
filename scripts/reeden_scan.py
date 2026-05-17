#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sqlite3
import sys
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any


BOOK_EXTS = {".txt", ".epub", ".mobi", ".azw", ".azw3", ".pdf", ".md", ".html", ".htm"}
TEXT_EXTS = {".txt", ".md", ".csv", ".json", ".jsonl", ".yaml", ".yml"}
DB_EXTS = {".db", ".db3", ".sqlite", ".sqlite3"}
BINARY_STORE_EXTS = {".hive"}
ARCHIVE_EXTS = {".zip"}

NOTE_RE = re.compile(
    r"(划线|高亮|笔记|备注|书摘|摘录|想法|批注|highlight|annotation|note|comment|quote|bookmark)",
    re.IGNORECASE,
)
BOOK_HINT_RE = re.compile(r"《([^》]{1,100})》")
TIME_FIELD_RE = re.compile(r"(time|date|created|updated|createTime|updateTime|timestamp)", re.IGNORECASE)

TITLE_KEYS = ("bookTitle", "book_title", "title", "name", "bookName", "book_name")
AUTHOR_KEYS = ("author", "authors", "authorName", "creator")
CHAPTER_KEYS = ("chapter", "chapterTitle", "chapterName", "chapter_name", "section")
TEXT_KEYS = ("text", "content", "markText", "highlight", "quote", "abstract", "note", "comment", "remark")
PROGRESS_KEYS = ("progress", "readingProgress", "percent")
READ_TIME_KEYS = ("readTime", "readingTime", "recordReadingTime", "duration")
DEFAULT_DATA_DIRS = (
    Path.home() / "Library/Application Support/app.reeden",
    Path.home() / ".local/share/app.reeden",
    Path.home() / ".config/app.reeden",
    Path(os.environ["APPDATA"]) / "app.reeden" if os.environ.get("APPDATA") else None,
)


@dataclass
class FileHit:
    path: str
    kind: str
    size: int
    modified: str
    detail: str = ""


@dataclass
class NoteHit:
    source: str
    title: str = ""
    author: str = ""
    chapter: str = ""
    text: str = ""
    created: str = ""
    confidence: str = "inferred"


def rel(path: Path, base: Path | None) -> str:
    if base is None:
        return str(path)
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def fmt_time(ts: float) -> str:
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    except (OSError, OverflowError, ValueError):
        return ""


def human_size(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{n} B"
        value /= 1024
    return f"{n} B"


def read_text(path: Path, max_bytes: int) -> str:
    raw = path.read_bytes()[:max_bytes]
    return decode_bytes(raw)


def decode_bytes(raw: bytes) -> str:
    for enc in ("utf-8", "utf-8-sig", "gb18030", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def normalize_timestamp(value: Any) -> str:
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return ""
        if re.match(r"^\d{10,13}$", value):
            value = int(value)
        else:
            return value[:40]
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 10_000_000_000:
            ts /= 1000
        if 946684800 <= ts <= 4102444800:
            return fmt_time(ts)
    return ""


def first_value(obj: dict[str, Any], keys: tuple[str, ...]) -> str:
    lowered = {str(k).lower(): v for k, v in obj.items()}
    for key in keys:
        if key in obj and obj[key] not in (None, ""):
            return stringify(obj[key])
        lk = key.lower()
        if lk in lowered and lowered[lk] not in (None, ""):
            return stringify(lowered[lk])
    return ""


def stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return ", ".join(stringify(v) for v in value if v is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)[:500]
    return str(value)


def note_from_dict(obj: dict[str, Any], source: str) -> NoteHit | None:
    text = first_value(obj, TEXT_KEYS)
    has_note_key = any(NOTE_RE.search(str(k)) for k in obj.keys())
    has_text = bool(text and len(text.strip()) >= 2)
    if not (has_text or has_note_key):
        return None

    created = ""
    for key, value in obj.items():
        if TIME_FIELD_RE.search(str(key)):
            created = normalize_timestamp(value)
            if created:
                break

    return NoteHit(
        source=source,
        title=first_value(obj, TITLE_KEYS),
        author=first_value(obj, AUTHOR_KEYS),
        chapter=first_value(obj, CHAPTER_KEYS),
        text=text.strip()[:1000],
        created=created,
        confidence="structured",
    )


def walk_json_notes(data: Any, source: str, out: list[NoteHit], limit: int = 5000) -> None:
    if len(out) >= limit:
        return
    if isinstance(data, dict):
        hit = note_from_dict(data, source)
        if hit:
            out.append(hit)
        for value in data.values():
            walk_json_notes(value, source, out, limit)
    elif isinstance(data, list):
        for item in data:
            walk_json_notes(item, source, out, limit)
            if len(out) >= limit:
                break


def parse_json_notes_text(text: str, source: str) -> list[NoteHit]:
    notes: list[NoteHit] = []
    try:
        data = json.loads(text)
        walk_json_notes(data, source, notes)
        return notes
    except json.JSONDecodeError:
        pass

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        walk_json_notes(data, source, notes)
    return notes


def parse_json_notes(path: Path, source: str, max_bytes: int) -> list[NoteHit]:
    return parse_json_notes_text(read_text(path, max_bytes), source)


def parse_csv_notes_text(text: str, source: str) -> list[NoteHit]:
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except csv.Error:
        dialect = csv.excel
    notes: list[NoteHit] = []
    try:
        reader = csv.DictReader(text.splitlines(), dialect=dialect)
        for row in reader:
            hit = note_from_dict(dict(row), source)
            if hit:
                notes.append(hit)
    except csv.Error:
        return []
    return notes


def parse_csv_notes(path: Path, source: str, max_bytes: int) -> list[NoteHit]:
    return parse_csv_notes_text(read_text(path, max_bytes), source)


def parse_text_notes_text(text: str, source: str) -> list[NoteHit]:
    if not NOTE_RE.search(text) and not BOOK_HINT_RE.search(text):
        return []

    title = ""
    m = BOOK_HINT_RE.search(text[:5000])
    if m:
        title = m.group(1).strip()

    notes: list[NoteHit] = []
    current_heading = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            current_heading = line.lstrip("#").strip()
            if not title:
                hm = BOOK_HINT_RE.search(current_heading)
                title = hm.group(1).strip() if hm else current_heading[:120]
            continue
        if NOTE_RE.search(line) or line.startswith(">") or line.startswith("- "):
            cleaned = re.sub(r"^[-*>#\s]+", "", line).strip()
            if len(cleaned) < 2:
                continue
            notes.append(
                NoteHit(
                    source=source,
                    title=title,
                    chapter=current_heading,
                    text=cleaned[:1000],
                    confidence="text-pattern",
                )
            )
    return notes


def parse_text_notes(path: Path, source: str, max_bytes: int) -> list[NoteHit]:
    return parse_text_notes_text(read_text(path, max_bytes), source)


def inspect_sqlite(path: Path) -> dict[str, Any] | None:
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    except sqlite3.Error:
        return None
    try:
        try:
            cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            tables = [r[0] for r in cur.fetchall()]
        except sqlite3.DatabaseError:
            return None
        table_info = []
        for table in tables[:50]:
            try:
                cols = [r[1] for r in conn.execute(f"PRAGMA table_info({quote_ident(table)})").fetchall()]
                count = conn.execute(f"SELECT COUNT(*) FROM {quote_ident(table)}").fetchone()[0]
            except sqlite3.Error:
                cols = []
                count = None
            note_like = any(NOTE_RE.search(c) for c in cols) or any(
                c.lower() in {k.lower() for k in TEXT_KEYS + TITLE_KEYS + CHAPTER_KEYS} for c in cols
            )
            table_info.append({"name": table, "columns": cols, "rows": count, "note_like": note_like})
        return {"tables": table_info}
    finally:
        conn.close()


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def unique_paths(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    out: list[Path] = []
    for path in paths:
        expanded = path.expanduser()
        key = str(expanded)
        try:
            key = str(expanded.resolve())
        except OSError:
            pass
        if key not in seen:
            seen.add(key)
            out.append(expanded)
    return out


def default_data_dirs() -> list[Path]:
    env_value = os.environ.get("REEDEN_DATA_DIR", "").strip()
    candidates: list[Path] = []
    if env_value:
        for item in env_value.split(os.pathsep):
            item = item.strip()
            if item:
                candidates.append(Path(item))
        return unique_paths(candidates)
    candidates.extend(path for path in DEFAULT_DATA_DIRS if path is not None)
    return unique_paths(candidates)


def existing_default_data_dirs() -> list[Path]:
    return [path for path in default_data_dirs() if path.exists()]


def inspect_zip(path: Path, source: str, max_text_bytes: int) -> tuple[dict[str, Any] | None, list[NoteHit]]:
    notes: list[NoteHit] = []
    try:
        with zipfile.ZipFile(path) as zf:
            entries = [info for info in zf.infolist() if not info.is_dir()]
            summary_entries = []
            for info in entries[:200]:
                ext = Path(info.filename).suffix.lower()
                summary_entries.append({"name": info.filename, "size": info.file_size, "kind": ext.lstrip(".")})
                if ext not in TEXT_EXTS or info.file_size > max_text_bytes:
                    continue
                try:
                    with zf.open(info) as fp:
                        text = decode_bytes(fp.read(max_text_bytes))
                except (OSError, RuntimeError, zipfile.BadZipFile):
                    continue
                entry_source = f"{source}!/{info.filename}"
                if ext in {".json", ".jsonl"}:
                    notes.extend(parse_json_notes_text(text, entry_source))
                elif ext == ".csv":
                    notes.extend(parse_csv_notes_text(text, entry_source))
                else:
                    notes.extend(parse_text_notes_text(text, entry_source))
            return {"entry_count": len(entries), "entries": summary_entries}, notes
    except (OSError, zipfile.BadZipFile):
        return None, notes


def gather_paths(paths: list[Path]) -> tuple[list[Path], Path | None]:
    expanded: list[Path] = []
    roots = [p.expanduser().resolve() for p in unique_paths(paths)]
    for root in roots:
        if root.is_file():
            expanded.append(root)
        elif root.is_dir():
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames if d not in {".git", "node_modules", "__pycache__"}]
                for filename in filenames:
                    expanded.append(Path(dirpath) / filename)
    base = roots[0] if len(roots) == 1 and roots[0].is_dir() else None
    return expanded, base


def scan(paths: list[Path], max_text_bytes: int, auto_discovered: bool = False) -> dict[str, Any]:
    files, base = gather_paths(paths)
    file_hits: list[FileHit] = []
    note_hits: list[NoteHit] = []
    db_summaries: dict[str, Any] = {}
    archive_summaries: dict[str, Any] = {}
    errors: list[str] = []

    for path in files:
        try:
            st = path.stat()
        except OSError as exc:
            errors.append(f"{path}: {exc}")
            continue
        ext = path.suffix.lower()
        source = rel(path, base)
        modified = fmt_time(st.st_mtime)

        if ext in BOOK_EXTS:
            file_hits.append(FileHit(source, "book", st.st_size, modified, ext.lstrip(".")))

        if ext in DB_EXTS:
            info = inspect_sqlite(path)
            if info:
                file_hits.append(FileHit(source, "sqlite", st.st_size, modified, f"{len(info['tables'])} tables"))
                db_summaries[source] = info
            else:
                file_hits.append(FileHit(source, "database-candidate", st.st_size, modified, "not SQLite or unreadable"))

        if ext in BINARY_STORE_EXTS:
            file_hits.append(FileHit(source, "binary-store", st.st_size, modified, "Hive/custom binary store"))

        if ext in ARCHIVE_EXTS:
            archive_info, archive_notes = inspect_zip(path, source, max_text_bytes)
            if archive_info:
                file_hits.append(FileHit(source, "archive", st.st_size, modified, f"{archive_info['entry_count']} entries"))
                archive_summaries[source] = archive_info
                note_hits.extend(archive_notes)

        if ext in TEXT_EXTS:
            try:
                text = read_text(path, min(max_text_bytes, 64_000))
            except OSError as exc:
                errors.append(f"{path}: {exc}")
                continue
            if NOTE_RE.search(text) or BOOK_HINT_RE.search(text):
                file_hits.append(FileHit(source, "note-candidate", st.st_size, modified))
            try:
                if ext in {".json", ".jsonl"}:
                    note_hits.extend(parse_json_notes(path, source, max_text_bytes))
                elif ext == ".csv":
                    note_hits.extend(parse_csv_notes(path, source, max_text_bytes))
                else:
                    note_hits.extend(parse_text_notes(path, source, max_text_bytes))
            except OSError as exc:
                errors.append(f"{path}: {exc}")

    deduped_notes: list[NoteHit] = []
    seen_notes: set[tuple[str, str, str, str, str]] = set()
    for note in note_hits:
        key = (note.title, note.author, note.chapter, note.text, note.created)
        if key in seen_notes:
            continue
        seen_notes.add(key)
        deduped_notes.append(note)
    note_hits = deduped_notes

    by_ext = Counter(Path(hit.path).suffix.lower() or hit.detail for hit in file_hits if hit.kind == "book")
    by_kind = Counter(hit.kind for hit in file_hits)
    notes_by_title: dict[str, int] = defaultdict(int)
    for note in note_hits:
        key = note.title or "(unknown title)"
        notes_by_title[key] += 1

    return {
        "scan_roots": [str(p.expanduser()) for p in unique_paths(paths)],
        "auto_discovered": auto_discovered,
        "scanned_files": len(files),
        "file_hits": [asdict(h) for h in file_hits],
        "book_count": by_kind.get("book", 0),
        "book_formats": dict(sorted(by_ext.items())),
        "note_candidate_files": by_kind.get("note-candidate", 0),
        "note_records": [asdict(n) for n in note_hits[:1000]],
        "note_record_count": len(note_hits),
        "notes_by_title": dict(sorted(notes_by_title.items(), key=lambda item: item[1], reverse=True)[:25]),
        "sqlite": db_summaries,
        "archives": archive_summaries,
        "errors": errors,
    }


def print_markdown(result: dict[str, Any]) -> None:
    print("# Reeden Scan Summary")
    print()
    if result.get("scan_roots"):
        print("- Scan roots:")
        for root in result["scan_roots"]:
            print(f"  - `{root}`")
    if result.get("auto_discovered"):
        print("- Source mode: auto-discovered Reeden data directory")
    print(f"- Scanned files: {result['scanned_files']}")
    print(f"- Book-like files: {result['book_count']}")
    if result["book_formats"]:
        formats = ", ".join(f"{k or '(none)'}: {v}" for k, v in result["book_formats"].items())
        print(f"- Book formats: {formats}")
    print(f"- Note candidate files: {result['note_candidate_files']}")
    print(f"- Parsed note-like records: {result['note_record_count']}")
    if result["sqlite"]:
        print(f"- SQLite-like databases: {len(result['sqlite'])}")
    if result.get("archives"):
        print(f"- Archive files: {len(result['archives'])}")

    books = [h for h in result["file_hits"] if h["kind"] == "book"]
    if books:
        print("\n## Books")
        for hit in books[:50]:
            print(f"- `{hit['path']}` ({hit['detail']}, {human_size(hit['size'])})")
        if len(books) > 50:
            print(f"- ... {len(books) - 50} more")

    if result["notes_by_title"]:
        print("\n## Note Counts By Title")
        for title, count in result["notes_by_title"].items():
            print(f"- {title}: {count}")

    note_files = [h for h in result["file_hits"] if h["kind"] == "note-candidate"]
    if note_files:
        print("\n## Note Candidate Files")
        for hit in note_files[:50]:
            print(f"- `{hit['path']}` ({human_size(hit['size'])})")
        if len(note_files) > 50:
            print(f"- ... {len(note_files) - 50} more")

    if result["sqlite"]:
        print("\n## SQLite Candidates")
        for path, info in result["sqlite"].items():
            note_tables = [t for t in info["tables"] if t["note_like"]]
            label = f"{len(info['tables'])} tables"
            if note_tables:
                label += f", {len(note_tables)} note-like"
            print(f"- `{path}`: {label}")

    db_candidates = [h for h in result["file_hits"] if h["kind"] == "database-candidate"]
    binary_stores = [h for h in result["file_hits"] if h["kind"] == "binary-store"]
    if db_candidates or binary_stores:
        print("\n## Binary Or Custom Data Stores")
        for hit in [*db_candidates[:25], *binary_stores[:25]]:
            print(f"- `{hit['path']}` ({hit['detail']}, {human_size(hit['size'])})")

    if result.get("archives"):
        print("\n## Archives")
        for path, info in result["archives"].items():
            print(f"- `{path}`: {info['entry_count']} entries")
            for entry in info["entries"][:8]:
                print(f"  - `{entry['name']}` ({entry['kind'] or 'file'}, {human_size(entry['size'])})")

    notes = result["note_records"]
    if notes:
        print("\n## Sample Note Records")
        for note in notes[:10]:
            title = note["title"] or "(unknown title)"
            chapter = f" / {note['chapter']}" if note["chapter"] else ""
            text = note["text"].replace("\n", " ")[:180]
            print(f"- {title}{chapter}: {text} [`{note['source']}`]")

    if result["errors"]:
        print("\n## Warnings")
        for err in result["errors"][:20]:
            print(f"- {err}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan Reeden exports, sync folders, book folders, or the default local Reeden data directory."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Files or folders to scan. If omitted, the scanner auto-detects the local Reeden data directory.",
    )
    parser.add_argument(
        "--source",
        "-s",
        action="append",
        type=Path,
        default=[],
        help="Manually add a Reeden export, sync folder, app data folder, or book folder. Can be used multiple times.",
    )
    parser.add_argument(
        "--auto",
        action="store_true",
        help="Also scan auto-detected Reeden data directories in addition to manually provided sources.",
    )
    parser.add_argument(
        "--list-defaults",
        action="store_true",
        help="Print default Reeden data directory candidates and whether they exist, then exit.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    parser.add_argument("--max-text-bytes", type=int, default=500_000, help="Maximum bytes to read from each text file")
    args = parser.parse_args()

    if args.list_defaults:
        rows = [{"path": str(path), "exists": path.exists()} for path in default_data_dirs()]
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        else:
            print("# Reeden Default Data Directory Candidates")
            for row in rows:
                status = "exists" if row["exists"] else "missing"
                print(f"- `{row['path']}`: {status}")
        return 0

    paths = unique_paths([*args.paths, *args.source])
    auto_discovered = False
    if args.auto or not paths:
        auto_paths = existing_default_data_dirs()
        if auto_paths:
            paths = unique_paths([*paths, *auto_paths])
            auto_discovered = True

    if not paths:
        print("No Reeden source found.", file=sys.stderr)
        print("Tried these default data directory candidates:", file=sys.stderr)
        for path in default_data_dirs():
            print(f"  - {path}", file=sys.stderr)
        print("", file=sys.stderr)
        print("Manual usage examples:", file=sys.stderr)
        print("  python3 reeden_scan.py --source '/path/to/Reeden export or sync folder'", file=sys.stderr)
        print("  REEDEN_DATA_DIR='/path/to/app.reeden' python3 reeden_scan.py", file=sys.stderr)
        return 2

    missing = [str(p) for p in paths if not p.expanduser().exists()]
    if missing:
        print(f"Missing path(s): {', '.join(missing)}", file=sys.stderr)
        return 2

    result = scan(paths, args.max_text_bytes, auto_discovered=auto_discovered)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_markdown(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
