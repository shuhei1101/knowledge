"""scripts/check_all.py の単体テスト。"""

import re
import subprocess
from collections.abc import Callable, Mapping
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, NoReturn, cast

import pytest

import check_all
import knowledge_checks
from _common import ConfigError
from _lint import LintFinding, LintSource, MdmarkCheckError
from _process import LimitExceededError, start_deadline
from _settings import Limit, SettingsError
from check_all import (
    MetaSchemaError,
    Target,
    build_validators,
    check_lints,
    check_target,
    list_targets,
)

if TYPE_CHECKING:
    from jsonschema import Draft202012Validator

    from _common import DocumentRow

# リポジトリの直下
_REPO = Path(__file__).resolve().parents[3]

# 時間切れにならない、処理全体の期限
_DEADLINE = start_deadline(Limit(key="timeouts.test.limit_sec", sec=3600.0))

type RepoFactory = Callable[[Mapping[str, str]], Path]

# 両方とも引けた場合の lint CLI の在りか
_CLIS = {"markdownlint-cli2": "/bin/markdownlint-cli2", "textlint": "/bin/textlint"}

# 失敗させるルールの違反と、警告にしたルールの違反
_ERROR_FINDING = LintFinding(
    PurePosixPath("docs/rule/rule-a.yaml"),
    8,
    "items[0].body",
    "markdownlint",
    "MD036",
    "Emphasis used instead of a heading",
    warning=False,
)
_WARNING_FINDING = LintFinding(
    PurePosixPath("docs/rule/rule-a.yaml"),
    8,
    "items[0].body",
    "textlint",
    "one-sentence-per-line",
    "1 行に 2 文があります",
    warning=True,
)


def _meta() -> Draft202012Validator:
    """リポジトリの拡張したメタスキーマの検査器を返す。"""
    return check_all.load_meta_validator(_REPO)


def _find_clis(_lint_dir: Path) -> dict[str, str | None]:
    """lint CLI の在りか確認の差し替え。両方とも引けたパスを返す。"""
    return dict(_CLIS)


def _no_lints(*_args: object) -> tuple[list[LintFinding], LimitExceededError | None]:
    """lint 検査の差し替え。違反を返さない。"""
    return [], None


def _no_findings(*_args: object) -> list[LintFinding]:
    """Markdown lint と map 点検の呼び出しの差し替え。違反を返却しない。"""
    return []


def _exceeding(subject: str) -> Callable[..., NoReturn]:
    """子プロセスを待つ関数の差し替え。指定した主語の時間切れを送出する関数を返却する。"""

    def _exceed(*_args: object, **_kwargs: object) -> NoReturn:
        raise LimitExceededError(subject, Limit(key="timeouts.check_all.limit_sec", sec=1.0))

    return _exceed


def _lints_returning(
    findings: list[LintFinding], error: LimitExceededError | None = None
) -> Callable[..., tuple[list[LintFinding], LimitExceededError | None]]:
    """lint 検査の差し替え。渡した違反と時間切れの理由を返す関数を返す。"""

    def _check(*_args: object) -> tuple[list[LintFinding], LimitExceededError | None]:
        return findings, error

    return _check


def _which_without_npx(name: str, *_args: object, **_kwargs: object) -> str | None:
    """shutil.which の差し替え。npx のみ見つからない。"""
    return None if name == "npx" else f"/bin/{name}"


def _failing_map_check(*_args: object) -> list[LintFinding]:
    """map 点検呼び出しの差し替え。点検の失敗を送出する。"""
    message = "mdmark の終了コード 1: npm error code E404"
    raise MdmarkCheckError(message)


# scripts/lint/.yamllint.yaml と同じ内容の設定
_YAMLLINT_CONFIG = (
    "extends: default\n"
    "rules:\n"
    "  comments:\n"
    "    level: error\n"
    "  document-start: disable\n"
    "  line-length: disable\n"
    "  truthy:\n"
    "    check-keys: false\n"
)

# scripts/lint/.yamllint-schemas.yaml と同じ内容の設定
_YAMLLINT_SCHEMAS_CONFIG = (
    "rules:\n  brackets:\n    forbid: non-empty\n  braces:\n    forbid: non-empty\n"
)

# 違反の無い規約の文書
_VALID_A = (
    "id: rule-a\n"
    "kind: rule\n"
    "name: 規約 A\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 本文\n"
)
_VALID_B = (
    "id: rule-b\n"
    "kind: rule\n"
    "name: 規約 B\n"
    "description: 説明\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: '[A](id:rule-a#overview)'\n"
)

# description が無く、項目の ID が重複した文書
_BROKEN_BOTH = (
    "id: rule-c\n"
    "kind: rule\n"
    "name: 規約 C\n"
    "items:\n"
    "  - id: x\n"
    "    name: 一つ目\n"
    "  - id: x\n"
    "    name: 二つ目\n"
)


def test_main(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """違反の無いリポジトリ（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A, "docs/rule/rule-b.yaml": _VALID_B})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _no_lints)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 0
    assert (
        capsys.readouterr().out.splitlines()[-1]
        == "2 件の文書を検査し、違反は 0 件、警告は 0 件でした"
    )


def test_main_when_violations(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """違反がある（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/rule-b.yaml": (
                "id: rule-b\nkind: rule\nname: 規約 B\nitems:\n  - id: overview\n    name: 概要\n"
            ),
            "docs/rule/rule-c.yaml": (
                "id: rule-c\n"
                "kind: rule\n"
                "name: 規約 C\n"
                "description: 説明\n"
                "items:\n"
                "  - id: x\n"
                "    name: 一つ目\n"
                "  - id: x\n"
                "    name: 二つ目\n"
            ),
        }
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _no_lints)
    # 実行
    code = check_all.main([])
    # 検証
    out = capsys.readouterr().out
    assert code == 1
    assert re.search(r"^docs/rule/rule-b\.yaml:\d+: \$: schema: ", out, re.MULTILINE)
    assert re.search(r"^docs/rule/rule-c\.yaml:8: items\[1\]\.id: ", out, re.MULTILINE)


