# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "ruamel.yaml==0.19.1",
#     "ruamel.yaml.clib==0.2.15",
#     "yamllint==1.38.0",
# ]
# ///
"""標準入力でまとめて受け取った文書に、スキーマで見られない決まりを当て、違反の配列を JSON で標準出力へ出す。

project-index の validators にある knowledge-checks。項目 ID の重複・id: の参照と related の to が実在するか・aliases の衝突・文書内の aliases の重複と、
対応表の examples が照合と合うか、Markdown 項目の markdownlint-cli2・textlint の違反、文書 YAML の yamllint の違反、map 点検のずれを検査する。
標準入力は {"id", "kind", "body"} の JSON 配列で、違反は配列の位置を index に持つ。
作業ディレクトリは配信元（knowledge のリポジトリ）直下にする。

Usage:
# 文書 1 件を検査する
jq -Rs '[{id: "dev-yaml", kind: "rule", body: .}]' docs/rule/dev-yaml.yaml | uv run --frozen --script scripts/knowledge_checks.py
# lint の設定と CLI を持つフォルダを指定して検査する
jq -Rs '[{id: "dev-yaml", kind: "rule", body: .}]' docs/rule/dev-yaml.yaml | uv run --frozen --script scripts/knowledge_checks.py [--lint-dir scripts/lint]
"""

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import traceback
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, TypedDict, cast

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.error import YAMLError

from _common import (
    MDMARK_REF,
    SOURCE_REPOSITORIES,
    ConfigError,
    DocumentError,
    DocumentRow,
    Violation,
    as_list,
    as_mapping,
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
    value_line,
)
from _lint import (
    DEFAULT_LINT_DIR,
    MARKDOWNLINT,
    TEXTLINT,
    LintOutputError,
    LintSource,
    MdmarkCheckError,
    collect_map_sources,
    collect_sources,
    find_lint_clis,
    load_yamllint_config,
    run_map_check,
    run_markdown_lints,
    run_yamllint,
)
from _process import LimitExceededError, start_deadline
from _settings import SettingsError, load_limits

# 対応表の照合は slop-check のフックが持つものを使う
sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "plugins/slop-check/hooks/post-tool-use")
)
from slop_check import compile_entry, entry_hits

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from _process import Deadline

# 本文の [名前](id:文書の ID) と [名前](id:文書の ID#項目の ID)
ID_LINK = re.compile(r"\]\(id:([^)#\s]+)(?:#([^)\s]+))?\)")

# 索引キャッシュのファイル書式のバージョン。IndexEntry（継承元の IndexValues を含む）のキーか意味を変えたら 1 増やす
INDEX_CACHE_VERSION = 1

# キャッシュの起点（XDG_CACHE_HOME か ~/.cache）配下の、索引のキャッシュを置くフォルダ
INDEX_CACHE_DIR = "knowledge-checks"

# records を持たない行での名前の取り方。文書そのものを照合の相手にする
WHOLE_DOCUMENT = "$"

# ID 索引の元にする文書
_DOCS_GLOB = "docs/**/*.yaml"

# 索引キャッシュのファイル名にする、配信元直下のパスから求めた SHA-256 の先頭から取る文字数
_CACHE_NAME_CHARS = 16

# 対応表を表す文書の種類
_WORD_LIST_KIND = "word-list"


@dataclass(frozen=True, slots=True, kw_only=True)
class InputDocument:
    """標準入力の配列の要素 1 件から取り出した、検査する文書。"""

    # 文書の種類。project-index.yaml の documents[].id
    kind: str
    # 文書の YAML
    body: str


class IndexValues(TypedDict):
    """文書 1 件から取り出した、ID の索引と名前の索引の元になる値。"""

    # 最上位の id。文字列でない・読めない文書は None
    id: str | None
    item_ids: list[str]
    # 名前の取り方。None = 取り出さない、WHOLE_DOCUMENT = 文書そのもの、それ以外 = records のキー
    names_key: str | None
    # （相手の id、"name" か "aliases"、値）
    names: list[tuple[str, str, str]]


class IndexEntry(IndexValues):
    """索引の元になるファイル 1 件から取り出した索引の値と、取り出した時点でファイルが持つ更新時刻・サイズ。"""

    # 取り出した場合の更新時刻（ナノ秒）とサイズ。キャッシュの値を使えるかの判定に使う
    mtime_ns: int
    size: int


class IndexedViolation(Violation):
    """まとめて受け取った文書のうち、どの文書の違反かを持つ違反 1 件。"""

    # 違反した文書の、標準入力の配列での位置（0 始まり）
    index: int


@dataclass(frozen=True, slots=True, kw_only=True)
class DocumentIndexes:
    """参照と aliases を照合する 2 つの索引と、索引を作る際に見つかった違反。"""

    # 文書 ID → 項目 ID
    ids: Mapping[str, frozenset[str]]
    # 正規化した名前 → （ID、name か aliases）。None = project-index.yaml を読めず、aliases の衝突を検査しない
    names: Mapping[str, Sequence[tuple[str, str]]] | None
    # project-index.yaml を読めない違反（0 件か 1 件）。読めた文書ごとの違反に加える
    config_violations: tuple[Violation, ...] = ()


