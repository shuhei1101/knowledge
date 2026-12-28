"""scripts/_common.py の単体テスト。"""

from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import pytest
from ruamel.yaml.comments import CommentedMap

import _common
from _common import (
    CodeBlock,
    ConfigError,
    DocumentError,
    _line_col,  # pyright: ignore[reportPrivateUsage]
    code_blocks,
    fenced_positions,
    format_path,
    iter_strings,
    line_of,
    list_row_files,
    load_config,
    load_document,
    load_safe,
    read_texts,
    split_reference,
    strings,
)

if TYPE_CHECKING:
    from pathlib import Path

    from _common import DocumentRow


def test_load_document() -> None:
    """マッピングの文書を読む（正常系）。"""
    # 準備
    text = "id: a\nitems:\n  - id: x\n"
    # 実行
    doc = load_document(text)
    # 検証
    assert isinstance(doc, CommentedMap)
    assert _line_col(doc).key("items") == (1, 0)


def test_load_document_when_broken() -> None:
    """読めない YAML（異常系）。"""
    # 準備
    text = "items:\n  - id: a\n    name: [\n"
    # 実行・検証
    with pytest.raises(DocumentError) as raised:
        load_document(text)
    assert raised.value.line >= 3


def test_load_document_when_not_mapping() -> None:
    """最上位が配列（異常系）。"""
    # 準備
    text = "- a\n"
    # 実行・検証
    with pytest.raises(DocumentError, match="最上位がマッピングではありません") as raised:
        load_document(text)
    assert raised.value.line == 1


def test_load_safe_when_colon_in_flow() -> None:
    """フロー内の `:` を持つ plain scalar を読み込む（正常系）。"""
    # 実行
    result = load_safe("tags: [topic:x]\n")
    # 検証
    assert result == {"tags": ["topic:x"]}


def test_format_path() -> None:
    """キーと添字をつなぐ（正常系）。"""
    # 実行
    result = format_path(["items", 3, "body"])
    # 検証
    assert result == "items[3].body"


def test_format_path_when_empty() -> None:
    """文書全体（正常系）。"""
    # 実行
    result = format_path([])
    # 検証
    assert result == "$"


def test_iter_strings() -> None:
    """入れ子の文字列をパスと行で返す（正常系）。"""
    # 準備
    doc = load_document(
        "id: a\nrev: 1\nitems:\n  - id: x\n    body: |-\n      本文の 1 行目\n      本文の 2 行目\n"
    )
    # 実行
    result = list(iter_strings(doc))
    # 検証
    assert result == [
        (("id",), 1, "a"),
        (("items", 0, "id"), 4, "x"),
        (("items", 0, "body"), 6, "本文の 1 行目\n本文の 2 行目"),
    ]


def test_iter_strings_when_flow_scalar() -> None:
    """1 行の文字列は同じ行（正常系）。"""
    # 準備
    doc = load_document("id: a\ndescription: 説明\n")
    # 実行
    result = list(iter_strings(doc))
    # 検証
    assert result[1] == (("description",), 2, "説明")


def test_read_texts(tmp_path: Path) -> None:
    """全てのファイルを読む（正常系）。"""
    # 準備
    first = tmp_path / "c.yaml"
    second = tmp_path / "a.yaml"
    third = tmp_path / "b.yaml"
    first.write_text("シー", encoding="utf-8")
    second.write_text("エー", encoding="utf-8")
    third.write_text("ビー", encoding="utf-8")
    # 実行
    result = read_texts([first, second, third])
    # 検証
    assert list(result.items()) == [(first, "シー"), (second, "エー"), (third, "ビー")]


def test_read_texts_when_unreadable(tmp_path: Path) -> None:
    """読めないファイルは None（正常系）。"""
    # 準備
    missing = tmp_path / "missing.yaml"
    sjis = tmp_path / "sjis.yaml"
    sjis.write_bytes("規約".encode("shift_jis"))
    # 実行
    result = read_texts([missing, sjis])
    # 検証
    assert result == {missing: None, sjis: None}


def test_line_of() -> None:
    """入れ子キーの行（正常系）。"""
    # 準備
    doc = load_document(
        "id: a\nname: 文書\nitems:\n  - id: x\n    name: 一つ目\n  - id: y\n    name: 二つ目\n"
    )
    # 実行
    result = line_of(doc, ["items", 1, "name"])
    # 検証
    assert result == 7


