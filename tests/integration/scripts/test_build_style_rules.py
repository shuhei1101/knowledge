"""文体のルールのコピーの作成（scripts/build_style_rules.py）を対象にした結合テスト。"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from conftest import Completed

# conftest にある fixture の型
type RunScript = Callable[..., Completed]

# 原本の規約とコピーの置き場所
_SOURCE = Path("docs/rule/convention-writing-style.yaml")
_COPY = Path("plugins/slop-check/hooks/session-start/writing-style-rules.json")

# 項目 style-rules-01 の body
_BODY = (
    "全てに、次の 5 ルールを適用する。\n\n| # | ルール |\n| --- | --- |\n| 1 | 硬い文体で記載する |"
)

# 項目 style-rules-01 を持つ規約
_RULE = (
    "id: convention-writing-style\n"
    "kind: rule\n"
    "name: 文章の書き方\n"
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
    "      | --- | --- |\n"
    "      | 1 | 硬い文体で記載する |\n"
)

# 項目 style-rules-01 を持たない規約
_RULE_WITHOUT_ITEM = (
    "id: convention-writing-style\n"
    "kind: rule\n"
    "name: 文章の書き方\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 概要の本文。\n"
)

# 前回のコピー
_OLD_COPY = '{\n  "source": "convention-writing-style#style-rules-01",\n  "text": "前回"\n}\n'


def _repo(root: Path, rule: str | None, copy: str | None) -> Path:
    """規約（rule が None なら持たない）とコピー（copy が None なら持たない）を持つリポジトリ直下を作る。"""
    (root / _COPY).parent.mkdir(parents=True)
    if rule is not None:
        (root / _SOURCE).parent.mkdir(parents=True)
        (root / _SOURCE).write_text(rule, encoding="utf-8")
    if copy is not None:
        (root / _COPY).write_text(copy, encoding="utf-8")
    return root


def test_normal(run_script: RunScript, tmp_path: Path) -> None:
    """規約の文体のルールの項目から、フックが読み込む JSON のコピーを書き出す（正常系）。"""
    # 準備
    root = _repo(tmp_path / "repo", _RULE, None)
    # 実行
    first = run_script("build_style_rules", root)
    copied = (root / _COPY).read_bytes()
    second = run_script("build_style_rules", root)
    # 検証
    assert first.exit_code == 0
    assert second.exit_code == 0
    data = cast("dict[str, object]", json.loads(copied.decode("utf-8")))
    assert list(data) == ["source", "text"]
    assert data["source"] == "convention-writing-style#style-rules-01"
    assert data["text"] == _BODY
    assert (root / _COPY).read_bytes() == copied


def test_error_when_source_missing(run_script: RunScript, tmp_path: Path) -> None:
    """規約の YAML が無ければ、コピーを書き換えずに終わる（異常系）。"""
    # 準備
    root = _repo(tmp_path / "repo", None, _OLD_COPY)
    # 実行
    result = run_script("build_style_rules", root)
    # 検証
    assert result.exit_code == 2
    assert "docs/rule/convention-writing-style.yaml" in result.stderr
    assert (root / _COPY).read_text(encoding="utf-8") == _OLD_COPY


def test_error_when_item_missing(run_script: RunScript, tmp_path: Path) -> None:
    """規約に項目 style-rules-01 が無ければ、コピーを書き換えずに終わる（異常系）。"""
    # 準備
    root = _repo(tmp_path / "repo", _RULE_WITHOUT_ITEM, _OLD_COPY)
    # 実行
    result = run_script("build_style_rules", root)
    # 検証
    assert result.exit_code == 2
    assert "docs/rule/convention-writing-style.yaml" in result.stderr
    assert "style-rules-01" in result.stderr
    assert (root / _COPY).read_text(encoding="utf-8") == _OLD_COPY


def test_normal_when_called_as_generator(run_script: RunScript, tmp_path: Path) -> None:
    """書き込んだ規約のパスを引数に受けても、原本からコピーを再作成する（正常系）。"""
    # 準備
    root = _repo(tmp_path / "repo", _RULE, None)
    run_script("build_style_rules", root)
    expected = (root / _COPY).read_bytes()
    (root / _COPY).write_text(_OLD_COPY, encoding="utf-8")
    # 実行
    result = run_script("build_style_rules", root, args=["docs/rule/dev-branch-strategy.yaml"])
    # 検証
    assert result.exit_code == 0
    assert (root / _COPY).read_bytes() == expected
