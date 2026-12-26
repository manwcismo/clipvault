# 📋 ClipVault — 剪贴板历史管理器

Never lose something you copied. Capture clipboard text, search your
history, pin the important bits, export everything. Pure Python 3.10+
standard library, zero dependencies, stored locally as JSON.

复制过的内容不再丢：记录、搜索、置顶、导出。纯 Python 标准库，
零依赖，本地 JSON 存储。

## Usage / 用法

```bash
python -m clipvault capture            # save current clipboard / 保存当前剪贴板
python -m clipvault add "some text"    # add manually / 手动添加
python -m clipvault list               # pinned first / 列表（置顶在前）
python -m clipvault search keyword     # search / 搜索
python -m clipvault pin <id>           # pin / 置顶（unpin, delete 同理）
python -m clipvault export --format txt -o history.txt
```

Clipboard reading uses platform tools: PowerShell `Get-Clipboard` on
Windows, `pbpaste` on macOS, `wl-paste`/`xclip`/`xsel` on Linux. If none
is available, `capture` tells you and manual `add` still works.

读取剪贴板走系统工具：Windows 用 PowerShell，macOS 用 pbpaste，
Linux 用 wl-paste/xclip/xsel；没有工具时手动 add 照样可用。

## Features / 功能

- Deduplication (re-copying moves an entry to the top), pinning, search
- Keeps up to 500 unpinned entries; pinned entries are never evicted
- Export to JSON or plain text; `--store` / `CLIPVAULT_STORE` to relocate
- Browser demo in `docs/` using the Clipboard API + localStorage

## Limits / 限制

- Text only (no images/files yet); no background watcher — run `capture`
  yourself or bind it to a hotkey / scheduler.

## Tests

```bash
python -m unittest discover -s tests
```

MIT License © manwcismo
