"""文体のルールのコピーにある注入文を、SessionStart の additionalContext で返却するフック。

標準入力の SessionStart の入力は読み捨て、文体ルールのコピーの `text` を加工せずに
`hookSpecificOutput.additionalContext` で標準出力へ出す。
コピーを読み込めない場合は、理由を標準エラーへ出して何も注入せずに終わる。
セッションの開始は止めず、終了コードは常に 0。
Python 標準ライブラリのみで記載し、端末の python3（3.12 以上）で起動する。

Usage:
# SessionStart の入力を標準入力で指定する
echo '{"hook_event_name": "SessionStart", "source": "startup"}' | python3 inject_style_rules.py
"""

import argparse
import io
import json
import os
import sys
import traceback
from collections.abc import Sequence
from pathlib import Path
from typing import cast

# 文体ルールのコピーのファイル名（hooks/session-start/ に配置する）
COPY_NAME = "writing-style-rules.json"


def _use_utf8(stream: object) -> None:
    """標準入出力を UTF-8 にする（Windows 既定のエンコーディングで入出力しない）。"""
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8")


def _default_copy_path() -> Path:
    """環境変数から、読み込む文体ルールのコピーのパスを返却する。"""
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    # プラグインとして起動された場合は、プラグインのフォルダにあるコピーを読み込む
    if plugin_root:
        return Path(plugin_root) / "hooks" / "session-start" / COPY_NAME
    return Path(__file__).with_name(COPY_NAME)


def load_style_text(path: Path) -> str:
    """文体ルールのコピーから text を読み込む。"""
    data = cast("object", json.loads(path.read_text(encoding="utf-8")))
    # 最上位がオブジェクトで、text が空でない文字列の場合のみ注入文にする
    if isinstance(data, dict):
        text = cast("dict[str, object]", data).get("text")
        if isinstance(text, str) and text:
            return text
    message = "text が空でない文字列ではありません"
    raise ValueError(message)


def main(argv: Sequence[str] | None = None, *, copy_path: Path | None = None) -> int:
    """標準入力を読み捨て、文体ルールの注入文を SessionStart の JSON で標準出力へ出す。"""
    parser = argparse.ArgumentParser(description="文体のルールを SessionStart で注入する")
    parser.parse_args(argv)
    _use_utf8(sys.stdin)
    _use_utf8(sys.stdout)
    _use_utf8(sys.stderr)

    try:
        # 入力の中身は使用しないため、最後まで読み捨てる
        sys.stdin.read()
        path = copy_path if copy_path is not None else _default_copy_path()
        # コピーを読み込めない場合は、注入せずにセッションの開始を続ける
        try:
            text = load_style_text(path)
        except (OSError, ValueError) as error:
            print(f"文体のルールのコピーを読み込めません: {path}: {error}", file=sys.stderr)
            return 0
        output = {
            "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}
        }
        print(json.dumps(output, ensure_ascii=False))
    except Exception:  # noqa: BLE001 - 想定していない例外もセッションの開始を止めずに traceback のみ出す
        traceback.print_exc()
    return 0


if __name__ == "__main__":
    sys.exit(main())
