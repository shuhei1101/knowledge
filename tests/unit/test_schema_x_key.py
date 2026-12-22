"""schemas/ のスキーマで、要素が name を持つ配列が x-key を持つか確認する単体テスト。"""

from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from ruamel.yaml import YAML

if TYPE_CHECKING:
    from collections.abc import Iterator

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
    node: object = _DOCUMENTS[target]
    for part in pointer.strip("/").split("/"):
        node = cast("Schema", node)[part]
    return target, cast("Schema", node)


def _property_names(path: Path, schema: Schema) -> frozenset[str]:
    """`$ref` と組み合わせのキーをたどり、オブジェクトが持つキーの名前を集める。"""
    names = frozenset(cast("Schema", schema.get("properties", {})))
    if "$ref" in schema:
        names |= _property_names(*_resolve(path, cast("str", schema["$ref"])))
    for key in _COMPOSITION_KEYS:
        for part in cast("list[Schema]", schema.get(key, [])):
            names |= _property_names(path, part)
    return names


def _arrays(node: object, pointer: str = "") -> Iterator[tuple[str, Schema]]:
    """スキーマの中にある、要素のスキーマを持つ配列の位置とスキーマを並べる。"""
    if isinstance(node, dict):
        schema = cast("Schema", node)
        if schema.get("type") == "array" and isinstance(schema.get("items"), dict):
            yield pointer, schema
        for key, child in schema.items():
            yield from _arrays(child, f"{pointer}/{key}")
    elif isinstance(node, list):
        for index, child in enumerate(cast("list[object]", node)):
            yield from _arrays(child, f"{pointer}/{index}")


@pytest.mark.parametrize("path", _DOCUMENTS, ids=_name)
def test_schema_x_key(path: Path) -> None:
    """要素が name を持つ配列は、要素が持つキーを x-key で指す（正常系）。"""
    # 実行
    missing = [
        pointer
        for pointer, array in _arrays(_DOCUMENTS[path])
        if "name" in (names := _property_names(path, cast("Schema", array["items"])))
        and array.get("x-key") not in names
    ]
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
