"""タイムアウトの点検の Issue の起票で、各スクリプトが共有する値と処理。"""

import json
import subprocess
import sys
import time
from pathlib import Path

import yaml

SETTINGS = Path.home() / ".config/ai-monitor/settings.yaml"
PR = "shuhei1101/knowledge#806"
KNOWLEDGE_REPO = "shuhei1101/knowledge"
LABEL = "確認:task-planner"
TITLE = "既存のタイムアウトを、規約『資源値の決め方』の新基準で点検する"
BODY = f"""## 背景

knowledge の {PR} で、タイムアウトの基準に下限値を設けた。
旧基準は実測値の倍率のみで値を決めるため、実測値が短い待機では、正常な処理が時間切れで失敗する。

## 要望

このリポジトリの既存のタイムアウト・待ちの上限を全て洗い出し、新基準に合わない値を修正する。

- 値の決め方: knowledge の判定フローチャート『タイムアウトの決め方』（`flowchart-timeout`）
- 下限値と共通の決まり: knowledge の規約『資源値の決め方』（`dev-resource-values`）の「値の型ごとの導き方」と「タイムアウト共通の決まり」

| 点検項目 | 基準 |
| --- | --- |
| 値 | 待機対象ごとの下限値以上で、区切りのよい値に切り上げている |
| 入れ子の待ち | 外側の待ちが、内側の上限の合計に余裕を加えた値以上である |
| 時間切れのエラー | 上限値と設定のキーを含む |
| 設定 | ユーザー設定で上書き可能である |
| 固定時間の待機 | 条件の確認に置き換え可能なものを置き換えている |

## 完了の確認

- 洗い出した全てのタイムアウトについて、待機対象・変更前の値・変更後の値（変更しない場合は理由）の一覧がある
- 値を記載した設計書・テストが、変更後の値と一致する

## 依存・後続

- 依存: なし（{PR} はマージ済み）
- 後続: なし
"""

# API の呼び出し 1 回の上限は、外部 API の応答を待つ上限の下限値 60 秒
# スクリプト全体の上限は、外側のコマンドの待ちの上限 300 秒から余裕 50% を除いた 300 ÷ 1.5 = 200 秒
LIMIT_SEC = 60
TOTAL_SEC = 200
ATTEMPTS = 3
DEADLINE = time.monotonic() + TOTAL_SEC


class CommandError(Exception):
    """コマンドの失敗。"""


def run_once(args, stdin=None):
    """コマンドを、全体の上限の残り時間の中で 1 回実行する。"""
    left = min(LIMIT_SEC, DEADLINE - time.monotonic())
    command = " ".join(args)
    # 全体の上限に達している場合は、実行せずに失敗にする
    if left <= 0:
        raise CommandError(f"{command}: 全体の上限 {TOTAL_SEC} 秒（common.py の TOTAL_SEC）に達しました")
    try:
        done = subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=left, check=False)
    except subprocess.TimeoutExpired as error:
        raise CommandError(f"{command}: {left:.0f} 秒（common.py の LIMIT_SEC・TOTAL_SEC）で終わりません") from error
    # コマンドが失敗した場合は、原因の stderr を例外で伝える
    if done.returncode != 0:
        raise CommandError(f"{command}: {done.stderr.strip()}")
    return done.stdout


def read(args):
    """読み取りのコマンドを、一時的な失敗に備えて ATTEMPTS 回まで実行する。"""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return run_once(args)
        except CommandError:
            # 最後の試行も失敗した場合は、呼び出し元へ伝える
            if attempt == ATTEMPTS:
                raise
            time.sleep(attempt)
    raise AssertionError


def load_repos():
    """監視対象の全てのリポジトリを、稼働中の設定から参照する。"""
    settings = yaml.safe_load(SETTINGS.read_text(encoding="utf-8"))
    return [project["repo"] for project in settings["projects"]]


def find_merge():
    """origin/develop にあるこの PR の squash commit の SHA と日時を返却する。無ければ None。"""
    commits = json.loads(read(["gh", "api", f"repos/{KNOWLEDGE_REPO}/commits?sha=develop&per_page=100"]))
    for commit in commits:
        # 件名の末尾の PR 番号で、この PR の squash commit を見分ける
        if commit["commit"]["message"].splitlines()[0].endswith("(#806)"):
            return commit["sha"], commit["commit"]["committer"]["date"]
    return None


def find_issues(repo, since):
    """マージの後に更新された、この作業が起票した Issue を返却する。"""
    path = f"repos/{repo}/issues?state=all&since={since}&per_page=100"
    pages = json.loads(read(["gh", "api", "--paginate", "--slurp", path]))
    return [
        issue
        for page in pages
        for issue in page
        if "pull_request" not in issue and issue["title"] == TITLE and PR in (issue["body"] or "")
    ]


def fail(step, error):
    """失敗の行と原因を出して終える。"""
    print(f"{step}: failed")
    print(error)
    sys.exit(1)
