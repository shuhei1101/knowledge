"""文書 YAML の読み込み・項目パスと行の対応・違反の型・ファイルの並列読み込み。

入口のスクリプト（knowledge_checks.py・knowledge_markdown.py・check_all.py・build_pages.py）が同じフォルダから import する。
"""

import re
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Protocol, TypedDict, cast

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.error import YAMLError
from ruamel.yaml.scalarstring import FoldedScalarString, LiteralScalarString

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence
    from pathlib import Path

# スクリプトの起動から終わりまでの上限（秒）。project-index が 1 回に設ける制限時間に収める
LIMIT_SEC = 20.0

# read_texts が並列に読むスレッドの数。/mnt/c の 259 件を 1 件ずつ読むと 3.4 秒、16 で 0.2 秒
READ_WORKERS = 16

# リポジトリ直下にある project-index の配信設定
CONFIG = "project-index.yaml"

# 「Pages 成果物の作成」と「全文書の検査」が npx で呼ぶ mdmark の参照
# 採用バージョンのタグに固定する。リリース前の変更が要る場合のみ、develop の配布物を作り直した commit の SHA にする
MDMARK_REF = "v0.17.2"

# 「Pages 成果物の作成」と map の点検が、一時フォルダに置く mdmark 設定のファイル名
MDMARK_CONFIG = "mdmark.config.yaml"

# 本文の id: で参照できる別の配信元の ID → shuhei1101 のリポジトリ名
# project-index.yaml をリポジトリの直下に持つ配信元のみを入れる
SOURCE_REPOSITORIES: Mapping[str, str] = {
    "ai-monitor": "ai-monitor",
    "aituber": "aituber",
    "alias-inject": "alias-inject",
    "claude-balancer": "claude-balancer",
    "dev-docs": "dev-docs",
    "gui-support": "gui-support",
    "mdmark": "mdmark",
    "media-transcript": "media-transcript",
    "mindstella": "mindstella",
    "observability": "observability",
    "project-index": "project-index",
    "rule-inject": "rule-inject",
    "shuhdev-gateway": "shuhdev-gateway",
    "voice-input": "voice-paste",
}

# コードブロックを囲む行。字下げ 3 文字までのバッククォートかチルダの 3 文字以上（mark）と、その後ろ（info）
FENCE = re.compile(r"^ {0,3}(?P<mark>`{3,}|~{3,})(?P<info>.*)$")

type PathPart = str | int


class Violation(TypedDict):
    """project-index の validators が定める約束への違反 1 件。"""

    # 違反した項目のパス（items[3].body）。文書全体にかかるものは $
    path: str
    # 違反の内容。先頭に文書の行を「{行} 行目: 」で置く
    rule: str
    fix: str


class DocumentRow(TypedDict, total=False):
    """project-index.yaml にある documents[] の 1 行のうち、スクリプトが参照するキー。"""

    id: str
    # 種類が使うスキーマのパス、または行に記載したスキーマ
    schema: str | Mapping[str, object]
    # 行が指すファイルの glob
    paths: list[str]
    # paths から除くファイル名の glob
    exclude: list[str]
    # False なら行が指すファイルを列挙しない
    enabled: bool
    # 1 ファイル内の配列を文書にする場合に、配列を指すキー
    records: str
    # 用語・エイリアスを持つ行の種類
    alias_type: str
    # 行の文書を Markdown にする変換の ID
    converter: str
    # 行の文書に適用する検査の ID
    validators: list[str]


# DocumentRow のキーごとに値の型を確認する。list[str] のキーは要素まで確認する
_ROW_CHECKS: dict[str, Callable[[object], bool]] = {
    "id": lambda value: isinstance(value, str),
    "schema": lambda value: isinstance(value, str) or as_mapping(value) is not None,
    "paths": lambda value: _is_strings(value),
    "exclude": lambda value: _is_strings(value),
    "enabled": lambda value: isinstance(value, bool),
    "records": lambda value: isinstance(value, str),
    "alias_type": lambda value: isinstance(value, str),
    "converter": lambda value: isinstance(value, str),
    "validators": lambda value: _is_strings(value),
}


