"""rule-inject のプロジェクトの登録を参照する共通の処理。"""

import json
import subprocess
from pathlib import Path

PLUGIN = "rule-inject@rule-inject"
PROJECT = "/home/shuhei2441"
REQUIRED = "32e23dcf703db07940897549ca6c15c67266d19d"
CLONE = "/home/shuhei2441/repo/rule-inject"
INSTALLED = Path("/home/shuhei2441/.claude/plugins/installed_plugins.json")
BACKUP = Path("/home/shuhei2441/.claude/plugins/installed_plugins.json.bak-pr742")


def find_entry(data: dict) -> dict | None:
    """ホームのプロジェクトに登録された rule-inject の行を返す。"""
    for entry in data["plugins"].get(PLUGIN, []):
        if entry.get("scope") == "project" and entry.get("projectPath") == PROJECT:
            return entry
    return None


def read_commit() -> str | None:
    """登録されている rule-inject の commit を返す。"""
    entry = find_entry(json.loads(INSTALLED.read_text(encoding="utf-8")))
    return entry["gitCommitSha"] if entry else None


def is_supported(commit: str) -> bool:
    """commit が `commands` を追加した commit を含むかを返す。"""
    if commit == REQUIRED:
        return True
    result = subprocess.run(
        ["git", "-C", CLONE, "merge-base", "--is-ancestor", REQUIRED, commit],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode not in (0, 1):
        print("commit の照合: failed")
        print(result.args, result.stderr.strip())
        raise SystemExit(1)
    return result.returncode == 0
