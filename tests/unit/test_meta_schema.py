"""schemas/meta.schema.yaml が持つ、表し方と図の種類を表す語彙を、dev-docs が変換に使う型と照合する単体テスト。"""

from pathlib import Path
from typing import cast, get_args

import pytest
from dev_docs.features.convert.types import DiagramKind, Shape  # pyright: ignore[reportMissingTypeStubs]
from ruamel.yaml import YAML

# リポジトリ直下の schemas/meta.schema.yaml
_META_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "meta.schema.yaml"


def _enum(key: str) -> frozenset[str]:
    """メタスキーマの properties.{key}.enum を集合で返却する。"""
    text = _META_SCHEMA.read_text(encoding="utf-8")
    # ruamel.yaml の load は戻り値に型を付けていないので、読んだマッピングの型にする
    schema = cast(
        "dict[str, dict[str, dict[str, list[str]]]]",
        YAML(typ="safe").load(text),  # pyright: ignore[reportUnknownMemberType]
    )
    return frozenset(schema["properties"][key]["enum"])


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        # Shape の body は項目本文の表し方で、メタスキーマの x-shape には記載しない
        pytest.param("x-shape", frozenset(get_args(Shape.__value__)) - {"body"}, id="x_shape"),
        pytest.param("x-diagram", frozenset(get_args(DiagramKind.__value__)), id="x_diagram"),
    ],
)
def test_meta_schema(key: str, expected: frozenset[str]) -> None:
    """メタスキーマの enum が dev-docs の変換に使う型と一致する（正常系）。"""
    # 実行
    result = _enum(key)
    # 検証
    assert result - expected == frozenset(), "メタスキーマにのみある値"
    assert expected - result == frozenset(), "dev-docs が変換に使う型にのみある値"