def test_main_when_lint_findings(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """lint の違反と警告（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A, "docs/rule/rule-b.yaml": _VALID_B})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(
        check_all, "check_lints", _lints_returning([_ERROR_FINDING, _WARNING_FINDING])
    )
    # 実行
    code = check_all.main([])
    # 検証
    lines = capsys.readouterr().out.splitlines()
    assert code == 1
    assert (
        "docs/rule/rule-a.yaml:8: items[0].body: markdownlint/MD036: "
        "Emphasis used instead of a heading"
    ) in lines
    assert (
        "docs/rule/rule-a.yaml:8: items[0].body: warning: textlint/one-sentence-per-line: "
        "1 行に 2 文があります"
    ) in lines
    assert lines[-1] == "2 件の文書を検査し、違反は 1 件、警告は 1 件でした"


def test_main_when_only_warnings(
    monkeypatch: pytest.MonkeyPatch,
    repo_factory: RepoFactory,
) -> None:
    """警告のみ（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A, "docs/rule/rule-b.yaml": _VALID_B})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _lints_returning([_WARNING_FINDING]))
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 0


def test_main_when_check_cli_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """検査の CLI が無い（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A})
    monkeypatch.chdir(root)
    # 実行
    code = check_all.main(["--lint-dir", str(tmp_path / "missing")])
    # 検証
    err_lines = capsys.readouterr().err.splitlines()
    assert code == 2
    assert [line.split(" ", 1)[0] for line in err_lines] == [
        "markdownlint-cli2",
        "textlint",
    ]


def test_main_when_npx_missing(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """npx が無い（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all.shutil, "which", _which_without_npx)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 2
    assert "npx" in capsys.readouterr().err


def test_main_when_mdmark_check_fails(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """mdmark の点検が失敗する（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-b.yaml": _BROKEN_BOTH})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _lints_returning([_ERROR_FINDING]))
    monkeypatch.setattr(check_all, "run_map_check", _failing_map_check)
    # 実行
    code = check_all.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 2
    assert re.search(r"^docs/rule/rule-b\.yaml:\d+: \$: schema: ", captured.out, re.MULTILINE)
    assert "markdownlint/MD036" in captured.out
    assert "mdmark の点検が失敗しました" in captured.err


# yamllint の違反
_YAML_FINDING = LintFinding(
    PurePosixPath("rules.yaml"), 1, "-", "yamllint", "comments", "空白が足りません", warning=False
)


def test_main_when_limit_exceeded(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """処理時間の上限を超える（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-b.yaml": _BROKEN_BOTH})
    monkeypatch.chdir(root)
    error = LimitExceededError("textlint が", Limit(key="timeouts.check_all.limit_sec", sec=1.0))
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _lints_returning([_YAML_FINDING], error))
    monkeypatch.setattr(check_all, "run_map_check", _exceeding("mdmark の点検が"))
    # 実行
    code = check_all.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 2
    assert re.search(r"^docs/rule/rule-b\.yaml:\d+: \$: schema: ", captured.out, re.MULTILINE)
    assert "yamllint/comments" in captured.out
    assert captured.out.splitlines()[-1].startswith("1 件の文書を検査し、")
    assert captured.err.splitlines() == [
        "textlint が 1 秒で終わりませんでした（設定: timeouts.check_all.limit_sec）",
        "mdmark の点検が 1 秒で終わりませんでした（設定: timeouts.check_all.limit_sec）",
    ]


def test_main_when_markdown_templates_limit_exceeded(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """Markdown テンプレートの生成が処理時間の上限を超える（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-b.yaml": _BROKEN_BOTH})
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(
        check_all, "check_markdown_templates", _exceeding("Markdown テンプレートの生成が")
    )
    monkeypatch.setattr(check_all, "check_lints", _lints_returning([_YAML_FINDING]))
    monkeypatch.setattr(check_all, "run_map_check", _no_findings)
    # 実行
    code = check_all.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 2
    assert re.search(r"^docs/rule/rule-b\.yaml:\d+: \$: schema: ", captured.out, re.MULTILINE)
    assert "yamllint/comments" in captured.out
    assert captured.out.splitlines()[-1].startswith("1 件の文書を検査し、")
    assert captured.err.splitlines() == [
        "Markdown テンプレートの生成が 1 秒で終わりませんでした"
        "（設定: timeouts.check_all.limit_sec）"
    ]


def test_main_when_settings_invalid(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """設定を読み込めない（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A})
    monkeypatch.chdir(root)

    def _invalid(*_args: object) -> dict[str, Limit]:
        message = (
            "settings.local.yaml: timeouts.check_all.limit_sec: 0 より大きい数ではありません（0）"
        )
        raise SettingsError(message)

    monkeypatch.setattr(check_all, "load_limits", _invalid)
    # 実行
    code = check_all.main([])
    # 検証
    captured = capsys.readouterr()
    assert code == 2
    assert captured.out == ""
    assert "settings.local.yaml: timeouts.check_all.limit_sec: " in captured.err


def test_main_when_config_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """project-index.yaml が無い（正常系）。"""
    # 準備
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 2
    assert "project-index.yaml" in capsys.readouterr().err