# 起動から終了までに検査の CLI を待つ上限の、設定のキー
WRITE_CHECK_LIMIT_KEY = "timeouts.write_check.limit_sec"

# 終了コード。1 = 設定を読み込めないか、標準入力を文書の配列として読めないか、想定していない例外
_EXIT_UNEXPECTED = 1


def _use_utf8(stream: object) -> None:
    """標準入出力を UTF-8 にする（Windows 既定のエンコーディングで読み書きしない）。"""
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """標準入力の文書の配列を検査し、違反の配列を JSON で標準出力へ出す。"""
    parser = argparse.ArgumentParser(
        description="標準入力の文書の JSON 配列を検査し、違反を JSON の配列で出す"
    )
    parser.add_argument(
        "--lint-dir",
        type=Path,
        default=DEFAULT_LINT_DIR,
        help="lint の設定と node_modules/.bin/ の markdownlint-cli2・textlint を持つフォルダ",
    )
    args = parser.parse_args(argv)
    lint_dir = cast("Path", args.lint_dir)
    _use_utf8(sys.stdin)
    _use_utf8(sys.stdout)

    try:
        limit = load_limits([WRITE_CHECK_LIMIT_KEY])[WRITE_CHECK_LIMIT_KEY]
    except SettingsError as error:
        print(error.message, file=sys.stderr)
        return _EXIT_UNEXPECTED
    # 全ての CLI で、起動からの上限を共有する
    deadline = start_deadline(limit)

    try:
        documents = read_documents(sys.stdin.read())
        violations = check_documents(documents, Path.cwd(), lint_dir, deadline)
    except Exception:  # noqa: BLE001 - 全ての例外は traceback を出して終了コードで返す
        traceback.print_exc()
        return _EXIT_UNEXPECTED
    print(json.dumps(violations, ensure_ascii=False))
    return 0


def read_documents(text: str) -> list[InputDocument]:
    """project-index が渡した文書の JSON 配列から、文書の種類と YAML を配列の順に取り出す。"""
    rows = as_list(cast("object", json.loads(text)))
    if rows is None:
        message = "標準入力が文書の JSON 配列ではありません"
        raise ValueError(message)
    documents: list[InputDocument] = []
    for position, row in enumerate(rows):
        element = as_mapping(row)
        kind = element.get("kind") if element is not None else None
        body = element.get("body") if element is not None else None
        # オブジェクトでないか kind・body が文字列でない要素: どの文書かを位置で示す
        if not isinstance(kind, str) or not isinstance(body, str):
            message = f"標準入力の配列の {position} 番目に文字列の kind と body がありません"
            raise ValueError(message)
        documents.append(InputDocument(kind=kind, body=body))
    return documents


def check_documents(
    documents: Sequence[InputDocument], root: Path, lint_dir: Path, deadline: Deadline
) -> list[IndexedViolation]:
    """まとめて受け取った文書に全ての検査を当て、違反を文書の位置の順に並べて返す。"""
    # 文書が無い: 索引を作らない
    if not documents:
        return []
    indexes = build_indexes(root, documents)
    texts = [document.body for document in documents]
    violations: list[IndexedViolation] = [
        {**violation, "index": position}
        for position, text in enumerate(texts)
        for violation in check_document(text, indexes)
    ]
    # lint と map の点検は、CLI の起動を減らすため全ての文書をまとめて当てる
    violations.extend(check_markdown_lints(texts, lint_dir, deadline))
    violations.extend(check_yamllint(texts, lint_dir))
    violations.extend(check_map(texts, deadline))
    # 安定ソートのため、同じ文書の中では検査の順が残る
    return sorted(violations, key=lambda violation: violation["index"])


def build_indexes(root: Path, documents: Sequence[InputDocument]) -> DocumentIndexes:
    """配信元の文書を、まとめて受け取った文書の内容に置き換えて、ID の索引と名前の索引を作る。"""
    rows: list[DocumentRow] | None
    config_violations: tuple[Violation, ...] = ()
    try:
        rows = load_config(root)
    except ConfigError as error:
        # 照合の相手を決められないので、名前の索引を作らずに違反を 1 件のみ記録する
        rows = None
        config_violations = (
            {
                "path": "$",
                "rule": f"1 行目: {error.message}。aliases の衝突を検査できません",
                "fix": "配信元の直下に読める project-index.yaml を置く",
            },
        )
    sources = list_index_sources(root, rows or [])
    entries = read_index_entries(root, sources, cache=index_cache_path(root))
    # 受け取った文書と同じ ID の値を除く（キャッシュは上で書き込み済みのため、受け取った内容は入らない）
    inputs = extract_input_values(documents, rows or [])
    kept = {path: entry for path, entry in entries.items() if entry["id"] not in inputs}
    # 残した値の索引に、受け取った文書の値を加える
    ids = build_id_index(kept)
    ids.update({doc_id: frozenset(values["item_ids"]) for doc_id, values in inputs.items()})
    names: dict[str, list[tuple[str, str]]] | None = None
    # project-index.yaml を読めた場合のみ、名前の索引を作る
    if rows is not None:
        names = build_name_index(kept, sources)
        for values in inputs.values():
            for target_id, field, value in values["names"]:
                names.setdefault(normalize_name(value), []).append((target_id, field))
    return DocumentIndexes(ids=ids, names=names, config_violations=config_violations)


