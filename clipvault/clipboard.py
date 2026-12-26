"""Best-effort system clipboard access via platform tools (stdlib only)."""
from __future__ import annotations

import platform
import shutil
import subprocess


class ClipboardUnavailable(RuntimeError):
    pass


def _run(cmd: list[str]) -> str:
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    if out.returncode != 0:
        raise ClipboardUnavailable(f"{cmd[0]} failed: {out.stderr.strip()}")
    return out.stdout


def get_clipboard() -> str:
    """Read text from the system clipboard, or raise ClipboardUnavailable."""
    system = platform.system()
    if system == "Windows":
        return _run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"])
    if system == "Darwin":
        return _run(["pbpaste"])
    for cmd in (["wl-paste", "--no-newline"], ["xclip", "-selection",
                "clipboard", "-o"], ["xsel", "--clipboard", "--output"]):
        if shutil.which(cmd[0]):
            return _run(cmd)
    raise ClipboardUnavailable(
        "no clipboard tool found (install wl-clipboard, xclip or xsel), "
        "or add text manually with: clipvault add \"your text\"")


def set_clipboard(text: str) -> None:
    system = platform.system()
    if system == "Windows":
        subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Set-Clipboard", "-Value", text], check=True)
        return
    if system == "Darwin":
        subprocess.run(["pbcopy"], input=text, text=True, check=True)
        return
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--input"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=text, text=True, check=True)
            return
    raise ClipboardUnavailable("no clipboard tool found")
