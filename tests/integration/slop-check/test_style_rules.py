"""文体のルールの注入（plugins/slop-check/hooks/session-start/inject_style_rules.py）を対象にした結合テスト。"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from conftest import Completed

# conftest にある fixture の型
type RunStyleHook = Callable[[str, Path], Completed]

# 注入文の 1 行目と 5 ルールの表
_TEXT = (
    "文書・ルール・Issue / PR の本文・チャットの返答の全てに、次の文体のルールを適用する。\n"
    "\n"
    "| # | ルール | 悪い例 | 良い例 |\n"
    "| --- | --- | --- | --- |\n"
    "| 1 | 硬い文体で記載し、口語を使用しない | 確認しておく | 確認する |\n"
    "| 2 | 1 文の中で「の」を 2 つ以上続けない | 文書の検索の条件 | 文書検索の条件 |\n"
    "| 3 | 一般的な外来語は外来語のまま使用する | 設定の写しを取る | 設定のコピーを取る |\n"
    "| 4 | 定着した複合名詞は 1 語にする | 変更する項目 | 変更項目 |\n"
    "| 5 | 英字・コードの単語にも 2 を適用する | MCP のツールの完全名 | MCP ツールの完全名 |"
)

# SessionStart の入力
_STARTUP = '{"session_id": "s1", "hook_event_name": "SessionStart", "source": "startup"}'
_COMPACT = '{"session_id": "s1", "hook_event_name": "SessionStart", "source": "compact"}'


def _plugin(root: Path, copy: str | None) -> Path:
    """文体ルールのコピー（copy が None なら持たない）を置いたプラグインのフォルダを作る。"""
    folder = root / "hooks" / "session-start"
    folder.mkdir(parents=True)
    if copy is not None:
        (folder / "writing-style-rules.json").write_text(copy, encoding="utf-8")
    return root


def _copy(text: str) -> str:
    """text を持つ文体ルールのコピーの中身を作る。"""
    return json.dumps(
        {"source": "convention-writing-style#style-rules-01", "text": text},
        ensure_ascii=False,
        indent=2,
    )


def test_normal(run_style_hook: RunStyleHook, tmp_path: Path) -> None:
    """セッションの開始で、コピーの注入文を additionalContext で返却する（正常系）。"""
    # 準備
    root = _plugin(tmp_path / "plugin", _copy(_TEXT))
    # 実行
    result = run_style_hook(_STARTUP, root)
    # 検証
    assert result.exit_code == 0
    output = cast("dict[str, object]", json.loads(result.stdout))
    hook_output = cast("dict[str, object]", output["hookSpecificOutput"])
    assert hook_output["hookEventName"] == "SessionStart"
    assert hook_output["additionalContext"] == _TEXT
    assert "systemMessage" not in output
    assert "decision" not in output
    assert result.stderr == ""


def test_normal_when_context_compacted(run_style_hook: RunStyleHook, tmp_path: Path) -> None:
    """source が compact でも、同じ注入文を返却する（正常系）。"""
    # 準備
    root = _plugin(tmp_path / "plugin", _copy(_TEXT))
    startup = run_style_hook(_STARTUP, root)
    # 実行
    result = run_style_hook(_COMPACT, root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout == startup.stdout


def test_error_when_copy_missing(run_style_hook: RunStyleHook, tmp_path: Path) -> None:
    """文体ルールのコピーが無ければ、何も出さずに終了コード 0 で終わる（異常系）。"""
    # 準備
    root = _plugin(tmp_path / "plugin", None)
    # 実行
    result = run_style_hook(_STARTUP, root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout == ""
    assert str(root / "hooks" / "session-start" / "writing-style-rules.json") in result.stderr


def test_error_when_copy_invalid(run_style_hook: RunStyleHook, tmp_path: Path) -> None:
    """コピーが JSON として読み込めなければ、何も出さずに終了コード 0 で終わる（異常系）。"""
    # 準備
    root = _plugin(tmp_path / "plugin", "{")
    # 実行
    result = run_style_hook(_STARTUP, root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout == ""
    assert str(root / "hooks" / "session-start" / "writing-style-rules.json") in result.stderr
