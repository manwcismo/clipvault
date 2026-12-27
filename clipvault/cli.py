"""ClipVault command line interface."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .clipboard import ClipboardUnavailable, get_clipboard, set_clipboard
from .core import Vault

DEFAULT_STORE = os.environ.get(
    "CLIPVAULT_STORE", str(Path.home() / ".clipvault.json"))


def _show(entries: list[dict]) -> None:
    for e in entries:
        pin = "📌 " if e["pinned"] else "   "
        first = e["text"].splitlines()[0][:80]
        print(f"{pin}[{e['id']}] {first}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="clipvault",
                                 description="Clipboard history manager.")
    ap.add_argument("--store", default=DEFAULT_STORE,
                    help="history JSON file (default: ~/.clipvault.json or "
                         "$CLIPVAULT_STORE; must come before the subcommand)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="add text manually")
    p.add_argument("text")
    p.add_argument("--pin", action="store_true")
    sub.add_parser("capture", help="add current system clipboard content")
    p = sub.add_parser("list", help="list history (pinned first)")
    p.add_argument("--pinned", action="store_true")
    p = sub.add_parser("search", help="search history")
    p.add_argument("query")
    p = sub.add_parser("copy", help="copy an entry back to the clipboard")
    p.add_argument("id", help="entry id or unambiguous prefix")
    for name in ("pin", "unpin", "delete"):
        p = sub.add_parser(name)
        p.add_argument("id")
    p = sub.add_parser("export", help="export history")
    p.add_argument("--format", choices=["json", "txt"], default="json")
    p.add_argument("-o", "--output")
    args = ap.parse_args(argv)
    try:
        return _run(args)
    except KeyError as exc:
        print(f"error: no entry with id {exc.args[0]!r}", file=sys.stderr)
        return 1
    except (ValueError, OSError, ClipboardUnavailable) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _run(args) -> int:
    vault = Vault(args.store)

    if args.cmd == "add":
        e = vault.add(args.text, pinned=args.pin)
        print(f"saved [{e['id']}]")
    elif args.cmd == "capture":
        text = get_clipboard()
        if not text.strip():
            print("clipboard is empty", file=sys.stderr)
            return 1
        e = vault.add(text)
        print(f"captured [{e['id']}]")
    elif args.cmd == "list":
        _show(vault.list(pinned_only=args.pinned))
    elif args.cmd == "search":
        _show(vault.search(args.query))
    elif args.cmd == "copy":
        e = vault.get(args.id)
        set_clipboard(e["text"])
        print(f"copied [{e['id']}]")
    elif args.cmd in ("pin", "unpin"):
        e = vault.set_pinned(args.id, args.cmd == "pin")
        print(f"{'pinned' if e['pinned'] else 'unpinned'} [{e['id']}]")
    elif args.cmd == "delete":
        e = vault.delete(args.id)
        print(f"deleted [{e['id']}]")
    elif args.cmd == "export":
        data = vault.export(args.format)
        if args.output:
            Path(args.output).write_text(data, encoding="utf-8")
            print(f"exported to {args.output}")
        else:
            print(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