def test_list_targets(tmp_path: Path) -> None:
    """行のパターンで引く（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "scripts").mkdir()
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    (tmp_path / "docs" / "rule" / "b.yaml").write_text("id: b\n", encoding="utf-8")
    (tmp_path / "scripts" / "files.yaml").write_text("files: []\n", encoding="utf-8")
    rows: list[DocumentRow] = [
        {
            "id": "rule",
            "paths": ["docs/rule/*.yaml"],
            "schema": "schemas/rule.schema.yaml",
            "validators": ["knowledge-checks"],
        },
        {
            "id": "scripts",
            "paths": ["scripts/files.yaml"],
            "schema": "schemas/knowledge-files.schema.yaml",
            "records": "files",
        },
    ]
    # 実行
    result = list_targets(tmp_path, rows, source_name="knowledge")
    # 検証
    assert result == [
        Target(
            path=PurePosixPath("docs/rule/a.yaml"),
            schema="schemas/rule.schema.yaml",
            checks=True,
        ),
        Target(
            path=PurePosixPath("docs/rule/b.yaml"),
            schema="schemas/rule.schema.yaml",
            checks=True,
        ),
        Target(
            path=PurePosixPath("scripts/files.yaml"),
            schema="schemas/knowledge-files.schema.yaml",
            checks=False,
        ),
    ]


def test_list_targets_when_excluded(tmp_path: Path) -> None:
    """exclude と無効な行（正常系）。"""
    # 準備
    (tmp_path / "docs" / "rule").mkdir(parents=True)
    (tmp_path / "docs" / "guide").mkdir(parents=True)
    (tmp_path / "docs" / "rule" / "index.yaml").write_text("items: []\n", encoding="utf-8")
    (tmp_path / "docs" / "rule" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    (tmp_path / "docs" / "guide" / "g.yaml").write_text("id: g\n", encoding="utf-8")
    rows: list[DocumentRow] = [
        {
            "id": "rule",
            "paths": ["docs/rule/*.yaml"],
            "exclude": ["index.yaml"],
            "schema": "schemas/rule.schema.yaml",
        },
        {
            "id": "guide",
            "paths": ["docs/guide/*.yaml"],
            "schema": "schemas/guide.schema.yaml",
            "enabled": False,
        },
    ]
    # 実行
    result = list_targets(tmp_path, rows, source_name="knowledge")
    # 検証
    assert result == [
        Target(
            path=PurePosixPath("docs/rule/a.yaml"),
            schema="schemas/rule.schema.yaml",
            checks=False,
        )
    ]


def _write_scenario(root: Path) -> None:
    """設計書 1 件を配置する。"""
    (root / "docs" / "scenario").mkdir(parents=True)
    (root / "docs" / "scenario" / "SC-1-1.yaml").write_text("id: SC-1-1\n", encoding="utf-8")


def test_list_targets_when_foreign_source(tmp_path: Path) -> None:
    """別の配信元を指す行（正常系）。"""
    # 準備
    _write_scenario(tmp_path)
    rows: list[DocumentRow] = [
        {
            "id": "scenario",
            "paths": ["docs/scenario/*.yaml"],
            "schema": {
                "source": "ai-monitor",
                "path": "schemas/design/scenario.schema.yaml",
                "ref": "v1.0.0",
            },
        }
    ]
    # 実行
    result = list_targets(tmp_path, rows, source_name="knowledge")
    # 検証
    assert result == []


def test_list_targets_when_inline_schema(tmp_path: Path) -> None:
    """行に記載したスキーマ（正常系）。"""
    # 準備
    _write_scenario(tmp_path)
    rows: list[DocumentRow] = [
        {"id": "scenario", "paths": ["docs/scenario/*.yaml"], "schema": {"type": "object"}}
    ]
    # 実行
    result = list_targets(tmp_path, rows, source_name=None)
    # 検証
    assert result == []


@pytest.mark.parametrize(
    "schema",
    [
        pytest.param(
            {
                "source": "knowledge",
                "path": "schemas/design/scenario.schema.yaml",
                "ref": "design-schemas/v1.0.0",
            },
            id="path_and_ref",
        ),
        pytest.param(
            {"source": "knowledge", "path": "schemas/design/scenario.schema.yaml"}, id="path_only"
        ),
        pytest.param({"source": "knowledge", "ref": "design-schemas/v1.0.0"}, id="ref_only"),
    ],
)
def test_list_targets_when_own_source(tmp_path: Path, schema: dict[str, object]) -> None:
    """自身の配信元を source で指す行（異常系）。"""
    # 準備
    _write_scenario(tmp_path)
    rows: list[DocumentRow] = [
        {"id": "scenario", "paths": ["docs/scenario/*.yaml"], "schema": schema}
    ]
    # 実行・検証
    with pytest.raises(
        ConfigError, match=r"documents\[0\] の schema.*スキーマのパスを文字列で指定してください"
    ):
        list_targets(tmp_path, rows, source_name="knowledge")


def test_build_validators(repo_factory: RepoFactory) -> None:
    """他のスキーマへの $ref を解く（正常系）。"""
    # 準備
    root = repo_factory({})
    # 実行
    result = build_validators(root, ["schemas/rule.schema.yaml"])
    # 検証
    validator = result["schemas/rule.schema.yaml"]
    assert not isinstance(validator, str)
    assert [
        e.message
        for e in validator.iter_errors({"id": "a", "kind": "rule", "name": "名前"})  # pyright: ignore[reportUnknownMemberType]
    ] == ["'description' is a required property"]


def test_build_validators_when_missing(repo_factory: RepoFactory) -> None:
    """スキーマが無い（正常系）。"""
    # 準備
    root = repo_factory({})
    # 実行
    result = build_validators(root, ["schemas/missing.schema.yaml"])
    # 検証
    assert isinstance(result["schemas/missing.schema.yaml"], str)


def test_check_target(repo_factory: RepoFactory) -> None:
    """スキーマと文書の違反を並べる（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-c.yaml": _BROKEN_BOTH})
    validator = build_validators(root, ["schemas/rule.schema.yaml"])["schemas/rule.schema.yaml"]
    target = Target(
        path=PurePosixPath("docs/rule/rule-c.yaml"),
        schema="schemas/rule.schema.yaml",
        checks=True,
    )
    # 実行
    result = check_target(
        target, _BROKEN_BOTH, validator, knowledge_checks.DocumentIndexes(ids={}, names={})
    )
    # 検証
    assert len(result) == 2
    assert result[0][2].startswith("schema: ")
    assert result[1][0] == 7
    assert result[1][1] == "items[1].id"
    assert "行目: " not in result[1][2]


def test_check_target_when_no_checks(repo_factory: RepoFactory) -> None:
    """文書の違反検査を当てない行（正常系）。"""
    # 準備
    text = "id: rule-c\nkind: rule\nname: 規約 C\ndescription: 説明\nitems:\n  - id: x\n  - id: x\n"
    root = repo_factory({})
    validator = build_validators(root, ["schemas/rule.schema.yaml"])["schemas/rule.schema.yaml"]
    target = Target(
        path=PurePosixPath("docs/rule/rule-c.yaml"),
        schema="schemas/rule.schema.yaml",
        checks=False,
    )
    # 実行
    result = check_target(
        target, text, validator, knowledge_checks.DocumentIndexes(ids={}, names={})
    )
    # 検証
    assert result == []


def test_check_target_when_unreadable() -> None:
    """読めないファイル（正常系）。"""
    # 準備
    target = Target(
        path=PurePosixPath("docs/rule/rule-c.yaml"),
        schema="schemas/rule.schema.yaml",
        checks=True,
    )
    # 実行
    result = check_target(
        target, None, "スキーマが無い", knowledge_checks.DocumentIndexes(ids={}, names={})
    )
    # 検証
    assert result == [(1, "$", "ファイルを UTF-8 で読めません")]


def test_check_target_when_broken(repo_factory: RepoFactory) -> None:
    """読めない YAML（正常系）。"""
    # 準備
    root = repo_factory({})
    validator = build_validators(root, ["schemas/rule.schema.yaml"])["schemas/rule.schema.yaml"]
    target = Target(
        path=PurePosixPath("docs/rule/rule-c.yaml"),
        schema="schemas/rule.schema.yaml",
        checks=True,
    )
    # 実行
    result = check_target(
        target,
        "items:\n  - id: a\n    name: [\n",
        validator,
        knowledge_checks.DocumentIndexes(ids={}, names={}),
    )
    # 検証
    assert len(result) == 1
    assert result[0][0] >= 3
    assert result[0][1] == "$"
    assert result[0][2].startswith("YAML として読めません: ")


