"""MCP を持つ 10 のリポジトリへ、MCP の説明文を MCP ごとに 1 つの YAML に移す Issue を起票する。"""

import sys

sys.dont_write_bytecode = True

import json
import subprocess
import time
from pathlib import Path

OWNER = "shuhei1101"
ORIGIN = "shuhei1101/knowledge#608"
KNOWLEDGE = "shuhei1101/knowledge"
LABELS = ["type:refactor", "確認:task-planner"]
DATA = Path(__file__).resolve().parent / "対象.json"
# 一時的な通信エラーの再試行の回数と間隔（秒）
RETRY_COUNT = 3
RETRY_INTERVAL_SEC = 5


def gh(args: list[str]) -> str:
    """gh を呼び、一時的な失敗は上限つきで再試行して標準出力を返却する。"""
    last = None
    for _ in range(RETRY_COUNT):
        done = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
        if done.returncode == 0:
            return done.stdout
        last = done
        time.sleep(RETRY_INTERVAL_SEC)
    print(f"gh {' '.join(args)}")
    print(last.stderr if last else "")
    raise RuntimeError("gh failed")


def latest_tag_has_mcp_kind() -> tuple[str, bool]:
    """knowledge の最新のタグの prompt.schema.yaml が kind: mcp を持つかを返却する。"""
    refs = json.loads(gh(["api", f"repos/{KNOWLEDGE}/git/matching-refs/tags/v"]))
    versions = [r["ref"].removeprefix("refs/tags/") for r in refs]
    versions = [v for v in versions if all(p.isdigit() for p in v[1:].split("."))]
    tag = max(versions, key=lambda v: tuple(int(p) for p in v[1:].split(".")))
    body = gh(["api", f"repos/{KNOWLEDGE}/contents/schemas/prompt.schema.yaml?ref={tag}",
               "-H", "Accept: application/vnd.github.raw"])
    return tag, "      - mcp\n" in body


def build_body(repo: str, row: dict[str, str], workspace: str) -> str:
    """起点 Issue の「各リポジトリの Issue の本文」のとおりに本文を組み立てる。"""
    return f"""## 必読

| 資料 | パス |
| --- | --- |
| 話し合いのフォルダ（動画作成） | `{workspace}` |
| 調べた結果と起票の下書き | `{workspace}/docs/A-64.mark.md` |
| 検討事項 D-47 | `{workspace}/.mindstella/decisions.yaml` |
| 利用者のコメント（TH-78） | `{workspace}/.mindstella/threads.yaml` |

## 困っていること・現状

MCP の説明文が、instructions・ツールの description・引数の description で別々の場所にある。

| リポジトリ | MCP のサーバー | instructions | ツールの description | 引数の description |
| --- | --- | --- | --- | --- |
| {repo} | {row["server"]} | {row["instructions"]} | {row["tool_description"]} | {row["arg_description"]} |

## やりたいこと

MCP ごとの YAML 1 つ（`content/prompts/mcp/{{サーバー名}}.yaml`・`kind: mcp`）に、instructions・ツールの description・引数の description を移し、コードは YAML を参照してツールと引数に登録するだけにする。
instructions が無いサーバーは、ツールを呼ぶ場面・呼ばない場面・ツール間の順序を新規に記載する。

## 決定事項

| 検討事項 | 決定 | 理由 |
| --- | --- | --- |
| 構造をどうするか（D-47） | knowledge のテンプレート『MCP のプロンプトファイル』（`template-mcp-prompt`）と `schemas/prompt.schema.yaml` に従い、リポジトリごとのスキーマを作らない | 利用者の指示 |

## タスク

| No | 内容 |
| --- | --- |
| 1 | instructions・ツールの description・引数の description を、MCP ごとの YAML へ移す |
| 2 | コードを、YAML を読み込んでツールと引数に登録する構造にし、docstring・`Field(description=...)` から本文を削除する |
| 3 | コードが登録するツール・引数と YAML のキーが一致する（足りない・余らない）ことをテストで確認する |
| 4 | マージの前に、話し合いのフォルダの決定とずれていないか、勝手に落とした説明が無いかを突き合わせる |

## 依存・後続

| 種類 | Issue |
| --- | --- |
| 依存 | {ORIGIN} |
"""


def existing_issue(repo: str, title: str) -> str | None:
    """同じ題名の Issue の URL を返却する（無ければ None）。"""
    out = gh(["issue", "list", "-R", f"{OWNER}/{repo}", "--state", "all", "--search", f"in:title {title}",
              "--json", "title,url", "-L", "20"])
    for item in json.loads(out):
        if item["title"] == title:
            return item["url"]
    return None


def main() -> int:
    """前提確認 → 計画 → 適用の順に起票する。"""
    dry_run = sys.argv[1:] == ["--dry-run"]
    # 前提確認
    if sys.argv[1:] not in ([], ["--dry-run"]):
        print("前提確認: failed")
        print(f"引数: {sys.argv[1:]}")
        return 1
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if len(data["rows"]) != 10:
        print("前提確認: failed")
        print(f"対象の件数: {len(data['rows'])}")
        return 1
    try:
        tag, ok = latest_tag_has_mcp_kind()
    except RuntimeError:
        print("前提確認: failed")
        return 1
    if not ok:
        print(f"knowledge の最新のタグ {tag} の kind: mcp: missing")
        if not dry_run:
            print("前提確認: failed")
            return 1
    else:
        print(f"knowledge の最新のタグ {tag} の kind: mcp: ok")
    print("前提確認: ok")

    failed = False
    for repo, row in data["rows"].items():
        # 計画
        try:
            url = existing_issue(repo, data["title"])
        except RuntimeError:
            print(f"{repo} の起票: failed")
            failed = True
            continue
        if url:
            print(f"{repo} の起票: skipped（{url}）")
            continue
        if dry_run:
            print(f"{repo} の起票: changed（ラベル {', '.join(LABELS)}）")
            continue
        # 適用
        body = build_body(repo, row, data["workspace"])
        try:
            created = gh(["issue", "create", "-R", f"{OWNER}/{repo}", "--title", data["title"], "--body", body,
                          *sum((["--label", label] for label in LABELS), [])])
        except RuntimeError:
            print(f"{repo} の起票: failed")
            failed = True
            continue
        print(f"{repo} の起票: changed（{created.strip()}）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
