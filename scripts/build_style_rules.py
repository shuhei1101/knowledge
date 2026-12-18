# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "ruamel.yaml==0.19.1",
# ]
# ///
"""規約『文章の書き方』の文体のルールの項目から、プラグイン slop-check の SessionStart フックが読み込む JSON のコピーを書き出す。

リポジトリ直下で起動する。規約の文体のルールを変えたら実行し、コピーを一緒に commit する。

Usage:
# 文体のルールのコピーを作り直す
uv run --frozen --script scripts/build_style_rules.py
# project-index の生成として、書き込んだ規約のパスを受けて作り直す（パスは使用しない）
uv run --frozen --script scripts/build_style_rules.py [docs/rule/convention-writing-style.yaml]
"""

import argparse
import json
import sys
import traceback
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, cast

from _common import DocumentError, load_document

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from ruamel.yaml.comments import CommentedMap

# 原本の規約とコピーのパス（リポジトリ直下から）
SOURCE = PurePosixPath("docs/rule/convention-writing-style.yaml")
COPY = PurePosixPath("plugins/slop-check/hooks/session-start/writing-style-rules.json")

# コピーの text にする項目の ID
ITEM_ID = "style-rules-01"

# 終了コード。2 = 規約が読み込めないか項目が無くコピーを書き換えなかった、1 = 想定していない例外
_EXIT_SOURCE_UNREADABLE = 2
_EXIT_UNEXPECTED = 1


def main(argv: Sequence[str] | None = None) -> int:
    """規約を読み込み、コピーを書き出して終了コードを返却する。"""
    parser = argparse.ArgumentParser(
        description="規約『文章の書き方』から文体のルールのコピーを作る"
    )
    # project-index の生成が書き込んだ規約のパスを指定する。コピーは原本から作るため使用しない
    parser.add_argument("paths", nargs="*", help="書き込んだ規約のパス（使用しない）")
    parser.parse_args(argv)

    try:
        root = Path.cwd()
        # 規約が読み込めない場合は、前回のコピーを残す
        try:
            doc = load_document((root / SOURCE).read_text(encoding="utf-8"))
        except (OSError, DocumentError) as error:
            print(f"規約を読み込めません: {SOURCE}: {error}", file=sys.stderr)
            return _EXIT_SOURCE_UNREADABLE
        body = find_rules_body(doc)
        # 文体のルールの項目が無い場合も、前回のコピーを残す
        if body is None:
            print(f"規約に項目 {ITEM_ID} がありません: {SOURCE}", file=sys.stderr)
            return _EXIT_SOURCE_UNREADABLE
        (root / COPY).write_text(render_copy(body), encoding="utf-8", newline="\n")
    except Exception:  # noqa: BLE001 - 想定していない例外は traceback を出して終了コードで返却する
        traceback.print_exc()
        return _EXIT_UNEXPECTED
    return 0


def find_rules_body(doc: CommentedMap) -> str | None:
    """読み込んだ規約から、文体のルールの項目の body を取り出す。"""
    items = cast("Mapping[str, object]", doc).get("items")
    if not isinstance(items, list):
        return None
    for item in cast("list[object]", items):
        if not isinstance(item, dict):
            continue
        mapping = cast("Mapping[str, object]", item)
        if mapping.get("id") != ITEM_ID:
            continue
        body = mapping.get("body")
        # body が空でない文字列の場合のみ本文にする
        if isinstance(body, str) and body:
            return str(body)
        return None
    return None


def render_copy(body: str) -> str:
    """文体のルールの本文から、コピーする JSON の文字列を作る。"""
    copy = {"source": f"convention-writing-style#{ITEM_ID}", "text": body}
    return json.dumps(copy, ensure_ascii=False, indent=2) + "\n"


if __name__ == "__main__":
    sys.exit(main())
