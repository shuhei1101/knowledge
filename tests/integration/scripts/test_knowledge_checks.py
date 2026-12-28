"""文書の違反検査（scripts/knowledge_checks.py）の結合テスト。"""

import hashlib
import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict, cast

from _common import MDMARK_REF

if TYPE_CHECKING:
    import pytest
    from conftest import Completed

# conftest の fixture の型
type RunScript = Callable[..., Completed]
type RepoFactory = Callable[[dict[str, str]], Path]
type SetLimit = Callable[[str, float], Path]


class _Violation(TypedDict):
    """標準出力の配列に並ぶ違反 1 件。"""

    index: int
    path: str
    rule: str
    fix: str


# 項目 x を持つ配信元の文書
_DOC_A = "id: a\nkind: rule\nname: A\ndescription: A の文書\nitems:\n  - id: x\n    name: X\n    body: 本文\n"


def _to_stdin(*documents: str) -> str:
    """文書の YAML を、project-index が標準入力に渡す文書の JSON 配列にする。"""
    return json.dumps(
        [
            {"id": f"doc-{position}", "kind": "rule", "body": document}
            for position, document in enumerate(documents)
        ],
        ensure_ascii=False,
    )


def _hashes(root: Path) -> dict[str, str]:
    """フォルダ配下の全ファイルのハッシュを返す。"""
    return {
        str(file.relative_to(root)): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in sorted(root.rglob("*"))
        if file.is_file()
    }


def test_normal(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """違反の無い文書に空の配列を返す（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    before = _hashes(root)
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      [A](id:a#x)\n"
        "related:\n"
        "  - to: a\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []
    assert _hashes(root) == before


def test_normal_when_violations(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """項目の ID の重複・参照切れを全て配列で返す（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: 本文。\n"
        "  - id: p\n"
        "    body: 本文。\n"
        "  - id: q\n"
        "    body: '[B](id:missing)'\n"
        "related:\n"
        "  - to: missing\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [v["path"] for v in violations] == [
        "items[1].id",
        "items[2].body",
        "related[0].to",
    ]
    # rule 先頭の行番号が、文書内の該当する行を指す
    assert [v["rule"].split(": ")[0] for v in violations] == ["5 行目", "8 行目", "10 行目"]


def test_normal_when_word_list_examples_fail(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """対応表の行にある examples が照合と合わなければ、1 件 1 違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    (root / "docs" / "word-list").mkdir()
    stdin = (
        "id: self\n"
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
    lines = stdin.splitlines()
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == [
        "entries[0].examples.hit[0]",
        "entries[1].examples.pass[0]",
        "entries[2].pattern",
    ]
    # rule 先頭の行番号が、文書内の該当する行を指す
    for violation, text in zip(violations, ["直した", "形式", "形("], strict=True):
        number = int(violation["rule"].split(" 行目")[0])
        assert text in lines[number - 1]


# docs/rule/*.yaml の行が alias_type を持ち、docs/word-list/*.yaml の行は持たない project-index.yaml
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


def test_normal_when_aliases_collide(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """ほかの文書の name・aliases と正規化して一致する aliases を、1 件 1 違反で返す（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _ALIAS_CONFIG,
            "docs/rule/a.yaml": "id: a\nname: Alpha 規約\naliases:\n  - アルファ\n",
            # 書き込む前の b
            "docs/rule/b.yaml": "id: b\nname: B\naliases:\n  - ベータ\n",
            "docs/word-list/w.yaml": "id: w\nname: 単語表\n",
        }
    )
    stdin = (
        "id: b\nname: B\naliases:\n  - ' ａｌｐｈａ 規約 '\n  - アルファ\n  - ベータ\n  - 単語表\n"
    )
    lines = stdin.splitlines()
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["aliases[0]", "aliases[1]"]
    assert "`a` の name" in violations[0]["rule"]
    assert "`a` の aliases" in violations[1]["rule"]
    # rule 先頭の行番号が、文書内の該当する行を指す
    for violation, text in zip(violations, ["ａｌｐｈａ", "アルファ"], strict=True):
        number = int(violation["rule"].split(" 行目")[0])
        assert text in lines[number - 1]


# 規約の行（alias_type: doc）と用語集の行（records: terms・alias_type: term）を持つ project-index.yaml
_TERMS_CONFIG = (
    'version: "3"\n'
    "name: knowledge\n"
    "documents:\n"
    "  - id: rule\n"
    "    paths: [docs/rule/*.yaml]\n"
    "    alias_type: doc\n"
    "  - id: terms\n"
    "    paths: [docs/terms.yaml]\n"
    "    records: terms\n"
    "    alias_type: term\n"
)


