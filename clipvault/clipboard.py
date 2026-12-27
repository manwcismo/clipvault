"""Best-effort system clipboard access via platform tools (stdlib only)."""
from __future__ import annotations

import platform
import shutil
import subprocess


class ClipboardUnavailable(RuntimeError):
    pass


def _run(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ClipboardUnavailable(f"{cmd[0]} failed: {exc}") from exc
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
    """Copy *text* to the system clipboard, or raise ClipboardUnavailable."""
    system = platform.system()
    if system == "Windows":
        cmd, kwargs = (["powershell", "-NoProfile", "-Command",
                        "Set-Clipboard", "-Value", text], {})
    elif system == "Darwin":
        cmd, kwargs = ["pbcopy"], {"input": text}
    else:
        cmd, kwargs = None, {"input": text}
        for candidate in (["wl-copy"], ["xclip", "-selection", "clipboard"],
                          ["xsel", "--clipboard", "--input"]):
            if shutil.which(candidate[0]):
                cmd = candidate
                break
        if cmd is None:
            raise ClipboardUnavailable(
                "no clipboard tool found "
                "(install wl-clipboard, xclip or xsel)")
    try:
        subprocess.run(cmd, text=True, timeout=10, check=True, **kwargs)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ClipboardUnavailable(f"{cmd[0]} failed: {exc}") from exc
