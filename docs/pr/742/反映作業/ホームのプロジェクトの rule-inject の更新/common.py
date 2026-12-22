"""rule-inject のプロジェクトの登録を参照する共通の処理。"""

import json
import random
import subprocess
import time
from pathlib import Path

PLUGIN = "rule-inject@rule-inject"
PROJECT = "/home/shuhei2441"
REQUIRED = "32e23dcf703db07940897549ca6c15c67266d19d"
CLONE = "/home/shuhei2441/repo/rule-inject"
INSTALLED = Path("/home/shuhei2441/.claude/plugins/installed_plugins.json")
BACKUP = Path("/home/shuhei2441/.claude/plugins/installed_plugins.json.bak-pr742")

# 待ちの上限（秒）。通信する処理は、2026-12-22 の実測の最大値の 10 倍を切り上げた値にする
# 更新: 3.88 秒（一時の設定フォルダでの marketplace add。clone を含み、plugin update の 0.45 秒より重い）
UPDATE_TIMEOUT = 40
# git ls-remote: 2.22 秒
LS_REMOTE_TIMEOUT = 23
# 手元のみの処理（git merge-base・claude --version）: 0.03 秒。10 倍は 1 秒に満たないため、起動の遅れを含めて 5 秒にする
LOCAL_TIMEOUT = 5
# 再試行。間隔は 0〜2 秒、0〜4 秒（指数バックオフ + ジッター）で、合計は最大 6 秒
# 実行.py の待ちの合計は、更新 40 秒 × 3 回 + 間隔 6 秒 + merge-base 5 秒 × 4 回 = 146 秒
# 余裕 50% を加えた 219 秒は、コマンドの待ちの上限 300 秒に収まる
# 疎通確認.py は 23 秒 × 3 回 + 6 秒 + 5 秒 × 2 回 = 85 秒で、余裕 50% を加えて 128 秒
ATTEMPTS = 3
BACKOFF_BASE = 2


def run(command: list[str], timeout: int, cwd: str | None = None) -> tuple[int | None, str]:
    """コマンドを実行し、終了コード（タイムアウトは None）と、コマンドと出力の説明を返す。"""
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        # text=True でも、タイムアウトの例外が持つ出力は bytes になる
        output = [
            part.decode(errors="replace") if isinstance(part, bytes) else part or ""
            for part in (error.stdout, error.stderr)
        ]
        return None, f"{command} が {timeout} 秒でタイムアウト\n{output[0].strip()}\n{output[1].strip()}"
    return result.returncode, f"{command}\n{result.stdout.strip()}\n{result.stderr.strip()}"


def wait_before_retry(attempt: int, detail: str) -> None:
    """attempt 回目（1 始まり）の失敗の内容を出力し、次の試行まで待つ。"""
    print(f"{attempt} 回目の試行に失敗したため、再試行する")
    print(detail)
    time.sleep(random.uniform(0, BACKOFF_BASE**attempt))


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
    code, detail = run(
        ["git", "-C", CLONE, "merge-base", "--is-ancestor", REQUIRED, commit], LOCAL_TIMEOUT
    )
    if code not in (0, 1):
        print("commit の照合: failed")
        print(detail)
        raise SystemExit(1)
    return code == 0
