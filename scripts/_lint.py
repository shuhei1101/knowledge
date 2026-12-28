"""全文書の検査と書き込みの検査で当てる markdownlint-cli2・textlint・yamllint と mdmark による map の点検について、在りかの確認と呼び出しと違反行の対応。

check_all.py・knowledge_checks.py が同じフォルダから import する。
"""

import json
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Literal, cast

from yamllint import linter  # pyright: ignore[reportMissingTypeStubs]
from yamllint.config import YamlLintConfig  # pyright: ignore[reportMissingTypeStubs]

from _common import (
    MDMARK_CONFIG,
    MDMARK_REF,
    DocumentError,
    code_blocks,
    format_path,
    iter_strings,
    load_document,
)
from _process import run_command

if TYPE_CHECKING:
    import subprocess
    from collections.abc import Mapping, Sequence

    from _process import Deadline

# lint フォルダの node_modules/.bin/ から引くコマンド名
MARKDOWNLINT = "markdownlint-cli2"
TEXTLINT = "textlint"

# パスの末尾がこのキーの文字列を Markdown の項目として lint を当てる
MARKDOWN_KEY = "body"

# ユーザー向けの文書で、直下にあれば Markdown の項目として取り出す冒頭リードのキー
_LEAD_KEY = "lead"

# 設定と npm の依存を持つフォルダの既定
DEFAULT_LINT_DIR = Path(__file__).parent / "lint"

# lint フォルダ内の設定ファイル
_MARKDOWNLINT_CONFIG = ".markdownlint-cli2.jsonc"
_YAMLLINT_CONFIG = ".yamllint.yaml"

# schemas/ のスキーマに当てる yamllint の設定。brackets・braces の forbid: non-empty のみを持つ
YAMLLINT_SCHEMAS_CONFIG = ".yamllint-schemas.yaml"

# ファイル全体に当てた lint を表す項目のパス
_WHOLE_FILE = "-"

# markdownlint-cli2 と textlint の終了コード。0 = error の違反なし、1 = error の違反あり。それ以外は CLI 自身の失敗
_EXIT_CODES = (0, 1)

# textlint の severity で warning を表す値
_TEXTLINT_WARNING = 1

# YAML として読めない誤りで yamllint の rule が None の場合のルール名
_YAMLLINT_SYNTAX = "syntax"

# markdownlint-cli2 が標準エラーに出す違反の行: {ファイル}:{行}[:{列}] {error|warning} {ルール名}/{別名} {内容}
_MARKDOWNLINT_LINE = re.compile(
    r"^(?P<file>.+?\.md):(?P<line>\d+)(?::\d+)? (?P<level>error|warning) "
    r"(?P<rule>[^/\s]+)/\S+ (?P<message>.*)$"
)

# この文字列を含む文字列の項目を map の点検にかける
MAP_START = "<!-- map -->"

# map の範囲を閉じるマーカー
_MAP_END = "<!-- /map -->"

# map の点検で、項目を 1 つずつ書き出す一時ファイルの拡張子
_MAP_SUFFIX = ".mark.md"

# 一時フォルダの .mark.md を全て点検の対象にする mdmark の設定。out は必須のキーで、check は書き出さない
_MAP_CHECK_CONFIG = 'build:\n  include: ["*.mark.md"]\n  out: out.html\n'

# mdmark の check --config が出すずれの行: {ファイル}:{行}: {種類}: {内容}
_MDMARK_LINE = re.compile(
    r"^(?P<file>\d+\.mark\.md):(?P<line>\d+): (?P<kind>[a-z_]+): (?P<message>.*)$"
)

# mdmark の check --config が点検した場合の最後の行: ずれ {件数} 件
_MDMARK_SUMMARY = re.compile(r"^ずれ \d+ 件$")

# 違反にする mdmark のずれについて、種類の接頭辞（map の誤り）
_MAP_KIND_PREFIX = "map_"

type LintTool = Literal["markdownlint", "textlint", "yamllint", "mdmark"]

# textlint の文体の設定を選ぶ、文書の読み手の区分
type LintAudience = Literal["developer", "user"]

# kind がこの値の YAML 文書を、ユーザー向けの文書として .textlintrc.user.json で検査する
_USER_DOC_KINDS = frozenset({"guide"})