def test_check_target_when_schema_unavailable() -> None:
    """スキーマを使用できない（正常系）。"""
    # 準備
    target = Target(
        path=PurePosixPath("docs/scenario/SC-1-1.yaml"),
        schema="schemas/design/scenario.schema.yaml",
        checks=False,
    )
    # 実行
    result = check_target(
        target,
        "id: SC-1-1\n",
        "ファイルがありません",
        knowledge_checks.DocumentIndexes(ids={}, names={}),
    )
    # 検証
    assert result == [
        (
            1,
            "$",
            "スキーマ schemas/design/scenario.schema.yaml を使えません: ファイルがありません",
        )
    ]


# 1 行を持つ正本の対応表
_WORD_LIST_SOURCE = (
    "id: word-list-ai-slop\n"
    "kind: word-list\n"
    "entries:\n"
    "  - id: han\n"
    "    ng: 版\n"
    "    ok: [バージョン]\n"
)


def test_check_word_list_copy(repo_factory: RepoFactory) -> None:
    """一致する（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/word-list/word-list-ai-slop.yaml": _WORD_LIST_SOURCE,
            "plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json": (
                '{\n  "entries": [\n    {\n      "id": "han",\n      "ng": "版",\n'
                '      "ok": [\n        "バージョン"\n      ]\n    }\n  ]\n}\n'
            ),
        }
    )
    # 実行
    result = check_all.check_word_list_copy(root)
    # 検証
    assert result == []


def test_check_word_list_copy_when_stale(repo_factory: RepoFactory) -> None:
    """一致しない（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/word-list/word-list-ai-slop.yaml": _WORD_LIST_SOURCE,
            "plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json": '{\n  "entries": []\n}\n',
        }
    )
    # 実行
    result = check_all.check_word_list_copy(root)
    # 検証
    assert len(result) == 1
    assert result[0][0] == "plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json"
    assert result[0][1] == 1
    assert result[0][2] == "$"
    assert "build_word_list.py" in result[0][3]


# テンプレートの検査に使う ER 図のスキーマ
_TEMPLATE_SOURCE_ER = (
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

# _TEMPLATE_SOURCE_ER の $ref の解決先
_TEMPLATE_SOURCE_COMMON = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    description: 変わらない ID。\n"
)

# _TEMPLATE_SOURCE_ER から生成した template-er.yaml
_GENERATED_TEMPLATE_ER = (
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
    "  - id: key-rules-01\n"
    "    name: キーごとの決まり\n"
    "    body: |-\n"
    '      <!-- table: {"kind": "data"} -->\n'
    "\n"
    "      | 名前 | 決まり | 悪い例 | 理由 |\n"
    "      | --- | --- | --- | --- |\n"
    "      | id | 改名でも変えない。 | - | - |\n"
    "\n"
    "      <!-- /table -->\n"
)


def test_check_design_templates(repo_factory: RepoFactory) -> None:
    """一致する（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _TEMPLATE_SOURCE_COMMON,
            "schemas/design/er.schema.yaml": _TEMPLATE_SOURCE_ER,
            "docs/template/template-er.yaml": _GENERATED_TEMPLATE_ER,
        }
    )
    # 実行
    result = check_all.check_design_templates(root)
    # 検証
    assert result == []


def test_check_design_templates_when_stale(repo_factory: RepoFactory) -> None:
    """一致しない（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _TEMPLATE_SOURCE_COMMON,
            "schemas/design/er.schema.yaml": _TEMPLATE_SOURCE_ER + "      - 2 つ目の決まり。\n",
            "docs/template/template-er.yaml": _GENERATED_TEMPLATE_ER,
        }
    )
    # 実行
    result = check_all.check_design_templates(root)
    # 検証
    assert len(result) == 1
    assert result[0][0] == "docs/template/template-er.yaml"
    assert result[0][1] == 3
    assert result[0][2] == "items"
    assert "schemas/design/er.schema.yaml" in result[0][3]
    assert "build_templates.py" in result[0][3]


def test_check_design_templates_when_template_missing(repo_factory: RepoFactory) -> None:
    """テンプレートが無い（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _TEMPLATE_SOURCE_COMMON,
            "schemas/design/er.schema.yaml": _TEMPLATE_SOURCE_ER,
        }
    )
    # 実行
    result = check_all.check_design_templates(root)
    # 検証
    assert len(result) == 1
    assert result[0][0] == "docs/template/template-er.yaml"


def test_check_design_templates_when_ref_unresolvable(repo_factory: RepoFactory) -> None:
    """$ref を解決できないスキーマ（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _TEMPLATE_SOURCE_COMMON,
            "schemas/design/er.schema.yaml": _TEMPLATE_SOURCE_ER.replace(
                "$defs/id", "$defs/無い型"
            ),
            "docs/template/template-er.yaml": "id: template-er\nkind: template\nitems: []\n",
        }
    )
    # 実行
    result = check_all.check_design_templates(root)
    # 検証
    assert result == []


def _first_source_md036(sources: list[LintSource], *_args: object) -> list[LintFinding]:
    """Markdown lint 呼び出しの差し替え。1 件目の Markdown に MD036 の違反を返す。"""
    return [
        LintFinding(
            sources[0].path,
            11,
            sources[0].item_path,
            "markdownlint",
            "MD036",
            "太字",
            warning=False,
        )
    ]


def test_check_lints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo_factory: RepoFactory
) -> None:
    """3 つの lint の違反を並べる（正常系）。"""
    # 準備
    doc = (
        "id: rule-a\n"
        "kind: rule\n"
        "name: 規約 A\n"
        "description: 説明\n"
        "items:\n"
        "  - id: overview\n"
        "    name: 概要\n"
        "    body: |-\n"
        "      本文。\n"
        "\n"
        "      **太字のみの段落**\n"
    )
    root = repo_factory({"docs/rule/rule-a.yaml": doc, "rules.yaml": "key: foo #bar\n"})
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    (lint_dir / ".yamllint.yaml").write_text(_YAMLLINT_CONFIG, encoding="utf-8")
    (lint_dir / ".yamllint-schemas.yaml").write_text(_YAMLLINT_SCHEMAS_CONFIG, encoding="utf-8")
    target = Target(PurePosixPath("docs/rule/rule-a.yaml"), "schemas/rule.schema.yaml", checks=True)
    texts = {root / "docs/rule/rule-a.yaml": doc}
    monkeypatch.setattr(
        check_all,
        "run_markdown_lints",
        _first_source_md036,
    )
    # 実行
    result, error = check_lints(root, [target], texts, lint_dir, _CLIS, _DEADLINE)
    # 検証
    assert error is None
    assert [(str(f.path), f.tool, f.rule) for f in result] == [
        ("docs/rule/rule-a.yaml", "markdownlint", "MD036"),
        ("rules.yaml", "yamllint", "comments"),
        ("rules.yaml", "yamllint", "comments"),
    ]


