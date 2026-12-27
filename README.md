# 📋 ClipVault — 剪贴板历史管理器

Never lose something you copied. Capture clipboard text, search your
history, pin the important bits, export everything. Pure Python 3.10+
standard library, zero dependencies, stored locally as JSON.

复制过的内容不再丢：记录、搜索、置顶、导出。纯 Python 标准库，
零依赖，本地 JSON 存储。

## Install / 安装

No third-party packages needed — clone and run, or install the command:

```bash
git clone https://github.com/manwcismo/clipvault.git
cd clipvault
python -m clipvault --help        # run from the clone / 克隆后直接用
pip install .                     # optional: provides the `clipvault` command
```

Requires Python 3.10+. 需要 Python 3.10 或更新。

## Usage / 用法

```bash
python -m clipvault capture            # save current clipboard / 保存当前剪贴板
python -m clipvault add "some text"    # add manually / 手动添加（--pin 直接置顶）
python -m clipvault list               # pinned first / 列表（置顶在前，--pinned 只看置顶）
python -m clipvault search keyword     # search / 搜索（不分大小写）
python -m clipvault copy <id>          # copy an entry back / 把一条复制回剪贴板
python -m clipvault pin <id>           # pin / 置顶（unpin, delete 同理）
python -m clipvault export --format txt -o history.txt
python -m clipvault export             # JSON to stdout / JSON 打到终端
```

- History lives in `~/.clipvault.json` by default; `--store <path>` (or
  the `CLIPVAULT_STORE` environment variable) relocates it. `--store`
  must come **before** the subcommand. 历史默认存在 `~/.clipvault.json`，
  `--store` 要写在子命令前面。
- `<id>` may be an unambiguous prefix of the 8-character id shown by
  `list`; if a prefix matches several entries the command refuses and
  lists them instead of guessing. id 可以只写不重样的前缀，重样会报错让你写长点。
- Text is stripped of leading/trailing whitespace when saved, and empty
  text is rejected. Errors (unknown id, empty text, no clipboard tool)
  print to stderr and exit with code 1.

Clipboard reading uses platform tools: PowerShell `Get-Clipboard` on
Windows, `pbpaste` on macOS, `wl-paste`/`xclip`/`xsel` on Linux. If none
is available, `capture` tells you and manual `add` still works.

读取剪贴板走系统工具：Windows 用 PowerShell，macOS 用 pbpaste，
Linux 用 wl-paste/xclip/xsel；没有工具时手动 add 照样可用。

## Features / 功能

- Deduplication (re-copying moves an entry to the top), pinning, search
- Keeps up to 500 unpinned entries; pinned entries are never evicted
- Export to JSON or plain text; `--store` / `CLIPVAULT_STORE` to relocate
- Saves are atomic (temp file + replace); if the store file is corrupt,
  it is first copied to `<store>.corrupt-<timestamp>.bak` instead of
  being silently overwritten
- Browser demo in `docs/` using the Clipboard API + localStorage

## Limits / 限制

- Text only (no images/files yet); no background watcher — run `capture`
  yourself or bind it to a hotkey / scheduler.
- History is stored as **plain-text JSON** — anything you capture
  (passwords, tokens) sits readable in the store file. Don't sync or
  share it carelessly, and delete sensitive entries with `delete`.
  历史是明文 JSON，复制过密码的话记得删掉那条、别乱同步这个文件。

## Tests

```bash
python -m unittest discover -s tests
```

MIT License © manwcismo
