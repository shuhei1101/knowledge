"""scripts/knowledge_checks.py の単体テスト。"""

import json
import os
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

import pytest
from ruamel.yaml import YAMLError

import knowledge_checks
from _common import MDMARK_REF, load_config, load_document
from _lint import (
    DEFAULT_LINT_DIR,
    LintFinding,
    LintOutputError,
    LintSource,
    MdmarkCheckError,
)
from _process import Deadline, LimitExceededError, start_deadline
from _settings import Limit, SettingsError
from knowledge_checks import (
    INDEX_CACHE_VERSION,
    build_id_index,
    build_name_index,
    check_alias_duplicates,
    check_aliases,
    check_document,
    check_duplicate_ids,
    check_references,
    extract_index_entry,
    index_cache_path,
    list_index_sources,
    load_index_cache,
    load_index_data,
    normalize_name,
    read_index_entries,
    remove_stale_index_caches,
    save_index_cache,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from _common import DocumentRow
    from knowledge_checks import IndexEntry, InputDocument

# 時間切れにならない、処理全体の期限
_DEADLINE = start_deadline(Limit(key="timeouts.test.limit_sec", sec=3600.0))

# 誤りの無い規約の文書
_VALID_DOC = (
    "id: self\n"
    "kind: rule\n"
    "name: 文書\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 本文\n"
)

# documents[] が空の project-index.yaml
_EMPTY_CONFIG = 'version: "3"\nname: knowledge\ndocuments: []\n'

# docs/rule/*.yaml の行のみが alias_type を持つ project-index.yaml
_ALIAS_CONFIG = (
    'version: "3"\n'
    "name: knowledge\n"
    "documents:\n"
    "  - id: rule\n"
    "    paths: [docs/rule/*.yaml]\n"
    "    alias_type: doc\n"
    "  - id: word-list\n"
    "    paths: [docs/word-list/*.yaml]\n"
)


def _document(body: str, kind: str = "rule") -> InputDocument:
    """まとめて受け取った文書 1 件を作る。"""
    return knowledge_checks.InputDocument(kind=kind, body=body)


def _violation(index: int, rule: str) -> dict[str, str | int]:
    """位置と内容のみが違う違反を作る。"""
    return {"index": index, "path": "items[0].body", "rule": rule, "fix": "f"}


def _no_violations(*_args: object) -> list[dict[str, str | int]]:
    """違反を返さない検査の差し替え。"""
    return []


def test_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stdin_factory: Callable[[str], None],
) -> None:
    """違反の無い文書（正常系）。"""
    # 準備
    monkeypatch.chdir(tmp_path)
    received: list[tuple[object, ...]] = []

    def _record(*args: object) -> list[dict[str, str | int]]:
        received.append(args)
        return []

    monkeypatch.setattr(knowledge_checks, "check_documents", _record)
    stdin_factory('[{"id": "a", "kind": "rule", "body": "id: a\\n"}]')
    # 実行
    code = knowledge_checks.main(["--lint-dir", str(tmp_path / "lint")])
    # 検証
    assert code == 0
    assert json.loads(capsys.readouterr().out) == []
    assert [args[:3] for args in received] == [
        ([_document("id: a\n")], tmp_path, tmp_path / "lint")
    ]
    assert isinstance(received[0][3], Deadline)


def test_main_when_violations(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stdin_factory: Callable[[str], None],
) -> None:
    """違反を JSON で出す（正常系）。"""

    # 準備
    def _found(*_args: object) -> list[dict[str, str | int]]:
        return [_violation(0, "3 行目: 重複")]

    monkeypatch.setattr(knowledge_checks, "check_documents", _found)
    stdin_factory('[{"id": "a", "kind": "rule", "body": "id: a\\n"}]')
    # 実行
    code = knowledge_checks.main([])
    # 検証
    out = capsys.readouterr().out
    assert code == 0
    assert json.loads(out) == [
        {"index": 0, "path": "items[0].body", "rule": "3 行目: 重複", "fix": "f"}
    ]
    assert "行目: 重複" in out


def test_main_when_stdin_invalid(
    capsys: pytest.CaptureFixture[str], stdin_factory: Callable[[str], None]
) -> None:
    """標準入力が配列でない（正常系）。"""
    # 準備
    stdin_factory(_VALID_DOC)
    # 実行
    code = knowledge_checks.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "Traceback" in captured.err


def test_main_when_unexpected_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stdin_factory: Callable[[str], None],
) -> None:
    """想定していない例外（正常系）。"""

    # 準備
    def _raise(*_args: object) -> list[object]:
        message = "想定していない例外"
        raise RuntimeError(message)

    monkeypatch.setattr(knowledge_checks, "check_documents", _raise)
    stdin_factory("[]")
    # 実行
    code = knowledge_checks.main([])
    # 検証
    assert code == 1
    assert "Traceback" in capsys.readouterr().err


def test_main_when_settings_invalid(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stdin_factory: Callable[[str], None],
) -> None:
    """設定を読み込めない（正常系）。"""
    # 準備

    def _invalid(*_args: object) -> dict[str, Limit]:
        message = (
            "settings.local.yaml: timeouts.write_check.limit_sec: 0 より大きい数ではありません（0）"
        )
        raise SettingsError(message)

    monkeypatch.setattr(knowledge_checks, "load_limits", _invalid)
    monkeypatch.setattr(knowledge_checks, "check_documents", _fail)
    stdin_factory('[{"id": "a", "kind": "rule", "body": "id: a\\n"}]')
    # 実行
    code = knowledge_checks.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert captured.err.splitlines() == [
        "settings.local.yaml: timeouts.write_check.limit_sec: 0 より大きい数ではありません（0）"
    ]


def test_read_documents() -> None:
    """kind と body を配列の順に取り出す（正常系）。"""
    # 準備
    text = (
        '[{"id": "b", "kind": "rule", "body": "id: b\\n"},'
        ' {"id": "a", "kind": "guide", "body": "id: a\\n"}]'
    )
    # 実行
    result = knowledge_checks.read_documents(text)
    # 検証
    assert result == [_document("id: b\n"), _document("id: a\n", "guide")]


def test_read_documents_when_not_array() -> None:
    """配列でない JSON（異常系）。"""
    # 実行・検証
    with pytest.raises(ValueError, match="JSON 配列"):
        knowledge_checks.read_documents('{"body": "id: a"}')


def test_read_documents_when_body_missing() -> None:
    """body の無い要素（異常系）。"""
    # 実行・検証
    with pytest.raises(ValueError, match="1 番目"):
        knowledge_checks.read_documents(
            '[{"id": "a", "kind": "rule", "body": "id: a"}, {"id": "b", "kind": "rule"}]'
        )


def test_read_documents_when_kind_missing() -> None:
    """kind の無い要素（異常系）。"""
    # 実行・検証
    with pytest.raises(ValueError, match="0 番目"):
        knowledge_checks.read_documents('[{"body": "id: a"}]')


