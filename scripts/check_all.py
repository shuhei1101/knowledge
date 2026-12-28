# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "jsonschema>=4.26.0",
#     "ruamel.yaml==0.19.1",
#     "ruamel.yaml.clib==0.2.15",
#     "yamllint==1.38.0",
# ]
# ///
"""project-index.yaml の documents[] が指す全ての文書にスキーマの検査と文書の違反検査を当て、終了コードで合否を返す。

手元から、リポジトリの直下で起動する。違反は 1 件 1 行で「{ファイルのパス}:{行}: {項目のパス}: {内容}」と出す。
対応表のコピーが正本と一致するか、設計書と Markdown のテンプレートがスキーマと一致するかも確かめ、文書に markdownlint-cli2・textlint・yamllint を当てる。

Usage:
# 全ての文書を検査する（違反があれば終了コード 1）
uv run --frozen --script scripts/check_all.py
# lint の設定と npm の依存を別のフォルダから使う
uv run --frozen --script scripts/check_all.py [--lint-dir {フォルダ}]
"""

import argparse
import io
import re
import shutil
import sys
import tarfile
import traceback
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, cast

from _workflow import check_workflows
from build_templates import (
    COMMAND,
    DATA_KEYWORDS,
    SCHEMAS_DIR,
    TEMPLATE_IDS,
    TEMPLATES_DIR,
    BuildError,
    build_items,
    load_schemas,
    read_items,
)
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError
from referencing import Registry
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012, Schema, SchemaRegistry, SchemaResource
from ruamel.yaml.error import YAMLError

from _common import (
    CONFIG,
    ConfigError,
    DocumentError,
    DocumentRow,
    as_mapping,
    format_path,
    key_line,
    line_of,
    list_row_files,
    load_config,
    load_document,
    load_safe,
    load_source_name,
    read_texts,
)
from _lint import (
    DEFAULT_LINT_DIR,
    YAMLLINT_SCHEMAS_CONFIG,
    LintFinding,
    LintOutputError,
    LintSource,
    MdmarkCheckError,
    collect_map_sources,
    collect_sources,
    find_lint_clis,
    load_yamllint_config,
    mdmark_npx_command,
    run_map_check,
    run_markdown_lints,
    run_yamllint,
)
from _process import LimitExceededError, run_command, start_deadline
from _settings import SettingsError, load_limits
from build_word_list import COPY, SOURCE, render_copy
from knowledge_checks import (
    DocumentIndexes,
    build_id_index,
    build_name_index,
    check_document,
    list_index_sources,
    read_index_entries,
)

if TYPE_CHECKING:
    import subprocess
    from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence

    from ruamel.yaml.comments import CommentedMap

    from _common import PathPart
    from _process import Deadline

# 文書の違反検査を指す validators[] の id
CHECKS_ID = "knowledge-checks"

# documents[] に無く、yamllint を当てるリポジトリ直下のファイル
YAMLLINT_EXTRA = ("project-index.yaml", "rules.yaml")

# 設計書のスキーマ（knowledge の正本）を置くフォルダ
DESIGN_SCHEMAS_DIR = PurePosixPath("schemas/design")

# JSON Schema 2020-12 のメタスキーマに x-rules・x-bad-examples の形を足したメタスキーマ
META_SCHEMA_PATH = PurePosixPath("schemas/meta.schema.yaml")

# Markdown テンプレートのフォルダ
MARKDOWN_TEMPLATES_DIR = PurePosixPath("docs/template/markdown")

# スキーマのキーワードのうち、値が名前 → スキーマの対応であるもの
_NAMED_SCHEMA_KEYWORDS = frozenset({"properties", "patternProperties", "$defs", "dependentSchemas"})

# yamllint を当てる文書の拡張子
_YAML_SUFFIXES = (".yaml", ".yml")

# workflow のファイルと突き合わせる、インターフェース定義の行が持つ schema
_INTERFACE_SCHEMA = "schemas/design/interface.schema.yaml"

# mdmark を呼ぶ npx のコマンド名
_NPX = "npx"

# スキーマのファイル名の末尾
_SCHEMA_SUFFIX = ".schema.yaml"

# 互いに $ref で引き合うスキーマの置き場所と名前
_SCHEMAS_GLOB = f"schemas/*{_SCHEMA_SUFFIX}"

# safe で読み込んだ YAML の値（examples の要素）。jsonschema が検査する対象の型に合わせる
type JsonValue = str | int | float | bool | Mapping[str, JsonValue] | Sequence[JsonValue] | None

# 文書の違反検査が返す rule の先頭にある「{行} 行目: 」
_RULE_LINE = re.compile(r"^(\d+) 行目: (.*)$", re.DOTALL)

# 検査の CLI が引けない際に標準エラーへ出す理由
_CLI_MISSING = "{name} がありません。開発コマンドの『環境構築（クローン直後）』で入れてください"

# Markdown テンプレートの生成を担うスクリプト名と、作り直すコマンド
_MARKDOWN_SCRIPT = "build_markdown_templates.py"
_MARKDOWN_COMMAND = f"uv run --frozen --script scripts/{_MARKDOWN_SCRIPT}"