def test_check_lints_when_limit_exceeded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo_factory: RepoFactory
) -> None:
    """Markdown の lint が期限までに終わらない（正常系）。"""
    # 準備
    root = repo_factory({"docs/rule/rule-a.yaml": _VALID_A, "rules.yaml": "key: foo #bar\n"})
    lint_dir = _schema_lint_dir(tmp_path)
    target = Target(PurePosixPath("docs/rule/rule-a.yaml"), "schemas/rule.schema.yaml", checks=True)
    texts = {root / "docs/rule/rule-a.yaml": _VALID_A}
    monkeypatch.setattr(check_all, "run_markdown_lints", _exceeding("textlint が"))
    # 実行
    result, error = check_lints(root, [target], texts, lint_dir, _CLIS, _DEADLINE)
    # 検証
    assert [(str(f.path), f.tool, f.rule) for f in result] == [
        ("rules.yaml", "yamllint", "comments"),
        ("rules.yaml", "yamllint", "comments"),
    ]
    assert str(error) == (
        "textlint が 1 秒で終わりませんでした（設定: timeouts.check_all.limit_sec）"
    )


# フロー形式のシーケンスを持つ、スキーマに合う規約の文書
_FLOW_DOC = (
    "id: rule-a\n"
    "kind: rule\n"
    "name: 規約 A\n"
    "description: 説明\n"
    "tags: [{name: scope:規約}]\n"
    "items:\n"
    "  - id: overview\n"
    "    name: 概要\n"
    "    body: 本文。\n"
)


def _schema_lint_dir(tmp_path: Path) -> Path:
    """文書とスキーマの yamllint 設定を持つ lint のフォルダを作る。"""
    lint_dir = tmp_path / "lint"
    lint_dir.mkdir()
    (lint_dir / ".yamllint.yaml").write_text(_YAMLLINT_CONFIG, encoding="utf-8")
    (lint_dir / ".yamllint-schemas.yaml").write_text(_YAMLLINT_SCHEMAS_CONFIG, encoding="utf-8")
    return lint_dir


def test_check_lints_when_schemas_use_flow_style(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo_factory: RepoFactory
) -> None:
    """スキーマのフロー形式のみを違反にする（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/rule-a.yaml": _FLOW_DOC,
            "schemas/rule.schema.yaml": "type: object\nrequired: [id, title]\n",
            "schemas/design/common.schema.yaml": "properties: {id: {type: string}}\n",
        }
    )
    lint_dir = _schema_lint_dir(tmp_path)
    target = Target(PurePosixPath("docs/rule/rule-a.yaml"), "schemas/rule.schema.yaml", checks=True)
    texts = {root / "docs/rule/rule-a.yaml": _FLOW_DOC}
    monkeypatch.setattr(check_all, "run_markdown_lints", _no_findings)
    # 実行
    result, error = check_lints(root, [target], texts, lint_dir, _CLIS, _DEADLINE)
    # 検証
    assert error is None
    assert [(str(f.path), f.line, f.tool, f.rule) for f in result] == [
        ("schemas/design/common.schema.yaml", 1, "yamllint", "braces"),
        ("schemas/design/common.schema.yaml", 1, "yamllint", "braces"),
        ("schemas/rule.schema.yaml", 2, "yamllint", "brackets"),
    ]


def test_check_lints_when_schema_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, repo_factory: RepoFactory
) -> None:
    """UTF-8 で読めないスキーマを飛ばす（正常系）。"""
    # 準備
    root = repo_factory({"schemas/rule.schema.yaml": "type: object\nrequired: [id, title]\n"})
    (root / "schemas/design").mkdir()
    (root / "schemas/design/broken.schema.yaml").write_bytes(b"\xff")
    lint_dir = _schema_lint_dir(tmp_path)
    monkeypatch.setattr(check_all, "run_markdown_lints", _no_findings)
    # 実行
    result, error = check_lints(root, [], {}, lint_dir, _CLIS, _DEADLINE)
    # 検証
    assert error is None
    assert [(str(f.path), f.tool, f.rule) for f in result] == [
        ("schemas/rule.schema.yaml", "yamllint", "brackets"),
    ]


# 設計書のスキーマが $ref で指す共通の型
_DESIGN_COMMON = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    pattern: ^[A-Z]+-\\d+$\n"
    "    x-used-by:\n"
    "      - 実装で、ID にする。\n"
)

# 共通の型を $ref で指し、合う examples を持つ設計書のスキーマ
_DESIGN_SCENARIO = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: シナリオ\n"
    "type: object\n"
    "required:\n"
    "  - id\n"
    "properties:\n"
    "  id:\n"
    "    $ref: common.schema.yaml#/$defs/id\n"
    "examples:\n"
    "  - id: SC-1\n"
)

# required の id を持たない examples[0] を持つ設計書のスキーマ（10 行目が要素）
_DESIGN_BAD_EXAMPLE = (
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
)

# 共通の型に無い $defs を指す設計書のスキーマ（5 行目が $ref）
_DESIGN_BAD_REF = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 参照\n"
    "properties:\n"
    "  id:\n"
    "    $ref: common.schema.yaml#/$defs/missing\n"
)

# type に無い型の名前を書いた設計書のスキーマ（3 行目が type）
_DESIGN_BAD_TYPE = "$schema: https://json-schema.org/draft/2020-12/schema\ntitle: 型\ntype: strin\n"


def test_check_design_schemas(repo_factory: RepoFactory) -> None:
    """誤りの無いスキーマ（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _DESIGN_COMMON,
            "schemas/design/scenario.schema.yaml": _DESIGN_SCENARIO,
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert result == []