def extract_input_values(
    documents: Sequence[InputDocument], rows: Sequence[DocumentRow]
) -> dict[str, IndexValues]:
    """まとめて受け取った文書から、配信元の値と置き換える索引の値を文書 ID ごとに取り出す。"""
    # 名前を照合の相手にする種類（alias_type を持つ行の ID）
    named_kinds = {row.get("id") for row in rows if row.get("alias_type") is not None}
    inputs: dict[str, IndexValues] = {}
    for document in documents:
        try:
            data = load_index_data(document.body)
        except YAMLError:
            # 読めない文書は飛ばし、配信元に同じ ID の文書があればその値を残す
            continue
        names_key = WHOLE_DOCUMENT if document.kind in named_kinds else None
        values = extract_index_values(data, names_key)
        # id の無い文書は、どの文書とも置き換えない
        if values["id"] is not None:
            inputs[values["id"]] = values
    return inputs


def check_document(text: str, indexes: DocumentIndexes) -> list[Violation]:
    """文書 1 件に、参照や aliases など文書の中身の検査を当て、違反を並べて返す。"""
    try:
        doc = load_document(text)
    except DocumentError as error:
        # 読めない文書は 1 件のみ返す
        return [
            {
                "path": "$",
                "rule": f"{error.line} 行目: YAML として読めません: {error.message}",
                "fix": "YAML の文法の誤りを修正する",
            }
        ]
    violations = [
        *check_duplicate_ids(doc),
        *check_references(doc, indexes.ids),
        *indexes.config_violations,
    ]
    if indexes.names is not None:
        violations.extend(check_aliases(doc, indexes.names))
    # 文書内の重複は project-index.yaml を使用しないので、名前索引の有無によらず適用する
    violations.extend(check_alias_duplicates(doc))
    # 対応表は examples の検査を後ろにつなぐ
    if _field(doc, "kind") == _WORD_LIST_KIND:
        violations.extend(check_word_list(doc))
    return violations


def _field(node: CommentedMap, key: str) -> object:
    """マッピングにあるキーの値を返す。無ければ None。"""
    return cast("Mapping[str, object]", node).get(key)


def _rows(node: CommentedMap, key: str) -> list[tuple[int, CommentedMap]]:
    """キーの値である配列のうち、マッピングの要素を添字と並べて返す。配列でなければ空。"""
    value = _field(node, key)
    if not isinstance(value, CommentedSeq):
        return []
    return [
        (position, row)
        for position, row in enumerate(cast("list[object]", value))
        if isinstance(row, CommentedMap)
    ]


def _item_ids(doc: CommentedMap) -> frozenset[str]:
    """文書の items[].id の集合を返す。"""
    return frozenset(_item_id_list(doc))


def _item_id_list(doc: Mapping[str, object]) -> list[str]:
    """items[] のマッピング要素が持つ、文字列の id を並び順に返す（round-trip と安全な型のどちらの文書にも使う）。"""
    items = as_list(doc.get("items")) or []
    return [
        item_id
        for item in items
        if (row := as_mapping(item)) is not None and isinstance(item_id := row.get("id"), str)
    ]


def build_id_index(entries: Mapping[PurePosixPath, IndexEntry]) -> dict[str, frozenset[str]]:
    """索引の元になる値のうち docs/**/*.yaml のものから、文書 ID → 項目 ID の索引を作る。"""
    index: dict[str, frozenset[str]] = {}
    for path, entry in sorted(entries.items()):
        # docs の外にあるファイル（alias_type の行のみのもの）は ID の索引に入れない
        if not path.full_match(_DOCS_GLOB):
            continue
        # id の無い文書は飛ばす（その文書の誤りはその文書の検査で出る）
        if entry["id"] is not None:
            index[entry["id"]] = frozenset(entry["item_ids"])
    return index


def normalize_name(value: str) -> str:
    """照合の前に、名前へ NFKC・前後の空白除去・英字の大文字小文字統一を適用する。"""
    return unicodedata.normalize("NFKC", value).strip().casefold()


def build_name_index(
    entries: Mapping[PurePosixPath, IndexEntry], sources: Mapping[PurePosixPath, str | None]
) -> dict[str, list[tuple[str, str]]]:
    """名前の取り方を持つファイルの値から、正規化した名前 → （ID、name か aliases）の索引を作る。"""
    names: dict[str, list[tuple[str, str]]] = {}
    for path, key in sorted(sources.items()):
        # alias_type の行に無いファイルは名前を集めない
        if key is None:
            continue
        entry = entries.get(path)
        # 読めなかったファイルと、別の取り方で取り出した値は飛ばす
        if entry is None or entry["names_key"] != key:
            continue
        for target_id, field, value in entry["names"]:
            names.setdefault(normalize_name(value), []).append((target_id, field))
    return names


