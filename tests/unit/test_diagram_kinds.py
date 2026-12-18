"""設計書スキーマにある図ノードの kind・線の line を、dev-docs が定義する図の種類と照合する単体テスト。"""

import json
import re
from importlib.resources import files
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from ruamel.yaml import YAML

if TYPE_CHECKING:
    from collections.abc import Callable

# リポジトリ直下の schemas/design/common.schema.yaml
_COMMON_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "design" / "common.schema.yaml"

# description の「記載しなければ `{値}`」から既定の値を取り出す
_DEFAULT_PATTERN = re.compile(r"記載しなければ `([^`]+)`")


def _schema_key(path: tuple[str, ...]) -> dict[str, object]:
    """common.schema.yaml で path が指す位置にあるキーの定義を返却する。"""
    text = _COMMON_SCHEMA.read_text(encoding="utf-8")
    # ruamel.yaml の load は戻り値に型を付けていないので、取得したマッピングの型にする
    node = cast("dict[str, object]", YAML(typ="safe").load(text))  # pyright: ignore[reportUnknownMemberType]
    for part in path:
        node = cast("dict[str, object]", node[part])
    return node


def _schema_vocabulary(path: tuple[str, ...]) -> tuple[frozenset[str], str]:
    """キーが持つ enum の集合と、description に記載した既定の値を返却する。"""
    key = _schema_key(path)
    match = _DEFAULT_PATTERN.search(cast("str", key["description"]))
    assert match is not None, "description に既定の値が無い"
    return frozenset(cast("list[str]", key["enum"])), match.group(1)


def _dev_docs_kinds() -> dict[str, object]:
    """dev-docs パッケージの diagram_kinds.json を返却する。"""
    text = (
        files("dev_docs.features.convert")
        .joinpath("diagram_kinds.json")
        .read_text(encoding="utf-8")
    )
    return cast("dict[str, object]", json.loads(text))


def _dev_docs_node_kinds() -> tuple[frozenset[str], str]:
    """dev-docs が定義するノード種類の集合と既定の種類を返却する。"""
    kinds = _dev_docs_kinds()
    return frozenset(cast("dict[str, object]", kinds["node_kinds"])), cast(
        "str", kinds["default_node_kind"]
    )


def _dev_docs_lines() -> tuple[frozenset[str], str]:
    """dev-docs が定義する線種の集合（既定の線を含む）と既定の線を返却する。"""
    kinds = _dev_docs_kinds()
    default = cast("str", kinds["default_line"])
    # map.lines は既定の線を除く線の種類を持つので、既定の線を加える
    map_kinds = cast("dict[str, object]", kinds["map"])
    lines = frozenset(cast("dict[str, object]", map_kinds["lines"])) | {default}
    return lines, default


@pytest.mark.parametrize(
    ("path", "load_expected"),
    [
        pytest.param(
            ("$defs", "flowchart_node", "properties", "kind"), _dev_docs_node_kinds, id="node_kind"
        ),
        pytest.param(
            ("$defs", "flowchart", "properties", "edges", "items", "properties", "line"),
            _dev_docs_lines,
            id="edge_line",
        ),
    ],
)
def test_diagram_kinds(
    path: tuple[str, ...], load_expected: Callable[[], tuple[frozenset[str], str]]
) -> None:
    """スキーマの enum と既定が、dev-docs の定義する図の種類と一致する（正常系）。"""
    # 準備
    expected_values, expected_default = load_expected()
    # 実行
    values, default = _schema_vocabulary(path)
    # 検証
    assert values - expected_values == frozenset(), "スキーマにのみある値"
    assert expected_values - values == frozenset(), "dev-docs が定義する図の種類にのみある値"
    assert default == expected_default, "既定値の食い違い"
