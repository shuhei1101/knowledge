"""rule-inject のプラグインの登録を参照し、登録ごとに作業 PR の rules.yaml を読み込めるかを判定する。"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

# 全アカウントの plugins は、このフォルダへのシンボリックリンク
CONFIG_DIR = Path("/home/shuhei2441/.claude")
INSTALLED = CONFIG_DIR / "plugins" / "installed_plugins.json"
PLUGIN = "rule-inject@rule-inject"
PROJECT_DIR = "/home/shuhei2441"
# 作業ディレクトリ（作業 PR のリポジトリの直下）の索引
INDEX = Path("rules.yaml")
BACKUP_SUFFIX = "-pr817"
# 実行スクリプトが適用した直後の、ホームのプロジェクトの登録の記録
APPLIED = INSTALLED.with_name(f"{INSTALLED.name}.applied{BACKUP_SUFFIX}")
# 索引の読み取りの上限（秒）。実測の最大 0.4 秒の 10 倍が 10 秒より短いため、下限の 10 秒にする
READ_TIMEOUT_SECONDS = 10

# 登録されたバージョンのフックと同じ関数で索引を読み込み、projects を持つエントリの件数を出力する
_READ_INDEX = """
import os, sys
from rule_inject.features.index.service import read_index_text
path = sys.argv[1]
content = read_index_text(path, open(path, encoding="utf-8").read(), dict(os.environ))
print(sum("projects" in outcome.raw for outcome in content.outcomes))
"""


def run_command(
    command: list[str], *, timeout: int, cwd: str | None = None, env: dict[str, str] | None = None
) -> tuple[bool, str]:
    """コマンドを実行し、成功したかと、出力（時間切れの場合はその旨）を返却する。"""
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            env={**os.environ, **(env or {})},
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"{' '.join(command)}\n上限の {timeout} 秒を過ぎました"
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def load_entries(path: Path = INSTALLED) -> list[dict[str, str]]:
    """rule-inject の登録を全て返却する。"""
    return json.loads(path.read_text(encoding="utf-8"))["plugins"][PLUGIN]


def is_home_project(entry: dict[str, str]) -> bool:
    """ホームのプロジェクトの登録かを返却する。"""
    return entry["scope"] == "project" and entry.get("projectPath") == PROJECT_DIR


def read_index(entry: dict[str, str]) -> tuple[bool, str]:
    """登録されたバージョンで索引を読み込み、projects を全て読み込めたかと、件数かエラーの最後の行を返却する。"""
    expected = len(re.findall(r"^    projects:$", INDEX.read_text(encoding="utf-8"), re.MULTILINE))
    succeeded, output = run_command(
        ["python3", "-B", "-c", _READ_INDEX, str(INDEX.resolve())],
        timeout=READ_TIMEOUT_SECONDS,
        env={"PYTHONPATH": f"{entry['installPath']}/src"},
    )
    last_line = output.splitlines()[-1] if output else "出力がありません"
    # 読み込めない場合は、エラーの内容のみを返却する
    if not succeeded:
        return False, last_line
    detail = f"projects.exclude を持つエントリ {last_line} 件・期待する件数 {expected} 件"
    return expected > 0 and int(last_line) == expected, detail


def label(entry: dict[str, str]) -> str:
    """結果の行に使用する、登録の名前を返却する。"""
    return f"{entry['scope']} の登録（{entry['version']}）"
