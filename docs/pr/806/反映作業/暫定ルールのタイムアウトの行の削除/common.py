"""暫定ルールのタイムアウトの行の削除で、各スクリプトが共有する値と処理。"""

import re
import subprocess
import sys
from pathlib import Path

TARGET = Path("/home/shuhei2441/.claude/CLAUDE.md")
BACKUP_DIR = Path("/home/shuhei2441/.claude")
SECTION = "## 暫定ルール"
ROW_HEAD = "| タイムアウト |"
# 行の削除条件が指す規約の名前。別の決まりに書き換えられた行を削除しないために照合する
ROW_CONDITION = "資源値の決め方"
BACKUP_NAME = re.compile(r"^CLAUDE\.md\.bak-\d{8}-\d{6}-pr806$")
# git の 1 回の実行を待つ上限で、ネットワークの応答を待つ上限の下限値 60 秒
LIMIT_SEC = 60


def fail(step, reason):
    """失敗の行と原因を出して終える。"""
    print(f"{step}: failed")
    print(reason)
    sys.exit(1)


def find_rows(text):
    """暫定ルールのセクションにある、区分がタイムアウトの行の位置を返却する。"""
    found = []
    inside = False
    for index, line in enumerate(text.splitlines(keepends=True)):
        # 見出しで、対象のセクションの中にいるかを切り替える
        if line.startswith("## "):
            inside = line.rstrip() == SECTION
        # 対象のセクションの中にある、区分が一致する行のみを集める
        elif inside and line.startswith(ROW_HEAD):
            found.append(index)
    return found


def remove_row(text):
    """対象の行を除いた内容を返却する。"""
    lines = text.splitlines(keepends=True)
    del lines[find_rows(text)[0]]
    return "".join(lines)


def latest_backup():
    """この作業が取得した、対象の行を持つ最新のバックアップを返却する。無ければ None。"""
    paths = sorted(path for path in BACKUP_DIR.iterdir() if BACKUP_NAME.match(path.name))
    paths = [path for path in paths if len(find_rows(path.read_text(encoding="utf-8"))) == 1]
    return paths[-1] if paths else None


def is_merged():
    """origin/develop に、この PR の squash commit があるか。"""
    try:
        subprocess.run(
            ["git", "fetch", "--quiet", "origin", "develop"], check=True, capture_output=True, text=True, timeout=LIMIT_SEC
        )
        done = subprocess.run(
            ["git", "log", "origin/develop", "--format=%H", "--grep=(#806)$", "-n", "1"],
            check=True, capture_output=True, text=True, timeout=LIMIT_SEC,
        )
    except subprocess.TimeoutExpired as error:
        fail("前提確認", f"{' '.join(error.cmd)}: {LIMIT_SEC} 秒（common.py の LIMIT_SEC）で終わりません")
    except subprocess.CalledProcessError as error:
        fail("前提確認", f"{' '.join(error.cmd)}: {error.stderr}")
    return bool(done.stdout.strip())