# lint フォルダにある、読み手ごとに適用する textlint の設定。キーの並びが textlint を呼ぶ順になる
_TEXTLINT_CONFIGS: Mapping[LintAudience, str] = {
    "developer": ".textlintrc.json",
    "user": ".textlintrc.user.json",
}


@dataclass(frozen=True)
class LintSource:
    """一時の .md 1 つに書き出す、文書にある Markdown の項目か .md の文書 1 つ。"""

    # 文書の、リポジトリ直下からのパス
    path: PurePosixPath
    # 項目のパス。.md の文書は -
    item_path: str
    # 本文 1 行目がある文書の行（1 始まり）。.md の文書は 1
    start_line: int
    text: str
    # 適用する textlint の設定を決める文書の読み手。collect_sources が文書の kind から決める
    audience: LintAudience = "developer"


@dataclass(frozen=True)
class LintFinding:
    """3 つの CLI のどれかが返した違反 1 件を、元文書の行にしたもの。"""

    path: PurePosixPath
    # 元文書の行（1 始まり）
    line: int
    # 項目のパス。ファイル全体に当てた lint は -
    item_path: str
    tool: LintTool
    rule: str
    message: str
    # CLI が warning で返したか
    warning: bool


class MdmarkCheckError(Exception):
    """mdmark の check --config が返す終了コードが 0・1 でないか、標準出力の最終行が ずれ {件数} 件 でない。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class LintOutputError(Exception):
    """markdownlint-cli2・textlint の終了コードが 0・1 でないか、出力が読めない。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def find_lint_clis(lint_dir: Path) -> dict[str, str | None]:
    """lint フォルダの node_modules/.bin/ から markdownlint-cli2・textlint の実行ファイルを引く。"""
    bin_dir = lint_dir / "node_modules" / ".bin"
    return {name: shutil.which(name, path=bin_dir) for name in (MARKDOWNLINT, TEXTLINT)}


def collect_sources(path: PurePosixPath, text: str) -> list[LintSource]:
    """文書 1 件から、Markdown の項目か .md の文書全体を取り出す。"""
    # .md の文書は全体を 1 つとして当てる
    if path.suffix == ".md":
        return [LintSource(path, _WHOLE_FILE, 1, text)]
    try:
        doc = load_document(text)
    except DocumentError:
        # 読めない文書の違反は文書 1 件の検査が出す
        return []
    audience = _audience_of(doc)
    return [
        LintSource(path, format_path(parts), line, value, audience)
        for parts, line, value in iter_strings(doc)
        if parts
        and (parts[-1] == MARKDOWN_KEY or (audience == "user" and list(parts) == [_LEAD_KEY]))
    ]


def _audience_of(doc: object) -> LintAudience:
    """文書の kind から、適用する textlint の設定を決める読み手を返す。"""
    kind = cast("Mapping[str, object]", doc).get("kind") if isinstance(doc, dict) else None
    return "user" if isinstance(kind, str) and kind in _USER_DOC_KINDS else "developer"


def collect_map_sources(path: PurePosixPath, text: str) -> list[LintSource]:
    """YAML の文書 1 件から、値に map を開くマーカーを含む文字列の項目を取り出す。"""
    # map の点検は YAML 文書の項目のみに当てる
    if path.suffix not in {".yaml", ".yml"}:
        return []
    try:
        doc = load_document(text)
    except DocumentError:
        # 読めない文書の違反は文書 1 件の検査が出す
        return []
    return [
        LintSource(path, format_path(parts), line, value)
        for parts, line, value in iter_strings(doc)
        if MAP_START in value
    ]


def extract_map_mermaid(text: str) -> str | None:
    """最初の map の範囲内にある、最初の mermaid コードブロックの中身を返却する。"""
    start = text.find(MAP_START)
    if start < 0:
        return None
    end = text.find(_MAP_END, start)
    # 閉じのマーカーが無ければ map の範囲を決められない
    if end < 0:
        return None
    lines = text[start + len(MAP_START) : end].splitlines()
    # 情報文字列が mermaid で閉じを持つ最初のコードブロックで、開きと閉じの間にある行
    for block in code_blocks(lines):
        if block.info == "mermaid" and block.end is not None:
            return "\n".join(lines[block.start + 1 : block.end])
    return None


