# Reeden Skill

Reeden skill 是一个面向 Codex 的本地阅读助手。它仿照微信读书 skill 的使用体验，但按 Reeden 的本地优先架构设计：优先读取本机 Reeden 数据目录、导出的笔记/划线、同步目录或电子书文件夹，而不是调用不存在的云端网关 API。

## 能做什么

- 自动扫描当前用户的 Reeden 数据目录。
- 手动添加 Reeden 导出文件、同步目录、App 数据目录或电子书目录。
- 盘点本地书库，统计 TXT、EPUB、MOBI、AZW、AZW3、PDF、MD、HTML 等格式。
- 发现笔记、划线、备注、书摘、JSON/JSONL/CSV 结构化记录、SQLite 数据库候选项、`.hive`/非 SQLite 自定义存储和 `metadata.zip` 元数据压缩包。
- 给 Codex 提供 Reeden 同步、AI、本地工具、TTS、翻译等使用指导。
- 在能力不确定时明确提示边界，例如不伪造微信读书式公开点评、好友数据或云端推荐 API。

## 默认数据目录

扫描器不会写入具体个人用户名。macOS 默认会按当前用户推导：

```bash
~/Library/Application Support/app.reeden
```

扫描脚本不传路径时会自动尝试这个目录，也会检查常见的 Reeden 数据目录候选项。

## 基本用法

在 skill 目录中运行：

```bash
python3 scripts/reeden_scan.py
```

输出 JSON：

```bash
python3 scripts/reeden_scan.py --json
```

查看默认扫描目录候选项：

```bash
python3 scripts/reeden_scan.py --list-defaults
```

## 手动添加目录

可以用位置参数：

```bash
python3 scripts/reeden_scan.py "/path/to/Reeden Export or Sync Folder"
```

也可以用 `--source`，适合一次添加多个目录：

```bash
python3 scripts/reeden_scan.py --source "/path/to/Reeden Export" --source "/path/to/Books"
```

同时扫描默认 Reeden 数据目录和额外目录：

```bash
python3 scripts/reeden_scan.py --auto --source "/path/to/Extra Books"
```

临时覆盖默认目录：

```bash
REEDEN_DATA_DIR="/path/to/app.reeden" python3 scripts/reeden_scan.py
```

多个默认目录可用系统路径分隔符分开：

```bash
REEDEN_DATA_DIR="/path/one:/path/two" python3 scripts/reeden_scan.py
```

## 安装到 Codex

把整个 `reeden` 文件夹放到 Codex skills 目录：

```bash
cp -R reeden ~/.codex/skills/reeden
```

安装后可以在 Codex 中用 `$reeden` 触发，例如：

```text
Use $reeden 扫描我的 Reeden 书库并总结最近的笔记。
```

## Hermes / OpenClaw

这个 skill 主要也可以安装到 Hermes 或 OpenClaw 这类 skill runner。发布版不包含个人目录，默认目录通过当前用户的 home 目录推导。

推荐用法：

```bash
python3 scripts/reeden_scan.py
python3 scripts/reeden_scan.py --source "/mounted/path/to/app.reeden"
REEDEN_DATA_DIR="/mounted/path/to/app.reeden" python3 scripts/reeden_scan.py
```

如果 Hermes/OpenClaw 运行环境无法访问桌面端默认目录，请把 Reeden 数据目录、同步目录、导出的笔记目录或电子书目录作为 `--source` 传入。

## Reeden 存储格式提示

实测 Reeden 数据目录里可能出现：

- `.hive`：二进制/自定义存储，不能按纯文本读取。
- `reeden.db` 或其他 `.db`：不一定是标准 SQLite。
- `sync/restore/metadata.zip`：可能包含可解压的元数据，扫描器会列出 zip 内部条目，并尝试解析其中的 JSON、CSV 或文本记录。

扫描器遇到非 SQLite `.db` 或 `.hive` 不会报错退出，只会标记为候选数据源，并继续扫描其他目录和 `metadata.zip`。

## 文件结构

```text
reeden/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── data-sources.md
│   ├── public-capabilities.md
│   └── workflows.md
└── scripts/
    └── reeden_scan.py
```

## 注意事项

- 默认只读扫描，不会修改 Reeden 数据。
- Reeden 同步目录可能包含真实阅读进度和笔记，做文件级修改前应先备份并确认。
- 如果只有电子书文件，脚本可以做书库盘点，但不能可靠推断真实阅读时长或读完状态。
- 扫描器是 best-effort 工具。它会发现候选文件和结构化线索，正式结论仍应基于具体源文件字段。