def test_line_of_when_missing() -> None:
    """無いキーは親の行（正常系）。"""
    # 準備
    doc = load_document(
        "id: a\nname: 文書\nitems:\n  - id: x\n    name: 一つ目\n  - id: y\n    name: 二つ目\n"
    )
    # 実行
    result = line_of(doc, ["items", 1, "nope"])
    # 検証
    assert result == 6


def test_line_of_when_empty() -> None:
    """文書全体（正常系）。"""
    # 準備
    doc = load_document("id: a\nname: 文書\n")
    # 実行
    result = line_of(doc, [])
    # 検証
    assert result == 1


def test_load_config(tmp_path: Path) -> None:
    """行を読む（正常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(
        "name: knowledge\n"
        "documents:\n"
        "  - id: rule\n"
        "    paths:\n"
        "      - docs/rule/*.yaml\n"
        "    schema: schemas/rule.schema.yaml\n"
        "  - id: guide\n"
        "    paths:\n"
        "      - docs/guide/*.yaml\n"
        "    schema: schemas/guide.schema.yaml\n",
        encoding="utf-8",
    )
    # 実行
    result = load_config(tmp_path)
    # 検証
    assert len(result) == 2


def test_load_config_when_missing(tmp_path: Path) -> None:
    """ファイルが無い（異常系）。"""
    # 実行・検証
    with pytest.raises(ConfigError, match=r"project-index\.yaml がありません"):
        load_config(tmp_path)


def test_load_config_when_broken(tmp_path: Path) -> None:
    """YAML として読めない（異常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(
        "name: knowledge\ndocuments: [\n", encoding="utf-8"
    )
    # 実行・検証
    with pytest.raises(ConfigError, match=r"project-index\.yaml の \d+ 行目が読めません"):
        load_config(tmp_path)


def test_load_config_when_no_documents(tmp_path: Path) -> None:
    """documents が無い（異常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text("name: knowledge\n", encoding="utf-8")
    # 実行・検証
    with pytest.raises(ConfigError, match=r"project-index\.yaml に documents の配列がありません"):
        load_config(tmp_path)


def test_load_config_when_wrong_type(tmp_path: Path) -> None:
    """行にあるキーの型が違う（異常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(
        "name: knowledge\ndocuments:\n  - id: rule\n    paths: docs/*.yaml\n",
        encoding="utf-8",
    )
    # 実行・検証
    with pytest.raises(ConfigError, match=r"documents\[0\] の paths の型が違います"):
        load_config(tmp_path)


def test_load_config_when_wrong_item_type(tmp_path: Path) -> None:
    """配列要素の型が違う（異常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(
        "name: knowledge\n"
        "documents:\n"
        "  - id: rule\n"
        "    paths:\n"
        "      - docs/*.yaml\n"
        "    validators:\n"
        "      - 1\n",
        encoding="utf-8",
    )
    # 実行・検証
    with pytest.raises(ConfigError, match=r"documents\[0\] の validators の型が違います"):
        load_config(tmp_path)


def test_list_row_files(tmp_path: Path) -> None:
    """行のパターンで引く（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "b.yaml").write_text("id: b\n", encoding="utf-8")
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    (tmp_path / "docs" / "rule" / "index.yaml").write_text("items: []\n", encoding="utf-8")
    row: DocumentRow = {"id": "rule", "paths": ["docs/rule/*.yaml"], "exclude": ["index.yaml"]}
    # 実行
    result = list_row_files(tmp_path, row)
    # 検証
    assert result == [PurePosixPath("docs/rule/a.yaml"), PurePosixPath("docs/rule/b.yaml")]


def test_list_row_files_when_disabled(tmp_path: Path) -> None:
    """無効な行（正常系）。"""
    # 準備
    (tmp_path / "docs" / "guide").mkdir(parents=True)
    (tmp_path / "docs" / "guide" / "g.yaml").write_text("id: g\n", encoding="utf-8")
    row: DocumentRow = {"id": "guide", "paths": ["docs/guide/*.yaml"], "enabled": False}
    # 実行
    result = list_row_files(tmp_path, row)
    # 検証
    assert result == []


def test_strings() -> None:
    """文字列のみを返す（正常系）。"""
    # 実行
    result = strings(["a", 1, "b"])
    # 検証
    assert result == ["a", "b"]


