"""schemas/ のスキーマで、要素を名前か ID で指せる配列が x-key を持つか確認する単体テスト。"""

from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

import pytest
from ruamel.yaml import YAML

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

type Schema = dict[str, object]

# リポジトリ直下の schemas/
_SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"

# 複数のスキーマを組み合わせるキー
_COMPOSITION_KEYS = ("allOf", "anyOf", "oneOf")


def _load(path: Path) -> Schema:
    """スキーマのファイルを読み込む。"""
    # ruamel.yaml の load は戻り値に型を付けていないので、読み込んだマッピングの型にする
    return cast("Schema", YAML(typ="safe").load(path.read_text(encoding="utf-8")))  # pyright: ignore[reportUnknownMemberType]


_DOCUMENTS = {path: _load(path) for path in sorted(_SCHEMAS.rglob("*.schema.yaml"))}


def _name(path: Path) -> str:
    """schemas/ からの相対パスを返却する。"""
    return path.relative_to(_SCHEMAS).as_posix()


# `items` を必須にする種類のスキーマ
_ITEMS_KINDS = [
    path
    for path, document in _DOCUMENTS.items()
    if "items" in cast("list[str]", document.get("required", [])) and "allOf" in document
]


def _resolve(path: Path, reference: str) -> tuple[Path, Schema]:
    """`$ref` が指すファイルとスキーマを返却する。"""
    file, _, pointer = reference.partition("#")
    target = (path.parent / file).resolve() if file else path
    node = _DOCUMENTS[target]
    for part in pointer.strip("/").split("/"):
        node = cast("Schema", node[part])
    return target, node


def _names(
    path: Path, schema: Schema, keyword: Literal["properties", "required"]
) -> frozenset[str]:
    """`$ref` と組み合わせのキーをたどり、オブジェクトが持つキー（`required` は必須のキー）の名前を集める。"""
    names = frozenset(cast("Iterable[str]", schema.get(keyword, ())))
    # 別の定義を指すスキーマ: 指す先が持つ名前を加える
    if "$ref" in schema:
        names |= _names(*_resolve(path, cast("str", schema["$ref"])), keyword)
    for key in _COMPOSITION_KEYS:
        for part in cast("list[Schema]", schema.get(key, [])):
            names |= _names(path, part, keyword)
    return names


def _lacks_x_key(path: Path, array: Schema) -> bool:
    """要素を名前か ID で指せる配列に、要素が持つキーを指す x-key が無いかを返却する。"""
    element = cast("Schema", array["items"])
    names = _names(path, element, "properties")
    # 要素が name も必須の id も持たない: 要素を名前で指せないため、x-key を求めない
    if "name" not in names and "id" not in _names(path, element, "required"):
        return False
    return array.get("x-key") not in names


def _arrays(node: object, pointer: str = "") -> Iterator[tuple[str, Schema]]:
    """スキーマの中にある、要素のスキーマを持つ配列の位置とスキーマを並べる。"""
    # 辞書: スキーマとして確認し、キーごとの値をたどる
    if isinstance(node, dict):
        schema = cast("Schema", node)
        # 要素のスキーマを持つ配列: 位置とスキーマを返却する。
        # `type: array` の無い `properties.items`（allOf で取り込む項目への追加の指定）は対象外で、
        # `test_schema_x_key_when_items_kind` で確認する
        if schema.get("type") == "array" and isinstance(schema.get("items"), dict):
            yield pointer, schema
        for key, child in schema.items():
            yield from _arrays(child, f"{pointer}/{key}")
    # リスト（`allOf` など）: 要素ごとにたどる
    elif isinstance(node, list):
        for index, child in enumerate(cast("list[object]", node)):
            yield from _arrays(child, f"{pointer}/{index}")


@pytest.mark.parametrize("path", _DOCUMENTS, ids=_name)
def test_schema_x_key(path: Path) -> None:
    """要素が name か必須の id を持つ配列は、要素が持つキーを x-key で指す（正常系）。"""
    # 実行
    missing = [pointer for pointer, array in _arrays(_DOCUMENTS[path]) if _lacks_x_key(path, array)]
    # 検証
    assert missing == [], "x-key を持たないか、要素に無いキーを指す配列"


@pytest.mark.parametrize("path", _ITEMS_KINDS, ids=_name)
def test_schema_x_key_when_items_kind(path: Path) -> None:
    """allOf で取り込む items の x-key を、種類のスキーマの properties に持つ（正常系）。"""
    # 準備
    properties = cast("dict[str, Schema]", _DOCUMENTS[path]["properties"])
    # 実行
    x_key = properties.get("items", {}).get("x-key")
    # 検証
    assert x_key in {"id", "name"}, "properties.items の x-key"
