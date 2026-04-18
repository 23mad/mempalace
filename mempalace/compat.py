"""Windows/console compatibility helpers."""

from __future__ import annotations

import os
import sys

from .migrate import contains_palace_database


def console_safe_text(text: str, stream=None) -> str:
    """Return text that can be written to the target stream encoding."""
    stream = stream or sys.stdout
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
        return text
    except (UnicodeEncodeError, LookupError):
        return text.encode(encoding, errors="replace").decode(encoding, errors="replace")


def safe_console_print(text: str = "", stream=None, **kwargs):
    """Print text after degrading unsupported characters for the target console."""
    stream = stream or kwargs.pop("file", None) or sys.stdout
    print(console_safe_text(text, stream=stream), file=stream, **kwargs)


def console_symbol(unicode_symbol: str, fallback: str, stream=None) -> str:
    """Prefer a unicode symbol, but fall back when the console cannot encode it."""
    stream = stream or sys.stdout
    return unicode_symbol if console_safe_text(unicode_symbol, stream=stream) == unicode_symbol else fallback


def describe_palace_open_issue(palace_path: str, exc: Exception | None = None) -> dict:
    """Classify palace-open failures as missing-path vs existing-but-unopenable."""
    if not os.path.isdir(palace_path) or not contains_palace_database(palace_path):
        return {
            "kind": "missing",
            "summary": "No palace found",
            "message": f"No palace found at {palace_path}",
            "hint": "Run: mempalace init <dir> then mempalace mine <dir>",
        }

    detail = str(exc) if exc is not None else "Unknown palace open error"
    return {
        "kind": "open_failed",
        "summary": "Palace open failed",
        "message": f"Palace open failed at {palace_path}",
        "detail": detail,
        "hint": "Check file permissions, file locks, or database integrity.",
    }