def list_index_sources(root: Path, rows: Sequence[DocumentRow]) -> dict[PurePosixPath, str | None]:
    """ID 索引と名前索引の元になるファイルを、ファイルごとの名前の取り方と並べて列挙する。"""
    # docs のファイルは全て ID 索引の元にする（名前は取り出さない）
    sources: dict[PurePosixPath, str | None] = {
        PurePosixPath(path.relative_to(root).as_posix()): None
        for path in root.glob(_DOCS_GLOB)
        if path.is_file()
    }
    # alias_type を持つ行のファイルは名前の取り方を付ける。複数の行にあれば最初の行の取り方を使う
    named: dict[PurePosixPath, str] = {}
    for row in rows:
        if row.get("alias_type") is None:
            continue
        key = row.get("records", WHOLE_DOCUMENT)
        for file in list_row_files(root, row):
            named.setdefault(file, key)
    sources.update(named)
    return dict(sorted(sources.items()))


def index_cache_path(root: Path) -> Path:
    """配信元直下の絶対パスごとに 1 つの、索引キャッシュのファイルパスを作る。"""
    base = os.environ.get("XDG_CACHE_HOME", "")
    # XDG_CACHE_HOME が絶対パスならその下、それ以外は ~/.cache の下に置く
    start = Path(base) if base and Path(base).is_absolute() else Path.home() / ".cache"
    digest = hashlib.sha256(root.resolve().as_posix().encode("utf-8")).hexdigest()
    return start / INDEX_CACHE_DIR / f"{digest[:_CACHE_NAME_CHARS]}.json"


def read_index_entries(
    root: Path, sources: Mapping[PurePosixPath, str | None], *, cache: Path | None
) -> dict[PurePosixPath, IndexEntry]:
    """更新時刻とサイズが同じファイルはキャッシュの値を使い、違うファイルのみを読んで索引の元になる値を集める。"""
    # キャッシュを使う場合は、無くなった配信元のキャッシュを消してから今のキャッシュを読む
    cached: dict[PurePosixPath, IndexEntry] = {}
    if cache is not None:
        remove_stale_index_caches(cache.parent, cache)
        cached = load_index_cache(cache, root)

    # 更新時刻・サイズ・名前の取り方が同じファイルはキャッシュの値を使い、ほかは読む
    entries: dict[PurePosixPath, IndexEntry] = {}
    pending: dict[PurePosixPath, os.stat_result] = {}
    for path, names_key in sources.items():
        try:
            stat = (root / path).stat()
        except OSError:
            continue
        hit = cached.get(path)
        if (
            hit is not None
            and hit["mtime_ns"] == stat.st_mtime_ns
            and hit["size"] == stat.st_size
            and hit["names_key"] == names_key
        ):
            entries[path] = hit
        else:
            pending[path] = stat

    # 読むファイルを並列に読み、索引の元になる値を取り出す
    texts = read_texts([root / path for path in pending])
    extracted = 0
    for path, stat in pending.items():
        text = texts[root / path]
        # 読めないファイルは飛ばす
        if text is None:
            continue
        try:
            data = load_index_data(text)
        except YAMLError:
            # YAML として読めない文書は、id の無い値にして次の検査で読み直さない
            data = None
        entries[path] = extract_index_entry(data, sources[path], stat)
        extracted += 1

    ordered = dict(sorted(entries.items()))
    # 取り出した値があるか、無くなったファイルがある場合のみキャッシュを書き直す
    if cache is not None and (extracted > 0 or cached.keys() - ordered.keys()):
        save_index_cache(cache, root, ordered)
    return ordered


def load_index_data(text: str) -> object:
    """索引の元になる文書を安全な型で読む。C の実装で読めない文書は Python の実装で読み直す。"""
    try:
        # ruamel.yaml.clib があれば C の実装で読む
        return cast("object", YAML(typ="safe").load(text))  # pyright: ignore[reportUnknownMemberType]
    except YAMLError:
        # C の実装はフロー内の : を持つ plain scalar を読めないので、Python の実装で読み直す
        return load_safe(text)


def extract_index_values(data: object, names_key: str | None) -> IndexValues:
    """安全な型で読んだ文書から、ID 索引と名前索引の元になる値を取り出す。"""
    doc = as_mapping(data)
    entry_id: str | None = None
    item_ids: list[str] = []
    names: list[tuple[str, str, str]] = []
    # マッピングでない文書は、id も項目も名前も持たない値にする
    if doc is not None:
        doc_id = doc.get("id")
        entry_id = doc_id if isinstance(doc_id, str) else None
        item_ids = _item_id_list(doc)
        # 名前の取り方を持つファイルのみ、照合相手の名前を取り出す
        if names_key is not None:
            for target in _match_entries(doc, names_key):
                names.extend(_entry_names(target))
    return {"id": entry_id, "item_ids": item_ids, "names_key": names_key, "names": names}


