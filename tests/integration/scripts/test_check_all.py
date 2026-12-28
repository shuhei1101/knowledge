"""全文書の検査（scripts/check_all.py）を対象にした結合テスト。"""

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from conftest import Completed, HangingNpx

# conftest にある fixture の型
type RunScript = Callable[..., Completed]
type RepoFactory = Callable[[dict[str, str]], Path]
type SetLimit = Callable[[str, float], Path]
type TagRepository = Callable[[Path, str], None]

# リポジトリの直下
_REPO = Path(__file__).resolve().parents[3]


def test_normal(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """違反の無い文書のみなら終了コード 0 で終わる（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/a.yaml": "id: a\nkind: rule\nname: A\ndescription: A の文書\nitems:\n  - id: x\n    body: '[B](id:b)'\n",
            "docs/rule/b.yaml": "id: b\nkind: rule\nname: B\ndescription: B の文書\nitems:\n  - id: y\n    body: 本文。\n",
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout.splitlines()[-1] == "2 件の文書を検査し、違反は 0 件、警告は 0 件でした"


def test_normal_when_design_schemas_invalid(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """設計書のスキーマを全て検査し終えてから、全ての誤りを違反として出して終了コード 1 で終わる（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 共通\n"
                "$defs:\n"
                "  id:\n"
                "    type: string\n"
                "    x-used-by:\n"
                "      - 実装で、ID にする。\n"
                "  plain:\n"
                "    type: string\n"
            ),
            # 3 行目の type が無い型の名前
            "schemas/design/bad-type.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\ntitle: 型\ntype: strin\n"
            ),
            # 7 行目の description が「。」を 3 つ持つ
            "schemas/design/bad-description.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 説明\n"
                "type: object\n"
                "properties:\n"
                "  a:\n"
                "    type: string\n"
                "    description: 一文目。二文目。三文目。\n"
                "    x-used-by:\n"
                "      - 実装で、a にする。\n"
            ),
            # 5 行目の $ref が共通の型に無い $defs を指す
            "schemas/design/bad-ref.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 参照\n"
                "properties:\n"
                "  id:\n"
                "    $ref: common.schema.yaml#/$defs/missing\n"
            ),
            # 10 行目の examples[0] が required の id を持たない
            "schemas/design/bad-example.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: シナリオ\n"
                "type: object\n"
                "required:\n"
                "  - id\n"
                "properties:\n"
                "  id:\n"
                "    $ref: common.schema.yaml#/$defs/id\n"
                "examples:\n"
                "  - title: x\n"
            ),
            # 3 行目の x-rules が配列でない
            "schemas/design/bad-rules.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 決まり\n"
                "x-rules: 文字列\n"
            ),
            # 5 行目の a に x-used-by が無く、7 行目の b が x-used-by の無い型を指す。
            # x-used-by を持つ型を指す c と、if の条件内の d は違反にしない
            "schemas/design/bad-used-by.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 使用先\n"
                "type: object\n"
                "properties:\n"
                "  a:\n"
                "    type: string\n"
                "  b:\n"
                "    $ref: common.schema.yaml#/$defs/plain\n"
                "  c:\n"
                "    $ref: common.schema.yaml#/$defs/id\n"
                "allOf:\n"
                "  - if:\n"
                "      properties:\n"
                "        d:\n"
                "          const: x\n"
                "    then:\n"
                "      required:\n"
                "        - a\n"
            ),
            # 2 行目の x-rules が配列でない
            "schemas/template.schema.yaml": "title: テンプレート\nx-rules: 文字列\n",
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert len(lines) == 9
    assert lines[0].startswith(
        "schemas/design/bad-description.schema.yaml:7: properties.a.description: metaschema: "
    )
    assert lines[1].startswith("schemas/design/bad-example.schema.yaml:10: examples[0]: examples: ")
    assert lines[2].startswith(
        "schemas/design/bad-ref.schema.yaml:5: properties.id.$ref: "
        "$ref: common.schema.yaml#/$defs/missing "
    )
    assert lines[3].startswith("schemas/design/bad-rules.schema.yaml:3: x-rules: metaschema: ")
    assert lines[4].startswith("schemas/design/bad-type.schema.yaml:3: type: metaschema: ")
    assert lines[5] == (
        "schemas/design/bad-used-by.schema.yaml:5: properties.a: "
        "x-used-by: 使用先（x-used-by）が記載されていません"
    )
    assert lines[6] == (
        "schemas/design/bad-used-by.schema.yaml:7: properties.b: "
        "x-used-by: 使用先（x-used-by）が記載されていません"
    )
    assert lines[7].startswith("schemas/template.schema.yaml:2: x-rules: metaschema: ")
    assert lines[8] == "0 件の文書を検査し、違反は 8 件、警告は 0 件でした"