# 起動から終了までに子プロセスを待つ上限の、設定のキー
CHECK_LIMIT_KEY = "timeouts.check_all.limit_sec"

# 設計書のテンプレートが無い違反が持つ内容の頭
_TEMPLATE_MISSING = "テンプレートがありません: "

# 終了コード。1 = 違反がある・想定していない例外、2 = 検査を始めなかったか、終えられなかった
_EXIT_VIOLATIONS = 1
_EXIT_NOT_STARTED = 2


class MetaSchemaError(Exception):
    """schemas/meta.schema.yaml が無い・読めない・メタスキーマに合わない。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        # 標準エラーへ出す理由の 1 行
        self.message = message


class MarkdownTemplateError(Exception):
    """Markdown テンプレートの生成が終了コード 2 で終わった・起動できない。"""


class PinnedSchemaError(Exception):
    """タグの時点のスキーマのフォルダを取得できない。"""


@dataclass(frozen=True)
class Target:
    """documents[] の行から引いた文書 1 件と、当てる検査。"""

    # リポジトリ直下からのパス
    path: PurePosixPath
    # 行の schema のパス（schemas/rule.schema.yaml など）
    schema: str
    # 行の validators に knowledge-checks を持つか
    checks: bool
    # スキーマを取得するタグかコミット。None は作業ツリーのスキーマ
    ref: str | None = None


def _use_utf8(stream: object) -> None:
    """標準出力を UTF-8 にする（Windows 既定のエンコーディングで書かない）。"""
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """全ての文書を検査し、違反を 1 件 1 行で出して終了コードで合否を返す。"""
    parser = argparse.ArgumentParser(description="project-index.yaml が指す全ての文書の違反を出す")
    parser.add_argument(
        "--lint-dir",
        type=Path,
        default=DEFAULT_LINT_DIR,
        help="lint の設定と npm の依存（node_modules/.bin/）を持つフォルダ",
    )
    args = parser.parse_args(argv)
    lint_dir = cast("Path", args.lint_dir)
    _use_utf8(sys.stdout)

    try:
        limit = load_limits([CHECK_LIMIT_KEY])[CHECK_LIMIT_KEY]
    except SettingsError as error:
        print(error.message, file=sys.stderr)
        return _EXIT_NOT_STARTED
    # 全ての子プロセスで、起動からの上限を共有する
    deadline = start_deadline(limit)

    try:
        # 検査の CLI が 1 つでも無ければ検査を始めない
        found = _find_check_clis(lint_dir)
        if found is None:
            return _EXIT_NOT_STARTED
        clis, npx = found
        root = Path.cwd()
        # project-index.yaml か拡張したメタスキーマを使えなければ検査を始めない
        try:
            rows = load_config(root)
            meta = load_meta_validator(root)
            targets = list_targets(root, rows, source_name=load_source_name(root))
        except (ConfigError, MetaSchemaError) as error:
            print(error.message, file=sys.stderr)
            return _EXIT_NOT_STARTED

        texts = read_texts([root / target.path for target in targets])
        validators, schema_error = _build_target_validators(root, targets, deadline)
        # ID の索引と名前の索引は全ての文書で 1 度のみ作る（全件を読むのでキャッシュは使わない）
        sources = list_index_sources(root, rows)
        entries = read_index_entries(root, sources, cache=None)
        indexes = DocumentIndexes(
            ids=build_id_index(entries), names=build_name_index(entries, sources)
        )

        count = _print_targets(root, targets, texts, validators, indexes)
        # スキーマが自身の検査を通るかと、対応表のコピーと設計書のテンプレートが正本と一致するか
        design_schemas = check_design_schemas(root, meta)
        design_templates = check_design_templates(root)
        markdown_templates, markdown_error = _check_markdown_templates_after(
            root, design_schemas, design_templates, deadline
        )
        for file_path, line, path, message in (
            *design_schemas,
            *check_document_schemas(root, meta),
            *check_word_list_copy(root),
            *design_templates,
            *markdown_templates,
            *check_workflows(root, _interface_docs(targets, texts, root)),
        ):
            print(f"{file_path}:{line}: {path}: {message}")
            count += 1
        # lint の違反は失敗させるルールのみを数え、警告にしたルールは警告として数える
        try:
            findings, lint_error = check_lints(root, targets, texts, lint_dir, clis, deadline)
        except LintOutputError as error:
            print(error.message, file=sys.stderr)
            return _EXIT_VIOLATIONS
        warnings = _print_lints(findings)
        count += len(findings) - warnings
        # map の点検は lint の違反を出し終えてから呼び、失敗しても lint の違反は失わない
        try:
            map_findings, map_error = _check_maps(
                _map_sources(root, targets, texts), mdmark_npx_command(npx), deadline
            )
        except MdmarkCheckError as error:
            print(f"mdmark の点検が失敗しました: {error.message}", file=sys.stderr)
            return _EXIT_NOT_STARTED
        map_warnings = _print_lints(map_findings)
        warnings += map_warnings
        count += len(map_findings) - map_warnings
        print(f"{len(targets)} 件の文書を検査し、違反は {count} 件、警告は {warnings} 件でした")
    except Exception:  # noqa: BLE001 - 想定していない例外は traceback を出して終了コードで返す
        traceback.print_exc()
        return _EXIT_VIOLATIONS
    else:
        return _exit_code(count, (schema_error, markdown_error, lint_error, map_error))


def _print_targets(
    root: Path,
    targets: Sequence[Target],
    texts: Mapping[Path, str | None],
    validators: Mapping[tuple[str, str | None], Draft202012Validator | str | None],
    indexes: DocumentIndexes,
) -> int:
    """文書ごとの違反を 1 件 1 行で出し、違反の数を返却する。"""
    count = 0
    for target in targets:
        text = texts[root / target.path]
        validator = validators[target.schema, target.ref]
        for line, path, message in check_target(target, text, validator, indexes):
            print(f"{target.path}:{line}: {path}: {message}")
            count += 1
    return count


def _exit_code(count: int, errors: Sequence[Exception | None]) -> int:
    """違反の数と、終えられなかった検査の理由から終了コードを決める。"""
    # 終えられなかった検査がある場合、最終行の後に理由を 1 行ずつ出す
    reasons = [error for error in errors if error is not None]
    for reason in reasons:
        print(reason, file=sys.stderr)
    if reasons:
        return _EXIT_NOT_STARTED
    return _EXIT_VIOLATIONS if count else 0


def _check_maps(
    sources: Sequence[LintSource], command: Sequence[str], deadline: Deadline
) -> tuple[list[LintFinding], LimitExceededError | None]:
    """map を点検し、違反と、期限までに終わらなかった理由を返却する。"""
    try:
        return run_map_check(sources, command, deadline), None
    except LimitExceededError as error:
        return [], error


def _print_lints(findings: Sequence[LintFinding]) -> int:
    """lint の違反を 1 件 1 行で出し、警告にしたルールの違反数を返す。"""
    warnings = 0
    for finding in findings:
        prefix = "warning: " if finding.warning else ""
        print(
            f"{finding.path}:{finding.line}: {finding.item_path}: "
            f"{prefix}{finding.tool}/{finding.rule}: {finding.message}"
        )
        if finding.warning:
            warnings += 1
    return warnings


def _pinned_schema(
    index: int, schema: Mapping[str, object], source_name: str | None
) -> tuple[str, str] | None:
    """自身の配信元のタグを指す schema から、パスとタグを取り出す。検査しない schema は None。"""
    source = schema.get("source")
    # 別の配信元を指す行と、行に記載したスキーマは検査しない
    if not isinstance(source, str) or source != source_name:
        return None
    path, ref = schema.get("path"), schema.get("ref")
    # 自身の配信元を指すのに不足がある: 検査から除外せず、設定の誤りにする
    if not isinstance(path, str) or not isinstance(ref, str):
        message = f"{CONFIG} の documents[{index}] の schema に path と ref が必要です"
        raise ConfigError(message)
    return path, ref


def list_targets(
    root: Path, rows: Sequence[DocumentRow], *, source_name: str | None
) -> list[Target]:
    """documents[] の行にある paths・exclude に当たるファイルを、当てる検査と並べて返す。"""
    # 同じファイルは最初に当たった行で 1 件にする
    targets: dict[PurePosixPath, Target] = {}
    for index, row in enumerate(rows):
        schema = row.get("schema")
        # 無効な行と、スキーマを持たない行は検査しない
        if row.get("enabled") is False or not schema:
            continue
        if isinstance(schema, str):
            # 作業ツリーのスキーマを指す
            path, ref = schema, None
        else:
            # タグのスキーマを指すか、行にスキーマを記載している
            pinned = _pinned_schema(index, schema, source_name)
            if pinned is None:
                continue
            path, ref = pinned
        checks = CHECKS_ID in row.get("validators", [])
        for relative in list_row_files(root, row):
            targets.setdefault(relative, Target(path=relative, schema=path, checks=checks, ref=ref))
    return sorted(targets.values(), key=lambda target: target.path)


def _build_target_validators(
    root: Path, targets: Sequence[Target], deadline: Deadline
) -> tuple[
    dict[tuple[str, str | None], Draft202012Validator | str | None], LimitExceededError | None
]:
    """文書が使用するスキーマの（パス、タグ）→ 検査器と、期限までに終わらなかった理由を返却する。"""
    paths = dict.fromkeys(target.schema for target in targets if target.ref is None)
    pinned = dict.fromkeys(
        (target.schema, target.ref) for target in targets if target.ref is not None
    )
    validators: dict[tuple[str, str | None], Draft202012Validator | str | None] = {}
    for path, validator in build_validators(root, paths).items():
        validators[path, None] = validator
    pinned_validators, limit_error = build_pinned_validators(root, pinned, deadline)
    for (path, ref), validator in pinned_validators.items():
        validators[path, ref] = validator
    return validators, limit_error


def build_validators(
    root: Path, schema_paths: Iterable[str]
) -> dict[str, Draft202012Validator | str]:
    """行の schema と同じフォルダのスキーマを互いの $ref で引けるようにした、パス → 検査器を作る。"""
    # フォルダごとに別の登録にし、schemas/ の knowledge-common.schema.yaml#/$defs/... と、
    # schemas/design/ の common.schema.yaml#/$defs/... の $ref を取り違えずに解く
    registries: dict[PurePosixPath, SchemaRegistry] = {}
    validators: dict[str, Draft202012Validator | str] = {}
    for schema_path in schema_paths:
        try:
            text = (root / schema_path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            validators[schema_path] = f"読めません: {error}"
            continue
        folder = PurePosixPath(schema_path).parent
        if folder not in registries:
            registries[folder] = _registry(_read_folder(root / folder))
        validators[schema_path] = _validator(text, registries[folder])
    return validators


def _validator(text: str, registry: SchemaRegistry) -> Draft202012Validator | str:
    """スキーマの中身から検査器を作る。使用できないスキーマは理由を返却する。"""
    try:
        schema = cast("Schema", load_safe(text))
        Draft202012Validator.check_schema(schema)
    except YAMLError as error:
        return f"読めません: {error}"
    except SchemaError as error:
        return f"スキーマとして正しくありません: {error.message}"
    return Draft202012Validator(schema, registry=registry)


def _read_folder(folder: Path) -> dict[str, str]:
    """フォルダの *.schema.yaml を、ファイル名 → 中身で返却する。"""
    texts: dict[str, str] = {}
    for path in sorted(folder.glob(f"*{_SCHEMA_SUFFIX}")):
        try:
            texts[path.name] = path.read_text(encoding="utf-8")
        except OSError, UnicodeDecodeError:
            # 読めないスキーマは、それを使う行の検査器を作る際に理由を返す
            continue
    return texts


def _registry(texts: Mapping[str, str]) -> SchemaRegistry:
    """ファイル名 → 中身のスキーマを、ファイル名を URI にして登録した Registry を返す。"""
    resources: list[tuple[str, SchemaResource]] = []
    for name, text in texts.items():
        try:
            contents = as_mapping(load_safe(text))
        except YAMLError:
            # 読めないスキーマは、それを使う行の検査器を作る際に理由を返す
            continue
        if contents is not None:
            resources.append((name, DRAFT202012.create_resource(contents)))
    return Registry[Schema]().with_resources(resources)


def fetch_schema_folder(
    root: Path,
    folder: PurePosixPath,
    ref: str,
    deadline: Deadline,
    *,
    run: Callable[..., subprocess.CompletedProcess[str]] = run_command,
) -> dict[str, str]:
    """git archive で、タグの時点のフォルダの直下にある *.schema.yaml を取得する。"""
    texts: dict[str, str] = {}
    with TemporaryDirectory() as temporary:
        # run_command は標準出力を文字列にするため、tar はファイルに出力する
        output = Path(temporary) / "schemas.tar"
        try:
            completed = run(
                ["git", "archive", "--format=tar", f"--output={output}", ref, str(folder)],
                deadline=deadline,
                subject="タグのスキーマの取得が",
                cwd=root,
            )
        except OSError as error:
            msg = f"git を起動できません: {error}"
            raise PinnedSchemaError(msg) from error
        if completed.returncode != 0:
            # 違反は 1 件 1 行で出すため、改行を空白にする
            msg = " ".join(completed.stderr.split())
            raise PinnedSchemaError(msg)

        # 展開せずに読む
        with tarfile.open(output) as archive:
            for member in archive:
                path = PurePosixPath(member.name)
                # サブフォルダのファイルと、スキーマでないファイルは使用しない
                if path.parent != folder or not path.name.endswith(_SCHEMA_SUFFIX):
                    continue
                # 通常のファイル以外（リンクなど）は使用しない
                body = archive.extractfile(member) if member.isfile() else None
                if body is None:
                    continue
                try:
                    texts[path.name] = body.read().decode("utf-8")
                except UnicodeDecodeError as error:
                    msg = f"{path.name} を UTF-8 で読めません"
                    raise PinnedSchemaError(msg) from error
    return texts


def build_pinned_validators(
    root: Path,
    schemas: Iterable[tuple[str, str]],
    deadline: Deadline,
    *,
    fetch: Callable[[Path, PurePosixPath, str, Deadline], dict[str, str]] = fetch_schema_folder,
) -> tuple[dict[tuple[str, str], Draft202012Validator | str | None], LimitExceededError | None]:
    """タグの時点の同じフォルダで $ref を解く検査器と、期限までに終わらなかった理由を返却する。"""
    # フォルダとタグの組み合わせごとに 1 回のみ取得する。取得できない場合は理由、時間切れは None を持つ
    folders: dict[
        tuple[PurePosixPath, str], tuple[dict[str, str], SchemaRegistry] | str | None
    ] = {}
    validators: dict[tuple[str, str], Draft202012Validator | str | None] = {}
    limit_error: LimitExceededError | None = None
    for schema_path, ref in schemas:
        path = PurePosixPath(schema_path)
        key = (path.parent, ref)
        if key not in folders:
            try:
                fetched = fetch(root, path.parent, ref, deadline)
                folders[key] = (fetched, _registry(fetched))
            except PinnedSchemaError as error:
                folders[key] = str(error)
            except LimitExceededError as error:
                folders[key] = None
                limit_error = error
        found = folders[key]
        if found is None or isinstance(found, str):
            # 取得できないフォルダのスキーマは、全て同じ理由（時間切れは None）にする
            validators[schema_path, ref] = found
            continue
        texts, registry = found
        text = texts.get(path.name)
        validators[schema_path, ref] = (
            "ファイルがありません" if text is None else _validator(text, registry)
        )
    return validators, limit_error


def _split_line(rule: str) -> tuple[int, str]:
    """違反が持つ rule の先頭にある「{行} 行目: 」を行と残りに分ける。"""
    matched = _RULE_LINE.match(rule)
    if matched is None:
        return 1, rule
    return int(matched.group(1)), matched.group(2)


def check_target(
    target: Target,
    text: str | None,
    validator: Draft202012Validator | str | None,
    indexes: DocumentIndexes,
) -> list[tuple[int, str, str]]:
    """文書 1 件にスキーマの検査と文書の違反検査を当て、（行、項目のパス、内容）で返す。"""
    if text is None:
        return [(1, "$", "ファイルを UTF-8 で読めません")]
    try:
        doc = load_document(text)
    except DocumentError as error:
        return [(error.line, "$", f"YAML として読めません: {error.message}")]

    results: list[tuple[int, str, str]] = []
    # 検査器を作れなかったスキーマ: 理由を 1 件にする
    if isinstance(validator, str):
        name = target.schema if target.ref is None else f"{target.schema}（{target.ref}）"
        results.append((1, "$", f"スキーマ {name} を使えません: {validator}"))
    # 取得が時間切れになったスキーマ（None）: 検査せず、理由は最後に標準エラーへ出す
    elif validator is not None:
        errors = cast("Iterable[ValidationError]", validator.iter_errors(doc))  # pyright: ignore[reportUnknownMemberType]
        for error in errors:
            parts = list(error.absolute_path)
            results.append((line_of(doc, parts), format_path(parts), f"schema: {error.message}"))

    # 文書の違反検査は、validators に knowledge-checks を持つ行の文書のみに当てる
    if target.checks:
        for violation in check_document(text, indexes):
            line, rule = _split_line(violation["rule"])
            results.append((line, violation["path"], rule))
    return results


def check_lints(
    root: Path,
    targets: Sequence[Target],
    texts: Mapping[Path, str | None],
    lint_dir: Path,
    clis: Mapping[str, str],
    deadline: Deadline,
) -> tuple[list[LintFinding], LimitExceededError | None]:
    """設計書を含む文書の Markdown に markdownlint-cli2・textlint、YAML のファイルに yamllint を当てる。"""
    sources: list[LintSource] = []
    yaml_files: list[tuple[PurePosixPath, str]] = []
    for target in targets:
        text = texts.get(root / target.path)
        # 読めなかった文書の違反は文書 1 件の検査が出す
        if text is None:
            continue
        sources.extend(collect_sources(target.path, text))
        if target.path.suffix in _YAML_SUFFIXES:
            yaml_files.append((target.path, text))
    # documents[] に無い直下の設定ファイルは、在るもののみに当てる
    for name in YAMLLINT_EXTRA:
        path = root / name
        if path.is_file():
            yaml_files.append((PurePosixPath(name), path.read_text(encoding="utf-8")))

    findings: list[LintFinding] = []
    limit_error: LimitExceededError | None = None
    try:
        findings.extend(run_markdown_lints(sources, lint_dir, clis, deadline))
    except LimitExceededError as error:
        # 子プロセスを使用しない yamllint は、期限を過ぎても適用する
        limit_error = error
    config = load_yamllint_config(lint_dir)
    for path, text in yaml_files:
        findings.extend(run_yamllint(path, text, config))
    # schemas/ のスキーマには、フロー形式を違反にする設定のみを当てる
    schemas_config = load_yamllint_config(lint_dir, YAMLLINT_SCHEMAS_CONFIG)
    for path, text in _read_schema_texts(root):
        findings.extend(run_yamllint(path, text, schemas_config))
    return sorted(findings, key=lambda finding: (str(finding.path), finding.line)), limit_error


def _read_schema_texts(root: Path) -> list[tuple[PurePosixPath, str]]:
    """schemas/ の直下と schemas/design/ のスキーマを、パスの順に読む。"""
    paths = sorted(
        [
            *root.glob(_SCHEMAS_GLOB),
            *(root / DESIGN_SCHEMAS_DIR).glob(f"*{_SCHEMA_SUFFIX}"),
        ]
    )
    texts: list[tuple[PurePosixPath, str]] = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError, UnicodeDecodeError:
            # 読めないスキーマの違反は、設計書スキーマの検査と、種類ごとの文書スキーマの検査が出す
            continue
        texts.append((PurePosixPath(path.relative_to(root).as_posix()), text))
    return texts


def load_meta_validator(root: Path) -> Draft202012Validator:
    """schemas/meta.schema.yaml を読み、スキーマの検査器を作る。"""
    try:
        schema = load_safe((root / META_SCHEMA_PATH).read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(cast("Schema", schema))
    except (OSError, UnicodeDecodeError, YAMLError) as error:
        message = f"{META_SCHEMA_PATH} を使えません: {error}"
        raise MetaSchemaError(message) from error
    except SchemaError as error:
        message = f"{META_SCHEMA_PATH} を使えません: {error.message}"
        raise MetaSchemaError(message) from error
    return Draft202012Validator(cast("Schema", schema))


def check_document_schemas(
    root: Path, meta: Draft202012Validator
) -> list[tuple[str, int, str, str]]:
    """schemas/*.schema.yaml に、拡張したメタスキーマの検査を当てる。"""
    results: list[tuple[str, int, str, str]] = []
    folder = PurePosixPath("schemas")
    docs, unreadable = _read_schemas(root, folder)
    results.extend(unreadable)
    for name, doc in docs.items():
        relative = str(folder / name)
        results.extend(
            (relative, line, path, message) for line, path, message in _check_meta(doc, meta)
        )
    return sorted(results, key=lambda result: (result[0], result[1]))


def _read_schemas(
    root: Path, folder: PurePosixPath
) -> tuple[dict[str, CommentedMap], list[tuple[str, int, str, str]]]:
    """フォルダの *.schema.yaml を読み、読めたスキーマと読めなかったファイルの違反を返す。"""
    results: list[tuple[str, int, str, str]] = []
    docs: dict[str, CommentedMap] = {}
    for path in sorted((root / folder).glob(f"*{_SCHEMA_SUFFIX}")):
        relative = str(folder / path.name)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError, UnicodeDecodeError:
            results.append((relative, 1, "$", "ファイルを UTF-8 で読めません"))
            continue
        try:
            docs[path.name] = load_document(text)
        except DocumentError as error:
            results.append((relative, error.line, "$", f"YAML として読めません: {error.message}"))
    return docs, results


def _check_meta(doc: CommentedMap, meta: Draft202012Validator) -> list[tuple[int, str, str]]:
    """スキーマ 1 件のメタスキーマ違反を、行・項目のパス・内容の組で返す。"""
    errors = cast("list[ValidationError]", list(meta.iter_errors(doc)))  # pyright: ignore[reportUnknownMemberType]
    results: list[tuple[int, str, str]] = []
    for error in errors:
        parts = list(error.absolute_path)
        results.append((line_of(doc, parts), format_path(parts), f"metaschema: {error.message}"))
    return results


def check_design_schemas(root: Path, meta: Draft202012Validator) -> list[tuple[str, int, str, str]]:
    """schemas/design/ の設計書スキーマに、拡張したメタスキーマ・$ref・examples・x-used-by の検査を当てる。"""
    # フォルダが無いリポジトリは検査しない
    if not (root / DESIGN_SCHEMAS_DIR).is_dir():
        return []

    docs, results = _read_schemas(root, DESIGN_SCHEMAS_DIR)

    # schemas/*.schema.yaml とは別に、ファイル名を URI にして登録する（同じ名前の common.schema.yaml を取り違えない）
    registry = Registry[Schema]().with_resources(
        (name, DRAFT202012.create_resource(doc)) for name, doc in docs.items()
    )
    for name, doc in docs.items():
        relative = str(DESIGN_SCHEMAS_DIR / name)
        meta_results = _check_meta(doc, meta)
        results.extend((relative, line, path, message) for line, path, message in meta_results)
        # メタスキーマに合わないスキーマは、$ref・examples・x-used-by を辿れないので後の検査を当てない
        if meta_results:
            continue
        for line, path, message in _check_schema_refs(name, doc, registry):
            results.append((relative, line, path, message))
        for line, path, message in _check_used_by(name, doc, registry):
            results.append((relative, line, path, message))
    return sorted(results, key=lambda result: (result[0], result[1]))


def _iter_schemas(
    node: object, parts: tuple[PathPart, ...] = ()
) -> Iterator[tuple[tuple[PathPart, ...], Mapping[str, object]]]:
    """スキーマを辿り、スキーマのマッピングごとに（項目のパス、マッピング）を返す。"""
    if isinstance(node, list):
        for index, value in enumerate(cast("list[object]", node)):
            yield from _iter_schemas(value, (*parts, index))
        return
    schema = as_mapping(node)
    if schema is None:
        return
    yield parts, schema
    for key, value in schema.items():
        # データの値（examples・enum・const・default）の中はスキーマではない
        if key in DATA_KEYWORDS:
            continue
        named = as_mapping(value) if key in _NAMED_SCHEMA_KEYWORDS else None
        # 名前 → スキーマの対応: キーは名前のため、キーワードと見なさずに値のスキーマを辿る
        if named is not None:
            for child_name, child in named.items():
                yield from _iter_schemas(child, (*parts, key, child_name))
        else:
            yield from _iter_schemas(value, (*parts, key))


def _json_pointer(parts: Sequence[PathPart]) -> str:
    """項目のパスを JSON Pointer にする。"""
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def _check_schema_refs(
    name: str, doc: CommentedMap, registry: SchemaRegistry
) -> Iterator[tuple[int, str, str]]:
    """スキーマ 1 件の、$ref 解決と examples 検査の誤りを（行、項目のパス、内容）で返す。"""
    resolver = registry.resolver(base_uri=name)
    for parts, schema in _iter_schemas(doc):
        ref = schema.get("$ref")
        # $ref: ファイル名を基準の URI にして登録から引く
        if isinstance(ref, str):
            try:
                resolver.lookup(ref)
            except Unresolvable:
                ref_parts = [*parts, "$ref"]
                yield (
                    line_of(doc, ref_parts),
                    format_path(ref_parts),
                    f"$ref: {ref} を解決できません",
                )
        examples = schema.get("examples")
        # examples: その examples を持つスキーマを $ref で指した検査器で、要素ごとに検査する
        if not isinstance(examples, list):
            continue
        validator = Draft202012Validator(
            {"$ref": f"{name}#{_json_pointer(parts)}"}, registry=registry
        )
        for index, example in enumerate(cast("list[object]", examples)):
            try:
                found = validator.iter_errors(cast("JsonValue", example))  # pyright: ignore[reportUnknownMemberType]
                errors = cast("list[ValidationError]", list(found))
            except Unresolvable:
                # 解決できない $ref は $ref の検査が出す
                continue
            for error in errors:
                error_parts = [*parts, "examples", index, *error.absolute_path]
                yield (
                    line_of(doc, error_parts),
                    format_path(error_parts),
                    f"examples: {error.message}",
                )


def _inside_if(parts: Sequence[PathPart]) -> bool:
    """項目のパスがキーワードとしての if が持つ値の中を通るか（if という名前のプロパティは含めない）。"""
    return any(
        part == "if" and (index == 0 or parts[index - 1] not in _NAMED_SCHEMA_KEYWORDS)
        for index, part in enumerate(parts)
    )


def _check_used_by(
    name: str, doc: CommentedMap, registry: SchemaRegistry
) -> Iterator[tuple[int, str, str]]:
    """スキーマ 1 件の properties 配下のキーのうち、使用先（x-used-by）が無いものを（行、項目のパス、内容）で返す。"""
    resolver = registry.resolver(base_uri=name)
    for parts, schema in _iter_schemas(doc):
        properties = as_mapping(schema.get("properties"))
        # if の条件内のキーは値の条件で、使用先を持たない
        if properties is None or _inside_if(parts):
            continue
        for key, value in properties.items():
            child = as_mapping(value)
            if child is None or "x-used-by" in child:
                continue
            ref = child.get("$ref")
            # $ref で型を指すキーは、型が使用先を持てばよい
            if isinstance(ref, str):
                try:
                    target = as_mapping(resolver.lookup(ref).contents)
                except Unresolvable:
                    # 解決できない $ref は $ref の検査が出す
                    continue
                if target is not None and "x-used-by" in target:
                    continue
            key_parts = [*parts, "properties", key]
            yield (
                line_of(doc, key_parts),
                format_path(key_parts),
                "x-used-by: 使用先（x-used-by）が記載されていません",
            )


def check_word_list_copy(root: Path) -> list[tuple[str, int, str, str]]:
    """正本から作り直したコピーの中身が、置いてあるコピーと一致するかを確かめる。"""
    # 正本が無い・読めない場合の違反は文書の検査で出る
    try:
        doc = load_document((root / SOURCE).read_text(encoding="utf-8"))
    except OSError, UnicodeDecodeError, DocumentError:
        return []
    try:
        current = (root / COPY).read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        current = None
    if current == render_copy(doc):
        return []
    return [
        (
            str(COPY),
            1,
            "$",
            "対応表のコピーが正本と一致しません。uv run --frozen --script scripts/build_word_list.py で作り直してください",
        )
    ]


def check_design_templates(root: Path) -> list[tuple[str, int, str, str]]:
    """種類のスキーマから組み立てた items が、対応するテンプレートの items と一致するかを確かめる。"""
    if not (root / SCHEMAS_DIR).is_dir():
        return []
    # 読めないスキーマ・解決できない $ref は設計書スキーマの検査が違反にする
    try:
        schemas = load_schemas(root, check_refs=False)
    except BuildError:
        return []

    results: list[tuple[str, int, str, str]] = []
    for name, schema in schemas.docs.items():
        template_id = TEMPLATE_IDS.get(cast("str", schema.get("x-kind")))
        # 対応表に行が無いスキーマ（共通・目次）はテンプレートを持たない
        if template_id is None:
            continue
        path = TEMPLATES_DIR / f"{template_id}.yaml"
        schema_path = SCHEMAS_DIR / name
        try:
            doc = load_document((root / path).read_text(encoding="utf-8"))
        except OSError, UnicodeDecodeError, DocumentError:
            results.append((str(path), 1, "$", f"{_TEMPLATE_MISSING}{schema_path}"))
            continue
        try:
            items = build_items(name, schemas)
        except BuildError:
            continue
        if read_items(doc) == items:
            continue
        line = key_line(doc, "items") if "items" in doc else 1
        results.append(
            (
                str(path),
                line,
                "items",
                f"テンプレートがスキーマ {schema_path} と一致しません。{COMMAND} で作り直してください",
            )
        )
    return sorted(results, key=lambda result: result[0])


def _check_markdown_templates_after(
    root: Path,
    design_schemas: Sequence[tuple[str, int, str, str]],
    design_templates: Sequence[tuple[str, int, str, str]],
    deadline: Deadline,
) -> tuple[list[tuple[str, int, str, str]], MarkdownTemplateError | LimitExceededError | None]:
    """設計書のスキーマに違反が無く YAML のテンプレートが揃う場合のみ Markdown のテンプレートを比べる。"""
    if design_schemas or any(row[3].startswith(_TEMPLATE_MISSING) for row in design_templates):
        return [], None
    try:
        return check_markdown_templates(root, deadline), None
    except (MarkdownTemplateError, LimitExceededError) as error:
        # 比べられなかった理由は、違反の行を全て出した後に出す
        return [], error


def check_markdown_templates(
    root: Path,
    deadline: Deadline,
    *,
    run: Callable[..., subprocess.CompletedProcess[str]] = run_command,
) -> list[tuple[str, int, str, str]]:
    """Markdown テンプレートの生成を --check で起動し、ずれを違反にする。"""
    if not (root / MARKDOWN_TEMPLATES_DIR).is_dir():
        return []
    script = Path(__file__).resolve().parent / _MARKDOWN_SCRIPT
    try:
        completed = run(
            ["uv", "run", "--frozen", "--script", str(script), "--check"],
            deadline=deadline,
            subject="Markdown テンプレートの生成が",
            cwd=root,
        )
    except OSError as error:
        msg = f"Markdown テンプレートの生成を起動できません: {error}"
        raise MarkdownTemplateError(msg) from error

    # 0 = ずれが無い、1 = ずれがある、それ以外 = 比べられなかった
    if completed.returncode == 0:
        return []
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    # 1 以外か、ずれの行を出さずに 1 で終わった（import の失敗など）場合は比べられなかった
    if completed.returncode != _EXIT_VIOLATIONS or not lines:
        raise MarkdownTemplateError(completed.stderr.strip())
    results: list[tuple[str, int, str, str]] = []
    for line in lines:
        path, tab, schema = line.partition("\t")
        # タブを持つ行は中身のずれ、持たない行は生成の対象に無い Markdown
        if tab:
            message = (
                f"Markdown のテンプレートがスキーマ {schema} と一致しません。"
                f"{_MARKDOWN_COMMAND} で再作成してください"
            )
        else:
            message = f"生成の対象に無い Markdown です。{_MARKDOWN_COMMAND} で削除してください"
        results.append((path, 1, "$", message))
    return sorted(results, key=lambda result: result[0])


def _find_check_clis(lint_dir: Path) -> tuple[dict[str, str], str] | None:
    """lint の CLI と npx の在りかを引く。1 つでも無ければ標準エラーへ出して None を返却する。"""
    lint_clis = find_lint_clis(lint_dir)
    npx = shutil.which(_NPX)
    missing = [name for name, path in {**lint_clis, _NPX: npx}.items() if path is None]
    for name in missing:
        print(_CLI_MISSING.format(name=name), file=sys.stderr)
    if npx is None or missing:
        return None
    return {name: path for name, path in lint_clis.items() if path is not None}, npx


def _map_sources(
    root: Path, targets: Sequence[Target], texts: Mapping[Path, str | None]
) -> list[LintSource]:
    """中身を読み込めた文書ごとに、map を含む項目を取り出す。"""
    return [
        source
        for target in targets
        if (text := texts[root / target.path]) is not None
        for source in collect_map_sources(target.path, text)
    ]


def _interface_docs(
    targets: Sequence[Target], texts: Mapping[Path, str | None], root: Path
) -> list[tuple[PurePosixPath, CommentedMap]]:
    """インターフェース定義の行が指す文書のうち、読み込めたものを返却する。"""
    docs: list[tuple[PurePosixPath, CommentedMap]] = []
    for target in targets:
        text = texts[root / target.path]
        # インターフェース定義でないか、中身を読めない文書は突き合わせない
        if target.schema != _INTERFACE_SCHEMA or text is None:
            continue
        try:
            docs.append((target.path, load_document(text)))
        except DocumentError:
            # 読めない文書の違反は文書 1 件の検査が出す
            continue
    return docs


if __name__ == "__main__":
    sys.exit(main())