def test_normal_when_aliases_collide_with_terms(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """records を持つ行の文書は、要素ごとの name・aliases を照合の相手にする（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _TERMS_CONFIG,
            "docs/terms.yaml": (
                "id: terms\n"
                "name: 用語集\n"
                "terms:\n"
                "  - id: ai-slop\n"
                "    name: AI slop\n"
                "    aliases:\n"
                "      - AI らしい単語\n"
            ),
        }
    )
    stdin = "id: b\nname: B\naliases:\n  - AI らしい単語\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["aliases[0]"]
    assert "`ai-slop` の aliases" in violations[0]["rule"]


def test_normal_when_aliases_duplicate(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """自分の name か前の aliases と正規化して一致する aliases を、1 件 1 違反で返す（正常系）。"""
    # 準備
    root = repo_factory({"project-index.yaml": _ALIAS_CONFIG, "docs/rule/a.yaml": _DOC_A})
    stdin = "id: b\nname: Beta 規約\naliases:\n  - ベータ\n  - ' ｂｅｔａ 規約 '\n  - べーた\n  - ' ベータ '\n"
    lines = stdin.splitlines()
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["aliases[1]", "aliases[3]"]
    assert "name" in violations[0]["rule"]
    assert "aliases[0]" in violations[1]["rule"]
    # rule 先頭の行番号が、文書内の該当する行を指す
    assert violations[0]["rule"].startswith("5 行目: ")
    assert "ｂｅｔａ 規約" in lines[4]
    assert violations[1]["rule"].startswith("7 行目: ")
    assert " ベータ " in lines[6]


def test_normal_when_config_missing(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """project-index.yaml が無ければ aliases を照合せず、path: $ の違反とほかの検査の違反を返す（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    (root / "project-index.yaml").unlink()
    stdin = "id: self\naliases:\n  - アルファ\nitems:\n  - id: p\n    body: '[B](id:missing)'\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert sorted(violation["path"] for violation in violations) == ["$", "items[0].body"]
    config = next(violation for violation in violations if violation["path"] == "$")
    assert "project-index.yaml" in config["rule"]


def test_normal_when_invalid_yaml(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """読めない入力を path: $ の違反 1 件で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = "items:\n  - id: a\n    name: [\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert len(violations) == 1
    assert violations[0]["path"] == "$"
    assert " 行目: " in violations[0]["rule"]


# docs/checksheet/*.yaml の行のみを持つ project-index.yaml
_CHECKSHEET_CONFIG = (
    'version: "3"\n'
    "name: knowledge\n"
    "validators:\n"
    "  - id: knowledge-checks\n"
    "    run: [uv, run, --frozen, --script, scripts/knowledge_checks.py]\n"
    "    on: [write]\n"
    "documents:\n"
    "  - id: checksheet\n"
    "    paths:\n"
    "      - docs/checksheet/*.yaml\n"
    "    schema: schemas/checksheet.schema.yaml\n"
    "    validators:\n"
    "      - knowledge-checks\n"
)


def test_normal_when_aspect_ids_duplicate(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """チェックシートの観点にある要素 ID の重複を、後に出た要素の違反にする（正常系）。"""
    # 準備
    root = repo_factory({"project-index.yaml": _CHECKSHEET_CONFIG})
    stdin = (
        "id: checksheet-review-common\n"
        "kind: checksheet\n"
        "items:\n"
        "  - id: overview\n"
        "    body: 概要。\n"
        "aspects:\n"
        "  - id: aspect-review-common-01\n"
        "    name: A\n"
        "  - id: aspect-review-common-01\n"
        "    name: B\n"
        "  - id: aspect-review-common-02\n"
        "    name: C\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["aspects[1].id"]
    assert "aspects[0]" in violations[0]["rule"]
    assert violations[0]["rule"].startswith("9 行目: ")


# scripts/lint/ の node_modules（textlint の本体とルール）
_LINT_DIR = Path(__file__).resolve().parents[3] / "scripts/lint"
_LINT_MODULES = _LINT_DIR / "node_modules"


def _copy_lint_configs(lint_dir: Path, names: list[str]) -> None:
    """scripts/lint/ の設定ファイルを、差し替えの lint のフォルダへコピーする。"""
    for name in names:
        shutil.copy(_LINT_DIR / name, lint_dir / name)


def test_normal_when_textlint_violations(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """Markdown 項目の textlint error の違反を、元文書の行を指す違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    before = _hashes(root)
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      概要を示す。\n"
        "      これはテストのためにここにある文で、助詞が重なるかを確かめるための文である。\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert violations[0]["rule"].startswith(
        "6 行目: textlint/ja-technical-writing/no-doubled-joshi: "
    )
    assert _hashes(root) == before


def test_normal_when_body_chains_no(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """段落と表のセルにある「の」の連鎖を、元文書の行を指す no-noun-no-chain の違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    before = _hashes(root)
    # 段落が文書の 5 行目、表のセルが文書の 9 行目
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      文書の検索の条件を確認する。\n"
        "\n"
        "      | 番号 | 例 |\n"
        "      | --- | --- |\n"
        "      | 1 | MCP のツールの完全名 |\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[dict[str, str]]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body", "items[0].body"]
    assert sorted(violation["rule"].split(": ")[0] for violation in violations) == [
        "5 行目",
        "9 行目",
    ]
    assert all(": textlint/no-noun-no-chain: " in violation["rule"] for violation in violations)
    assert _hashes(root) == before


def test_normal_when_bad_example_in_inline_code(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """インラインコードで囲んだ悪い例は 1 つの単語として扱い、違反にしない（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      | 悪い例 | 良い例 |\n"
        "      | --- | --- |\n"
        "      | `文書の検索の条件` | 文書検索の条件 |\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


def test_normal_when_guide_lead_textlint(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """手順書の直下の lead にもユーザー向けの textlint を適用し、違反を lead のパスで返す（正常系）。"""
    # 準備
    # 使い方の文書を配信する配信元（docs/guide/*/*.yaml の行のみ）
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "validators:\n"
                "  - id: knowledge-checks\n"
                "    run: [uv, run, --frozen, --script, scripts/knowledge_checks.py]\n"
                "    on: [write]\n"
                "documents:\n"
                "  - id: guide\n"
                "    paths:\n"
                "      - docs/guide/*/*.yaml\n"
                "    schema: schemas/guide.schema.yaml\n"
                "    validators:\n"
                "      - knowledge-checks\n"
            ),
        }
    )
    stdin = (
        "id: self\n"
        "kind: guide\n"
        "lead: |-\n"
        "  設定方法を説明します。\n"
        "  設定が必要である。\n"
        "steps:\n"
        "  - body: |-\n"
        "      設定を開く。\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[dict[str, str]]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["lead"]
    assert violations[0]["rule"].startswith("5 行目: textlint/")


def test_normal_when_user_doc_mixes_styles(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """kind が guide の文書はユーザー向けの文体の設定で検査し、本文の常体の文を違反にする（正常系）。"""
    # 準備
    # 使い方の文書を配信する配信元（docs/guide/*.yaml の行のみ）
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "validators:\n"
                "  - id: knowledge-checks\n"
                "    run: [uv, run, --frozen, --script, scripts/knowledge_checks.py]\n"
                "    on: [write]\n"
                "documents:\n"
                "  - id: guide\n"
                "    paths:\n"
                "      - docs/guide/*.yaml\n"
                "    schema: schemas/guide.schema.yaml\n"
                "    validators:\n"
                "      - knowledge-checks\n"
            ),
            "schemas/guide.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 使い方\n"
                "allOf:\n"
                "  - $ref: knowledge-common.schema.yaml#/$defs/metadata\n"
                "properties:\n"
                "  kind:\n"
                "    const: guide\n"
            ),
        }
    )
    stdin = (
        "id: self\n"
        "kind: guide\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      設定方法を説明します。\n"
        "      設定が必要である。\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[dict[str, str]]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert violations[0]["rule"].startswith(
        "7 行目: textlint/ja-technical-writing/no-mix-dearu-desumasu: "
    )