def test_normal_when_repository_schemas(run_script: RunScript, tmp_path: Path) -> None:
    """リポジトリにある全てのスキーマと設計書のテンプレートが違反なしで通る（正常系）。"""
    # 準備
    root = tmp_path / "repo"
    root.mkdir()
    shutil.copytree(_REPO / "schemas", root / "schemas")
    shutil.copytree(_REPO / "docs" / "template", root / "docs" / "template")
    (root / "project-index.yaml").write_text("documents: []\n", encoding="utf-8")
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout.splitlines() == ["0 件の文書を検査し、違反は 0 件、警告は 0 件でした"]


def test_normal_when_violations(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """全ての文書を検査し終えてから、全ての違反を出して終了コード 1 で終わる（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/a.yaml": "id: a\nkind: rule\nname: A\nitems:\n  - id: x\n    body: 本文。\n",
            "docs/rule/b.yaml": "id: b\nkind: rule\nname: B\ndescription: B の文書\nitems:\n  - id: y\n    body: 本文。\n  - id: y\n    body: 本文。\n",
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert lines[0].startswith("docs/rule/a.yaml:1: $: ")
    assert "description" in lines[0]
    assert lines[1].startswith("docs/rule/b.yaml:8: items[1].id: ")
    assert lines[-1] == "2 件の文書を検査し、違反は 2 件、警告は 0 件でした"


def test_normal_when_lint_violations(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """失敗させるルールによる lint の違反を、元の文書 YAML の行で出して終了コード 1 で終わる（正常系）。"""
    # 準備
    root = repo_factory(
        {
            # items[0].body の 3 行目（文書の 10 行目）が太字のみの段落
            "docs/rule/a.yaml": (
                "id: a\n"
                "kind: rule\n"
                "name: A\n"
                "description: A の文書\n"
                "items:\n"
                "  - id: x\n"
                "    body: |-\n"
                "      本文。\n"
                "\n"
                "      **太字のみの段落**\n"
            ),
            # 4 行目で、引用符の無い値にある # 以降がコメントになる
            "docs/rule/b.yaml": (
                "id: b\nkind: rule\nname: B\ndescription: B の文書 #bar\nitems:\n"
                "  - id: y\n    body: 本文。\n"
            ),
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert any(
        line.startswith("docs/rule/a.yaml:10: items[0].body: markdownlint/MD036: ")
        for line in lines
    )
    assert any(line.startswith("docs/rule/b.yaml:4: -: yamllint/comments: ") for line in lines)


def test_normal_when_user_doc_mixes_styles(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """使い方の文書はユーザー向けの文体の設定で本文の常体の文を違反にし、常体の規約は違反にしない（正常系）。"""
    # 準備
    body = "    body: |-\n      設定方法を説明{ending}。\n      設定が必要である。\n"
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "documents:\n"
                "  - id: rule\n"
                "    paths:\n"
                "      - docs/rule/*.yaml\n"
                "    schema: schemas/rule.schema.yaml\n"
                "  - id: guide\n"
                "    paths:\n"
                "      - docs/guide/*.yaml\n"
                "    schema: schemas/guide.schema.yaml\n"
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
            # items[0].body の 2 行目（文書の 9 行目）が常体の文
            "docs/guide/g.yaml": (
                "id: g\nkind: guide\nname: G\ndescription: G の文書\nitems:\n  - id: x\n"
                + body.format(ending="します")
            ),
            "docs/rule/a.yaml": (
                "id: a\nkind: rule\nname: A\ndescription: A の文書\nitems:\n  - id: x\n"
                + body.format(ending="する")
            ),
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert any(
        line.startswith(
            "docs/guide/g.yaml:9: items[0].body: textlint/ja-technical-writing/no-mix-dearu-desumasu: "
        )
        for line in lines
    )
    assert not any(line.startswith("docs/rule/a.yaml:") and "textlint" in line for line in lines)


def test_normal_when_documents_chain_no(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """「の」の連鎖と「の」を挟む言い回しを違反にし、良い例で記載した規約は違反にしない（正常系）。"""
    # 準備
    body = "    body: |-\n      {first}を確認する。\n      {second}を確認する。\n"
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "documents:\n"
                "  - id: rule\n"
                "    paths:\n"
                "      - docs/rule/*.yaml\n"
                "    schema: schemas/rule.schema.yaml\n"
            ),
            # items[0].body の 1 行目が文書の 8 行目、2 行目が 9 行目
            "docs/rule/a.yaml": (
                "id: a\nkind: rule\nname: A\ndescription: A の文書\nitems:\n  - id: x\n"
                + body.format(first="文書の検索の条件", second="検知の画面への表示")
            ),
            "docs/rule/b.yaml": (
                "id: b\nkind: rule\nname: B\ndescription: B の文書\nitems:\n  - id: x\n"
                + body.format(first="文書検索の条件", second="検知の画面表示")
            ),
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    for line_number in (8, 9):
        assert any(
            line.startswith(
                f"docs/rule/a.yaml:{line_number}: items[0].body: textlint/no-noun-no-chain: "
            )
            for line in lines
        )
    assert not any(line.startswith("docs/rule/b.yaml:") and "textlint" in line for line in lines)


def test_normal_when_schemas_use_flow_style(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """schemas/ にあるスキーマのフロー形式を yamllint の違反にし、docs/ にある文書のフロー形式は違反にしない（正常系）。"""
    # 準備
    rule_schema = (
        "$schema: https://json-schema.org/draft/2020-12/schema\n"
        "title: 規約\n"
        "allOf:\n"
        "  - $ref: knowledge-common.schema.yaml#/$defs/metadata\n"
        "properties:\n"
        "  kind:\n"
        "    const: rule\n"
        # 8 行目がフロー形式のシーケンス
        "required: [id, title]\n"
    )
    root = repo_factory(
        {
            "schemas/rule.schema.yaml": rule_schema,
            # 6 行目がフロー形式のシーケンスとマッピング
            "docs/rule/a.yaml": (
                "id: a\n"
                "kind: rule\n"
                "name: A\n"
                "title: A\n"
                "description: A の文書\n"
                "tags: [{name: scope:規約}]\n"
                "items:\n"
                "  - id: x\n"
                "    body: 本文。\n"
            ),
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert any(
        line.startswith("schemas/rule.schema.yaml:8: -: yamllint/brackets: ") for line in lines
    )
    assert not any(line.startswith("docs/rule/a.yaml:") for line in lines)


def test_normal_when_only_warnings(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """警告にしたルールの違反は警告の行として出し、終了コードには数えない（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/a.yaml": (
                "id: a\nkind: rule\nname: A\ndescription: A の文書\nitems:\n"
                "  - id: x\n    body: A です。B です。\n"
            ),
        }
    )
    # 既定の設定は警告にするルールを持たないため、one-sentence-per-line のみを警告にした lint のフォルダを作る
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    for name in (
        ".markdownlint-cli2.jsonc",
        "no-inline-strong.mjs",
        ".yamllint.yaml",
        ".yamllint-schemas.yaml",
    ):
        shutil.copy(_REPO / "scripts/lint" / name, lint_dir / name)
    (lint_dir / ".textlintrc.json").write_text(
        '{"rules": {"one-sentence-per-line": {"severity": "warning"}}}\n', encoding="utf-8"
    )
    (lint_dir / "node_modules").symlink_to(_REPO / "scripts/lint/node_modules")
    # 実行
    result = run_script("check_all", root, args=["--lint-dir", str(lint_dir)])
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 0
    assert any(
        line.startswith(
            "docs/rule/a.yaml:7: items[0].body: warning: textlint/one-sentence-per-line: "
        )
        for line in lines
    )
    assert lines[-1] == "1 件の文書を検査し、違反は 0 件、警告は 1 件でした"


