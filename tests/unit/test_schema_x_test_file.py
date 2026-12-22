"""schemas/design/ のスキーマで、テストファイルのキーを持つオブジェクトが x-test-file を持つか確認する単体テスト。"""

from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from ruamel.yaml import YAML

if TYPE_CHECKING:
    from collections.abc import Iterator

type Schema = dict[str, object]

# リポジトリ直下の schemas/design/
_DESIGN_SCHEMAS = Path(__file__).resolve().parents[2] / "schemas" / "design"

# 設計書に対応するテストファイルを記録するキー
_TEST_FILE_KEYS = frozenset({"test_file", "test_files"})


def _load(path: Path) -> Schema:
    """スキーマのファイルを読み込む。"""
    # ruamel.yaml の load は戻り値に型を付けていないので、読み込んだマッピングの型にする
    return cast("Schema", YAML(typ="safe").load(path.read_text(encoding="utf-8")))  # pyright: ignore[reportUnknownMemberType]


def _name(path: Path) -> str:
    """ファイル名を返却する。"""
    return path.name


def _test_file_objects(node: object, pointer: str = "") -> Iterator[tuple[str, Schema]]:
    """スキーマの中にある、テストファイルのキーを持つオブジェクトの位置とスキーマを並べる。"""
    # 辞書: スキーマとして確認し、キーごとの値をたどる
    if isinstance(node, dict):
        schema = cast("Schema", node)
        properties = schema.get("properties")
        # テストファイルのキーを持つオブジェクト: 位置とスキーマを返却する
        if isinstance(properties, dict) and _TEST_FILE_KEYS & cast("Schema", properties).keys():
            yield pointer, schema
        for key, child in schema.items():
            yield from _test_file_objects(child, f"{pointer}/{key}")
    # リスト（`allOf` など）: 要素ごとにたどる
    elif isinstance(node, list):
        for index, child in enumerate(cast("list[object]", node)):
            yield from _test_file_objects(child, f"{pointer}/{index}")


@pytest.mark.parametrize("path", sorted(_DESIGN_SCHEMAS.glob("*.schema.yaml")), ids=_name)
def test_schema_x_test_file(path: Path) -> None:
    """テストファイルのキーを持つオブジェクトは、そのキーを x-test-file で指す（正常系）。"""
    # 実行
    missing = [
        pointer
        for pointer, schema in _test_file_objects(_load(path))
        if schema.get("x-test-file")
        not in _TEST_FILE_KEYS & cast("Schema", schema["properties"]).keys()
    ]
    # 検証
    assert missing == [], "x-test-file を持たないか、別のキーを指すオブジェクト"