def test_strings_when_not_list() -> None:
    """配列でない値（正常系）。"""
    # 実行
    result = strings("a")
    # 検証
    assert result == []


def test_code_blocks() -> None:
    """バッククォートの囲み（正常系）。"""
    # 準備
    lines = ["```mermaid", "flowchart TD", "```"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=2, info="mermaid")]


def test_code_blocks_when_tilde() -> None:
    """チルダの囲み（正常系）。"""
    # 準備
    lines = ["~~~yaml", "a: 1", "~~~"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=2, info="yaml")]


def test_code_blocks_when_longer_fence() -> None:
    """長い囲み内の短いマーカー（正常系）。"""
    # 準備
    lines = ["````", "```yaml", "```", "````"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=3, info="")]


def test_code_blocks_when_closing_has_info() -> None:
    """情報文字列を持つ行では閉じない（正常系）。"""
    # 準備
    lines = ["```", "```yaml", "```"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=2, info="")]


def test_code_blocks_when_other_mark() -> None:
    """開きと違う文字では閉じない（正常系）。"""
    # 準備
    lines = ["~~~", "```", "~~~"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=2, info="")]


def test_code_blocks_when_indented() -> None:
    """字下げ 4 文字は囲みにしない（正常系）。"""
    # 準備
    lines = ["    ```", "a"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == []


def test_code_blocks_when_unclosed() -> None:
    """閉じの無い囲み（正常系）。"""
    # 準備
    lines = ["```", "a"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == [CodeBlock(start=0, end=None, info="")]


def test_code_blocks_when_backtick_in_info() -> None:
    """情報文字列にバッククォートを持つ行は開きにしない（正常系）。"""
    # 準備
    lines = ["```a`b"]
    # 実行
    result = code_blocks(lines)
    # 検証
    assert result == []


def test_fenced_positions() -> None:
    """囲み行の位置（正常系）。"""
    # 準備
    lines = ["a", "```", "b", "```", "c"]
    # 実行
    result = fenced_positions(lines)
    # 検証
    assert result == frozenset({1, 2, 3})


def test_fenced_positions_when_unclosed() -> None:
    """閉じの無い囲みは末尾まで（正常系）。"""
    # 準備
    lines = ["a", "~~~", "b"]
    # 実行
    result = fenced_positions(lines)
    # 検証
    assert result == frozenset({1, 2})


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        pytest.param("dev-docs/guide-setup-install", ("dev-docs", "guide-setup-install"), id="doc"),
        pytest.param("dev-docs/", ("dev-docs", ""), id="empty-doc"),
        pytest.param("/a", ("", "a"), id="empty-source"),
        pytest.param("dev-docs/a/b", ("dev-docs", "a/b"), id="nested"),
    ],
)
def test_split_reference(target: str, expected: tuple[str, str]) -> None:
    """配信元と文書に分ける（正常系）。"""
    # 実行
    result = split_reference(target)
    # 検証
    assert result == expected


def test_split_reference_when_same_source() -> None:
    """同じ配信元への参照（正常系）。"""
    # 実行
    result = split_reference("dev-yaml")
    # 検証
    assert result is None


def test_load_source_name(tmp_path: Path) -> None:
    """名前を読み込む（正常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text("name: knowledge\n", encoding="utf-8")
    # 実行
    result = _common.load_source_name(tmp_path)
    # 検証
    assert result == "knowledge"


def test_load_source_name_when_no_name(tmp_path: Path) -> None:
    """名前が無い（正常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text("documents: []\n", encoding="utf-8")
    # 実行
    result = _common.load_source_name(tmp_path)
    # 検証
    assert result is None


def test_load_source_name_when_missing(tmp_path: Path) -> None:
    """project-index.yaml が無い（異常系）。"""
    # 実行・検証
    with pytest.raises(ConfigError, match=r"project-index\.yaml がありません"):
        _common.load_source_name(tmp_path)


def test_load_source_name_when_broken(tmp_path: Path) -> None:
    """YAML として読み込めない（異常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text("name: [\n", encoding="utf-8")
    # 実行・検証
    with pytest.raises(ConfigError, match=r"project-index\.yaml の \d+ 行目が読めません"):
        _common.load_source_name(tmp_path)