def test_normal_when_word_list_copy_stale(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """対応表のコピーが正本から作り直したものと違えば、違反として出す（正常系）。"""
    # 準備
    word_list = (
        "id: word-list-ai-slop\n"
        "kind: word-list\n"
        "name: 対応表\n"
        "description: 対応表の文書\n"
        "entries:\n"
        "  - id: naosu\n"
        "    ng: 直す\n"
        "    ok: [修正]\n"
        "  - id: tasu\n"
        "    ng: 足す\n"
        "    ok: [追加]\n"
    )
    # コピーは正本の 1 行を除いたもの
    stale = '{\n  "entries": [\n    {\n      "id": "naosu",\n      "ng": "直す",\n      "ok": [\n        "修正"\n      ]\n    }\n  ]\n}\n'
    root = repo_factory(
        {
            "docs/word-list/word-list-ai-slop.yaml": word_list,
            "plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json": stale,
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 1
    line = next(
        line
        for line in result.stdout.splitlines()
        if line.startswith("plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json")
    )
    assert "scripts/build_word_list.py" in line


def test_normal_when_templates_out_of_date(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """設計書のテンプレートにある items がスキーマから組み立てたものと違えば、違反として出す（正常系）。"""
    # 準備
    common = (
        "$schema: https://json-schema.org/draft/2020-12/schema\n"
        "title: 共通\n"
        "$defs:\n"
        "  id:\n"
        "    type: string\n"
        "    description: 変わらない ID。\n"
    )
    # x-rules を 1 件追加したスキーマ。テンプレートは追加する前に生成したもの
    er = (
        "$schema: https://json-schema.org/draft/2020-12/schema\n"
        "title: ER 図\n"
        "description: データストアの構造をまとめる。\n"
        "x-kind: er\n"
        "type: object\n"
        "properties:\n"
        "  id:\n"
        "    $ref: common.schema.yaml#/$defs/id\n"
        "    title: ID\n"
        "    x-rules:\n"
        "      - 改名でも変えない。\n"
    )
    template = (
        "id: template-er\n"
        "kind: template\n"
        "items:\n"
        "  - id: overview\n"
        "    name: 概要\n"
        "    body: |-\n"
        "      データストアの構造をまとめる。\n"
        "  - id: item-list-01\n"
        "    name: 項目\n"
        "    body: |-\n"
        '      <!-- table: {"kind": "data"} -->\n'
        "\n"
        "      | 名前 | title | 型 | 必須 | 選択肢 | 制約 | description | 使用先 | examples |\n"
        "      | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "      | id | ID | string | - | - | - | 変わらない ID。 | - | - |\n"
        "\n"
        "      <!-- /table -->\n"
    )
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": common,
            "schemas/design/er.schema.yaml": er,
            "docs/template/template-er.yaml": template,
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 1
    line = next(
        line
        for line in result.stdout.splitlines()
        if line.startswith("docs/template/template-er.yaml:3: items: ")
    )
    assert "schemas/design/er.schema.yaml" in line
    assert "scripts/build_templates.py" in line


# 「Markdown テンプレートの生成」を差し替えるテストの、設計書スキーマの検査に違反しない共通と ER 図のスキーマ
_MARKDOWN_COMMON = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    description: 変わらない ID。\n"
)
_MARKDOWN_ER = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: ER 図\n"
    "description: データストアの構造をまとめる。\n"
    "x-kind: er\n"
    "type: object\n"
    "properties:\n"
    "  id:\n"
    "    $ref: common.schema.yaml#/$defs/id\n"
    "    title: ID\n"
    "    x-used-by:\n"
    "      - 検査で、参照の解決先にする。\n"
)


def _fake_markdown_generation(bin_dir: Path, body: str) -> Path:
    """build_markdown_templates.py の起動のみを body の動作に差し替え、それ以外は本物へ渡す uv を作る。"""
    real_uv = shutil.which("uv")
    assert real_uv is not None
    bin_dir.mkdir()
    fake = bin_dir / "uv"
    fake.write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        f"  *build_markdown_templates.py*) {body} ;;\n"
        "esac\n"
        f'exec "{real_uv}" "$@"\n',
        encoding="utf-8",
    )
    fake.chmod(0o755)
    return bin_dir


def test_normal_when_markdown_templates_out_of_date(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """Markdown のテンプレートが「Markdown テンプレートの生成」の --check でずれていれば、違反として出す（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _MARKDOWN_COMMON,
            "schemas/design/er.schema.yaml": _MARKDOWN_ER,
        }
    )
    # YAML のテンプレートは今のスキーマから items を生成した状態にする
    (root / "docs/template").mkdir(parents=True, exist_ok=True)
    (root / "docs/template/template-er.yaml").write_text(
        "id: template-er\nkind: template\nitems: []\n", encoding="utf-8"
    )
    run_script("build_templates", root)
    (root / "docs/template/markdown").mkdir(parents=True)
    bin_dir = _fake_markdown_generation(
        tmp_path / "bin",
        "printf 'docs/template/markdown/er.md\\tschemas/design/er.schema.yaml\\n'; exit 1",
    )
    # 実行
    result = run_script("check_all", root, path_prefix=bin_dir)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    line = next(line for line in lines if line.startswith("docs/template/markdown/er.md:1: $: "))
    assert "schemas/design/er.schema.yaml" in line
    assert "scripts/build_markdown_templates.py" in line
    assert not any(line.startswith("docs/template/template-er.yaml") for line in lines)


def test_error_when_markdown_template_generation_fails(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """「Markdown テンプレートの生成」が終了コード 2 で終わったら、他の検査を終えてから終了コード 2 で終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/a.yaml": "id: a\nkind: rule\nname: A\nitems:\n  - id: x\n    body: 本文。\n",
            "schemas/design/common.schema.yaml": _MARKDOWN_COMMON,
            "schemas/design/er.schema.yaml": _MARKDOWN_ER,
        }
    )
    # YAML のテンプレートは今のスキーマから items を生成した状態にする
    (root / "docs/template").mkdir(parents=True, exist_ok=True)
    (root / "docs/template/template-er.yaml").write_text(
        "id: template-er\nkind: template\nitems: []\n", encoding="utf-8"
    )
    run_script("build_templates", root)
    (root / "docs/template/markdown").mkdir(parents=True)
    bin_dir = _fake_markdown_generation(
        tmp_path / "bin", "echo 'dev-docs を取得できません' >&2; exit 2"
    )
    # 実行
    result = run_script("check_all", root, path_prefix=bin_dir)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 2
    assert lines[0].startswith("docs/rule/a.yaml:1: $: ")
    assert "description" in lines[0]
    assert lines[-1] == "1 件の文書を検査し、違反は 1 件、警告は 0 件でした"
    assert "dev-docs を取得できません" in result.stderr