@dataclass(frozen=True, slots=True, kw_only=True)
class CodeBlock:
    """Markdown 本文にあるコードブロック 1 つについて、開き行と閉じ行の位置と情報文字列。"""

    # 開き行の位置（0 始まり）
    start: int
    # 閉じ行の位置（0 始まり）。閉じが無ければ None（本文の末尾まで囲みの中）
    end: int | None
    # 情報文字列の最初の単語（mermaid など）。無ければ空文字
    info: str


class DocumentError(Exception):
    """YAML として読めないか、最上位がマッピングでない文書。"""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(f"{line} 行目: {message}")
        # 読めなかった行（1 始まり）。行が分からない場合は 1
        self.line = line
        self.message = message


class ConfigError(Exception):
    """project-index.yaml が無い・読めない・documents が配列でない。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class _LineCol(Protocol):
    """ruamel.yaml の .lc（キー・値・要素が始まる行と列。0 始まり）。"""

    def key(self, key: object) -> tuple[int, int]: ...

    def value(self, key: object) -> tuple[int, int]: ...

    def item(self, index: int) -> tuple[int, int]: ...


def _line_col(node: CommentedMap | CommentedSeq) -> _LineCol:
    """マッピング・配列について行と列の情報を返す。"""
    # ruamel.yaml は .lc に型を付けていないので、使う形の Protocol として引く
    return cast("_LineCol", getattr(node, "lc"))  # noqa: B009


def key_line(node: CommentedMap, key: object) -> int:
    """マッピングのキーがある文書の行（1 始まり）を返す。"""
    return _line_col(node).key(key)[0] + 1


def value_line(node: CommentedMap, key: object) -> int:
    """マッピングの値が始まる文書の行（1 始まり）を返す。"""
    return _line_col(node).value(key)[0] + 1


def item_line(node: CommentedSeq, index: int) -> int:
    """配列の要素が始まる文書の行（1 始まり）を返す。"""
    return _line_col(node).item(index)[0] + 1


def as_mapping(value: object) -> Mapping[str, object] | None:
    """マッピングなら文字列のキーで引ける形で返す。マッピングでなければ None。"""
    if isinstance(value, Mapping):
        return cast("Mapping[str, object]", value)
    return None


def as_list(value: object) -> list[object] | None:
    """配列なら要素の型を object にして返す。配列でなければ None。"""
    if isinstance(value, list):
        return cast("list[object]", value)
    return None


def _load(yaml: YAML, text: str) -> object:
    """YAML を読む。ruamel.yaml の load は戻り値に型を付けていないので object にする。"""
    return cast("object", yaml.load(text))  # pyright: ignore[reportUnknownMemberType]


def load_safe(text: str) -> object:
    """行の情報の要らない YAML（スキーマなど）を安全な型のみで読む。"""
    # C の実装はフロー内の : を持つ plain scalar を読めず round-trip と読める範囲が違うので、Python の実装に固定する
    return _load(YAML(typ="safe", pure=True), text)


def load_document(text: str) -> CommentedMap:
    """文書 YAML を行情報つきのマッピングとして読む。"""
    try:
        data = _load(YAML(typ="rt"), text)
    except YAMLError as error:
        # 誤りの位置を持つ例外（MarkedYAMLError）は、その行と理由を使う
        mark: object = getattr(error, "problem_mark", None)
        line: object = getattr(mark, "line", None)
        problem: object = getattr(error, "problem", None)
        raise DocumentError(
            line + 1 if isinstance(line, int) else 1,
            problem if isinstance(problem, str) and problem else str(error),
        ) from error
    # 空の文書・配列・スカラーは文書として扱わない
    if not isinstance(data, CommentedMap):
        raise DocumentError(1, "最上位がマッピングではありません")
    return data


def format_path(parts: Sequence[PathPart]) -> str:
    """キーと添字の並びを project-index の項目パスの書き方にする。"""
    if not parts:
        return "$"
    text = ""
    for part in parts:
        if isinstance(part, int):
            text += f"[{part}]"
        else:
            text += f".{part}" if text else part
    return text


def _string_line(line: int, value: str) -> int:
    """値が始まる行から、本文 1 行目がある文書の行を求める。"""
    # | と > のブロックは、インジケーターを置いた行の次から本文が始まる
    if isinstance(value, LiteralScalarString | FoldedScalarString):
        return line + 1
    return line


def iter_strings(
    node: CommentedMap | CommentedSeq, parts: tuple[PathPart, ...] = ()
) -> Iterator[tuple[tuple[PathPart, ...], int, str]]:
    """文書内の文字列の値を全て、項目のパスと本文 1 行目の行で返す。"""
    if isinstance(node, CommentedMap):
        for key, value in cast("Mapping[object, object]", node).items():
            child = (*parts, key if isinstance(key, str) else str(key))
            # マッピング・配列は子へたどる
            if isinstance(value, CommentedMap | CommentedSeq):
                yield from iter_strings(value, child)
            # 文字列は値の位置から行を求める。数・真偽値・null は飛ばす
            elif isinstance(value, str):
                yield child, _string_line(value_line(node, key), value), value
        return
    for index, value in enumerate(cast("list[object]", node)):
        child = (*parts, index)
        if isinstance(value, CommentedMap | CommentedSeq):
            yield from iter_strings(value, child)
        elif isinstance(value, str):
            yield child, _string_line(item_line(node, index), value), value


def _read_text(path: Path) -> str | None:
    """ファイルを UTF-8 で読む。読めなければ None。"""
    try:
        return path.read_text(encoding="utf-8")
    except OSError, UnicodeDecodeError:
        return None


def read_texts(paths: Sequence[Path]) -> dict[Path, str | None]:
    """ファイルを並列に UTF-8 で読み、パス → 中身で返す。"""
    with ThreadPoolExecutor(max_workers=READ_WORKERS) as pool:
        texts = list(pool.map(_read_text, paths))
    return dict(zip(paths, texts, strict=True))


def line_of(doc: CommentedMap, parts: Sequence[PathPart]) -> int:
    """キーと添字の並びが指す項目の、文書の行（1 始まり）を返す。"""
    line = 1
    node: object = doc
    for part in parts:
        # マッピングのキー: キーの行を控えて子へ進む
        if isinstance(node, CommentedMap) and part in node:
            line = key_line(node, part)
            node = cast("Mapping[object, object]", node)[part]
        # 配列の添字: 要素の行を控えて子へ進む
        elif isinstance(node, CommentedSeq) and isinstance(part, int) and 0 <= part < len(node):
            line = item_line(node, part)
            node = cast("list[object]", node)[part]
        # たどれない: そこまでの最も深い行を使う
        else:
            break
    return line


def _read_config(root: Path) -> CommentedMap:
    """project-index.yaml を読む。"""
    path = root / CONFIG
    if not path.is_file():
        message = f"{CONFIG} がありません"
        raise ConfigError(message)
    try:
        return load_document(path.read_text(encoding="utf-8"))
    except DocumentError as error:
        message = f"{CONFIG} の {error.line} 行目が読めません: {error.message}"
        raise ConfigError(message) from error


def load_source_name(root: Path) -> str | None:
    """project-index.yaml にある配信元の名前を読む。文字列でなければ None。"""
    name = cast("Mapping[str, object]", _read_config(root)).get("name")
    return name if isinstance(name, str) else None


def load_config(root: Path) -> list[DocumentRow]:
    """project-index.yaml にある documents[] の行を読む。"""
    documents = as_list(cast("Mapping[str, object]", _read_config(root)).get("documents"))
    rows = [as_mapping(row) for row in documents] if documents is not None else [None]
    if not all(row is not None for row in rows):
        message = f"{CONFIG} に documents の配列がありません"
        raise ConfigError(message)
    return [_document_row(index, row) for index, row in enumerate(rows) if row is not None]


def _is_strings(value: object) -> bool:
    """配列で、要素が全て文字列か。"""
    elements = as_list(value)
    return elements is not None and all(isinstance(element, str) for element in elements)


def _document_row(index: int, row: Mapping[str, object]) -> DocumentRow:
    """documents[] の 1 行について、DocumentRow のキーごとに値の型を確認し、行の型で返す。"""
    for key, check in _ROW_CHECKS.items():
        # キーが無い行は確認しない（全てのキーが任意）
        if key in row and not check(row[key]):
            message = f"{CONFIG} の documents[{index}] の {key} の型が違います"
            raise ConfigError(message)
    # 型を確認したので、スクリプトが参照しないキーを含めたまま行の型として扱う
    return cast("DocumentRow", row)


def strings(value: object) -> list[str]:
    """文字列の配列である値から、文字列のみを返す。配列でなければ空。"""
    elements = as_list(value)
    if elements is None:
        return []
    return [element for element in elements if isinstance(element, str)]


def list_row_files(root: Path, row: DocumentRow) -> list[PurePosixPath]:
    """documents[] の 1 行について、paths・exclude に当たるファイルを、リポジトリ直下からのパスで返す。"""
    if row.get("enabled") is False:
        return []
    exclude = row.get("exclude", [])
    files: set[PurePosixPath] = set()
    for pattern in row.get("paths", []):
        for file in root.glob(pattern):
            # ファイル名が exclude のどれかに当たるものを除く（project-index と同じ判定）
            if not file.is_file() or any(
                PurePosixPath(file.name).full_match(name) for name in exclude
            ):
                continue
            files.add(PurePosixPath(file.relative_to(root).as_posix()))
    return sorted(files)


def code_blocks(lines: Sequence[str]) -> list[CodeBlock]:
    """並べた Markdown の行から、CommonMark が定める囲みの規則でコードブロックを開きの順に返却する。"""
    blocks: list[CodeBlock] = []
    # 開いている囲み（開き行の位置・マーカー・情報文字列）
    opened: tuple[int, str, str] | None = None
    for index, line in enumerate(lines):
        matched = FENCE.match(line)
        if matched is None:
            continue
        mark = matched.group("mark")
        info = matched.group("info")
        if opened is None:
            # 囲みの外: バッククォートで開く行のうち、情報文字列にバッククォートがある行は開きにしない
            if mark[0] == "`" and "`" in info:
                continue
            words = info.split()
            opened = (index, mark, words[0] if words else "")
        elif mark[0] == opened[1][0] and len(mark) >= len(opened[1]) and not info.strip():
            # 囲みの中: 開きと同じ文字で開き以上の長さのマーカーのみの行で閉じる
            blocks.append(CodeBlock(start=opened[0], end=index, info=opened[2]))
            opened = None
    # 閉じが無いまま末尾に達した囲みは、末尾まで囲みの中にする
    if opened is not None:
        blocks.append(CodeBlock(start=opened[0], end=None, info=opened[2]))
    return blocks


def fenced_positions(lines: Sequence[str]) -> frozenset[int]:
    """コードブロックを囲んだ中と、開き行と閉じ行の位置を返却する。"""
    positions: set[int] = set()
    for block in code_blocks(lines):
        last = len(lines) - 1 if block.end is None else block.end
        positions.update(range(block.start, last + 1))
    return frozenset(positions)


def split_reference(target: str) -> tuple[str, str] | None:
    """id: の参照先を、別の配信元の ID と文書の ID に分ける。同じ配信元への参照なら None を返す。"""
    source_id, separator, doc_id = target.partition("/")
    return (source_id, doc_id) if separator else None