def test_check_design_schemas_when_invalid(repo_factory: RepoFactory) -> None:
    """3 種の誤り（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _DESIGN_COMMON,
            "schemas/design/bad-example.schema.yaml": _DESIGN_BAD_EXAMPLE,
            "schemas/design/bad-ref.schema.yaml": _DESIGN_BAD_REF,
            "schemas/design/bad-type.schema.yaml": _DESIGN_BAD_TYPE,
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 3
    assert result[0][:3] == ("schemas/design/bad-example.schema.yaml", 10, "examples[0]")
    assert result[0][3].startswith("examples: ")
    assert result[1][:3] == ("schemas/design/bad-ref.schema.yaml", 5, "properties.id.$ref")
    assert result[1][3].startswith("$ref: common.schema.yaml#/$defs/missing ")
    assert result[2][:3] == ("schemas/design/bad-type.schema.yaml", 3, "type")
    assert result[2][3].startswith("metaschema: ")


def test_check_design_schemas_when_nested_examples(repo_factory: RepoFactory) -> None:
    """入れ子の examples（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/common.schema.yaml": _DESIGN_COMMON,
            "schemas/design/scenario.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: シナリオ\n"
                "properties:\n"
                "  id:\n"
                "    $ref: common.schema.yaml#/$defs/id\n"
                "    examples:\n"
                "      - sc-1\n"
            ),
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][:3] == (
        "schemas/design/scenario.schema.yaml",
        7,
        "properties.id.examples[0]",
    )
    assert result[0][3].startswith("examples: ")


def test_check_design_schemas_when_property_named_default(repo_factory: RepoFactory) -> None:
    """default という名前のプロパティ（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/component.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 部品設計\n"
                "properties:\n"
                "  default:\n"
                "    type: string\n"
                "    examples:\n"
                "      - 1\n"
                "    x-used-by:\n"
                "      - 実装で、既定値にする。\n"
            ),
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][:3] == (
        "schemas/design/component.schema.yaml",
        7,
        "properties.default.examples[0]",
    )
    assert result[0][3].startswith("examples: ")


def test_check_design_schemas_when_folder_missing(repo_factory: RepoFactory) -> None:
    """フォルダが無い（正常系）。"""
    # 準備
    root = repo_factory({})
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert result == []


def test_check_design_schemas_when_broken(repo_factory: RepoFactory) -> None:
    """読めない YAML（正常系）。"""
    # 準備
    root = repo_factory({"schemas/design/common.schema.yaml": "title: [\n"})
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][0] == "schemas/design/common.schema.yaml"
    assert result[0][2] == "$"
    assert result[0][3].startswith("YAML として読めません: ")


def test_main_when_design_schemas_invalid(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """設計書のスキーマに誤りがある（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/rule-a.yaml": _VALID_A,
            "docs/rule/rule-b.yaml": _VALID_B,
            "schemas/design/common.schema.yaml": _DESIGN_COMMON,
            "schemas/design/scenario.schema.yaml": _DESIGN_BAD_EXAMPLE,
        }
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _no_lints)
    # 実行
    code = check_all.main([])
    # 検証
    out = capsys.readouterr().out
    assert code == 1
    assert re.search(
        r"^schemas/design/scenario\.schema\.yaml:10: examples\[0\]: examples: ", out, re.MULTILINE
    )
    assert out.splitlines()[-1] == "2 件の文書を検査し、違反は 1 件、警告は 0 件でした"


# properties の下に文字列の x-rules を持ち、$defs の下に reason の無い x-bad-examples の要素を持つスキーマ
_DESIGN_BAD_X_KEYS = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 決まり\n"
    "properties:\n"
    "  id:\n"
    "    x-rules: 1 件の文字列\n"
    "$defs:\n"
    "  a:\n"
    "    x-bad-examples:\n"
    "      - value: 悪い例\n"
)


def test_check_design_schemas_when_x_keys_invalid(repo_factory: RepoFactory) -> None:
    """x-rules・x-bad-examples の形が違う（正常系）。"""
    # 準備
    root = repo_factory({"schemas/design/bad-x.schema.yaml": _DESIGN_BAD_X_KEYS})
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert sorted(item[2] for item in result) == [
        "$defs.a.x-bad-examples[0]",
        "properties.id.x-rules",
    ]
    assert all(item[3].startswith("metaschema: ") for item in result)


def test_check_design_schemas_when_x_keys_in_data(repo_factory: RepoFactory) -> None:
    """値の中と同じ名前の項目（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/data.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 値の中\n"
                "properties:\n"
                "  x-rules:\n"
                "    type: string\n"
                "    x-used-by:\n"
                "      - 実装で、決まりにする。\n"
                "x-bad-examples:\n"
                "  - value:\n"
                "      $ref: missing.schema.yaml\n"
                "      x-rules: 文字列\n"
                "    reason: 理由\n"
            ),
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert result == []


# properties.a に x-used-by が無く、if 条件内のキーにも x-used-by が無いスキーマ（5 行目が a）
_DESIGN_USED_BY_MISSING = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 使用先\n"
    "type: object\n"
    "properties:\n"
    "  a:\n"
    "    type: string\n"
    "  b:\n"
    "    type: string\n"
    "    x-used-by:\n"
    "      - 実装で、値にする。\n"
    "allOf:\n"
    "  - if:\n"
    "      properties:\n"
    "        c:\n"
    "          const: x\n"
    "    then:\n"
    "      required:\n"
    "        - b\n"
)


def test_check_design_schemas_when_used_by_missing(repo_factory: RepoFactory) -> None:
    """x-used-by が無いキー（正常系）。"""
    # 準備
    root = repo_factory({"schemas/design/used-by.schema.yaml": _DESIGN_USED_BY_MISSING})
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][:3] == ("schemas/design/used-by.schema.yaml", 5, "properties.a")
    assert result[0][3].startswith("x-used-by: ")


# $defs.t（x-used-by あり）を指す a、$defs.u（x-used-by なし）を指す b、解決できない $ref を指す c を持つスキーマ
_DESIGN_REF_TYPE_USED_BY = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 型の使用先\n"
    "type: object\n"
    "properties:\n"
    "  a:\n"
    "    $ref: '#/$defs/t'\n"
    "  b:\n"
    "    $ref: '#/$defs/u'\n"
    "  c:\n"
    "    $ref: '#/$defs/missing'\n"
    "$defs:\n"
    "  t:\n"
    "    type: string\n"
    "    x-used-by:\n"
    "      - 実装で、値にする。\n"
    "  u:\n"
    "    type: string\n"
)


def test_check_design_schemas_when_ref_type_used_by(repo_factory: RepoFactory) -> None:
    """$ref 先の型の x-used-by（正常系）。"""
    # 準備
    root = repo_factory({"schemas/design/ref-type.schema.yaml": _DESIGN_REF_TYPE_USED_BY})
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert sorted((item[2], item[3].split(":", 1)[0]) for item in result) == [
        ("properties.b", "x-used-by"),
        ("properties.c.$ref", "$ref"),
    ]


def test_check_design_schemas_when_property_named_if(repo_factory: RepoFactory) -> None:
    """if という名前のプロパティ（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/named-if.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 名前が if\n"
                "properties:\n"
                "  if:\n"
                "    type: string\n"
            ),
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][2] == "properties.if"
    assert result[0][3].startswith("x-used-by: ")