def extract_index_entry(data: object, names_key: str | None, stat: os.stat_result) -> IndexEntry:
    """安全な型で読んだ文書から索引の値を取り出し、ファイルの更新時刻とサイズを加える。"""
    return {
        **extract_index_values(data, names_key),
        "mtime_ns": stat.st_mtime_ns,
        "size": stat.st_size,
    }


def _match_entries(doc: Mapping[str, object], key: str) -> list[Mapping[str, object]]:
    """照合の相手を返す。WHOLE_DOCUMENT は文書そのもの、それ以外は key の配列にあるマッピングの要素。"""
    if key == WHOLE_DOCUMENT:
        return [doc]
    # records キーの値が配列でなければ相手なし
    values = as_list(doc.get(key)) or []
    return [entry for value in values if (entry := as_mapping(value)) is not None]


def _entry_names(entry: Mapping[str, object]) -> list[tuple[str, str, str]]:
    """照合相手 1 件の name と aliases を（id、name か aliases、値）で返す。id の無い相手は空。"""
    entry_id = entry.get("id")
    if not isinstance(entry_id, str):
        return []
    names: list[tuple[str, str, str]] = []
    name = entry.get("name")
    if isinstance(name, str):
        names.append((entry_id, "name", name))
    names.extend((entry_id, "aliases", alias) for alias in strings(entry.get("aliases")))
    return names


def _cache_entry(value: object) -> IndexEntry | None:
    """キャッシュにある JSON の値 1 件が IndexEntry のキーと型に合えば、names をタプルにして返す。"""
    entry = as_mapping(value)
    if entry is None:
        return None
    mtime_ns = entry.get("mtime_ns")
    size = entry.get("size")
    entry_id = entry.get("id")
    item_ids = as_list(entry.get("item_ids"))
    names_key = entry.get("names_key")
    names = as_list(entry.get("names"))
    # bool は int の子のため除く
    if (
        type(mtime_ns) is not int
        or type(size) is not int
        or not (entry_id is None or isinstance(entry_id, str))
        or item_ids is None
        or not all(isinstance(item, str) for item in item_ids)
        or not (names_key is None or isinstance(names_key, str))
        or names is None
    ):
        return None
    triples: list[tuple[str, str, str]] = []
    for name in names:
        match as_list(name):
            # （相手の id、name か aliases、値）の 3 つの文字列のみを受ける
            case [str() as target_id, str() as field, str() as value]:
                triples.append((target_id, field, value))
            case _:
                return None
    return {
        "mtime_ns": mtime_ns,
        "size": size,
        "id": entry_id,
        "item_ids": [str(item) for item in item_ids],
        "names_key": names_key,
        "names": triples,
    }


def load_index_cache(path: Path, root: Path) -> dict[PurePosixPath, IndexEntry]:
    """索引のキャッシュを読み、書式のバージョンと配信元が合う場合のみ値を返す。"""
    try:
        data = cast("object", json.loads(path.read_text(encoding="utf-8")))
    except OSError, UnicodeDecodeError, json.JSONDecodeError:
        # 無い・読めないキャッシュは使わない
        return {}
    top = as_mapping(data)
    version = top.get("version") if top is not None else None
    # 書式のバージョンか配信元が違うキャッシュは使わない
    if (
        top is None
        or type(version) is not int
        or version != INDEX_CACHE_VERSION
        or top.get("root") != root.resolve().as_posix()
    ):
        return {}
    files = as_mapping(top.get("files"))
    if files is None:
        return {}
    entries: dict[PurePosixPath, IndexEntry] = {}
    for key, value in files.items():
        entry = _cache_entry(value)
        # 型の合わない値が 1 件でもあれば、キャッシュ全体を使わない
        if entry is None:
            return {}
        entries[PurePosixPath(key)] = entry
    return entries


def save_index_cache(path: Path, root: Path, entries: Mapping[PurePosixPath, IndexEntry]) -> None:
    """索引の元になる値を一時ファイルへ書いてから置き換える。書けない場合は書かずに返す。"""
    payload = {
        "version": INDEX_CACHE_VERSION,
        "root": root.resolve().as_posix(),
        "files": {path.as_posix(): entry for path, entry in entries.items()},
    }
    temp: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        # 同じフォルダの一時ファイルに書いてから置き換え、読み手に書きかけを見せない
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as file:
            temp = Path(file.name)
            json.dump(payload, file, ensure_ascii=False)
        os.replace(temp, path)
    except OSError:
        # 書けない場合はキャッシュを諦めて検査を続ける
        if temp is not None:
            with contextlib.suppress(OSError):
                temp.unlink()


