"""Pages 成果物の作成（scripts/build_pages.py）を対象にした結合テスト。"""

import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from conftest import Completed, HangingNpx

# conftest にある fixture の型
type RunScript = Callable[..., Completed]
type RepoFactory = Callable[[dict[str, str]], Path]
type SetLimit = Callable[[str, float], Path]
type ReplaceGithub = Callable[[Mapping[str, Sequence[str]]], None]

# 本物の変換スクリプトを呼ぶ変換コマンド。一時フォルダから、リポジトリのスクリプトを絶対パスで呼ぶ
_CONVERTER_RUN = [
    "uv",
    "run",
    "--frozen",
    "--script",
    str(Path(__file__).resolve().parents[3] / "scripts" / "knowledge_markdown.py"),
]

# 固定の Markdown を出す変換のコマンド
_FIXED_RUN = [sys.executable, "-c", "import sys; sys.stdin.read(); print('# 本文')"]

# 標準エラーに 1 行出して終了コード 1 で終わる変換のコマンド
_FAILING_RUN = [
    sys.executable,
    "-c",
    "import sys; sys.stdin.read(); sys.stderr.write('converter broken\\n'); sys.exit(1)",
]

# 標準エラーに 1 行出して終了コード 1 で終わる npx の差し替え
_FAILING_NPX = (
    f"#!{sys.executable}\nimport sys\nsys.stderr.write('mdmark broken\\n')\nsys.exit(1)\n"
)

# 公開の文書 a。b の項目、internal の文書 c、別の配信元の文書 2 件を参照する
_DOC_A = (
    "id: a\n"
    "kind: rule\n"
    "name: 文書 A\n"
    "description: A の文書\n"
    "visibility: public\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 公開 A の本文\n"
    "  - id: link\n"
    "    name: 参照\n"
    "    body: '[B の手順](id:b#step) と [C](id:c#step) と"
    " [導入](id:dev-docs/guide-setup-install) と [要求](id:voice-input/IF-1#request)'\n"
)

# 公開の文書 b
_DOC_B = (
    "id: b\n"
    "kind: rule\n"
    "name: 文書 B\n"
    "description: B の文書\n"
    "visibility: public\n"
    "items:\n"
    "  - id: step\n"
    "    name: 手順\n"
    "    body: 公開 B の本文\n"
)

# internal の文書 c
_DOC_C = (
    "id: c\n"
    "kind: rule\n"
    "name: 文書 C\n"
    "description: C の文書\n"
    "visibility: internal\n"
    "items:\n"
    "  - id: step\n"
    "    name: 手順\n"
    "    body: 非公開 C の本文\n"
)

# documents[] にどの文書も無い ID を参照する公開の文書 a
_DOC_A_MISSING = (
    "id: a\n"
    "kind: rule\n"
    "name: 文書 A\n"
    "description: A の文書\n"
    "visibility: public\n"
    "items:\n"
    "  - id: link\n"
    "    name: 参照\n"
    "    body: '[無い文書](id:missing)'\n"
)

# 一覧に無い配信元を参照する公開の文書 a
_DOC_A_UNKNOWN_SOURCE = (
    "id: a\n"
    "kind: rule\n"
    "name: 文書 A\n"
    "description: A の文書\n"
    "visibility: public\n"
    "items:\n"
    "  - id: link\n"
    "    name: 参照\n"
    "    body: '[導入](id:dev-doc/guide-setup-install)'\n"
)

# 別の配信元に無い文書を参照する公開の文書 a
_DOC_A_MISSING_SOURCE_DOC = (
    "id: a\n"
    "kind: rule\n"
    "name: 文書 A\n"
    "description: A の文書\n"
    "visibility: public\n"
    "items:\n"
    "  - id: link\n"
    "    name: 参照\n"
    "    body: '[無い文書](id:dev-docs/no-such-doc)'\n"
)

# 別の配信元のリポジトリ名と、develop にあるファイル
_REMOTES = {
    "dev-docs": ["docs/guide/導入/guide-setup-install.yaml"],
    "voice-paste": ["docs/interface/IF-1.py.yaml"],
}


def _config(run: list[str]) -> str:
    """docs/rule/ の文書を、渡したコマンドで変換する project-index.yaml を返す。"""
    # run は JSON の配列で書く（JSON は YAML として読める）
    return (
        'version: "3"\n'
        "name: knowledge\n"
        "converters:\n"
        "  - id: knowledge-markdown\n"
        f"    run: {json.dumps(run)}\n"
        "documents:\n"
        "  - id: rule\n"
        "    paths:\n"
        "      - docs/rule/*.yaml\n"
        "    schema: schemas/rule.schema.yaml\n"
        "    converter: knowledge-markdown\n"
    )


def test_normal(
    run_script: RunScript, repo_factory: RepoFactory, replace_github: ReplaceGithub
) -> None:
    """公開の文書のみを 1 枚の HTML にまとめ、終了コード 0 で終わる（正常系）。"""
    # 準備
    replace_github(_REMOTES)
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A,
            "docs/rule/b.yaml": _DOC_B,
            "docs/rule/c.yaml": _DOC_C,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    html = (root / "_site" / "index.html").read_text(encoding="utf-8")
    assert result.exit_code == 0
    assert sorted(path.name for path in (root / "_site").iterdir()) == ["index.html"]
    assert "公開 A の本文" in html
    assert "公開 B の本文" in html
    assert "非公開 C の本文" not in html
    assert "(./b.md#手順)" in html
    assert "(https://github.com/shuhei1101/knowledge/blob/develop/docs/rule/c.yaml)" in html
    assert (
        "(https://github.com/shuhei1101/dev-docs/blob/develop/"
        "docs/guide/%E5%B0%8E%E5%85%A5/guide-setup-install.yaml)"
    ) in html
    assert (
        "(https://github.com/shuhei1101/voice-paste/blob/develop/docs/interface/IF-1.py.yaml)"
        in html
    )