def mdmark_npx_command(npx: str) -> list[str]:
    """MDMARK_REF の mdmark を npx で起動するコマンド（check の前まで）を返す。"""
    return [npx, "-y", f"github:shuhei1101/mdmark#{MDMARK_REF}"]


def run_map_check(
    sources: Sequence[LintSource], command: Sequence[str], deadline: Deadline
) -> list[LintFinding]:
    """map を含む項目を 1 項目 1 ファイルに書き出して mdmark の check --config を 1 回呼び、map のずれを元文書の行で返却する。"""
    if not sources:
        return []
    with tempfile.TemporaryDirectory() as temporary:
        # 項目ごとのファイルに分け、閉じていない記法がほかの項目の点検に影響しないようにする
        workdir = Path(temporary)
        _write_sources(sources, workdir, suffix=_MAP_SUFFIX)
        (workdir / MDMARK_CONFIG).write_text(_MAP_CHECK_CONFIG, encoding="utf-8")
        result = run_command(
            [*command, "check", "--config", MDMARK_CONFIG],
            deadline=deadline,
            subject="mdmark の点検が",
            cwd=workdir,
        )
    lines = [text for text in result.stdout.splitlines() if text.strip()]
    # 点検した場合のみ、終了コードが 0・1 で最後の行が ずれ {件数} 件 になる
    if result.returncode not in _EXIT_CODES or not lines or not _MDMARK_SUMMARY.match(lines[-1]):
        message = f"mdmark が終了コード {result.returncode} で終わりました: {result.stderr.strip()}"
        raise MdmarkCheckError(message)
    findings: list[LintFinding] = []
    for text in lines[:-1]:
        match = _MDMARK_LINE.match(text)
        # map の誤りを表す種類のみを違反にし、legacy_mark など他の種類は捨てる
        if match is None or not match["kind"].startswith(_MAP_KIND_PREFIX):
            continue
        findings.append(
            _finding(
                sources[_source_index(match["file"])],
                int(match["line"]),
                "mdmark",
                match["kind"],
                match["message"],
                warning=False,
            )
        )
    return findings


def _run_cli(
    name: str, args: Sequence[str], cwd: Path, deadline: Deadline
) -> subprocess.CompletedProcess[str]:
    """CLI を呼び、終了コードが 0・1 でなければ LintOutputError を送出する。"""
    result = run_command(args, deadline=deadline, subject=f"{name} が", cwd=cwd)
    # 0・1 以外は CLI 自身の失敗: 標準エラーの最終行を理由にする
    if result.returncode not in _EXIT_CODES:
        lines = result.stderr.strip().splitlines()
        last = lines[-1] if lines else ""
        message = f"{name} が終了コード {result.returncode} で終わりました: {last}"
        raise LintOutputError(message)
    return result


def _source_index(file_path: str) -> int:
    """一時ファイル名（{添字:05d}.md か {添字:05d}.mark.md）から sources の添字を返す。"""
    return int(Path(file_path).name.split(".", 1)[0])


def _finding(
    source: LintSource, line: int, tool: LintTool, rule: str, message: str, *, warning: bool
) -> LintFinding:
    """一時の .md の行を元文書の行にした違反を作る。"""
    return LintFinding(
        path=source.path,
        line=source.start_line + line - 1,
        item_path=source.item_path,
        tool=tool,
        rule=rule,
        # 複数行の内容（textlint の理由・修正の行など）は 1 行にまとめる
        message=" ".join(message.split("\n")),
        warning=warning,
    )


def _parse_markdownlint(stderr: str, sources: Sequence[LintSource]) -> list[LintFinding]:
    """markdownlint-cli2 が標準エラーに出す違反の行を、元文書の行を指す違反にする。"""
    findings: list[LintFinding] = []
    for raw in stderr.splitlines():
        matched = _MARKDOWNLINT_LINE.match(raw)
        # 違反の行でない行（要約など）は読まない
        if matched is None:
            continue
        source = sources[_source_index(matched.group("file"))]
        findings.append(
            _finding(
                source,
                int(matched.group("line")),
                "markdownlint",
                matched.group("rule"),
                matched.group("message"),
                warning=matched.group("level") == "warning",
            )
        )
    return findings