def remove_stale_index_caches(directory: Path, keep: Path) -> None:
    """索引キャッシュのフォルダのうち、指す配信元のフォルダが無くなったファイルを削除する。"""
    if not directory.is_dir():
        return
    for path in directory.glob("*.json"):
        if path == keep:
            continue
        try:
            data = cast("object", json.loads(path.read_text(encoding="utf-8")))
        except OSError, UnicodeDecodeError, json.JSONDecodeError:
            # 読めないファイルは残す
            continue
        top = as_mapping(data)
        root = top.get("root") if top is not None else None
        # root が文字列で、そのフォルダが無い場合のみ削除する
        if isinstance(root, str) and not Path(root).is_dir():
            with contextlib.suppress(OSError):
                path.unlink()


def check_aliases(
    doc: CommentedMap, names: Mapping[str, Sequence[tuple[str, str]]]
) -> list[Violation]:
    """aliases の要素が、ほかの文書の name・aliases と正規化して一致したら違反にする。"""
    value = _field(doc, "aliases")
    if not isinstance(value, CommentedSeq):
        return []
    doc_id = _field(doc, "id")
    violations: list[Violation] = []
    for position, alias in enumerate(cast("list[object]", value)):
        if not isinstance(alias, str):
            continue
        # 書き込む前にあった自分の値は照合の相手にしない
        owners = [
            (owner, field)
            for owner, field in names.get(normalize_name(alias), [])
            if owner != doc_id
        ]
        if not owners:
            continue
        others = "、".join(f"`{owner}` の {field}" for owner, field in owners)
        line = line_of(doc, ["aliases", position])
        violations.append(
            {
                "path": f"aliases[{position}]",
                "rule": f"{line} 行目: 別名 `{alias}` が {others} と衝突しています",
                "fix": "指す文書を 1 件に決め、片方のみに登録する",
            }
        )
    return violations


def check_alias_duplicates(doc: CommentedMap) -> list[Violation]:
    """aliases の要素が、自分の name か前の要素と正規化して一致したら違反にする。"""
    value = _field(doc, "aliases")
    if not isinstance(value, CommentedSeq):
        return []
    # name が文字列でなければ記録せず、前の要素のみと照合する
    name = _field(doc, "name")
    own_name = normalize_name(name) if isinstance(name, str) else None
    # 正規化した値 → 最初に出た要素の添字
    first: dict[str, int] = {}
    violations: list[Violation] = []
    for position, alias in enumerate(cast("list[object]", value)):
        # 文字列でない要素は照合の相手にも入れない
        if not isinstance(alias, str):
            continue
        key = normalize_name(alias)
        line = line_of(doc, ["aliases", position])
        # 自分の name と一致: 前の要素とも一致していても name との一致として 1 件にする
        if key == own_name:
            violations.append(
                {
                    "path": f"aliases[{position}]",
                    "rule": f"{line} 行目: 別名 `{alias}` が name と同じです",
                    "fix": "片方のみ登録する",
                }
            )
        # 前の要素と一致: 最初に出た要素の添字を示す
        elif key in first:
            violations.append(
                {
                    "path": f"aliases[{position}]",
                    "rule": f"{line} 行目: 別名 `{alias}` が aliases[{first[key]}] と重複しています",
                    "fix": "片方のみ登録する",
                }
            )
        # どちらとも一致しない: 前の要素として記録する
        else:
            first[key] = position
    return violations


def check_duplicate_ids(doc: CommentedMap) -> list[Violation]:
    """items[].id と aspects[].id の重複を、それぞれの配列内で後に出た要素の違反にする。"""
    violations: list[Violation] = []
    # 配列のキーと、違反の文言に使う要素の呼び名（items の後に aspects の順で返す）
    for key, label in (("items", "項目"), ("aspects", "観点")):
        # 要素の ID → 最初に出た添字（配列ごとに数え直し、items と aspects はまたいで比べない）
        first: dict[str, int] = {}
        for position, row in _rows(doc, key):
            row_id = _field(row, "id")
            if not isinstance(row_id, str):
                continue
            # 先に出た ID と同じ: 後の要素を違反にする
            if row_id in first:
                line = value_line(row, "id")
                violations.append(
                    {
                        "path": format_path([key, position, "id"]),
                        "rule": f"{line} 行目: {label}の ID `{row_id}` が {key}[{first[row_id]}] と重複しています",
                        "fix": f"{label}の ID を文書の中で一意にする",
                    }
                )
            else:
                first[row_id] = position
    return violations


def _reference_fault(
    target_doc: str, target_item: str | None, known: Mapping[str, frozenset[str]]
) -> tuple[str, str] | None:
    """id: の参照 1 件の誤りを、違反の内容と修正方法で返す。誤りが無ければ None を返す。"""
    other = split_reference(target_doc)
    # 参照できない別の配信元
    if other is not None and other[0] not in SOURCE_REPOSITORIES:
        return f"参照先の配信元 `{other[0]}` が一覧にありません", "参照できる配信元の ID を指す"
    # 別の配信元の文書。文書と項目の実在は確認しない
    if other is not None and other[1]:
        return None
    # 文書が無い（別の配信元で、文書の ID が空の参照を含む）
    if target_doc not in known:
        return f"参照先の文書 `{target_doc}` がありません", "実在する文書の ID を指す"
    # 文書はあるが、指した項目が無い
    if target_item is not None and target_item not in known[target_doc]:
        return (
            f"参照先の項目 `{target_doc}#{target_item}` がありません",
            "実在する項目の ID を指す",
        )
    return None


