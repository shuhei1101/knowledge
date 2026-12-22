"""rule-inject のプラグインの登録を参照し、登録ごとに knowledge の rules.yaml を読めるかを判定する。"""

import json
import subprocess
from pathlib import Path

# 全アカウントの plugins は、このフォルダへのシンボリックリンク
CONFIG_DIR = Path("/home/shuhei2441/.claude")
INSTALLED = CONFIG_DIR / "plugins" / "installed_plugins.json"
PLUGIN = "rule-inject@rule-inject"
PROJECT_DIR = "/home/shuhei2441"
# 作業ディレクトリ（作業 PR のリポジトリの直下）の索引
INDEX = Path("rules.yaml")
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


def load_entries() -> list[dict[str, str]]:
    """rule-inject の登録を全て返却する。"""
    return json.loads(INSTALLED.read_text(encoding="utf-8"))["plugins"][PLUGIN]


def is_home_project(entry: dict[str, str]) -> bool:
    """ホームのプロジェクトの登録かを返却する。"""
    return entry["scope"] == "project" and entry.get("projectPath") == PROJECT_DIR


def read_index(entry: dict[str, str]) -> tuple[bool, str]:
    """登録されたバージョンで索引を読み、読めたかと、件数かエラーの最後の行を返却する。"""
    result = subprocess.run(
        ["python3", "-B", "-c", _READ_INDEX, str(INDEX.resolve())],
        env={"HOME": PROJECT_DIR, "PATH": "/usr/bin:/bin", "PYTHONPATH": f"{entry['installPath']}/src"},
        capture_output=True,
        text=True,
        timeout=READ_TIMEOUT_SECONDS,
        check=False,
    )
    # 読めなかったときは、エラーの内容だけを出す
    if result.returncode != 0:
        return False, result.stderr.strip().splitlines()[-1]
    count = int(result.stdout)
    return count > 0, f"有効なエントリ {count} 件"


def label(entry: dict[str, str]) -> str:
    """結果の行に使用する、登録の名前を返却する。"""
    return f"{entry['scope']} の登録（{entry['version']}）"