# map 内の Mermaid に `:` の無いメッセージの行を持つ文書（13 行目が誤りの行）
_MAP_INVALID = (
    "id: rule-a\n"
    "kind: rule\n"
    "name: 規約 A\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: |-\n"
    "      <!-- map -->\n"
    "\n"
    "      ```mermaid\n"
    "      sequenceDiagram\n"
    "        A->>B hello\n"
    "      ```\n"
    "\n"
    "      <!-- /map -->\n"
)

# 1 つの項目に誤りの無い map と前の記法によるマーカーの表を持つ文書
_MAP_WITH_LEGACY_TABLE = (
    "id: rule-b\n"
    "kind: rule\n"
    "name: 規約 B\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: |-\n"
    "      <!-- map -->\n"
    "\n"
    "      ```mermaid\n"
    "      sequenceDiagram\n"
    "        A->>B: hello\n"
    "      ```\n"
    "\n"
    "      <!-- /map -->\n"
    "\n"
    "      <!-- table: data -->\n"
    "\n"
    "      | 列 | 値 |\n"
    "      | --- | --- |\n"
    "      | a | 1 |\n"
    "\n"
    "      <!-- /table -->\n"
)

# インターフェース定義の行を加えた project-index.yaml
_CONFIG_WITH_INTERFACE = (
    'version: "3"\n'
    "name: knowledge\n"
    "documents:\n"
    "  - id: interface\n"
    "    paths:\n"
    "      - docs/interface/*.yaml\n"
    "    schema: schemas/design/interface.schema.yaml\n"
)