def test_check_documents(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """違反を文書の位置と検査の順に並べる（正常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(_EMPTY_CONFIG, encoding="utf-8")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    duplicated = "id: b\nitems:\n  - id: x\n  - id: x\n"
    received: list[Path] = []

    def _markdown(
        _texts: Sequence[str], lint: Path, _deadline: Deadline
    ) -> list[dict[str, str | int]]:
        received.append(lint)
        return [_violation(1, "markdown"), _violation(0, "markdown")]

    def _yaml(_texts: Sequence[str], lint: Path) -> list[dict[str, str | int]]:
        received.append(lint)
        return [_violation(1, "yaml"), _violation(0, "yaml")]

    def _map(_texts: Sequence[str], _deadline: Deadline) -> list[dict[str, str | int]]:
        return [_violation(0, "map")]

    monkeypatch.setattr(knowledge_checks, "check_markdown_lints", _markdown)
    monkeypatch.setattr(knowledge_checks, "check_yamllint", _yaml)
    monkeypatch.setattr(knowledge_checks, "check_map", _map)
    # 実行
    result = knowledge_checks.check_documents(
        [_document(_VALID_DOC), _document(duplicated)], tmp_path, tmp_path / "lint", _DEADLINE
    )
    # 検証
    assert [violation["index"] for violation in result] == [0, 0, 0, 1, 1, 1]
    assert [violation["rule"] for violation in result[:3]] == ["markdown", "yaml", "map"]
    assert result[3]["path"] == "items[1].id"
    assert [violation["rule"] for violation in result[4:]] == ["markdown", "yaml"]
    assert received == [tmp_path / "lint", tmp_path / "lint"]


def test_check_documents_when_index_shared(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """索引を 1 回のみ作る（正常系）。"""
    # 準備
    calls: list[Path] = []

    def _build(root: Path, _documents: Sequence[InputDocument]) -> object:
        calls.append(root)
        return knowledge_checks.DocumentIndexes(ids={}, names={})

    monkeypatch.setattr(knowledge_checks, "build_indexes", _build)
    monkeypatch.setattr(knowledge_checks, "check_markdown_lints", _no_violations)
    monkeypatch.setattr(knowledge_checks, "check_yamllint", _no_violations)
    monkeypatch.setattr(knowledge_checks, "check_map", _no_violations)
    # 実行
    result = knowledge_checks.check_documents(
        [_document(_VALID_DOC), _document(_VALID_DOC), _document(_VALID_DOC)],
        tmp_path,
        tmp_path / "lint",
        _DEADLINE,
    )
    # 検証
    assert result == []
    assert calls == [tmp_path]


def test_check_documents_when_config_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """project-index.yaml が無い（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setattr(knowledge_checks, "check_markdown_lints", _no_violations)
    monkeypatch.setattr(knowledge_checks, "check_yamllint", _no_violations)
    monkeypatch.setattr(knowledge_checks, "check_map", _no_violations)
    # 実行
    result = knowledge_checks.check_documents(
        [_document(_VALID_DOC), _document("items: [\n"), _document(_VALID_DOC)],
        tmp_path,
        tmp_path / "lint",
        _DEADLINE,
    )
    # 検証
    assert [violation["index"] for violation in result] == [0, 1, 2]
    assert [violation["path"] for violation in result] == ["$", "$", "$"]
    assert "project-index.yaml" in result[0]["rule"]
    assert "YAML として読めません" in result[1]["rule"]
    assert "project-index.yaml" in result[2]["rule"]


def test_check_documents_when_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """文書が無い（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks, "build_indexes", _fail)
    # 実行
    result = knowledge_checks.check_documents([], tmp_path, tmp_path / "lint", _DEADLINE)
    # 検証
    assert result == []


def test_build_indexes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """2 つの索引を作る（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "project-index.yaml").write_text(_ALIAS_CONFIG, encoding="utf-8")
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text(
        "id: a\nname: Alpha\nitems:\n  - id: x\n", encoding="utf-8"
    )
    # 実行
    result = knowledge_checks.build_indexes(tmp_path, [])
    # 検証
    assert result.ids == {"a": frozenset({"x"})}
    assert result.names == {"alpha": [("a", "name")]}
    assert result.config_violations == ()


def test_build_indexes_when_config_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """project-index.yaml が無い（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    # 実行
    result = knowledge_checks.build_indexes(tmp_path, [_document("id: b\naliases:\n  - ベータ\n")])
    # 検証
    assert result.ids == {"a": frozenset(), "b": frozenset()}
    assert result.names is None
    assert len(result.config_violations) == 1
    assert result.config_violations[0]["path"] == "$"
    assert "project-index.yaml" in result.config_violations[0]["rule"]
    assert "aliases の衝突を検査できません" in result.config_violations[0]["rule"]


def test_build_indexes_when_documents_replace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """同じ ID の文書を受け取った内容に置き換える（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "project-index.yaml").write_text(_ALIAS_CONFIG, encoding="utf-8")
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text(
        "id: a\naliases:\n  - アルファ\nitems:\n  - id: x\n", encoding="utf-8"
    )
    documents = [_document("id: a\naliases:\n  - ベータ\nitems:\n  - id: y\n")]
    # 実行
    result = knowledge_checks.build_indexes(tmp_path, documents)
    # 検証
    assert result.ids == {"a": frozenset({"y"})}
    assert result.names == {"ベータ": [("a", "aliases")]}


def test_build_indexes_when_documents_new(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """配信元に無い文書を索引に加える（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "project-index.yaml").write_text(_ALIAS_CONFIG, encoding="utf-8")
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text(
        "id: a\naliases:\n  - アルファ\n", encoding="utf-8"
    )
    documents = [_document("id: b\naliases:\n  - ' ｱﾙﾌｧ '\nitems:\n  - id: x\n")]
    # 実行
    result = knowledge_checks.build_indexes(tmp_path, documents)
    # 検証
    assert result.ids == {"a": frozenset(), "b": frozenset({"x"})}
    assert result.names == {"アルファ": [("a", "aliases"), ("b", "aliases")]}


def test_build_indexes_when_documents_not_cached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """受け取った内容をキャッシュに書き込まない（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "project-index.yaml").write_text(_ALIAS_CONFIG, encoding="utf-8")
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text(
        "id: a\naliases:\n  - アルファ\nitems:\n  - id: x\n", encoding="utf-8"
    )
    documents = [_document("id: a\naliases:\n  - ベータ\nitems:\n  - id: y\n")]
    knowledge_checks.build_indexes(tmp_path, documents)
    # 実行
    result = knowledge_checks.build_indexes(tmp_path, [])
    # 検証
    assert result.ids == {"a": frozenset({"x"})}
    assert result.names == {"アルファ": [("a", "aliases")]}


def test_extract_input_values() -> None:
    """alias_type を持つ種類の文書のみ名前を取り出す（正常系）。"""
    # 準備
    rows: list[DocumentRow] = [{"id": "rule", "alias_type": "doc"}, {"id": "word-list"}]
    documents = [
        _document("id: a\nname: Alpha\nitems:\n  - id: x\n"),
        _document("id: w\nname: 単語表\n", "word-list"),
    ]
    # 実行
    result = knowledge_checks.extract_input_values(documents, rows)
    # 検証
    assert result == {
        "a": {
            "id": "a",
            "item_ids": ["x"],
            "names_key": "$",
            "names": [("a", "name", "Alpha")],
        },
        "w": {"id": "w", "item_ids": [], "names_key": None, "names": []},
    }


def test_extract_input_values_when_unreadable() -> None:
    """索引に使用できない文書を飛ばす（正常系）。"""
    # 準備
    documents = [
        _document("items: [\n"),
        _document("- a\n"),
        _document("name: 名前のみ\n"),
        _document("id: b\n"),
    ]
    # 実行
    result = knowledge_checks.extract_input_values(documents, [])
    # 検証
    assert list(result) == ["b"]


