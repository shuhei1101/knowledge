"""rule-inject のプラグインの登録を参照し、登録ごとに knowledge の rules.yaml を読めるかを判定する。"""

import json
import os
import subprocess
from pathlib import Path

# 全アカウントの plugins は、このフォルダへのシンボリックリンク
CONFIG_DIR = Path("/home/shuhei2441/.claude")
INSTALLED = CONFIG_DIR / "plugins" / "installed_plugins.json"
PLUGIN = "rule-inject@rule-inject"
PROJECT_DIR = "/home/shuhei2441"
# 作業ディレクトリ（作業 PR のリポジトリの直下）の索引
INDEX = Path("rules.yaml")
# 作業 PR の rules.yaml のエントリの件数
EXPECTED_ENTRIES = 266
# 索引を 1 回読む時間の実測 0.2 秒の 10 倍を切り上げた値
READ_TIMEOUT_SECONDS = 5

# 登録されたバージョンのフックと同じ関数で索引を読み、有効なエントリの件数を出す
_READ_INDEX = """
import os, sys
from rule_inject.features.index.service import read_index_text
path = sys.argv[1]
content = read_index_text(path, open(path, encoding="utf-8").read(), dict(os.environ))
print(sum(outcome.status == "effective" for outcome in content.outcomes))
"""


def run_command(
    command: list[str], *, timeout: int, cwd: str | None = None, env: dict[str, str] | None = None
) -> tuple[bool, str]:
    """コマンドを実行し、成功したかと、出力（時間切れのときはその旨）を返却する。"""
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
        return False, f"{timeout} 秒で終わりませんでした"
    return result.returncode == 0, (result.stdout + result.stderr).strip()


def load_entries() -> list[dict[str, str]]:
    """rule-inject の登録を全て返却する。"""
    return json.loads(INSTALLED.read_text(encoding="utf-8"))["plugins"][PLUGIN]


def is_home_project(entry: dict[str, str]) -> bool:
    """ホームのプロジェクトの登録かを返却する。"""
    return entry["scope"] == "project" and entry.get("projectPath") == PROJECT_DIR


def read_index(entry: dict[str, str]) -> tuple[bool, str]:
    """登録されたバージョンで索引を読み、全てのエントリを読めたかと、件数かエラーの最後の行を返却する。"""
    succeeded, output = run_command(
        ["python3", "-B", "-c", _READ_INDEX, str(INDEX.resolve())],
        timeout=READ_TIMEOUT_SECONDS,
        env={"PYTHONPATH": f"{entry['installPath']}/src"},
    )
    last_line = output.splitlines()[-1] if output else "出力がありません"
    # 読めなかったときは、エラーの内容だけを出す
    if not succeeded:
        return False, last_line
    return int(last_line) == EXPECTED_ENTRIES, f"有効なエントリ {last_line} 件・期待する件数 {EXPECTED_ENTRIES} 件"


def label(entry: dict[str, str]) -> str:
    """結果の行に使用する、登録の名前を返却する。"""
    return f"{entry['scope']} の登録（{entry['version']}）"
