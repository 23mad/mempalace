"""Install and uninstall mempalace hooks for supported harnesses."""

import json
import shutil
import sys
from pathlib import Path

HARNESS_PATHS = {
    "cursor": Path.home() / ".cursor" / "hooks.json",
    "claude-code": Path.home() / ".claude" / "hooks.json",
}

MEMPALACE_COMMAND_PREFIX = "mempalace hook run"


def get_hooks_path(harness: str) -> Path:
    """Return the hooks.json path for a given harness."""
    if harness not in HARNESS_PATHS:
        raise ValueError(f"Unsupported harness: {harness}")
    return HARNESS_PATHS[harness]


def generate_cursor_hooks() -> dict:
    """Generate the mempalace hooks config for Cursor."""
    return {
        "version": 1,
        "hooks": {
            "sessionStart": [
                {"command": "mempalace hook run --hook session-start --harness cursor"}
            ],
            "stop": [
                {
                    "command": "mempalace hook run --hook stop --harness cursor",
                    "loop_limit": 1,
                }
            ],
            "preCompact": [
                {"command": "mempalace hook run --hook precompact --harness cursor"}
            ],
        },
    }


def _has_mempalace_hooks(config: dict) -> bool:
    """Check if any hook entry contains a mempalace command."""
    for event_hooks in config.get("hooks", {}).values():
        for hook in event_hooks:
            if isinstance(hook, dict) and MEMPALACE_COMMAND_PREFIX in hook.get("command", ""):
                return True
    return False


def install_hooks(harness: str, hooks_path: Path | None = None, force: bool = False):
    """Install mempalace hooks into the harness's hooks.json.

    Merges with existing hooks. Creates backup before writing.
    """
    if hooks_path is None:
        hooks_path = get_hooks_path(harness)

    new_hooks = generate_cursor_hooks()
    existing = {}

    if hooks_path.is_file():
        try:
            existing = json.loads(hooks_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            existing = {}

        if _has_mempalace_hooks(existing) and not force:
            print("MemPalace hooks already installed. Use --force to overwrite.", file=sys.stderr)
            sys.exit(1)

        if _has_mempalace_hooks(existing) and force:
            _remove_mempalace_entries(existing)

        shutil.copy2(hooks_path, hooks_path.with_suffix(".json.bak"))

    if "version" not in existing:
        existing["version"] = 1
    if "hooks" not in existing:
        existing["hooks"] = {}

    for event, entries in new_hooks["hooks"].items():
        if event not in existing["hooks"]:
            existing["hooks"][event] = []
        existing["hooks"][event].extend(entries)

    hooks_path.parent.mkdir(parents=True, exist_ok=True)
    hooks_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"MemPalace hooks installed to {hooks_path}")
    for event in new_hooks["hooks"]:
        print(f"  \u2713 {event}")


def _remove_mempalace_entries(config: dict):
    """Remove all mempalace hook entries from a config dict in-place."""
    hooks = config.get("hooks", {})
    empty_events = []
    for event, entries in hooks.items():
        hooks[event] = [
            e for e in entries
            if not (isinstance(e, dict) and MEMPALACE_COMMAND_PREFIX in e.get("command", ""))
        ]
        if not hooks[event]:
            empty_events.append(event)
    for event in empty_events:
        del hooks[event]


def uninstall_hooks(harness: str, hooks_path: Path | None = None):
    """Remove mempalace hooks from the harness's hooks.json."""
    if hooks_path is None:
        hooks_path = get_hooks_path(harness)

    if not hooks_path.is_file():
        print(f"No hooks.json found at {hooks_path}", file=sys.stderr)
        return

    try:
        config = json.loads(hooks_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"Failed to parse {hooks_path}", file=sys.stderr)
        return

    if not _has_mempalace_hooks(config):
        print("No MemPalace hooks found to remove.")
        return

    _remove_mempalace_entries(config)
    hooks_path.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"MemPalace hooks removed from {hooks_path}")
