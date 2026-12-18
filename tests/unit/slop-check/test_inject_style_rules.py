"""plugins/slop-check/hooks/session-start/inject_style_rules.py の単体テスト。"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import cast

import pytest

import inject_style_rules
from inject_style_rules import load_style_text

# 文体のルールの本文を持つコピー
_COPY = (
    "{\n"
    '  "source": "convention-writing-style#style-rules-01",\n'
    '  "text": "文書・ルール・Issue / PR 本文・チャット返答の全てに、次の 5 ルールを適用する。\\n\\n| # | ルール |"\n'
    "}\n"
)

# _COPY の text
_TEXT = "文書・ルール・Issue / PR 本文・チャット返答の全てに、次の 5 ルールを適用する。\n\n| # | ルール |"


def _set_stdin(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    """標準入力を、指定した文字列を UTF-8 で読み込むストリームに差し替える。"""
    monkeypatch.setattr(
        sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode("utf-8")), encoding="utf-8")
    )


def test_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """注入文を出す（正常系）。"""
    # 準備
    copy = tmp_path / "writing-style-rules.json"
    copy.write_text(_COPY, encoding="utf-8")
    _set_stdin(monkeypatch, '{"hook_event_name": "SessionStart", "source": "startup"}')
    # 実行
    code = inject_style_rules.main([], copy_path=copy)
    # 検証
    assert code == 0
    output = cast("dict[str, object]", json.loads(capsys.readouterr().out))
    assert output == {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": _TEXT}
    }


def test_main_when_stdin_not_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """入力を使用しない（正常系）。"""
    # 準備
    copy = tmp_path / "writing-style-rules.json"
    copy.write_text(_COPY, encoding="utf-8")
    _set_stdin(monkeypatch, "not json")
    # 実行
    code = inject_style_rules.main([], copy_path=copy)
    # 検証
    assert code == 0
    output = cast("dict[str, object]", json.loads(capsys.readouterr().out))
    assert output == {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": _TEXT}
    }


def test_main_when_copy_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """コピーが無い（異常系）。"""
    # 準備
    copy = tmp_path / "missing.json"
    _set_stdin(monkeypatch, '{"hook_event_name": "SessionStart", "source": "startup"}')
    # 実行
    code = inject_style_rules.main([], copy_path=copy)
    # 検証
    assert code == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert str(copy) in captured.err


def test_main_when_plugin_root_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLAUDE_PLUGIN_ROOT のコピーを読み込む（正常系）。"""
    # 準備
    folder = tmp_path / "hooks" / "session-start"
    folder.mkdir(parents=True)
    (folder / "writing-style-rules.json").write_text(_COPY, encoding="utf-8")
    monkeypatch.setenv("CLAUDE_PLUGIN_ROOT", str(tmp_path))
    _set_stdin(monkeypatch, '{"hook_event_name": "SessionStart", "source": "startup"}')
    # 実行
    code = inject_style_rules.main([])
    # 検証
    assert code == 0
    output = cast("dict[str, object]", json.loads(capsys.readouterr().out))
    assert cast("dict[str, object]", output["hookSpecificOutput"])["additionalContext"] == _TEXT


def test_main_when_plugin_root_unset(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """スクリプトと同じフォルダのコピーを読み込む（正常系）。"""
    # 準備
    monkeypatch.delenv("CLAUDE_PLUGIN_ROOT", raising=False)
    copy = Path(inject_style_rules.__file__).with_name("writing-style-rules.json")
    expected = cast("dict[str, object]", json.loads(copy.read_text(encoding="utf-8")))["text"]
    _set_stdin(monkeypatch, '{"hook_event_name": "SessionStart", "source": "startup"}')
    # 実行
    code = inject_style_rules.main([])
    # 検証
    assert code == 0
    output = cast("dict[str, object]", json.loads(capsys.readouterr().out))
    assert cast("dict[str, object]", output["hookSpecificOutput"])["additionalContext"] == expected


def test_load_style_text(tmp_path: Path) -> None:
    """text を返却する（正常系）。"""
    # 準備
    copy = tmp_path / "writing-style-rules.json"
    copy.write_text(_COPY, encoding="utf-8")
    # 実行
    result = load_style_text(copy)
    # 検証
    assert result == _TEXT


def test_load_style_text_when_not_json(tmp_path: Path) -> None:
    """JSON でない（異常系）。"""
    # 準備
    copy = tmp_path / "writing-style-rules.json"
    copy.write_text("{", encoding="utf-8")
    # 実行・検証
    with pytest.raises(ValueError, match="Expecting"):
        load_style_text(copy)


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(
            '{"source": "convention-writing-style#style-rules-01", "text": ""}', id="empty"
        ),
        pytest.param('{"source": "convention-writing-style#style-rules-01"}', id="missing"),
    ],
)
def test_load_style_text_when_text_empty(tmp_path: Path, content: str) -> None:
    """text が空（異常系）。"""
    # 準備
    copy = tmp_path / "writing-style-rules.json"
    copy.write_text(content, encoding="utf-8")
    # 実行・検証
    with pytest.raises(ValueError, match="text が空でない文字列ではありません"):
        load_style_text(copy)
