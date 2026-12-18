"""scripts/build_style_rules.py の単体テスト。"""

from typing import TYPE_CHECKING

import pytest

from _common import load_document
from build_style_rules import find_rules_body, main, render_copy

if TYPE_CHECKING:
    from pathlib import Path

# 項目 overview と style-rules-01 を持つ規約
_SOURCE = (
    "id: convention-writing-style\n"
    "kind: rule\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 概要の本文。\n"
    "  - id: style-rules-01\n"
    "    group: 文体\n"
    "    name: 文体の 5 ルール\n"
    "    body: |-\n"
    "      全てに、次の 5 ルールを適用する。\n"
    "\n"
    "      | # | ルール |\n"
)

# 項目 style-rules-01 を持たない規約
_SOURCE_WITHOUT_ITEM = (
    "id: convention-writing-style\n"
    "kind: rule\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 概要の本文。\n"
)

# body が空文字の style-rules-01 を持つ規約
_SOURCE_WITH_EMPTY_BODY = (
    "id: convention-writing-style\n"
    "kind: rule\n"
    "items:\n"
    "  - id: style-rules-01\n"
    "    name: 文体の 5 ルール\n"
    '    body: ""\n'
)

# _SOURCE から作ったコピー
_COPY = (
    "{\n"
    '  "source": "convention-writing-style#style-rules-01",\n'
    '  "text": "全てに、次の 5 ルールを適用する。\\n\\n| # | ルール |"\n'
    "}\n"
)

# 前回のコピー
_OLD_COPY = '{\n  "source": "convention-writing-style#style-rules-01",\n  "text": "前回"\n}\n'


def _make_repo(tmp_path: Path, source: str | None, copy: str | None) -> Path:
    """規約とコピーのフォルダを持つリポジトリの直下を作り、コピーのパスを返却する。"""
    folder = tmp_path / "plugins" / "slop-check" / "hooks" / "session-start"
    folder.mkdir(parents=True)
    if source is not None:
        (tmp_path / "docs" / "rule").mkdir(parents=True)
        (tmp_path / "docs" / "rule" / "convention-writing-style.yaml").write_text(
            source, encoding="utf-8"
        )
    copy_path = folder / "writing-style-rules.json"
    if copy is not None:
        copy_path.write_text(copy, encoding="utf-8")
    return copy_path


def test_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """コピーを書き出す（正常系）。"""
    # 準備
    copy_path = _make_repo(tmp_path, _SOURCE, None)
    monkeypatch.chdir(tmp_path)
    # 実行
    code = main([])
    # 検証
    assert code == 0
    assert copy_path.read_text(encoding="utf-8") == _COPY


def test_main_when_source_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """規約が無い（異常系）。"""
    # 準備
    copy_path = _make_repo(tmp_path, None, _OLD_COPY)
    monkeypatch.chdir(tmp_path)
    # 実行
    code = main([])
    # 検証
    assert code == 2
    assert "docs/rule/convention-writing-style.yaml" in capsys.readouterr().err
    assert copy_path.read_text(encoding="utf-8") == _OLD_COPY


def test_main_when_item_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """項目が無い（異常系）。"""
    # 準備
    copy_path = _make_repo(tmp_path, _SOURCE_WITHOUT_ITEM, _OLD_COPY)
    monkeypatch.chdir(tmp_path)
    # 実行
    code = main([])
    # 検証
    assert code == 2
    err = capsys.readouterr().err
    assert "docs/rule/convention-writing-style.yaml" in err
    assert "style-rules-01" in err
    assert copy_path.read_text(encoding="utf-8") == _OLD_COPY


def test_main_when_called_with_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """生成として呼ばれる（正常系）。"""
    # 準備
    copy_path = _make_repo(tmp_path, _SOURCE, None)
    monkeypatch.chdir(tmp_path)
    # 実行
    code = main(["docs/rule/dev-branch-strategy.yaml"])
    # 検証
    assert code == 0
    assert copy_path.read_text(encoding="utf-8") == _COPY


def test_find_rules_body() -> None:
    """項目の body（正常系）。"""
    # 準備
    doc = load_document(_SOURCE)
    # 実行
    result = find_rules_body(doc)
    # 検証
    assert result == "全てに、次の 5 ルールを適用する。\n\n| # | ルール |"


@pytest.mark.parametrize(
    "source",
    [
        pytest.param(_SOURCE_WITHOUT_ITEM, id="item-missing"),
        pytest.param(_SOURCE_WITH_EMPTY_BODY, id="body-empty"),
    ],
)
def test_find_rules_body_when_item_missing(source: str) -> None:
    """項目が無い・body が空（異常系）。"""
    # 準備
    doc = load_document(source)
    # 実行
    result = find_rules_body(doc)
    # 検証
    assert result is None


def test_render_copy() -> None:
    """2 つのキーを固定の順で（正常系）。"""
    # 準備
    body = "全てに、次の 5 ルールを適用する。\n\n| # | ルール |"
    # 実行
    result = render_copy(body)
    # 検証
    assert result == _COPY