# インターフェース定義の全ての項目を受け付けるスキーマ
_ANY_INTERFACE_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: インターフェース定義\n"
    "type: object\n"
)


def _changed_workflow() -> str:
    """IF-137-2 と concurrency の値が違い、設計書に無い step を 1 つ持つ workflow を返す。"""
    return (
        (_REPO / ".github/workflows/pages.yml")
        .read_text(encoding="utf-8")
        .replace("cancel-in-progress: false", "cancel-in-progress: true")
        .replace(
            "      - name: 成果物をアップロードする\n",
            "      - name: 成果物の大きさを確かめる\n        run: du -sh _site\n"
            "      - name: 成果物をアップロードする\n",
        )
    )


def test_normal_when_maps_invalid(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """map の誤りのみを違反として出し、前の記法のマーカー（legacy_mark）は違反にしない（正常系）。"""
    # 準備
    root = repo_factory(
        {"docs/rule/rule-a.yaml": _MAP_INVALID, "docs/rule/rule-b.yaml": _MAP_WITH_LEGACY_TABLE}
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 1
    assert any(
        line.startswith("docs/rule/rule-a.yaml:13: items[0].body: mdmark/map_invalid: ")
        for line in result.stdout.splitlines()
    )
    assert "legacy_mark" not in result.stdout


def test_normal_when_workflows_differ_from_interfaces(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """エントリーポイントが trigger のインターフェース定義と workflow ファイルとの食い違いを、食い違い 1 件ごとに違反として出す（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _CONFIG_WITH_INTERFACE,
            "docs/interface/IF-137-2.yml.yaml": (
                _REPO / "docs/interface/IF-137-2.yml.yaml"
            ).read_text(encoding="utf-8"),
            ".github/workflows/pages.yml": _changed_workflow(),
            "schemas/design/interface.schema.yaml": _ANY_INTERFACE_SCHEMA,
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = [
        line
        for line in result.stdout.splitlines()
        if line.startswith("docs/interface/IF-137-2.yml.yaml:")
    ]
    assert result.exit_code == 1
    assert any(": exclusivity: " in line and "cancel-in-progress: true" in line for line in lines)
    assert any(": overall_flow: " in line and "成果物の大きさを確かめる" in line for line in lines)
    assert all(".github/workflows/pages.yml" in line for line in lines)


def test_error_when_mdmark_check_fails(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """mdmark の点検が失敗したら、他の検査の違反を出し終えてから終了コード 2 で終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/rule-a.yaml": _MAP_WITH_LEGACY_TABLE.replace("rule-b", "rule-a"),
            "docs/rule/rule-c.yaml": (
                "id: rule-c\nkind: rule\nname: 規約 C\nitems:\n  - id: x\n    name: 一つ目\n"
            ),
        }
    )
    # npx を、標準出力に何も出さずに終了コード 1 で終わるものに差し替える
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "npx").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (bin_dir / "npx").chmod(0o755)
    # 実行
    result = run_script("check_all", root, path_prefix=bin_dir)
    # 検証
    assert result.exit_code == 2
    assert any(
        line.startswith("docs/rule/rule-c.yaml:") and ": schema: " in line
        for line in result.stdout.splitlines()
    )
    assert "mdmark の点検が失敗しました" in result.stderr
    assert "終了コード 1" in result.stderr