def test_extract_input_values_when_no_rows() -> None:
    """行が無い（正常系）。"""
    # 準備
    documents = [_document("id: a\nname: Alpha\n")]
    # 実行
    result = knowledge_checks.extract_input_values(documents, [])
    # 検証
    assert result == {"a": {"id": "a", "item_ids": [], "names_key": None, "names": []}}


def test_check_document() -> None:
    """違反を検査の順に並べる（正常系）。"""
    # 準備
    text = (
        "id: self\n"
        "items:\n"
        "  - id: x\n"
        "    body: 本文\n"
        "  - id: x\n"
        "    body: 本文\n"
        "  - id: y\n"
        "    body: '[B](id:missing)'\n"
        "related:\n"
        "  - to: missing\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    indexes = knowledge_checks.DocumentIndexes(ids={"a": frozenset()}, names={})
    # 実行
    result = check_document(text, indexes)
    # 検証
    assert [v["path"] for v in result] == [
        "items[1].id",
        "items[2].body",
        "related[0].to",
    ]


def test_check_document_when_word_list() -> None:
    """対応表にある examples の違反をつなぐ（正常系）。"""
    # 準備
    text = (
        "id: self\n"
        "kind: word-list\n"
        "entries:\n"
        "  - id: naosu\n"
        "    ng: 直す\n"
        "    ok: [修正]\n"
        "    examples:\n"
        "      hit: [修正した]\n"
        "      pass: []\n"
    )
    # 実行
    result = check_document(text, knowledge_checks.DocumentIndexes(ids={}, names={}))
    # 検証
    assert [violation["path"] for violation in result] == ["entries[0].examples.hit[0]"]


def test_check_document_when_aliases_collide() -> None:
    """aliases 衝突の違反を参照の後に並べる（正常系）。"""
    # 準備
    text = "id: b\naliases:\n  - アルファ\nitems:\n  - id: x\n    body: '[B](id:missing)'\n"
    indexes = knowledge_checks.DocumentIndexes(
        ids={"a": frozenset()}, names={"アルファ": [("a", "aliases")]}
    )
    # 実行
    result = check_document(text, indexes)
    # 検証
    assert [violation["path"] for violation in result] == ["items[0].body", "aliases[0]"]


def test_check_document_when_config_missing() -> None:
    """project-index.yaml を読み込めない（正常系）。"""
    # 準備
    text = (
        "id: b\naliases:\n  - アルファ\n  - ｱﾙﾌｧ\nitems:\n  - id: x\n    body: '[B](id:missing)'\n"
    )
    indexes = knowledge_checks.DocumentIndexes(
        ids={},
        names=None,
        config_violations=({"path": "$", "rule": "1 行目: 無い", "fix": "置く"},),
    )
    # 実行
    result = check_document(text, indexes)
    # 検証
    assert [violation["path"] for violation in result] == ["items[0].body", "$", "aliases[1]"]


def test_check_document_when_broken() -> None:
    """読み込めない YAML（正常系）。"""
    # 準備
    indexes = knowledge_checks.DocumentIndexes(
        ids={},
        names=None,
        config_violations=({"path": "$", "rule": "1 行目: 無い", "fix": "置く"},),
    )
    # 実行
    result = check_document("items:\n  - id: a\n    name: [\n", indexes)
    # 検証
    assert len(result) == 1
    assert result[0]["path"] == "$"
    assert "行目: YAML として読めません" in result[0]["rule"]


def _entry(
    entry_id: str | None,
    item_ids: list[str],
    names_key: str | None,
    names: list[tuple[str, str, str]],
) -> IndexEntry:
    """更新時刻・サイズを 0 にした索引の元になる値を作る。"""
    return {
        "mtime_ns": 0,
        "size": 0,
        "id": entry_id,
        "item_ids": item_ids,
        "names_key": names_key,
        "names": names,
    }


def test_build_id_index() -> None:
    """docs にある文書と項目の ID を集める（正常系）。"""
    # 準備
    entries = {
        PurePosixPath("docs/rule/a.yaml"): _entry("a", ["x", "y"], None, []),
        PurePosixPath("docs/guide/b.yaml"): _entry("b", [], None, []),
        PurePosixPath("skills/c.yaml"): _entry("c", [], None, []),
    }
    # 実行
    result = build_id_index(entries)
    # 検証
    assert result == {"a": frozenset({"x", "y"}), "b": frozenset()}


def test_build_id_index_when_no_id() -> None:
    """id の無い値を飛ばす（正常系）。"""
    # 準備
    entries = {
        PurePosixPath("docs/rule/a.yaml"): _entry("a", [], None, []),
        PurePosixPath("docs/rule/c.yaml"): _entry(None, [], None, []),
    }
    # 実行
    result = build_id_index(entries)
    # 検証
    assert result == {"a": frozenset()}


def test_normalize_name() -> None:
    """全角・前後の空白・大文字（正常系）。"""
    # 実行
    result = normalize_name(" ＡＬＰＨＡ 規約 ")
    # 検証
    assert result == "alpha 規約"


def test_build_name_index() -> None:
    """名前の取り方を持つファイルの名前のみを集める（正常系）。"""
    # 準備
    sources = {
        PurePosixPath("docs/rule/a.yaml"): "$",
        PurePosixPath("docs/word-list/w.yaml"): None,
    }
    entries = {
        PurePosixPath("docs/rule/a.yaml"): _entry(
            "a", [], "$", [("a", "name", "Alpha"), ("a", "aliases", "アルファ")]
        ),
        PurePosixPath("docs/word-list/w.yaml"): _entry("w", [], None, []),
    }
    # 実行
    result = build_name_index(entries, sources)
    # 検証
    assert result == {"alpha": [("a", "name")], "アルファ": [("a", "aliases")]}


def test_build_name_index_when_shared() -> None:
    """同じ名前の相手を全て並べる（正常系）。"""
    # 準備
    sources = {PurePosixPath("docs/rule/a.yaml"): "$", PurePosixPath("docs/rule/b.yaml"): "$"}
    entries = {
        PurePosixPath("docs/rule/a.yaml"): _entry("a", [], "$", [("a", "name", "Alpha")]),
        PurePosixPath("docs/rule/b.yaml"): _entry("b", [], "$", [("b", "aliases", " ＡＬＰＨＡ ")]),
    }
    # 実行
    result = build_name_index(entries, sources)
    # 検証
    assert result == {"alpha": [("a", "name"), ("b", "aliases")]}


def test_build_name_index_when_key_differs() -> None:
    """取り方の違う値を飛ばす（正常系）。"""
    # 準備
    sources = {PurePosixPath("docs/terms.yaml"): "terms"}
    entries = {
        PurePosixPath("docs/terms.yaml"): _entry("terms", [], "$", [("terms", "name", "用語集")])
    }
    # 実行
    result = build_name_index(entries, sources)
    # 検証
    assert result == {}


# alias_type を持つ行（docs/rule・docs/terms.yaml・skills）と持たない行（docs/word-list）の project-index.yaml
_SOURCES_CONFIG = (
    'version: "3"\n'
    "name: knowledge\n"
    "documents:\n"
    "  - id: rule\n"
    "    paths: [docs/rule/*.yaml]\n"
    "    alias_type: doc\n"
    "  - id: terms\n"
    "    paths: [docs/terms.yaml]\n"
    "    schema: schemas/terms.schema.yaml\n"
    "    records: terms\n"
    "    alias_type: term\n"
    "  - id: word-list\n"
    "    paths: [docs/word-list/*.yaml]\n"
    "  - id: skill\n"
    "    paths: [skills/*.yaml]\n"
    "    alias_type: skill\n"
)


def test_list_index_sources(tmp_path: Path) -> None:
    """docs の全ファイルと alias_type を持つ行のファイル（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "word-list").mkdir(parents=True)
    (tmp_path / "skills").mkdir()
    (tmp_path / "project-index.yaml").write_text(_SOURCES_CONFIG, encoding="utf-8")
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    (tmp_path / "docs" / "terms.yaml").write_text("id: terms\n", encoding="utf-8")
    (tmp_path / "docs" / "word-list" / "w.yaml").write_text("id: w\n", encoding="utf-8")
    (tmp_path / "skills" / "s.yaml").write_text("id: s\n", encoding="utf-8")
    rows = load_config(tmp_path)
    # 実行
    result = list_index_sources(tmp_path, rows)
    # 検証
    assert list(result.items()) == [
        (PurePosixPath("docs/rule/a.yaml"), "$"),
        (PurePosixPath("docs/terms.yaml"), "terms"),
        (PurePosixPath("docs/word-list/w.yaml"), None),
        (PurePosixPath("skills/s.yaml"), "$"),
    ]


def test_list_index_sources_when_no_rows(tmp_path: Path) -> None:
    """行が無い（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    # 実行
    result = list_index_sources(tmp_path, [])
    # 検証
    assert result == {PurePosixPath("docs/rule/a.yaml"): None}


def test_index_cache_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """XDG_CACHE_HOME の下に配信元ごとのファイル（正常系）。"""
    # 準備
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    (tmp_path / "r1").mkdir()
    (tmp_path / "r2").mkdir()
    # 実行
    first = index_cache_path(tmp_path / "r1")
    again = index_cache_path(tmp_path / "r1")
    other = index_cache_path(tmp_path / "r2")
    # 検証
    assert first.parent == tmp_path / "cache" / "knowledge-checks"
    assert first.suffix == ".json"
    assert other.parent == tmp_path / "cache" / "knowledge-checks"
    assert other.suffix == ".json"
    assert first == again
    assert first != other


def test_index_cache_path_when_xdg_unset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """XDG_CACHE_HOME が無い（正常系）。"""
    # 準備
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    # 実行
    result = index_cache_path(tmp_path / "r1")
    # 検証
    assert result.parent == tmp_path / ".cache" / "knowledge-checks"
    assert result.suffix == ".json"


# 索引の元ファイル a.yaml・b.yaml（名前を取り出さない）
_AB_SOURCES = {
    PurePosixPath("docs/rule/a.yaml"): None,
    PurePosixPath("docs/rule/b.yaml"): None,
}


def _write_ab(root: Path) -> None:
    """docs/rule/a.yaml（項目 x）と docs/rule/b.yaml を書き込む。"""
    (root / "docs" / "rule").mkdir(parents=True)
    (root / "docs" / "rule" / "a.yaml").write_text("id: a\nitems:\n  - id: x\n", encoding="utf-8")
    (root / "docs" / "rule" / "b.yaml").write_text("id: b\n", encoding="utf-8")


def test_read_index_entries(tmp_path: Path) -> None:
    """キャッシュが無い（正常系）。"""
    # 準備
    _write_ab(tmp_path)
    cache = tmp_path / "cache" / "x.json"
    # 実行
    result = read_index_entries(tmp_path, _AB_SOURCES, cache=cache)
    # 検証
    assert list(result) == [PurePosixPath("docs/rule/a.yaml"), PurePosixPath("docs/rule/b.yaml")]
    assert result[PurePosixPath("docs/rule/a.yaml")]["id"] == "a"
    assert result[PurePosixPath("docs/rule/a.yaml")]["item_ids"] == ["x"]
    assert result[PurePosixPath("docs/rule/b.yaml")]["id"] == "b"
    assert len(json.loads(cache.read_text(encoding="utf-8"))["files"]) == 2


def test_read_index_entries_when_cached(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """変わっていないファイルを読み込まない（正常系）。"""
    # 準備
    _write_ab(tmp_path)
    cache = tmp_path / "cache" / "x.json"
    first = read_index_entries(tmp_path, _AB_SOURCES, cache=cache)

    def _fail(text: str) -> object:
        raise AssertionError(text)

    monkeypatch.setattr(knowledge_checks, "load_index_data", _fail)
    # 実行
    result = read_index_entries(tmp_path, _AB_SOURCES, cache=cache)
    # 検証
    assert result == first


def test_read_index_entries_when_changed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """変わったファイルのみを再読み込みする（正常系）。"""
    # 準備
    _write_ab(tmp_path)
    cache = tmp_path / "cache" / "x.json"
    read_index_entries(tmp_path, _AB_SOURCES, cache=cache)
    changed = tmp_path / "docs" / "rule" / "a.yaml"
    changed.write_text("id: a\nitems:\n  - id: y\n", encoding="utf-8")
    os.utime(changed, ns=(1_000_000_000, 1_000_000_000))
    calls: list[str] = []
    load = knowledge_checks.load_index_data

    def _spy(text: str) -> object:
        calls.append(text)
        return load(text)

    monkeypatch.setattr(knowledge_checks, "load_index_data", _spy)
    # 実行
    result = read_index_entries(tmp_path, _AB_SOURCES, cache=cache)
    # 検証
    assert result[PurePosixPath("docs/rule/a.yaml")]["item_ids"] == ["y"]
    assert len(calls) == 1


def test_read_index_entries_when_names_key_changed(tmp_path: Path) -> None:
    """名前の取り方が変わったファイルを再読み込みする（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\nname: Alpha\n", encoding="utf-8")
    cache = tmp_path / "cache" / "x.json"
    read_index_entries(tmp_path, {PurePosixPath("docs/rule/a.yaml"): None}, cache=cache)
    # 実行
    result = read_index_entries(tmp_path, {PurePosixPath("docs/rule/a.yaml"): "$"}, cache=cache)
    # 検証
    assert result[PurePosixPath("docs/rule/a.yaml")]["names"] == [("a", "name", "Alpha")]


def test_read_index_entries_when_deleted(tmp_path: Path) -> None:
    """無くなったファイルをキャッシュから除く（正常系）。"""
    # 準備
    _write_ab(tmp_path)
    cache = tmp_path / "cache" / "x.json"
    read_index_entries(tmp_path, _AB_SOURCES, cache=cache)
    (tmp_path / "docs" / "rule" / "b.yaml").unlink()
    # 実行
    result = read_index_entries(tmp_path, {PurePosixPath("docs/rule/a.yaml"): None}, cache=cache)
    # 検証
    assert list(result) == [PurePosixPath("docs/rule/a.yaml")]
    assert list(json.loads(cache.read_text(encoding="utf-8"))["files"]) == ["docs/rule/a.yaml"]


def test_read_index_entries_when_broken(tmp_path: Path) -> None:
    """YAML として読み込めないファイル（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "c.yaml").write_text("items: [\n", encoding="utf-8")
    cache = tmp_path / "cache" / "x.json"
    # 実行
    result = read_index_entries(tmp_path, {PurePosixPath("docs/rule/c.yaml"): None}, cache=cache)
    # 検証
    entry = result[PurePosixPath("docs/rule/c.yaml")]
    assert entry["id"] is None
    assert entry["item_ids"] == []
    assert entry["names"] == []
    assert list(json.loads(cache.read_text(encoding="utf-8"))["files"]) == ["docs/rule/c.yaml"]


def test_read_index_entries_without_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """キャッシュを使用しない（正常系）。"""
    # 準備
    _write_ab(tmp_path)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    # 実行
    result = read_index_entries(tmp_path, _AB_SOURCES, cache=None)
    # 検証
    assert list(result) == [PurePosixPath("docs/rule/a.yaml"), PurePosixPath("docs/rule/b.yaml")]
    assert not (tmp_path / "xdg").exists()


def test_read_index_entries_when_colon_in_flow(tmp_path: Path) -> None:
    """C の実装で読み込めない書式の文書（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "d.yaml").write_text("id: d\ntags: [topic:x]\n", encoding="utf-8")
    cache = tmp_path / "cache" / "x.json"
    # 実行
    result = read_index_entries(tmp_path, {PurePosixPath("docs/rule/d.yaml"): None}, cache=cache)
    # 検証
    assert result[PurePosixPath("docs/rule/d.yaml")]["id"] == "d"


def test_extract_index_entry(tmp_path: Path) -> None:
    """索引の値に更新時刻とサイズを加える（正常系）。"""
    # 準備
    (tmp_path / "a.yaml").write_text("id: a\n", encoding="utf-8")
    stat = (tmp_path / "a.yaml").stat()
    data = {"id": "a", "name": "Alpha", "items": [{"id": "x"}]}
    # 実行
    result = extract_index_entry(data, "$", stat)
    # 検証
    assert result == {
        "mtime_ns": stat.st_mtime_ns,
        "size": stat.st_size,
        "id": "a",
        "item_ids": ["x"],
        "names_key": "$",
        "names": [("a", "name", "Alpha")],
    }


def test_extract_index_values() -> None:
    """文書そのものの名前（正常系）。"""
    # 準備
    data = {
        "id": "a",
        "name": "Alpha",
        "aliases": ["アルファ", 1],
        "items": [{"id": "x"}, {"name": "no-id"}, {"id": "y"}],
    }
    # 実行
    result = knowledge_checks.extract_index_values(data, "$")
    # 検証
    assert result == {
        "id": "a",
        "item_ids": ["x", "y"],
        "names_key": "$",
        "names": [("a", "name", "Alpha"), ("a", "aliases", "アルファ")],
    }


def test_extract_index_values_when_records() -> None:
    """records 要素の名前（正常系）。"""
    # 準備
    data = {
        "id": "terms",
        "name": "用語集",
        "terms": [
            {"id": "ai-slop", "name": "AI slop", "aliases": ["AI らしい単語"]},
            {"name": "名前のみ"},
        ],
    }
    # 実行
    result = knowledge_checks.extract_index_values(data, "terms")
    # 検証
    assert result["names"] == [
        ("ai-slop", "name", "AI slop"),
        ("ai-slop", "aliases", "AI らしい単語"),
    ]


def test_extract_index_values_when_not_mapping() -> None:
    """マッピングでない値（正常系）。"""
    # 実行
    result = knowledge_checks.extract_index_values(None, "$")
    # 検証
    assert result["id"] is None
    assert result["item_ids"] == []
    assert result["names"] == []


def test_extract_index_values_without_names_key() -> None:
    """名前を取り出さない（正常系）。"""
    # 準備
    data = {"id": "a", "name": "Alpha", "items": [{"id": "x"}]}
    # 実行
    result = knowledge_checks.extract_index_values(data, None)
    # 検証
    assert result["names"] == []
    assert result["id"] == "a"
    assert result["item_ids"] == ["x"]


def test_load_index_cache(tmp_path: Path) -> None:
    """書き込んだキャッシュを読み込む（正常系）。"""
    # 準備
    path = tmp_path / "cache" / "x.json"
    entries = {
        PurePosixPath("docs/rule/a.yaml"): _entry(
            "a", ["x"], "$", [("a", "name", "Alpha"), ("a", "aliases", "アルファ")]
        )
    }
    save_index_cache(path, tmp_path, entries)
    # 実行
    result = load_index_cache(path, tmp_path)
    # 検証
    assert result == entries


def test_load_index_cache_when_missing(tmp_path: Path) -> None:
    """ファイルが無い（正常系）。"""
    # 実行
    result = load_index_cache(tmp_path / "missing.json", tmp_path)
    # 検証
    assert result == {}


def test_load_index_cache_when_broken(tmp_path: Path) -> None:
    """JSON として読み込めない（正常系）。"""
    # 準備
    (tmp_path / "x.json").write_text("{", encoding="utf-8")
    # 実行
    result = load_index_cache(tmp_path / "x.json", tmp_path)
    # 検証
    assert result == {}


# version・root を差し込む、a.yaml の値 1 件を持つ索引のキャッシュ
_CACHE_JSON = (
    '{{"version": {version}, "root": {root}, "files": {{"docs/rule/a.yaml": '
    '{{"mtime_ns": {mtime_ns}, "size": 0, "id": "a", "item_ids": [], "names_key": null, "names": []}}}}}}'
)


def test_load_index_cache_when_version_differs(tmp_path: Path) -> None:
    """書式のバージョンが違う（正常系）。"""
    # 準備
    (tmp_path / "x.json").write_text(
        _CACHE_JSON.format(
            version=INDEX_CACHE_VERSION + 1,
            root=json.dumps(tmp_path.resolve().as_posix()),
            mtime_ns=0,
        ),
        encoding="utf-8",
    )
    # 実行
    result = load_index_cache(tmp_path / "x.json", tmp_path)
    # 検証
    assert result == {}


def test_load_index_cache_when_root_differs(tmp_path: Path) -> None:
    """ほかの配信元のキャッシュ（正常系）。"""
    # 準備
    (tmp_path / "x.json").write_text(
        _CACHE_JSON.format(
            version=INDEX_CACHE_VERSION,
            root=json.dumps((tmp_path / "other").resolve().as_posix()),
            mtime_ns=0,
        ),
        encoding="utf-8",
    )
    # 実行
    result = load_index_cache(tmp_path / "x.json", tmp_path)
    # 検証
    assert result == {}


def test_load_index_cache_when_entry_invalid(tmp_path: Path) -> None:
    """値の型が合わない（正常系）。"""
    # 準備
    (tmp_path / "x.json").write_text(
        _CACHE_JSON.format(
            version=INDEX_CACHE_VERSION,
            root=json.dumps(tmp_path.resolve().as_posix()),
            mtime_ns='"0"',
        ),
        encoding="utf-8",
    )
    # 実行
    result = load_index_cache(tmp_path / "x.json", tmp_path)
    # 検証
    assert result == {}


def test_save_index_cache(tmp_path: Path) -> None:
    """書き込んで置き換える（正常系）。"""
    # 準備
    path = tmp_path / "missing" / "x.json"
    entries = {PurePosixPath("docs/rule/a.yaml"): _entry("a", [], None, [])}
    # 実行
    save_index_cache(path, tmp_path, entries)
    # 検証
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert sorted(saved) == ["files", "root", "version"]
    assert list(path.parent.glob("*.tmp")) == []


def test_save_index_cache_when_unwritable(tmp_path: Path) -> None:
    """書き込めない（正常系）。"""
    # 準備
    (tmp_path / "file").write_text("", encoding="utf-8")
    path = tmp_path / "file" / "sub" / "x.json"
    # 実行
    save_index_cache(path, tmp_path, {})
    # 検証
    assert not path.exists()


def test_remove_stale_index_caches(tmp_path: Path) -> None:
    """無くなった配信元のキャッシュのみを削除する（正常系）。"""
    # 準備
    directory = tmp_path / "cache"
    directory.mkdir()
    (tmp_path / "live").mkdir()
    (directory / "live.json").write_text(
        json.dumps({"root": (tmp_path / "live").as_posix()}), encoding="utf-8"
    )
    (directory / "gone.json").write_text(
        json.dumps({"root": (tmp_path / "gone").as_posix()}), encoding="utf-8"
    )
    (directory / "broken.json").write_text("{", encoding="utf-8")
    (directory / "keep.json").write_text(
        json.dumps({"root": (tmp_path / "gone-too").as_posix()}), encoding="utf-8"
    )
    # 実行
    remove_stale_index_caches(directory, directory / "keep.json")
    # 検証
    assert sorted(path.name for path in directory.iterdir()) == [
        "broken.json",
        "keep.json",
        "live.json",
    ]


def test_remove_stale_index_caches_when_directory_missing(tmp_path: Path) -> None:
    """フォルダが無い（正常系）。"""
    # 実行
    remove_stale_index_caches(tmp_path / "missing", tmp_path / "missing" / "keep.json")
    # 検証
    assert not (tmp_path / "missing").exists()


def test_load_index_data() -> None:
    """文書を読み込む（正常系）。"""
    # 実行
    result = load_index_data("id: a\nitems: [{id: x}]\n")
    # 検証
    assert result == {"id": "a", "items": [{"id": "x"}]}


def test_load_index_data_when_colon_in_flow() -> None:
    """C の実装で読み込めない文書を再読み込みする（正常系）。"""
    # 実行
    result = load_index_data("id: a\ntags: [topic:x]\n")
    # 検証
    assert result == {"id": "a", "tags": ["topic:x"]}


def test_load_index_data_when_broken() -> None:
    """YAML として読み込めない（異常系）。"""
    # 実行・検証
    with pytest.raises(YAMLError, match="while parsing a flow node"):
        load_index_data("items: [\n")


def test_check_aliases() -> None:
    """name・aliases との衝突と、自分の除外（正常系）。"""
    # 準備
    doc = load_document("id: b\naliases:\n  - ' ａｌｐｈａ '\n  - アルファ\n  - ベータ\n")
    names = {
        "alpha": [("a", "name")],
        "アルファ": [("a", "aliases")],
        "ベータ": [("b", "aliases")],
    }
    # 実行
    result = check_aliases(doc, names)
    # 検証
    assert [violation["path"] for violation in result] == ["aliases[0]", "aliases[1]"]
    assert "`a` の name" in result[0]["rule"]
    assert result[0]["rule"].startswith("3 行目: ")
    assert "`a` の aliases" in result[1]["rule"]
    assert result[1]["rule"].startswith("4 行目: ")


def test_check_aliases_when_no_aliases() -> None:
    """aliases を持たない文書（正常系）。"""
    # 準備
    doc = load_document("id: b\nname: 文書\n")
    # 実行
    result = check_aliases(doc, {"文書": [("a", "name")]})
    # 検証
    assert result == []


def test_check_alias_duplicates() -> None:
    """name との一致と前の要素との重複（正常系）。"""
    # 準備
    doc = load_document(
        "id: b\nname: Beta 規約\naliases:\n  - ベータ\n  - ' ｂｅｔａ 規約 '\n  - べーた\n  - ' ベータ '\n"
    )
    # 実行
    result = check_alias_duplicates(doc)
    # 検証
    assert [violation["path"] for violation in result] == ["aliases[1]", "aliases[3]"]
    assert "name" in result[0]["rule"]
    assert result[0]["rule"].startswith("5 行目: ")
    assert result[0]["fix"] == "片方のみ登録する"
    assert "aliases[0]" in result[1]["rule"]
    assert result[1]["rule"].startswith("7 行目: ")
    assert result[1]["fix"] == "片方のみ登録する"


def test_check_alias_duplicates_when_no_name() -> None:
    """name を持たない文書（正常系）。"""
    # 準備
    doc = load_document("id: b\naliases:\n  - アルファ\n  - ｱﾙﾌｧ\n")
    # 実行
    result = check_alias_duplicates(doc)
    # 検証
    assert [violation["path"] for violation in result] == ["aliases[1]"]
    assert "aliases[0]" in result[0]["rule"]


def test_check_alias_duplicates_when_unique() -> None:
    """重複が無い（正常系）。"""
    # 準備
    doc = load_document("id: b\nname: Alpha\naliases:\n  - アルファ\n  - ベータ\n")
    # 実行
    result = check_alias_duplicates(doc)
    # 検証
    assert result == []


def test_check_duplicate_ids() -> None:
    """後の項目を違反にする（正常系）。"""
    # 準備
    doc = load_document("items:\n  - id: a\n  - id: b\n  - id: a\n")
    # 実行
    result = check_duplicate_ids(doc)
    # 検証
    assert len(result) == 1
    assert result[0]["path"] == "items[2].id"
    assert result[0]["rule"].startswith("4 行目: ")
    assert "items[0]" in result[0]["rule"]


def test_check_duplicate_ids_when_unique() -> None:
    """重複が無い（正常系）。"""
    # 準備
    doc = load_document("items:\n  - id: a\n  - id: b\n")
    # 実行
    result = check_duplicate_ids(doc)
    # 検証
    assert result == []


def test_check_duplicate_ids_when_aspects_duplicate() -> None:
    """観点 ID の重複を違反にし、項目とは比べない（正常系）。"""
    # 準備
    doc = load_document(
        "items:\n"
        "  - id: a\n"
        "aspects:\n"
        "  - id: a\n"
        "  - id: aspect-review-common-01\n"
        "  - id: aspect-review-common-01\n"
    )
    # 実行
    result = check_duplicate_ids(doc)
    # 検証
    assert len(result) == 1
    assert result[0]["path"] == "aspects[2].id"
    assert result[0]["rule"].startswith("6 行目: ")
    assert "観点の ID" in result[0]["rule"]
    assert "aspects[1]" in result[0]["rule"]


def test_check_references() -> None:
    """実在する参照は通す（正常系）。"""
    # 準備
    doc = load_document(
        "id: self\n"
        "items:\n"
        "  - id: overview\n"
        "    body: |-\n"
        "      [A](id:a#x) と [S](id:self#overview)\n"
        "related:\n"
        "  - to: a\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    # 実行
    result = check_references(doc, {"a": frozenset({"x"})})
    # 検証
    assert result == []


def test_check_references_when_missing() -> None:
    """文書・項目・関連の参照切れ（正常系）。"""
    # 準備
    doc = load_document(
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      1 行目\n"
        "      2 行目\n"
        "      [B](id:missing)\n"
        "  - id: q\n"
        "    body: '[C](id:a#nope)'\n"
        "related:\n"
        "  - to: gone\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    # 実行
    result = check_references(doc, {"a": frozenset({"x"})})
    # 検証
    assert [v["path"] for v in result] == ["items[0].body", "items[1].body", "related[0].to"]
    assert result[0]["rule"].startswith("7 行目: ")


def test_check_references_when_in_code_block() -> None:
    """コードブロック内の参照は見ない（正常系）。"""
    # 準備
    doc = load_document(
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      ```yaml\n"
        "      [B](id:missing)\n"
        "      ```\n"
        "      [C](id:gone)\n"
    )
    # 実行
    result = check_references(doc, {})
    # 検証
    assert len(result) == 1
    assert "gone" in result[0]["rule"]
    assert result[0]["rule"].startswith("8 行目: ")


def test_check_references_when_in_tilde_block() -> None:
    """チルダと長い囲み内の参照は見ない（正常系）。"""
    # 準備
    doc = load_document(
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      ~~~\n"
        "      [B](id:missing)\n"
        "      ~~~\n"
        "      ````\n"
        "      ```\n"
        "      [D](id:none)\n"
        "      ````\n"
    )
    # 実行
    result = check_references(doc, {})
    # 検証
    assert result == []


def test_check_references_when_other_source() -> None:
    """別の配信元への参照（正常系）。"""
    # 準備
    doc = load_document(
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      [A](id:dev-docs/guide-setup-install)\n"
        "      [B](id:project-index/CFG-1#keys)\n"
        "      [C](id:rule/dev-yaml)\n"
        "      [D](id:dev-docs/)\n"
    )
    # 実行
    result = check_references(doc, {})
    # 検証
    assert result == [
        {
            "path": "items[0].body",
            "rule": "7 行目: 参照先の配信元 `rule` が一覧にありません",
            "fix": "参照できる配信元の ID を指す",
        },
        {
            "path": "items[0].body",
            "rule": "8 行目: 参照先の文書 `dev-docs/` がありません",
            "fix": "実在する文書の ID を指す",
        },
    ]


def test_check_word_list() -> None:
    """hit・pass・正規表現の違反（正常系）。"""
    # 準備
    doc = load_document(
        "kind: word-list\n"
        "entries:\n"
        "  - id: naosu\n"
        "    ng: 直す\n"
        "    ok: [修正]\n"
        "    pattern: 直す\n"
        "    examples:\n"
        "      hit: [直した]\n"
        "      pass: [修正]\n"
        "  - id: katachi\n"
        "    ng: 形\n"
        "    ok: [構造]\n"
        "    pattern: 形\n"
        "    examples:\n"
        "      hit: [この形]\n"
        "      pass: [形式]\n"
        "  - id: broken\n"
        "    ng: 形\n"
        "    ok: [構造]\n"
        "    pattern: 形(\n"
        "    examples:\n"
        "      hit: [形]\n"
        "      pass: [形式]\n"
    )
    # 実行
    result = knowledge_checks.check_word_list(doc)
    # 検証
    assert [violation["path"] for violation in result] == [
        "entries[0].examples.hit[0]",
        "entries[1].examples.pass[0]",
        "entries[2].pattern",
    ]
    assert result[0]["rule"] == "8 行目: 「直した」にヒットしません"
    assert result[1]["rule"] == "16 行目: 「形式」にヒットします"
    assert result[2]["rule"].startswith("20 行目: 正規表現として読めません: ")


def test_check_word_list_when_valid() -> None:
    """examples が照合と合う（正常系）。"""
    # 準備
    doc = load_document(
        "kind: word-list\n"
        "entries:\n"
        "  - id: katachi\n"
        "    ng: 形\n"
        "    ok: [構造]\n"
        "    pattern: '(?<![㐀-鿿々])形(?![㐀-鿿々])'\n"
        "    examples:\n"
        "      hit: [この形で]\n"
        "      pass: [形式, 円形]\n"
    )
    # 実行
    result = knowledge_checks.check_word_list(doc)
    # 検証
    assert result == []


def _create_lint_clis(lint_dir: Path, names: Sequence[str]) -> None:
    """lint フォルダの node_modules/.bin/ に、実行権限のある CLI を置く。"""
    folder = lint_dir / "node_modules" / ".bin"
    folder.mkdir(parents=True)
    for name in names:
        path = folder / name
        path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        path.chmod(0o755)


def _fail(*_args: object) -> list[LintFinding]:
    message = "呼ばれない"
    raise AssertionError(message)


# map の範囲を items[0].body に持つ文書
_MAP_DOC = (
    "id: self\n"
    "kind: rule\n"
    "name: 文書\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: |-\n"
    "      <!-- map -->\n"
    "\n"
    "      ```mermaid\n"
    "      flowchart LR\n"
    "        a --> b\n"
    "      ```\n"
    "\n"
    "      <!-- /map -->\n"
)


# Markdown の項目を持たない文書
_NO_MARKDOWN_DOC = "id: self\nkind: rule\nname: 文書\ndescription: 説明\n"


def test_check_markdown_lints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """error の違反を元の文書の位置と行で返却する（正常系）。"""
    # 準備
    _create_lint_clis(tmp_path / "lint", ["markdownlint-cli2", "textlint"])
    received: list[Sequence[LintSource]] = []

    def _fake(sources: Sequence[LintSource], *_args: object) -> list[LintFinding]:
        received.append(sources)
        first, second = sources
        return [
            LintFinding(
                first.path, 3, "items[0].body", "markdownlint", "MD019", "空白が多い", warning=False
            ),
            LintFinding(
                second.path,
                5,
                "items[0].body",
                "textlint",
                "ja-technical-writing/no-doubled-joshi",
                "助詞が重なっています",
                warning=False,
            ),
            LintFinding(
                second.path,
                6,
                "items[0].body",
                "textlint",
                "one-sentence-per-line",
                "1 行に 2 文があります",
                warning=True,
            ),
        ]

    monkeypatch.setattr(knowledge_checks, "run_markdown_lints", _fake)
    # 実行
    result = knowledge_checks.check_markdown_lints(
        [_VALID_DOC, _VALID_DOC], tmp_path / "lint", _DEADLINE
    )
    # 検証
    assert [len(sources) for sources in received] == [2]
    assert [violation["index"] for violation in result] == [0, 1]
    assert result[0]["rule"].startswith("3 行目: markdownlint/MD019: ")
    assert result[1]["rule"].startswith("5 行目: textlint/ja-technical-writing/no-doubled-joshi: ")
    assert [violation["path"] for violation in result] == ["items[0].body", "items[0].body"]


def test_check_markdown_lints_when_no_markdown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Markdown の項目が無い（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks, "run_markdown_lints", _fail)
    # 実行
    result = knowledge_checks.check_markdown_lints(
        [_NO_MARKDOWN_DOC], tmp_path / "missing", _DEADLINE
    )
    # 検証
    assert result == []


def test_check_markdown_lints_when_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """markdownlint-cli2 が無い（正常系）。"""
    # 準備
    lint_dir = tmp_path / "lint"
    _create_lint_clis(lint_dir, ["textlint"])
    monkeypatch.setattr(knowledge_checks, "run_markdown_lints", _fail)
    # 実行
    result = knowledge_checks.check_markdown_lints(
        [_VALID_DOC, _NO_MARKDOWN_DOC, _VALID_DOC], lint_dir, _DEADLINE
    )
    # 検証
    assert [violation["index"] for violation in result] == [0, 2]
    assert [violation["path"] for violation in result] == ["$", "$"]
    assert "markdownlint-cli2" in result[0]["rule"]
    assert str(lint_dir) in result[0]["rule"]
    assert "textlint が" not in result[0]["rule"]
    assert "npm ci --prefix scripts/lint" in result[0]["fix"]


def test_check_markdown_lints_when_failed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CLI が失敗した（正常系）。"""
    # 準備
    _create_lint_clis(tmp_path / "lint", ["markdownlint-cli2", "textlint"])

    def _raise(*_args: object) -> Sequence[LintFinding]:
        message = "markdownlint-cli2 が終了コード 2 で終わりました: boom"
        raise LintOutputError(message)

    monkeypatch.setattr(knowledge_checks, "run_markdown_lints", _raise)
    # 実行
    result = knowledge_checks.check_markdown_lints(
        [_VALID_DOC, _VALID_DOC], tmp_path / "lint", _DEADLINE
    )
    # 検証
    assert [violation["index"] for violation in result] == [0, 1]
    assert [violation["path"] for violation in result] == ["$", "$"]
    assert "終了コード 2" in result[0]["rule"]
    assert "boom" in result[0]["rule"]


def _exceeding(subject: str) -> Callable[..., Sequence[LintFinding]]:
    """指定した主語の時間切れを送出する関数を返却する。"""

    def _exceed(*_args: object) -> Sequence[LintFinding]:
        raise LimitExceededError(subject, Limit(key="timeouts.write_check.limit_sec", sec=20.0))

    return _exceed


def test_check_markdown_lints_when_limit_exceeded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CLI が期限までに終わらない（正常系）。"""
    # 準備
    _create_lint_clis(tmp_path / "lint", ["markdownlint-cli2", "textlint"])
    monkeypatch.setattr(knowledge_checks, "run_markdown_lints", _exceeding("textlint が"))
    # 実行
    result = knowledge_checks.check_markdown_lints(
        [_VALID_DOC, _VALID_DOC], tmp_path / "lint", _DEADLINE
    )
    # 検証
    assert [violation["index"] for violation in result] == [0, 1]
    assert [violation["path"] for violation in result] == ["$", "$"]
    assert result[0]["rule"] == (
        "textlint が 20 秒で終わりませんでした（設定: timeouts.write_check.limit_sec）"
    )
    assert "分けて" in result[0]["fix"]


def test_check_yamllint() -> None:
    """error の違反をファイル全体の違反で返す（正常系）。"""
    # 準備
    text = "#コメント\n" + _VALID_DOC
    # 実行
    result = knowledge_checks.check_yamllint([_VALID_DOC, text], DEFAULT_LINT_DIR)
    # 検証
    assert len(result) == 1
    assert result[0]["index"] == 1
    assert result[0]["path"] == "-"
    assert result[0]["rule"].startswith("1 行目: yamllint/comments: ")


def test_check_yamllint_when_warning(tmp_path: Path) -> None:
    """warning の違反を返さない（正常系）。"""
    # 準備
    (tmp_path / ".yamllint.yaml").write_text(
        "extends: default\nrules:\n  comments:\n    level: warning\n"
        "  document-start: disable\n  line-length: disable\n",
        encoding="utf-8",
    )
    text = "#コメント\n" + _VALID_DOC
    # 実行
    result = knowledge_checks.check_yamllint([text], tmp_path)
    # 検証
    assert result == []


def test_check_yamllint_when_broken(monkeypatch: pytest.MonkeyPatch) -> None:
    """読み込めない YAML（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks, "run_yamllint", _fail)
    # 実行
    result = knowledge_checks.check_yamllint(["items:\n  - id: a\n    name: ["], DEFAULT_LINT_DIR)
    # 検証
    assert result == []


