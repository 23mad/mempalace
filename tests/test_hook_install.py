import json
from pathlib import Path
from unittest.mock import patch

import pytest

from mempalace.hook_install import (
    get_hooks_path,
    generate_cursor_hooks,
    install_hooks,
    uninstall_hooks,
)


def test_get_hooks_path_cursor():
    path = get_hooks_path("cursor")
    assert path == Path.home() / ".cursor" / "hooks.json"


def test_get_hooks_path_unknown():
    with pytest.raises(ValueError, match="Unsupported harness"):
        get_hooks_path("unknown")


def test_generate_cursor_hooks():
    config = generate_cursor_hooks()
    assert config["version"] == 1
    hooks = config["hooks"]
    assert "sessionStart" in hooks
    assert "stop" in hooks
    assert "preCompact" in hooks
    assert hooks["stop"][0]["loop_limit"] == 1
    for event in hooks:
        assert "mempalace hook run" in hooks[event][0]["command"]
        assert "--harness cursor" in hooks[event][0]["command"]


def test_install_fresh(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    install_hooks("cursor", hooks_path=hooks_file)
    assert hooks_file.is_file()
    config = json.loads(hooks_file.read_text())
    assert "sessionStart" in config["hooks"]
    assert "stop" in config["hooks"]
    assert "preCompact" in config["hooks"]


def test_install_merges_existing(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    existing = {
        "version": 1,
        "hooks": {
            "afterFileEdit": [{"command": "./format.sh"}],
        },
    }
    hooks_file.write_text(json.dumps(existing))
    install_hooks("cursor", hooks_path=hooks_file)
    config = json.loads(hooks_file.read_text())
    assert "afterFileEdit" in config["hooks"]
    assert config["hooks"]["afterFileEdit"] == [{"command": "./format.sh"}]
    assert "sessionStart" in config["hooks"]


def test_install_creates_backup(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    hooks_file.write_text('{"version": 1, "hooks": {}}')
    install_hooks("cursor", hooks_path=hooks_file)
    backup = tmp_path / "hooks.json.bak"
    assert backup.is_file()
    assert json.loads(backup.read_text()) == {"version": 1, "hooks": {}}


def test_install_aborts_if_present(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    install_hooks("cursor", hooks_path=hooks_file)
    with pytest.raises(SystemExit):
        install_hooks("cursor", hooks_path=hooks_file, force=False)


def test_install_force_overwrites(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    install_hooks("cursor", hooks_path=hooks_file)
    install_hooks("cursor", hooks_path=hooks_file, force=True)
    config = json.loads(hooks_file.read_text())
    assert "sessionStart" in config["hooks"]
    # Verify no duplicate entries
    assert len(config["hooks"]["sessionStart"]) == 1


def test_uninstall_removes_mempalace(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    existing = {
        "version": 1,
        "hooks": {
            "sessionStart": [
                {"command": "mempalace hook run --hook session-start --harness cursor"},
                {"command": "./my-other-init.sh"},
            ],
            "stop": [
                {"command": "mempalace hook run --hook stop --harness cursor", "loop_limit": 1},
            ],
            "preCompact": [
                {"command": "mempalace hook run --hook precompact --harness cursor"},
            ],
            "afterFileEdit": [{"command": "./format.sh"}],
        },
    }
    hooks_file.write_text(json.dumps(existing))
    uninstall_hooks("cursor", hooks_path=hooks_file)
    config = json.loads(hooks_file.read_text())
    assert "afterFileEdit" in config["hooks"]
    assert config["hooks"]["sessionStart"] == [{"command": "./my-other-init.sh"}]
    assert "stop" not in config["hooks"]
    assert "preCompact" not in config["hooks"]


def test_uninstall_no_file(tmp_path):
    hooks_file = tmp_path / "hooks.json"
    uninstall_hooks("cursor", hooks_path=hooks_file)