def test_error_when_check_cli_missing(
    run_script: RunScript, repo_factory: RepoFactory, tmp_path: Path
) -> None:
    """markdownlint-cli2・textlint・npx のどれかが見つからなければ検査を始めずに終わる（異常系）。"""
    # 準備
    root = repo_factory({})
    missing = tmp_path / "missing-lint"
    # 実行
    result = run_script("check_all", root, args=["--lint-dir", str(missing)])
    # 検証
    assert result.exit_code == 2
    assert result.stderr.splitlines() == [
        "markdownlint-cli2 がありません。開発コマンドの『環境構築（クローン直後）』で入れてください",
        "textlint がありません。開発コマンドの『環境構築（クローン直後）』で入れてください",
    ]


def test_error_when_config_missing(run_script: RunScript, tmp_path: Path) -> None:
    """project-index.yaml が無いか読めなければ検査を始めずに終わる（異常系）。"""
    # 準備
    root = tmp_path / "empty"
    root.mkdir()
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 2
    assert "project-index.yaml" in result.stderr


def test_error_when_meta_schema_unusable(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """拡張したメタスキーマを使えなければ検査を始めずに終わる（異常系）。"""
    # 準備
    root = repo_factory({})
    (root / "schemas/meta.schema.yaml").unlink()
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 2
    assert "schemas/meta.schema.yaml" in result.stderr


def test_normal_when_design_documents(run_script: RunScript, repo_factory: RepoFactory) -> None:
    """行の schema が schemas/design/ のスキーマである設計書にも、スキーマの検査と lint を適用し、$ref は同じフォルダのスキーマで解く（正常系）。"""
    # 準備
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
                "  - id: rule\n"
                "    paths:\n"
                "      - docs/rule/*.yaml\n"
                "    schema: schemas/rule.schema.yaml\n"
                "    validators:\n"
                "      - knowledge-checks\n"
                "  - id: scenario\n"
                "    paths:\n"
                "      - docs/scenario/*.yaml\n"
                "    schema: schemas/design/scenario.schema.yaml\n"
            ),
            # common.schema.yaml#/$defs/id を $ref で指す設計書のスキーマ
            "schemas/design/scenario.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: シナリオ\n"
                "type: object\n"
                "required:\n"
                "  - id\n"
                "  - title\n"
                "properties:\n"
                "  id:\n"
                "    $ref: common.schema.yaml#/$defs/id\n"
                "  title:\n"
                "    type: string\n"
                "    x-used-by:\n"
                "      - 生成で、見出しにする。\n"
            ),
            "schemas/design/common.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 共通の型\n"
                "$defs:\n"
                "  id:\n"
                "    type: string\n"
                "    pattern: ^SC-\\d+-\\d+$\n"
                "    x-used-by:\n"
                "      - 実装で、ID にする。\n"
            ),
            "docs/rule/a.yaml": (
                "id: a\nkind: rule\nname: A\ndescription: A の文書\n"
                "items:\n  - id: x\n    body: '[B](id:b)'\n"
            ),
            "docs/rule/b.yaml": (
                "id: b\nkind: rule\nname: B\ndescription: B の文書\n"
                "items:\n  - id: y\n    body: 本文。\n"
            ),
            # 2 行目でコメントの前にある空白が 1 つで、yamllint の comments にある min-spaces-from-content のみに当たる
            "docs/scenario/SC-1-1.yaml": "id: SC-1-1\ntitle: シナリオ # bar\n",
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = result.stdout.splitlines()
    assert result.exit_code == 1
    assert [line for line in lines if line.startswith("docs/scenario/SC-1-1.yaml:")] == [
        "docs/scenario/SC-1-1.yaml:2: -: yamllint/comments: too few spaces before comment: expected 2"
    ]
    assert not any(line.startswith("schemas/") for line in lines)