def _which_mdmark(_name: str) -> str:
    """mdmark のパスを返す shutil.which の差し替え。"""
    return "/usr/bin/mdmark"


def _which_none(_name: str) -> None:
    """何も見つからない shutil.which の差し替え。"""


def test_check_map(monkeypatch: pytest.MonkeyPatch) -> None:
    """map のずれを元の文書の位置と行で返却する（正常系）。"""
    # 準備
    received: list[Sequence[str]] = []

    def _fake(
        sources: Sequence[LintSource], command: Sequence[str], _deadline: Deadline
    ) -> list[LintFinding]:
        received.append(command)
        return [
            LintFinding(
                sources[0].path,
                4,
                "items[0].body",
                "mdmark",
                "map_invalid",
                "描けない",
                warning=False,
            )
        ]

    monkeypatch.setattr(knowledge_checks.shutil, "which", _which_mdmark)
    monkeypatch.setattr(knowledge_checks, "run_map_check", _fake)
    # 実行
    result = knowledge_checks.check_map([_VALID_DOC, _MAP_DOC], _DEADLINE)
    # 検証
    assert len(result) == 1
    assert result[0]["index"] == 1
    assert result[0]["path"] == "items[0].body"
    assert result[0]["rule"].startswith("4 行目: mdmark/map_invalid: ")
    assert received == [["/usr/bin/mdmark"]]