def test_normal_when_developer_doc_mixes_styles(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """kind が guide でない文書は開発者向けの文体の設定で検査し、本文の敬体の文を違反にする（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = (
        "id: self\n"
        "kind: rule\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      設定方法を説明します。\n"
        "      設定が必要である。\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[dict[str, str]]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert violations[0]["rule"].startswith(
        "6 行目: textlint/ja-technical-writing/no-mix-dearu-desumasu: "
    )


def test_normal_when_textlint_warning_only(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """警告にしたルールの違反は返さず、空の配列を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    # 既定の設定は警告にするルールを持たないため、one-sentence-per-line のみを警告にした lint のフォルダを作る
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    (lint_dir / ".textlintrc.json").write_text(
        '{"rules": {"one-sentence-per-line": {"severity": "warning"}}}\n', encoding="utf-8"
    )
    _copy_lint_configs(
        lint_dir, [".markdownlint-cli2.jsonc", "no-inline-strong.mjs", ".yamllint.yaml"]
    )
    (lint_dir / "node_modules").symlink_to(_LINT_MODULES)
    stdin = "id: self\nitems:\n  - id: p\n    body: A です。B です。\n"
    # 実行
    result = run_script(
        "knowledge_checks", root, _to_stdin(stdin), args=["--lint-dir", str(lint_dir)]
    )
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


def test_normal_when_textlint_missing(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """textlint が見つからなければ、path: $ の違反 1 件とほかの検査の違反を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    (lint_dir / ".textlintrc.json").write_text('{"rules": {}}\n', encoding="utf-8")
    _copy_lint_configs(lint_dir, [".yamllint.yaml"])
    stdin = "id: self\nitems:\n  - id: p\n    body: '[B](id:missing)'\n"
    # 実行
    result = run_script(
        "knowledge_checks", root, _to_stdin(stdin), args=["--lint-dir", str(lint_dir)]
    )
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body", "$"]
    assert "markdownlint-cli2" in violations[1]["rule"]
    assert "textlint" in violations[1]["rule"]
    assert str(lint_dir) in violations[1]["rule"]
    assert "npm ci --prefix scripts/lint" in violations[1]["fix"]


def test_normal_when_textlint_fails(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """textlint の終了コードが 0・1 でなければ、path: $ の違反 1 件を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    bin_dir = lint_dir / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    (lint_dir / ".textlintrc.json").write_text('{"rules": {}}\n', encoding="utf-8")
    textlint = bin_dir / "textlint"
    textlint.write_text("#!/bin/sh\necho 設定を読めません >&2\nexit 2\n", encoding="utf-8")
    textlint.chmod(0o700)
    markdownlint = bin_dir / "markdownlint-cli2"
    markdownlint.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    markdownlint.chmod(0o700)
    _copy_lint_configs(lint_dir, [".markdownlint-cli2.jsonc", ".yamllint.yaml"])
    stdin = "id: self\nitems:\n  - id: p\n    body: 本文です。\n"
    # 実行
    result = run_script(
        "knowledge_checks", root, _to_stdin(stdin), args=["--lint-dir", str(lint_dir)]
    )
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["$"]
    assert "終了コード 2" in violations[0]["rule"]
    assert "設定を読めません" in violations[0]["rule"]


def test_normal_when_lint_limit_exceeded(
    run_script: RunScript, repo_factory: RepoFactory, set_limit: SetLimit, tmp_path: Path
) -> None:
    """上限までに終わらない textlint を停止し、path: $ の違反 1 件を返却する（正常系）。"""
    # 準備
    set_limit("timeouts.write_check.limit_sec", 5)
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    bin_dir = lint_dir / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    (lint_dir / ".textlintrc.json").write_text('{"rules": {}}\n', encoding="utf-8")
    textlint = bin_dir / "textlint"
    textlint.write_text("#!/bin/sh\nsleep 300\n", encoding="utf-8")
    textlint.chmod(0o700)
    markdownlint = bin_dir / "markdownlint-cli2"
    markdownlint.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    markdownlint.chmod(0o700)
    _copy_lint_configs(lint_dir, [".markdownlint-cli2.jsonc", ".yamllint.yaml"])
    stdin = "id: self\nitems:\n  - id: p\n    body: 本文です。\n"
    # 実行
    result = run_script(
        "knowledge_checks", root, _to_stdin(stdin), args=["--lint-dir", str(lint_dir)]
    )
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["$"]
    assert (
        "textlint が 5 秒で終わりませんでした（設定: timeouts.write_check.limit_sec）"
        in violations[0]["rule"]
    )


def test_normal_when_markdownlint_violations(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """Markdown 項目の markdownlint-cli2 error の違反を元文書の行を指す違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      本文。\n"
        "\n"
        "      ##  見出し\n"
        "\n"
        "      本文。\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert violations[0]["rule"].startswith("7 行目: markdownlint/MD019: ")


def test_normal_when_markdownlint_fails(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """markdownlint-cli2 の終了コードが 0・1 でなければ、path: $ の違反 1 件を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    bin_dir = lint_dir / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    markdownlint = bin_dir / "markdownlint-cli2"
    markdownlint.write_text("#!/bin/sh\necho 設定を読めません >&2\nexit 2\n", encoding="utf-8")
    markdownlint.chmod(0o700)
    textlint = bin_dir / "textlint"
    textlint.write_text("#!/bin/sh\necho '[]'\nexit 0\n", encoding="utf-8")
    textlint.chmod(0o700)
    _copy_lint_configs(lint_dir, [".textlintrc.json", ".markdownlint-cli2.jsonc", ".yamllint.yaml"])
    stdin = "id: self\nitems:\n  - id: p\n    body: 本文です。\n"
    # 実行
    result = run_script(
        "knowledge_checks", root, _to_stdin(stdin), args=["--lint-dir", str(lint_dir)]
    )
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["$"]
    assert "markdownlint-cli2" in violations[0]["rule"]
    assert "終了コード 2" in violations[0]["rule"]
    assert "設定を読めません" in violations[0]["rule"]


def test_normal_when_yamllint_violations(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """文書 YAML の yamllint error の違反をファイル全体の違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = "#コメント\nid: self\nitems:\n  - id: p\n    body: 本文。\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["-"]
    assert violations[0]["rule"].startswith("1 行目: yamllint/comments: ")


# map の範囲に Mermaid として解釈できる flowchart を 2 つ持つ（mdmark の map_invalid）文書
_MAP_INVALID_DOC = (
    "id: self\n"
    "items:\n"
    "  - id: p\n"
    "    body: |-\n"
    "      <!-- map -->\n"
    "\n"
    "      ```mermaid\n"
    "      flowchart LR\n"
    "        a --> b\n"
    "      ```\n"
    "\n"
    "      ```mermaid\n"
    "      flowchart LR\n"
    "        c --> d\n"
    "      ```\n"
    "\n"
    "      <!-- /map -->\n"
)

# map の範囲に flowchart を 1 つ持つ、ほかの違反の無い文書
_MAP_DOC = (
    "id: self\n"
    "items:\n"
    "  - id: p\n"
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


def _mdmark_shim(folder: Path) -> Path:
    """MDMARK_REF の mdmark を npx で起動する mdmark を置いたフォルダを返す（ランナーの PATH に mdmark が無いため）。"""
    folder.mkdir(parents=True)
    shim = folder / "mdmark"
    shim.write_text(
        f'#!/bin/sh\nexec npx -y github:shuhei1101/mdmark#{MDMARK_REF} "$@"\n', encoding="utf-8"
    )
    shim.chmod(0o700)
    return folder


def test_normal_when_map_violations(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """map を含む項目で、mdmark map のずれを元文書の行を指す違反で返す（正常系）。"""
    # 準備
    root = repo_factory({})
    folder = _mdmark_shim(tmp_path / "bin")
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(_MAP_INVALID_DOC), path_prefix=folder)
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    # 行は items[0].body の 1 行目（<!-- map --> の行）
    assert violations[0]["rule"].startswith("5 行目: mdmark/map_invalid: ")


def test_normal_when_mdmark_missing(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """map を含む項目があり mdmark の CLI が PATH に無ければ、path: $ の違反 1 件を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    folder = tmp_path / "bin"
    folder.mkdir()
    # node（markdownlint-cli2・textlint が使用する）と uv のみを置き、mdmark を置かない
    for name in ("node", "uv"):
        found = shutil.which(name)
        assert found is not None
        (folder / name).symlink_to(found)
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(_MAP_DOC), path=str(folder))
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["$"]
    assert "mdmark の CLI" in violations[0]["rule"]
    assert (
        f"npm install -g https://codeload.github.com/shuhei1101/mdmark/tar.gz/{MDMARK_REF}"
        in violations[0]["fix"]
    )


def test_normal_when_map_check_fails(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """mdmark の終了コードが 0・1 でなければ、path: $ の違反 1 件を返す（正常系）。"""
    # 準備
    root = repo_factory({})
    folder = tmp_path / "bin"
    folder.mkdir()
    mdmark = folder / "mdmark"
    mdmark.write_text("#!/bin/sh\necho 点検できません >&2\nexit 2\n", encoding="utf-8")
    mdmark.chmod(0o700)
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(_MAP_DOC), path_prefix=folder)
    # 検証
    violations = json.loads(result.stdout)
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == ["$"]
    assert "終了コード 2" in violations[0]["rule"]
    assert "点検できません" in violations[0]["rule"]


# 索引のキャッシュを置くフォルダ（XDG_CACHE_HOME の下）
_CACHE_DIR = "knowledge-checks"


def _cache_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """子プロセスの XDG_CACHE_HOME を一時フォルダにし、索引のキャッシュを置くフォルダを返す。"""
    home = tmp_path / "cache"
    home.mkdir()
    monkeypatch.setenv("XDG_CACHE_HOME", str(home))
    return home / _CACHE_DIR


def test_normal_when_index_source_changed(
    run_script: RunScript,
    repo_factory: RepoFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """前回の検査後に索引の元文書が変わったら、変わった後の文書で参照と aliases を照合する（正常系）。"""
    # 準備
    cache_dir = _cache_home(monkeypatch, tmp_path)
    root = repo_factory({"project-index.yaml": _ALIAS_CONFIG, "docs/rule/a.yaml": _DOC_A})
    stdin = "id: b\nname: B\naliases:\n  - アルファ\nitems:\n  - id: p\n    body: '[A](id:a#x)'\n"
    first = run_script("knowledge_checks", root, _to_stdin(stdin))
    before = _hashes(root)
    (root / "docs" / "rule" / "a.yaml").write_text(
        "id: a\nkind: rule\nname: A\ndescription: A の文書\naliases:\n  - アルファ\n"
        "items:\n  - id: y\n    name: Y\n    body: 本文\n",
        encoding="utf-8",
    )
    # 実行
    second = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert first.exit_code == 0
    assert json.loads(first.stdout) == []
    assert second.exit_code == 0
    violations = json.loads(second.stdout)
    assert [violation["path"] for violation in violations] == ["items[0].body", "aliases[0]"]
    assert "`a` の aliases" in violations[1]["rule"]
    assert len(list(cache_dir.glob("*.json"))) == 1
    after = _hashes(root)
    changed = {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}
    assert changed == {str(Path("docs/rule/a.yaml"))}


def test_normal_when_index_cache_broken(
    run_script: RunScript,
    repo_factory: RepoFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """読み込めない索引のキャッシュを使用せず、全ての文書から索引を再作成して検査する（正常系）。"""
    # 準備
    cache_dir = _cache_home(monkeypatch, tmp_path)
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    stdin = "id: self\nitems:\n  - id: p\n    body: '[A](id:a#x) [B](id:missing)'\n"
    run_script("knowledge_checks", root, _to_stdin(stdin))
    (cache,) = cache_dir.glob("*.json")
    cache.write_text("{読み込めない", encoding="utf-8")
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert "missing" in violations[0]["rule"]
    assert isinstance(json.loads(cache.read_text(encoding="utf-8")), dict)


def test_normal_when_index_source_deleted(
    run_script: RunScript,
    repo_factory: RepoFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """前回の検査後に索引の元文書が削除されたら、削除された文書を索引から除いて参照を照合する（正常系）。"""
    # 準備
    _cache_home(monkeypatch, tmp_path)
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    stdin = "id: self\nitems:\n  - id: p\n    body: '[A](id:a)'\n"
    first = run_script("knowledge_checks", root, _to_stdin(stdin))
    (root / "docs" / "rule" / "a.yaml").unlink()
    # 実行
    second = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert first.exit_code == 0
    assert json.loads(first.stdout) == []
    assert second.exit_code == 0
    violations = json.loads(second.stdout)
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert "`a`" in violations[0]["rule"]


def test_normal_when_index_cache_unwritable(
    run_script: RunScript,
    repo_factory: RepoFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """索引のキャッシュを書き込めない場合も、全ての文書から作った索引で検査する（正常系）。"""
    # 準備
    home = tmp_path / "cache-file"
    home.write_text("フォルダでない", encoding="utf-8")
    monkeypatch.setenv("XDG_CACHE_HOME", str(home))
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    stdin = "id: self\nitems:\n  - id: p\n    body: '[A](id:a#x) [B](id:missing)'\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    violations = json.loads(result.stdout)
    assert [violation["path"] for violation in violations] == ["items[0].body"]
    assert "missing" in violations[0]["rule"]


def test_normal_when_stale_index_cache_exists(
    run_script: RunScript,
    repo_factory: RepoFactory,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """指す配信元フォルダが無くなった索引のキャッシュファイルを削除してから検査する（正常系）。"""
    # 準備
    cache_dir = _cache_home(monkeypatch, tmp_path)
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    other = tmp_path / "other"
    shutil.copytree(root, other)
    stdin = "id: self\nitems:\n  - id: p\n    body: '[A](id:a#x)'\n"
    run_script("knowledge_checks", other, _to_stdin(stdin))
    assert len(list(cache_dir.glob("*.json"))) == 1
    shutil.rmtree(other)
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []
    caches = [json.loads(path.read_text(encoding="utf-8")) for path in cache_dir.glob("*.json")]
    assert [cache["root"] for cache in caches] == [root.resolve().as_posix()]


def _recording_cli(folder: Path, name: str, calls: Path, command: str) -> None:
    """呼び出しのたびに calls へ 1 行を記録してから command を実行するシェルスクリプトを置く。"""
    folder.mkdir(parents=True, exist_ok=True)
    cli = folder / name
    cli.write_text(f"#!/bin/sh\necho called >> '{calls}'\n{command}\n", encoding="utf-8")
    cli.chmod(0o700)


def test_normal_when_multiple_documents(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """複数の文書を CLI の 1 回ずつの呼び出しで検査し、違反に文書の位置を付けて返す（正常系）。"""
    # 準備
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    lint_bin = lint_dir / "node_modules" / ".bin"
    markdownlint_calls = tmp_path / "markdownlint-calls"
    textlint_calls = tmp_path / "textlint-calls"
    mdmark_calls = tmp_path / "mdmark-calls"
    # 本物の CLI は、ルールの node_modules を持つ scripts/lint/ で起動する
    _recording_cli(
        lint_bin,
        "markdownlint-cli2",
        markdownlint_calls,
        f"cd '{_LINT_DIR}' && exec '{_LINT_MODULES}/.bin/markdownlint-cli2' \"$@\"",
    )
    _recording_cli(
        lint_bin,
        "textlint",
        textlint_calls,
        f"cd '{_LINT_DIR}' && exec '{_LINT_MODULES}/.bin/textlint' \"$@\"",
    )
    _copy_lint_configs(
        lint_dir,
        [".textlintrc.json", ".markdownlint-cli2.jsonc", "no-inline-strong.mjs", ".yamllint.yaml"],
    )
    folder = tmp_path / "bin"
    _recording_cli(folder, "mdmark", mdmark_calls, "echo 'ずれ 0 件'")
    # 助詞が重なる文は 1 件目の文書の 6 行目
    joshi_doc = (
        "id: doc-0\n"
        "kind: rule\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      これはテストのためにここにある文で、助詞が重なるかを確かめるための文である。\n"
    )
    map_doc = (
        "id: doc-1\n"
        "kind: rule\n"
        "items:\n"
        "  - id: p\n"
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
    # 重複した項目の ID は 3 件目の文書の 14 行目
    duplicate_doc = (
        "id: doc-2\n"
        "kind: rule\n"
        "items:\n"
        "  - id: p\n"
        "    body: |-\n"
        "      <!-- map -->\n"
        "\n"
        "      ```mermaid\n"
        "      flowchart LR\n"
        "        a --> b\n"
        "      ```\n"
        "\n"
        "      <!-- /map -->\n"
        "  - id: p\n"
        "    body: 本文。\n"
    )
    # 実行
    result = run_script(
        "knowledge_checks",
        root,
        _to_stdin(joshi_doc, map_doc, duplicate_doc),
        args=["--lint-dir", str(lint_dir)],
        path_prefix=folder,
    )
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (0, "items[0].body"),
        (2, "items[1].id"),
    ]
    assert violations[0]["rule"].startswith("6 行目: textlint/")
    assert violations[1]["rule"].startswith("14 行目: ")
    assert markdownlint_calls.read_text(encoding="utf-8").splitlines() == ["called"]
    assert textlint_calls.read_text(encoding="utf-8").splitlines() == ["called"]
    assert mdmark_calls.read_text(encoding="utf-8").splitlines() == ["called"]


def test_normal_when_one_document_unreadable(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """YAML として読み込めない文書はその文書のみの違反にし、残りの文書の検査を続ける（正常系）。"""
    # 準備
    root = repo_factory({})
    valid_doc = "id: doc-0\nitems:\n  - id: p\n    body: 本文。\n"
    broken_doc = "items:\n  - id: a\n    name: [\n"
    missing_doc = "id: doc-2\nitems:\n  - id: p\n    body: '[B](id:missing)'\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(valid_doc, broken_doc, missing_doc))
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (1, "$"),
        (2, "items[0].body"),
    ]
    assert " 行目: " in violations[0]["rule"]
    assert "missing" in violations[1]["rule"]


def test_normal_when_textlint_missing_for_multiple_documents(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """markdownlint-cli2・textlint が見つからない違反を、Markdown の項目を持つ文書のみに 1 件ずつ付ける（正常系）。"""
    # 準備
    root = repo_factory({})
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    _copy_lint_configs(lint_dir, [".textlintrc.json", ".yamllint.yaml"])
    first_doc = "id: doc-0\nitems:\n  - id: p\n    body: 本文。\n"
    no_markdown_doc = "id: doc-1\nitems:\n  - id: p\n    name: 名前\n"
    third_doc = "id: doc-2\nitems:\n  - id: p\n    body: 本文。\n"
    # 実行
    result = run_script(
        "knowledge_checks",
        root,
        _to_stdin(first_doc, no_markdown_doc, third_doc),
        args=["--lint-dir", str(lint_dir)],
    )
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (0, "$"),
        (2, "$"),
    ]


def test_normal_when_unclosed_fence_precedes_map(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """前の文書に閉じていないコードブロックがあっても、後の文書の map のずれを返す（正常系）。"""
    # 準備
    root = repo_factory({})
    folder = _mdmark_shim(tmp_path / "bin")
    # 正しい map の範囲の後ろに、閉じていない text のコードブロックを持つ文書
    unclosed_doc = f"{_MAP_DOC}\n      ```text\n      閉じていないコードブロック\n"
    # 実行
    result = run_script(
        "knowledge_checks",
        root,
        _to_stdin(unclosed_doc, _MAP_INVALID_DOC),
        path_prefix=folder,
    )
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (1, "items[0].body")
    ]
    # 行は 2 件目の文書の items[0].body の 1 行目（<!-- map --> の行）
    assert violations[0]["rule"].startswith("5 行目: mdmark/map_invalid: ")


def test_normal_when_documents_reference_each_other(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """配信元に無い文書とその項目への参照を、まとめて受け取った内容で確認し、違反にしない（正常系）。"""
    # 準備
    root = repo_factory({})
    before = _hashes(root)
    # 参照する側を先に置く
    referrer_doc = (
        "id: b\n"
        "kind: rule\n"
        "items:\n"
        "  - id: p\n"
        "    body: '[C](id:c#x)'\n"
        "related:\n"
        "  - to: c\n"
        "    type: references\n"
        "    when: いつでも\n"
    )
    target_doc = "id: c\nkind: rule\nitems:\n  - id: x\n    body: 本文。\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(referrer_doc, target_doc))
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []
    assert _hashes(root) == before


def test_normal_when_referenced_item_removed_in_same_input(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """配信元にはあるが、まとめて受け取った内容には無い項目への参照を、参照切れの違反にする（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    # 配信元の a にある項目 x を持たない内容
    removed_doc = "id: a\nkind: rule\nitems:\n  - id: y\n    body: 本文。\n"
    referrer_doc = "id: b\nkind: rule\nitems:\n  - id: p\n    body: '[A](id:a#x)'\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(removed_doc, referrer_doc))
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (1, "items[0].body")
    ]
    assert "a#x" in violations[0]["rule"]


def test_normal_when_aliases_collide_between_documents(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """まとめて受け取った文書どうしで一致する aliases を、両方の文書の違反にする（正常系）。"""
    # 準備
    root = repo_factory({"project-index.yaml": _ALIAS_CONFIG})
    stdin = json.dumps(
        [
            {
                "id": "b",
                "kind": "rule",
                "body": "id: b\nkind: rule\naliases:\n  - ベータ\n  - 単語表\n",
            },
            {"id": "c", "kind": "rule", "body": "id: c\nkind: rule\naliases:\n  - ' ﾍﾞｰﾀ '\n"},
            # alias_type を持たない種類の文書
            {"id": "w", "kind": "word-list", "body": "id: w\nkind: word-list\nname: 単語表\n"},
        ],
        ensure_ascii=False,
    )
    # 実行
    result = run_script("knowledge_checks", root, stdin)
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [
        (0, "aliases[0]"),
        (1, "aliases[0]"),
    ]
    assert "`c` の aliases" in violations[0]["rule"]
    assert "`b` の aliases" in violations[1]["rule"]


def test_normal_when_alias_moved_between_documents(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """まとめて受け取った内容で文書から削除した別名は照合の相手にせず、別の文書に付けても違反にしない（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _ALIAS_CONFIG,
            "docs/rule/a.yaml": "id: a\nkind: rule\naliases:\n  - アルファ\n",
        }
    )
    source_doc = "id: a\nkind: rule\n"
    destination_doc = "id: b\nkind: rule\naliases:\n  - アルファ\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(source_doc, destination_doc))
    # 検証
    assert result.exit_code == 0
    assert json.loads(result.stdout) == []


def test_normal_when_referenced_document_unreadable(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """読み込めない文書への参照は配信元の内容で確認し、読み込めない文書のみを違反にする（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/a.yaml": _DOC_A})
    broken_doc = "id: a\nitems:\n  - id: x\n    name: [\n"
    referrer_doc = "id: b\nkind: rule\nitems:\n  - id: p\n    body: '[A](id:a#x)'\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(broken_doc, referrer_doc))
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [(violation["index"], violation["path"]) for violation in violations] == [(0, "$")]


def test_normal_when_other_source_referenced(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """一覧にある配信元の文書とその項目への参照は、文書の実在を確認せずに違反にしない。一覧に無い配信元への参照は違反にする（正常系）。"""
    # 準備
    root = repo_factory({})
    stdin = (
        "id: self\n"
        "items:\n"
        "  - id: p\n"
        "    body: '[手順書](id:dev-docs/guide-setup-install) と [項目](id:project-index/CFG-1#keys)'\n"
        "  - id: q\n"
        "    body: '[空](id:dev-docs/)'\n"
        "  - id: r\n"
        "    body: '[無い](id:missing)'\n"
        "  - id: s\n"
        "    body: '[誤り](id:rule/dev-yaml)'\n"
    )
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    violations = cast("list[_Violation]", json.loads(result.stdout))
    assert result.exit_code == 0
    assert [violation["path"] for violation in violations] == [
        "items[1].body",
        "items[2].body",
        "items[3].body",
    ]
    assert "配信元 `rule` が一覧にありません" in violations[2]["rule"]


def test_error_when_stdin_not_array(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """標準入力を文書の JSON 配列として読み込めなければ、違反を出さずに終了コード 1 で終わる（異常系）。"""
    # 準備
    root = repo_factory({})
    # 文書 1 件の YAML を、配列にせずに渡す
    stdin = "id: self\nitems:\n  - id: p\n    body: 本文。\n"
    # 実行
    result = run_script("knowledge_checks", root, stdin)
    # 検証
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "Traceback" in result.stderr


def test_error_when_settings_invalid(
    run_script: RunScript, repo_factory: RepoFactory, set_limit: SetLimit
) -> None:
    """許可する範囲に無い上限があれば、検査を始めずに終わる（異常系）。"""
    # 準備
    config = set_limit("timeouts.write_check.limit_sec", 0)
    root = repo_factory({})
    stdin = "id: self\nitems:\n  - id: p\n    body: 本文。\n"
    # 実行
    result = run_script("knowledge_checks", root, _to_stdin(stdin))
    # 検証
    assert result.exit_code == 1
    assert (
        f"{config}: timeouts.write_check.limit_sec: 0 より大きい数ではありません（0）"
        in result.stderr
    )