def _parse_textlint(stdout: str, sources: Sequence[LintSource]) -> list[LintFinding]:
    """textlint が JSON で出す標準出力を、元文書の行を指す違反にする。"""
    try:
        data: object = json.loads(stdout)
    except json.JSONDecodeError as error:
        message = f"{TEXTLINT} の出力を読めません"
        raise LintOutputError(message) from error
    if not isinstance(data, list):
        message = f"{TEXTLINT} の出力を読めません"
        raise LintOutputError(message)
    findings: list[LintFinding] = []
    for result in cast("list[dict[str, object]]", data):
        source = sources[_source_index(cast("str", result["filePath"]))]
        for message in cast("list[dict[str, object]]", result["messages"]):
            findings.append(
                _finding(
                    source,
                    cast("int", message["line"]),
                    "textlint",
                    cast("str", message["ruleId"]),
                    cast("str", message["message"]),
                    warning=message["severity"] == _TEXTLINT_WARNING,
                )
            )
    return findings


def _write_sources(
    sources: Sequence[LintSource], folder: Path, *, suffix: str = ".md"
) -> list[str]:
    """Markdown を、sources の順に振った添字で {添字:05d}{拡張子} として一時フォルダに書き出し、絶対パスを返す。"""
    files: list[str] = []
    for index, source in enumerate(sources):
        path = folder / f"{index:05d}{suffix}"
        # 文書の項目にある |- は末尾の改行を落とすため、ファイル末尾の改行を補う（MD047 を項目に当てない）
        path.write_text(
            source.text if source.text.endswith("\n") else f"{source.text}\n", encoding="utf-8"
        )
        files.append(str(path))
    return files


def _call_textlint(
    files: Sequence[str],
    sources: Sequence[LintSource],
    lint_dir: Path,
    textlint: str,
    config: str,
    deadline: Deadline,
) -> list[LintFinding]:
    """書き出した .md に textlint を 1 回呼び、JSON の出力を、元文書の行を指す違反にする。"""
    result = _run_cli(
        TEXTLINT,
        [textlint, "--config", str(lint_dir / config), "--format", "json", *files],
        lint_dir,
        deadline,
    )
    return _parse_textlint(result.stdout, sources)


def run_markdown_lints(
    sources: Sequence[LintSource], lint_dir: Path, clis: Mapping[str, str], deadline: Deadline
) -> list[LintFinding]:
    """全ての Markdown を一時の .md に書き出し、markdownlint-cli2・textlint を 1 回ずつ呼んで、違反を元文書の行で返す。"""
    if not sources:
        return []
    with tempfile.TemporaryDirectory() as folder:
        # sources の添字をファイル名にし、違反のファイル名から元の項目を引く
        files = _write_sources(sources, Path(folder))
        markdownlint = _run_cli(
            MARKDOWNLINT,
            [clis[MARKDOWNLINT], "--config", str(lint_dir / _MARKDOWNLINT_CONFIG), *files],
            lint_dir,
            deadline,
        )
        textlint: list[LintFinding] = []
        for audience, config in _TEXTLINT_CONFIGS.items():
            # 読み手ごとに、その設定を適用する .md のみを選んで呼ぶ。該当が無ければ呼ばない
            chosen = [
                file
                for file, source in zip(files, sources, strict=True)
                if source.audience == audience
            ]
            if chosen:
                textlint.extend(
                    _call_textlint(chosen, sources, lint_dir, clis[TEXTLINT], config, deadline)
                )
    return _parse_markdownlint(markdownlint.stderr, sources) + textlint


def load_yamllint_config(lint_dir: Path, name: str = _YAMLLINT_CONFIG) -> YamlLintConfig:
    """lint フォルダにある yamllint の設定（既定は .yamllint.yaml）を読む。"""
    return YamlLintConfig(file=str(lint_dir / name))


def run_yamllint(path: PurePosixPath, text: str, config: YamlLintConfig) -> list[LintFinding]:
    """YAML のファイル 1 つに yamllint を当て、違反を返す。"""
    findings: list[LintFinding] = []
    for problem in linter.run(text, config, str(path)):  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
        # YAML として読めない誤りは rule が None になる
        rule = cast("str | None", problem.rule) or _YAMLLINT_SYNTAX
        level = cast("str", problem.level)
        findings.append(
            LintFinding(
                path=path,
                line=cast("int", problem.line),
                item_path=_WHOLE_FILE,
                tool="yamllint",
                rule=rule,
                message=cast("str", problem.desc),
                warning=level == "warning",
            )
        )
    return findings