# タグの時点の設計書のスキーマ。functions を持ち、id は同じフォルダの共通の型を $ref で指す
_TAGGED_MODULE_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: モジュール構成\n"
    "type: object\n"
    "additionalProperties: false\n"
    "required:\n"
    "  - id\n"
    "  - functions\n"
    "properties:\n"
    "  id:\n"
    "    $ref: common.schema.yaml#/$defs/id\n"
    "  functions:\n"
    "    type: array\n"
    "    x-used-by:\n"
    "      - 実装で、関数にする。\n"
)

# 作業ツリーの設計書のスキーマ。functions を持たない
_CURRENT_MODULE_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: モジュール構成\n"
    "type: object\n"
    "additionalProperties: false\n"
    "required:\n"
    "  - id\n"
    "properties:\n"
    "  id:\n"
    "    $ref: common.schema.yaml#/$defs/id\n"
)

# タグの時点と作業ツリーで、id の形式が違う共通の型
_COMMON_ID_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通の型\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    pattern: {pattern}\n"
    "    x-used-by:\n"
    "      - 実装で、ID にする。\n"
)

# タグの時点のスキーマにのみ合う設計書
_TAGGED_MODULE_DOC = "id: MOD-1-1\nfunctions:\n  - create_order\n"

# タグを指す設計書の行と、別の配信元を指す行を持つ project-index.yaml
_CONFIG_WITH_TAG = (
    'version: "3"\n'
    "name: knowledge\n"
    "documents:\n"
    "  - id: module\n"
    "    paths:\n"
    "      - docs/module/*.yaml\n"
    "    schema:\n"
    "      source: knowledge\n"
    "      path: schemas/design/module.schema.yaml\n"
    "      ref: {ref}\n"
    "  - id: pr_tasks\n"
    "    paths:\n"
    "      - docs/pr/*/tasks.yaml\n"
    "    schema:\n"
    "      source: ai-monitor\n"
    "      path: schemas/pr-tasks.schema.yaml\n"
    "      ref: v1.0.0\n"
)


def _pinned_repository(
    repo_factory: RepoFactory, tag_repository: TagRepository, *, ref: str
) -> Path:
    """design-schemas/v1.0.0 のタグの後にスキーマを変更し、設計書の行が ref を指すリポジトリを作る。"""
    root = repo_factory(
        {
            "project-index.yaml": _CONFIG_WITH_TAG.format(ref=ref),
            "docs/module/MOD-1-1.yaml": _TAGGED_MODULE_DOC,
            "docs/pr/1/tasks.yaml": "tasks: []\n",
            "schemas/design/module.schema.yaml": _TAGGED_MODULE_SCHEMA,
            "schemas/design/common.schema.yaml": _COMMON_ID_SCHEMA.format(pattern=r"^MOD-\d+-\d+$"),
        }
    )
    tag_repository(root, "design-schemas/v1.0.0")
    (root / "schemas/design/module.schema.yaml").write_text(
        _CURRENT_MODULE_SCHEMA, encoding="utf-8"
    )
    (root / "schemas/design/common.schema.yaml").write_text(
        _COMMON_ID_SCHEMA.format(pattern=r"^NEW-\d+$"), encoding="utf-8"
    )
    return root


def test_normal_when_schema_pinned_to_tag(
    run_script: RunScript, repo_factory: RepoFactory, tag_repository: TagRepository
) -> None:
    """作業ツリーのスキーマではなく、タグの時点のスキーマで設計書を検査する（正常系）。"""
    # 準備
    root = _pinned_repository(repo_factory, tag_repository, ref="design-schemas/v1.0.0")
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 0
    assert result.stdout.splitlines()[-1] == "1 件の文書を検査し、違反は 0 件、警告は 0 件でした"


def test_normal_when_pinned_schema_unavailable(
    run_script: RunScript, repo_factory: RepoFactory, tag_repository: TagRepository
) -> None:
    """タグのスキーマを取得できなければ、検査を省略せずに文書ごとの違反として出す（正常系）。"""
    # 準備
    root = _pinned_repository(repo_factory, tag_repository, ref="design-schemas/v9.0.0")
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = [
        line for line in result.stdout.splitlines() if line.startswith("docs/module/MOD-1-1.yaml:")
    ]
    assert result.exit_code == 1
    assert len(lines) == 1
    assert lines[0].startswith(
        "docs/module/MOD-1-1.yaml:1: $: スキーマ schemas/design/module.schema.yaml"
        "（design-schemas/v9.0.0） を使えません: fatal: "
    )