def check_references(doc: CommentedMap, index: Mapping[str, frozenset[str]]) -> list[Violation]:
    """本文の id: の参照と related[].to が、実在する文書・項目か、参照できる別の配信元を指すかを確かめる。"""
    # 自分を指す参照は、索引ではなく標準入力の内容で確かめる
    known = dict(index)
    doc_id = _field(doc, "id")
    if isinstance(doc_id, str):
        known[doc_id] = _item_ids(doc)

    violations: list[Violation] = []
    for parts, first_line, value in iter_strings(doc):
        fenced = fenced_positions(value.split("\n"))
        for match in ID_LINK.finditer(value):
            target_doc, target_item = match.group(1), match.group(2)
            offset = value.count("\n", 0, match.start())
            # コードブロック内の参照は記述例のため見ない
            if offset in fenced:
                continue
            # 本文 1 行目の行に、一致の前にある改行数を足した行
            line = first_line + offset
            fault = _reference_fault(target_doc, target_item, known)
            if fault is not None:
                rule, fix = fault
                violations.append(
                    {"path": format_path(parts), "rule": f"{line} 行目: {rule}", "fix": fix}
                )

    for position, row in _rows(doc, "related"):
        to = _field(row, "to")
        if isinstance(to, str) and to not in known:
            violations.append(
                {
                    "path": format_path(["related", position, "to"]),
                    "rule": f"{value_line(row, 'to')} 行目: 関連先の文書 `{to}` がありません",
                    "fix": "実在する文書の ID を指す",
                }
            )
    return violations


def _examples(entry: CommentedMap, key: str) -> list[tuple[int, str]]:
    """examples の hit か pass の文を添字と並べて返す。無ければ空。"""
    examples = _field(entry, "examples")
    if not isinstance(examples, CommentedMap):
        return []
    values = _field(examples, key)
    if not isinstance(values, CommentedSeq):
        return []
    return [
        (position, value)
        for position, value in enumerate(cast("list[object]", values))
        if isinstance(value, str)
    ]


def check_word_list(doc: CommentedMap) -> list[Violation]:
    """対応表の各行にある照合を examples の hit と pass に当て、合わないものを違反にする。"""
    violations: list[Violation] = []
    for position, entry in _rows(doc, "entries"):
        try:
            matcher = compile_entry(cast("Mapping[str, object]", entry))
        except re.error as error:
            # 読めない正規表現: その行の examples は当てない
            line = line_of(doc, ["entries", position, "pattern"])
            violations.append(
                {
                    "path": format_path(["entries", position, "pattern"]),
                    "rule": f"{line} 行目: 正規表現として読めません: {error}",
                    "fix": "Python の re で読める正規表現にする",
                }
            )
            continue
        # hit の文: ヒットしなければ違反
        for index, example in _examples(entry, "hit"):
            if not entry_hits(example, matcher):
                parts = ["entries", position, "examples", "hit", index]
                violations.append(
                    {
                        "path": format_path(parts),
                        "rule": f"{line_of(doc, parts)} 行目: 「{example}」にヒットしません",
                        "fix": "pattern を修正するか、hit の例を修正する",
                    }
                )
        # pass の文: ヒットすれば違反
        for index, example in _examples(entry, "pass"):
            if entry_hits(example, matcher):
                parts = ["entries", position, "examples", "pass", index]
                violations.append(
                    {
                        "path": format_path(parts),
                        "rule": f"{line_of(doc, parts)} 行目: 「{example}」にヒットします",
                        "fix": "pattern か allow を修正するか、pass の例を修正する",
                    }
                )
    return violations


# lint の CLI を入れるコマンド
_LINT_INSTALL = "npm ci --prefix scripts/lint"

# map の点検で PATH から探す mdmark CLI のコマンド名（project-index が書き込み時に行う点検と同じ CLI）
_MDMARK = "mdmark"


def _source_path(position: int) -> PurePosixPath:
    """lint の違反から文書の位置へ戻せるように、位置をファイル名にした YAML のパスを作る。"""
    return PurePosixPath(f"{position}.yaml")


def _source_position(path: PurePosixPath) -> int:
    """_source_path が作ったパスから、文書の位置を取り出す。"""
    return int(path.stem)


def _shared_violations(
    sources: Sequence[LintSource], violation: Violation
) -> list[IndexedViolation]:
    """CLI が無い・失敗した違反を、その CLI の対象の項目を持つ文書に 1 件ずつ付ける。"""
    positions = sorted({_source_position(source.path) for source in sources})
    return [{**violation, "index": position} for position in positions]


def _limit_violation(error: LimitExceededError) -> Violation:
    """検査の CLI が期限までに終わらない違反を作る。"""
    return {
        "path": "$",
        "rule": error.message,
        "fix": "文書を複数の書き込みに分けて再実行する",
    }