def test_error_when_converter_fails(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """変換のスクリプトが失敗した文書で止め、出力を残さずに終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _config(_FAILING_RUN),
            "docs/rule/a.yaml": _DOC_A,
            "docs/rule/b.yaml": _DOC_B,
            "docs/rule/c.yaml": _DOC_C,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 1
    assert "docs/rule/a.yaml" in result.stderr
    assert "converter broken" in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_reference_missing(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """documents に無い ID への参照があれば、出力を残さずに終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A_MISSING,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 1
    assert "docs/rule/a.yaml" in result.stderr
    assert "missing" in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_mdmark_fails(
    run_script: RunScript,
    repo_factory: RepoFactory,
    replace_github: ReplaceGithub,
    tmp_path: Path,
) -> None:
    """mdmark の build が失敗すれば、出力を残さずに終わる（異常系）。"""
    # 準備
    replace_github(_REMOTES)
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A,
            "docs/rule/b.yaml": _DOC_B,
            "docs/rule/c.yaml": _DOC_C,
        }
    )
    npx_dir = tmp_path / "npx-bin"
    npx_dir.mkdir()
    npx = npx_dir / "npx"
    npx.write_text(_FAILING_NPX, encoding="utf-8")
    npx.chmod(0o755)
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"], path_prefix=npx_dir)
    # 検証
    assert result.exit_code == 1
    assert "mdmark broken" in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_no_public(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """公開の文書が 0 件なら成果物を作り始めずに終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/c.yaml": _DOC_C,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 2
    assert "visibility: public の文書がありません" in result.stderr


def test_error_when_config_missing(run_script: RunScript, tmp_path: Path) -> None:
    """project-index.yaml が無いか読めなければ成果物を作り始めずに終わる（異常系）。"""
    # 準備
    root = tmp_path / "empty"
    root.mkdir()
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 2
    assert "project-index.yaml がありません" in result.stderr


def test_error_when_source_unknown(
    run_script: RunScript, repo_factory: RepoFactory, replace_github: ReplaceGithub
) -> None:
    """一覧に無い配信元の ID への参照があれば、出力を残さずに終わる（異常系）。"""
    # 準備
    replace_github(_REMOTES)
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A_UNKNOWN_SOURCE,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 1
    assert "docs/rule/a.yaml" in result.stderr
    assert "dev-doc/guide-setup-install" in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_source_fetch_fails(
    run_script: RunScript, repo_factory: RepoFactory, replace_github: ReplaceGithub
) -> None:
    """git が失敗すれば、出力を残さずに終わる（異常系）。"""
    # 準備
    replace_github({})
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A,
            "docs/rule/b.yaml": _DOC_B,
            "docs/rule/c.yaml": _DOC_C,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 1
    assert "dev-docs: " in result.stderr
    assert "fatal: " in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_source_document_missing(
    run_script: RunScript, repo_factory: RepoFactory, replace_github: ReplaceGithub
) -> None:
    """別の配信元のファイル一覧で文書を 1 件に特定できなければ、出力を残さずに終わる（異常系）。"""
    # 準備
    replace_github(_REMOTES)
    root = repo_factory(
        {
            "project-index.yaml": _config(_CONVERTER_RUN),
            "docs/rule/a.yaml": _DOC_A_MISSING_SOURCE_DOC,
        }
    )
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 1
    assert "docs/rule/a.yaml" in result.stderr
    assert "dev-docs/no-such-doc" in result.stderr
    assert not (root / "_site" / "index.html").exists()


def test_error_when_limit_exceeded(
    run_script: RunScript,
    repo_factory: RepoFactory,
    set_limit: SetLimit,
    hanging_npx: HangingNpx,
) -> None:
    """上限までに終わらない子プロセスを停止し、出力を残さずに終わる（異常系）。"""
    # 準備
    set_limit("timeouts.build_pages.limit_sec", 5)
    root = repo_factory({"project-index.yaml": _config(_FIXED_RUN), "docs/rule/b.yaml": _DOC_B})
    # 実行
    result = run_script(
        "build_pages", root, args=["--out", "_site"], path_prefix=hanging_npx.bin_dir
    )
    # 検証
    assert result.exit_code == 1
    assert (
        "mdmark の build が 5 秒で終わりませんでした（設定: timeouts.build_pages.limit_sec）"
        in result.stderr
    )
    assert hanging_npx.is_child_gone()
    assert not (root / "_site" / "index.html").exists()


def test_error_when_settings_invalid(
    run_script: RunScript, repo_factory: RepoFactory, set_limit: SetLimit
) -> None:
    """許可する範囲に無い上限があれば、成果物を作り始めずに終わる（異常系）。"""
    # 準備
    config = set_limit("timeouts.build_pages.limit_sec", 0)
    root = repo_factory({"project-index.yaml": _config(_FIXED_RUN), "docs/rule/b.yaml": _DOC_B})
    # 実行
    result = run_script("build_pages", root, args=["--out", "_site"])
    # 検証
    assert result.exit_code == 2
    assert (
        f"{config}: timeouts.build_pages.limit_sec: 0 より大きい数ではありません（0）"
        in result.stderr
    )
    assert not (root / "_site").exists()