def test_normal_when_pinned_interface_differs_from_workflow(
    run_script: RunScript, repo_factory: RepoFactory, tag_repository: TagRepository
) -> None:
    """インターフェース定義の行がタグのスキーマを指す場合も、workflow との食い違いを違反として出す（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "documents:\n"
                "  - id: interface\n"
                "    paths:\n"
                "      - docs/interface/*.yaml\n"
                "    schema:\n"
                "      source: knowledge\n"
                "      path: schemas/design/interface.schema.yaml\n"
                "      ref: design-schemas/v1.0.0\n"
            ),
            "docs/interface/IF-137-2.yml.yaml": (
                _REPO / "docs/interface/IF-137-2.yml.yaml"
            ).read_text(encoding="utf-8"),
            ".github/workflows/pages.yml": _changed_workflow(),
            "schemas/design/interface.schema.yaml": _ANY_INTERFACE_SCHEMA,
        }
    )
    tag_repository(root, "design-schemas/v1.0.0")
    # 実行
    result = run_script("check_all", root)
    # 検証
    lines = [
        line
        for line in result.stdout.splitlines()
        if line.startswith("docs/interface/IF-137-2.yml.yaml:")
    ]
    assert result.exit_code == 1
    assert len(lines) == 2
    assert any(": exclusivity: " in line and "cancel-in-progress: true" in line for line in lines)
    assert any(": overall_flow: " in line and "成果物の大きさを確かめる" in line for line in lines)


def test_error_when_pinned_schema_incomplete(
    run_script: RunScript, repo_factory: RepoFactory
) -> None:
    """自身の配信元を指す schema に ref が無ければ、検査から除外せずに終わる（異常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": (
                'version: "3"\n'
                "name: knowledge\n"
                "documents:\n"
                "  - id: module\n"
                "    paths:\n"
                "      - docs/module/*.yaml\n"
                "    schema:\n"
                "      source: knowledge\n"
                "      path: schemas/design/module.schema.yaml\n"
            ),
            "docs/module/MOD-1-1.yaml": _TAGGED_MODULE_DOC,
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 2
    assert "documents[0]" in result.stderr
    assert "path と ref が必要です" in result.stderr


def test_error_when_limit_exceeded(
    run_script: RunScript,
    repo_factory: RepoFactory,
    set_limit: SetLimit,
    hanging_npx: HangingNpx,
) -> None:
    """上限までに終わらない子プロセスを停止し、他の検査の違反を出し終えてから終わる（異常系）。"""
    # 準備
    # 上限は、点検の前に実行する lint の CLI が終わる長さにする
    set_limit("timeouts.check_all.limit_sec", 20)
    root = repo_factory(
        {
            "docs/rule/rule-a.yaml": _MAP_WITH_LEGACY_TABLE.replace("rule-b", "rule-a"),
            "docs/rule/rule-c.yaml": (
                "id: rule-c\nkind: rule\nname: 規約 C\nitems:\n  - id: x\n    name: 一つ目\n"
            ),
        }
    )
    # 実行
    result = run_script("check_all", root, path_prefix=hanging_npx.bin_dir)
    # 検証
    assert result.exit_code == 2
    assert any(
        line.startswith("docs/rule/rule-c.yaml:") and ": schema: " in line
        for line in result.stdout.splitlines()
    )
    assert (
        "mdmark の点検が 20 秒で終わりませんでした（設定: timeouts.check_all.limit_sec）"
        in result.stderr
    )
    assert hanging_npx.is_child_gone()


def test_error_when_settings_invalid(
    run_script: RunScript, repo_factory: RepoFactory, set_limit: SetLimit
) -> None:
    """許可する範囲に無い上限があれば、検査を始めずに終わる（異常系）。"""
    # 準備
    config = set_limit("timeouts.check_all.limit_sec", 0)
    root = repo_factory(
        {
            "docs/rule/a.yaml": (
                "id: a\nkind: rule\nname: A\ndescription: A の文書\n"
                "items:\n  - id: x\n    body: 本文。\n"
            )
        }
    )
    # 実行
    result = run_script("check_all", root)
    # 検証
    assert result.exit_code == 2
    assert (
        f"{config}: timeouts.check_all.limit_sec: 0 より大きい数ではありません（0）"
        in result.stderr
    )
    assert result.stdout == ""