def test_check_design_schemas_when_meta_invalid_and_used_by_missing(
    repo_factory: RepoFactory,
) -> None:
    """メタスキーマの誤りがあるファイルの x-used-by（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/bad-type.schema.yaml": (
                "$schema: https://json-schema.org/draft/2020-12/schema\n"
                "title: 型\n"
                "type: strin\n"
                "properties:\n"
                "  a:\n"
                "    type: string\n"
            ),
        }
    )
    # 実行
    result = check_all.check_design_schemas(root, _meta())
    # 検証
    assert result
    assert all(item[3].startswith("metaschema: ") for item in result)


def test_load_meta_validator() -> None:
    """正しい拡張したメタスキーマ（正常系）。"""
    # 準備
    invalid = {
        "x-rules": "最上位",
        "properties": {"a": {"x-rules": "properties の下"}},
        "$defs": {"b": {"x-bad-examples": [{"reason": "value が無い"}], "type": "strin"}},
    }
    valid = {
        "properties": {"x-rules": {"type": "string"}},
        "examples": [{"x-rules": "値"}],
        "x-bad-examples": [{"value": {"x-rules": "値"}, "reason": "理由"}],
    }
    # 実行
    validator = check_all.load_meta_validator(_REPO)
    # 検証
    paths = sorted(
        ".".join(map(str, error.absolute_path))
        for error in validator.iter_errors(invalid)  # pyright: ignore[reportUnknownMemberType]
    )
    assert paths == [
        "$defs.b.type",
        "$defs.b.x-bad-examples.0",
        "properties.a.x-rules",
        "x-rules",
    ]
    assert list(validator.iter_errors(valid)) == []  # pyright: ignore[reportUnknownMemberType]


def test_load_meta_validator_when_missing(tmp_path: Path) -> None:
    """ファイルが無い（異常系）。"""
    # 実行・検証
    with pytest.raises(MetaSchemaError) as caught:
        check_all.load_meta_validator(tmp_path)
    assert caught.value.message.startswith("schemas/meta.schema.yaml を使えません: ")


def test_load_meta_validator_when_broken(repo_factory: RepoFactory) -> None:
    """読めない YAML（異常系）。"""
    # 準備
    root = repo_factory({"schemas/meta.schema.yaml": "title: [\n"})
    # 実行・検証
    with pytest.raises(MetaSchemaError):
        check_all.load_meta_validator(root)


def test_load_meta_validator_when_invalid(repo_factory: RepoFactory) -> None:
    """メタスキーマに合わない（異常系）。"""
    # 準備
    root = repo_factory({"schemas/meta.schema.yaml": "type: strin\n"})
    # 実行・検証
    with pytest.raises(MetaSchemaError):
        check_all.load_meta_validator(root)


def test_check_document_schemas(repo_factory: RepoFactory) -> None:
    """誤りの無いスキーマ（正常系）。"""
    # 準備
    root = repo_factory(
        {"schemas/template.schema.yaml": "title: テンプレート\nx-rules:\n  - 1 文の決まり。\n"}
    )
    # 実行
    result = check_all.check_document_schemas(root, _meta())
    # 検証
    assert result == []


def test_check_document_schemas_when_invalid(repo_factory: RepoFactory) -> None:
    """x-rules の形が違う（正常系）。"""
    # 準備
    root = repo_factory({"schemas/rule.schema.yaml": "title: 規約\nx-rules: 文字列\n"})
    # 実行
    result = check_all.check_document_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][:3] == ("schemas/rule.schema.yaml", 2, "x-rules")
    assert result[0][3].startswith("metaschema: ")


def test_check_document_schemas_when_broken(repo_factory: RepoFactory) -> None:
    """読めない YAML（正常系）。"""
    # 準備
    root = repo_factory({"schemas/rule.schema.yaml": "title: [\n"})
    # 実行
    result = check_all.check_document_schemas(root, _meta())
    # 検証
    assert len(result) == 1
    assert result[0][2] == "$"
    assert result[0][3].startswith("YAML として読めません: ")


def test_main_when_document_schemas_invalid(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """schemas/ 直下のスキーマに誤りがある（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "docs/rule/rule-a.yaml": _VALID_A,
            "docs/rule/rule-b.yaml": _VALID_B,
            "schemas/template.schema.yaml": "title: テンプレート\nx-rules: 文字列\n",
        }
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _no_lints)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 1
    assert re.search(
        r"^schemas/template\.schema\.yaml:2: x-rules: metaschema: ",
        capsys.readouterr().out,
        re.MULTILINE,
    )


def test_main_when_meta_schema_unusable(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """拡張したメタスキーマが無い（正常系）。"""
    # 準備
    root = repo_factory({})
    (root / "schemas/meta.schema.yaml").unlink()
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 2
    assert "schemas/meta.schema.yaml" in capsys.readouterr().err


# common.schema.yaml#/$defs/id を $ref で指す設計書のスキーマと、その共通の型
_DESIGN_SCENARIO_SCHEMA = (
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
)
_DESIGN_COMMON_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通の型\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    pattern: ^SC-\\d+-\\d+$\n"
    "    x-used-by:\n"
    "      - 実装で、ID にする。\n"
)

# schemas/ 直下に置く、$defs/id の pattern が違う同じ名前の共通の型
_ROOT_COMMON_SCHEMA = (
    "$schema: https://json-schema.org/draft/2020-12/schema\n"
    "title: 共通の型\n"
    "$defs:\n"
    "  id:\n"
    "    type: string\n"
    "    pattern: ^X-\\d+$\n"
)

# 設計書のスキーマに合う設計書
_SCENARIO_DOC = "id: SC-1-1\ntitle: シナリオ\n"

# 規約文書と、schemas/design/ のスキーマを指す設計書の行を持つ project-index.yaml
_CONFIG_WITH_DESIGN = (
    'version: "3"\n'
    "name: knowledge\n"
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
)