def check_markdown_lints(
    texts: Sequence[str], lint_dir: Path, deadline: Deadline
) -> list[IndexedViolation]:
    """全文書の Markdown 項目に markdownlint-cli2・textlint をまとめて当て、error の違反を、元の文書の位置と行で返す。"""
    sources = [
        source
        for position, text in enumerate(texts)
        for source in collect_sources(_source_path(position), text)
    ]
    # Markdown の項目が無い（読めない文書を含む）: CLI を呼ばない
    if not sources:
        return []
    found = find_lint_clis(lint_dir)
    missing = [name for name in (MARKDOWNLINT, TEXTLINT) if found[name] is None]
    # CLI が入っていない: 対象の文書ごとに、書き込みを止める 1 件を返す
    if missing:
        return _shared_violations(
            sources,
            {
                "path": "$",
                "rule": f"1 行目: {'・'.join(missing)} が {lint_dir}/node_modules/.bin/ に見つかりません",
                "fix": f"{_LINT_INSTALL} を実行して markdownlint-cli2・textlint を入れる",
            },
        )
    clis = {name: path for name, path in found.items() if path is not None}
    try:
        findings = run_markdown_lints(sources, lint_dir, clis, deadline)
    except LimitExceededError as error:
        # 期限までに終わらない: 対象の文書ごとに、書き込みを止める 1 件を返す
        return _shared_violations(sources, _limit_violation(error))
    except LintOutputError as error:
        # CLI 自身が失敗した: 対象の文書ごとに、書き込みを止める 1 件を返す
        return _shared_violations(
            sources,
            {
                "path": "$",
                "rule": f"1 行目: markdownlint-cli2・textlint を実行できません: {error.message}",
                "fix": f"{_LINT_INSTALL} を実行して markdownlint-cli2・textlint を再インストールする",
            },
        )
    # warning ルールの違反は書き込みを止めない
    return [
        {
            "index": _source_position(finding.path),
            "path": finding.item_path,
            "rule": f"{finding.line} 行目: {finding.tool}/{finding.rule}: {finding.message}",
            "fix": f"文を書き換えて {finding.tool} の {finding.rule} の違反を無くす",
        }
        for finding in findings
        if not finding.warning
    ]


def check_yamllint(texts: Sequence[str], lint_dir: Path) -> list[IndexedViolation]:
    """文書ごとに YAML 全体へ yamllint を当て、error の違反をファイル全体の違反で返す。"""
    config = load_yamllint_config(lint_dir)
    violations: list[IndexedViolation] = []
    for position, text in enumerate(texts):
        try:
            load_document(text)
        except DocumentError:
            # 読めない文書の違反は文書の検査が出す
            continue
        violations.extend(
            {
                "index": position,
                "path": finding.item_path,
                "rule": f"{finding.line} 行目: yamllint/{finding.rule}: {finding.message}",
                "fix": f"YAML を書き換えて yamllint の {finding.rule} の違反を無くす",
            }
            for finding in run_yamllint(_source_path(position), text, config)
            if not finding.warning
        )
    return violations


def check_map(texts: Sequence[str], deadline: Deadline) -> list[IndexedViolation]:
    """全文書の map を含む項目を mdmark でまとめて点検し、map のずれを、元の文書の位置と行で返す。"""
    sources = [
        source
        for position, text in enumerate(texts)
        for source in collect_map_sources(_source_path(position), text)
    ]
    # map を含む項目が無い: mdmark の CLI を探さない
    if not sources:
        return []
    mdmark = shutil.which(_MDMARK)
    # mdmark の CLI が無い: 対象の文書ごとに、書き込みを止める 1 件を返す
    if mdmark is None:
        return _shared_violations(
            sources,
            {
                "path": "$",
                "rule": "1 行目: mdmark の CLI が PATH に見つかりません",
                "fix": (
                    "npm install -g"
                    f" https://codeload.github.com/shuhei1101/mdmark/tar.gz/{MDMARK_REF}"
                    " で mdmark の CLI を入れる"
                ),
            },
        )
    try:
        findings = run_map_check(sources, [mdmark], deadline)
    except LimitExceededError as error:
        # 期限までに終わらない: 対象の文書ごとに、書き込みを止める 1 件を返す
        return _shared_violations(sources, _limit_violation(error))
    except MdmarkCheckError as error:
        # mdmark の点検が失敗した: 対象の文書ごとに、書き込みを止める 1 件を返す
        return _shared_violations(
            sources,
            {
                "path": "$",
                "rule": f"1 行目: mdmark の点検が失敗しました: {error.message}",
                "fix": "PATH の mdmark の CLI が check --config を実行できるかを確認する",
            },
        )
    return [
        {
            "index": _source_position(finding.path),
            "path": finding.item_path,
            "rule": f"{finding.line} 行目: mdmark/{finding.rule}: {finding.message}",
            "fix": f"map の範囲を書き換えて mdmark の {finding.rule} のずれを無くす",
        }
        for finding in findings
    ]


if __name__ == "__main__":
    sys.exit(main())