def test_check_map_when_no_map(monkeypatch: pytest.MonkeyPatch) -> None:
    """map を含む項目が無い（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks.shutil, "which", _fail)
    monkeypatch.setattr(knowledge_checks, "run_map_check", _fail)
    # 実行
    result = knowledge_checks.check_map([_VALID_DOC], _DEADLINE)
    # 検証
    assert result == []


def test_check_map_when_mdmark_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """mdmark の CLI が無い（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks.shutil, "which", _which_none)
    monkeypatch.setattr(knowledge_checks, "run_map_check", _fail)
    # 実行
    result = knowledge_checks.check_map([_MAP_DOC, _VALID_DOC, _MAP_DOC], _DEADLINE)
    # 検証
    assert [violation["index"] for violation in result] == [0, 2]
    assert [violation["path"] for violation in result] == ["$", "$"]
    assert "mdmark の CLI" in result[0]["rule"]
    assert (
        f"npm install -g https://codeload.github.com/shuhei1101/mdmark/tar.gz/{MDMARK_REF}"
        in result[0]["fix"]
    )


def test_check_map_when_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    """mdmark の点検が失敗した（正常系）。"""
    # 準備

    def _raise(*_args: object) -> Sequence[LintFinding]:
        message = "mdmark が終了コード 2 で終わりました: boom"
        raise MdmarkCheckError(message)

    monkeypatch.setattr(knowledge_checks.shutil, "which", _which_mdmark)
    monkeypatch.setattr(knowledge_checks, "run_map_check", _raise)
    # 実行
    result = knowledge_checks.check_map([_MAP_DOC], _DEADLINE)
    # 検証
    assert len(result) == 1
    assert result[0]["index"] == 0
    assert result[0]["path"] == "$"
    assert "終了コード 2" in result[0]["rule"]
    assert "boom" in result[0]["rule"]
    assert "check --config" in result[0]["fix"]


def test_check_map_when_limit_exceeded(monkeypatch: pytest.MonkeyPatch) -> None:
    """mdmark が期限までに終わらない（正常系）。"""
    # 準備
    monkeypatch.setattr(knowledge_checks.shutil, "which", _which_mdmark)
    monkeypatch.setattr(knowledge_checks, "run_map_check", _exceeding("mdmark の点検が"))
    # 実行
    result = knowledge_checks.check_map([_MAP_DOC], _DEADLINE)
    # 検証
    assert len(result) == 1
    assert result[0]["index"] == 0
    assert result[0]["path"] == "$"
    assert result[0]["rule"] == (
        "mdmark の点検が 20 秒で終わりませんでした（設定: timeouts.write_check.limit_sec）"
    )
    assert "分けて" in result[0]["fix"]