def test_build_validators_when_design_schema(repo_factory: RepoFactory) -> None:
    """設計書スキーマの $ref を同じフォルダで解く（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "schemas/design/scenario.schema.yaml": _DESIGN_SCENARIO_SCHEMA,
            "schemas/design/common.schema.yaml": _DESIGN_COMMON_SCHEMA,
            "schemas/common.schema.yaml": _ROOT_COMMON_SCHEMA,
        }
    )
    # 実行
    result = build_validators(root, ["schemas/design/scenario.schema.yaml"])
    # 検証
    validator = result["schemas/design/scenario.schema.yaml"]
    assert not isinstance(validator, str)
    assert [e.message for e in validator.iter_errors({"id": "bad", "title": "シナリオ"})] == [  # pyright: ignore[reportUnknownMemberType]
        "'bad' does not match '^SC-\\\\d+-\\\\d+$'"
    ]


def test_main_when_design_documents(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """設計書の行（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _CONFIG_WITH_DESIGN,
            "docs/rule/rule-a.yaml": _VALID_A,
            "docs/rule/rule-b.yaml": _VALID_B,
            "docs/scenario/SC-1-1.yaml": _SCENARIO_DOC,
            "schemas/design/scenario.schema.yaml": _DESIGN_SCENARIO_SCHEMA,
            "schemas/design/common.schema.yaml": _DESIGN_COMMON_SCHEMA,
        }
    )
    monkeypatch.chdir(root)
    received: list[list[Target]] = []

    def _record(
        _root: Path, targets: list[Target], *_args: object
    ) -> tuple[list[LintFinding], LimitExceededError | None]:
        received.append(list(targets))
        return [], None

    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    monkeypatch.setattr(check_all, "check_lints", _record)
    # 実行
    code = check_all.main([])
    # 検証
    out = capsys.readouterr().out
    assert code == 0
    assert out.splitlines()[-1] == "3 件の文書を検査し、違反は 0 件、警告は 0 件でした"
    assert PurePosixPath("docs/scenario/SC-1-1.yaml") in [
        target.path for targets in received for target in targets
    ]


def _completed(
    code: int, out: str = "", err: str = ""
) -> tuple[
    Callable[..., subprocess.CompletedProcess[str]],
    list[tuple[tuple[object, ...], dict[str, object]]],
]:
    """子プロセス起動の差し替えと、受け取った引数の記録を返却する。"""
    calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    def _run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(cast("list[str]", args[0]), code, out, err)

    return _run, calls


def test_check_markdown_templates(tmp_path: Path) -> None:
    """ずれが無い（正常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)
    run, calls = _completed(0)
    # 実行
    result = check_all.check_markdown_templates(tmp_path, _DEADLINE, run=run)
    # 検証
    assert result == []
    args, kwargs = calls[0]
    assert "--check" in cast("list[str]", args[0])
    assert kwargs["cwd"] == tmp_path
    assert kwargs["deadline"] == _DEADLINE


def test_check_markdown_templates_when_folder_missing(tmp_path: Path) -> None:
    """docs/template/markdown/ が無い（正常系）。"""

    # 準備
    def _must_not_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        msg = "呼ばれてはいけない"
        raise AssertionError(msg)

    # 実行
    result = check_all.check_markdown_templates(tmp_path, _DEADLINE, run=_must_not_run)
    # 検証
    assert result == []


def test_check_markdown_templates_when_differences(tmp_path: Path) -> None:
    """ずれがある（正常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)
    run, _ = _completed(
        1,
        "docs/template/markdown/er.md\tschemas/design/er.schema.yaml\n"
        "docs/template/markdown/old.md\n",
    )
    # 実行
    result = check_all.check_markdown_templates(tmp_path, _DEADLINE, run=run)
    # 検証
    assert [r[0] for r in result] == [
        "docs/template/markdown/er.md",
        "docs/template/markdown/old.md",
    ]
    assert "schemas/design/er.schema.yaml" in result[0][3]
    assert "build_markdown_templates.py" in result[0][3]
    assert "生成の対象に無い" in result[1][3]


def test_check_markdown_templates_when_generation_fails(tmp_path: Path) -> None:
    """生成が終了コード 2 で終わる（異常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)
    run, _ = _completed(2, err="dev-docs を取得できません")
    # 実行・検証
    with pytest.raises(check_all.MarkdownTemplateError, match="dev-docs を取得できません"):
        check_all.check_markdown_templates(tmp_path, _DEADLINE, run=run)


def test_check_markdown_templates_when_exit_one_without_lines(tmp_path: Path) -> None:
    """ずれの行を出さずに終了コード 1 で終わる（異常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)
    run, _ = _completed(1, err="ModuleNotFoundError: No module named 'dev_docs'")
    # 実行・検証
    with pytest.raises(check_all.MarkdownTemplateError, match="ModuleNotFoundError"):
        check_all.check_markdown_templates(tmp_path, _DEADLINE, run=run)


def test_check_markdown_templates_when_timeout(tmp_path: Path) -> None:
    """時間切れをそのまま伝播する（正常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)

    def _timeout(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        subject = "Markdown テンプレートの生成が"
        raise LimitExceededError(subject, Limit(key="timeouts.check_all.limit_sec", sec=180.0))

    # 実行・検証
    with pytest.raises(LimitExceededError, match="180 秒"):
        check_all.check_markdown_templates(tmp_path, _DEADLINE, run=_timeout)


def test_check_markdown_templates_when_not_started(tmp_path: Path) -> None:
    """起動できない（異常系）。"""
    # 準備
    (tmp_path / "docs/template/markdown").mkdir(parents=True)

    def _missing(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        del args, kwargs
        msg = "uv"
        raise FileNotFoundError(msg)

    # 実行・検証
    with pytest.raises(check_all.MarkdownTemplateError, match="起動できません"):
        check_all.check_markdown_templates(tmp_path, _DEADLINE, run=_missing)


# 自身の配信元を source で指す設計書の行を加えた project-index.yaml
_CONFIG_WITH_OWN_SOURCE = (
    'version: "3"\n'
    "name: knowledge\n"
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
    "    schema:\n"
    "      source: knowledge\n"
    "      path: schemas/design/scenario.schema.yaml\n"
    "      ref: design-schemas/v1.0.0\n"
)


def test_main_when_schema_from_own_source(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_factory: RepoFactory,
) -> None:
    """自身の配信元を source で指す行がある（正常系）。"""
    # 準備
    root = repo_factory(
        {
            "project-index.yaml": _CONFIG_WITH_OWN_SOURCE,
            "docs/rule/rule-a.yaml": _VALID_A,
            "docs/scenario/SC-1-1.yaml": _SCENARIO_DOC,
        }
    )
    monkeypatch.chdir(root)
    monkeypatch.setattr(check_all, "find_lint_clis", _find_clis)
    # 実行
    code = check_all.main([])
    # 検証
    assert code == 2
    assert "スキーマのパスを文字列で指定してください" in capsys.readouterr().err
