# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "ruamel.yaml==0.19.1",
# ]
# ///
"""project-index.yaml の documents[] で visibility: public の文書を、mdmark の build で 1 枚の HTML にまとめる。

公開文書の配信ワークフローと手元から、リポジトリ直下で起動する。
変換は、dev-docs の画面と同じ Markdown にするため、import せずに converters[].run を子プロセスで呼び、
文書 ID への参照を、公開の文書なら 1 枚内のリンク、それ以外なら develop にある YAML の URL に書き換える。

Usage:
# 公開の文書を _site/index.html にまとめる（_site は中身を消してから書く）
uv run --frozen --script scripts/build_pages.py --out _site
"""

import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile
import traceback
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, cast
from urllib.parse import quote

from ruamel.yaml.error import YAMLError

from _common import (
    CONFIG,
    MDMARK_CONFIG,
    MDMARK_REF,
    SOURCE_REPOSITORIES,
    ConfigError,
    DocumentError,
    DocumentRow,
    as_list,
    as_mapping,
    fenced_positions,
    list_row_files,
    load_config,
    load_document,
    load_safe,
    split_reference,
)
from _process import LimitExceededError, narrow_deadline, run_command, start_deadline
from _settings import SettingsError, load_limits

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from _process import Deadline
    from _settings import Limit

# リポジトリと、その中のファイルを指す URL の頭
GITHUB_OWNER_URL = "https://github.com/shuhei1101/"

# 起動から終了までに子プロセスを待つ上限と、別の配信元 1 件のクローンを待つ上限の、設定のキー
BUILD_LIMIT_KEY = "timeouts.build_pages.limit_sec"
CLONE_LIMIT_KEY = "timeouts.build_pages.clone.limit_sec"

# Pages のトップになる HTML
OUTPUT_HTML = "index.html"

# overview の項目は見出しを持たない
_OVERVIEW_ID = "overview"

# 変換のスクリプトが項目の見出しにする深さ（group の段が無い項目）と、見出しで最大の深さ
_ITEM_HEADING = 2
_MAX_HEADING = 6

# group の段を区切る文字列
_GROUP_SEPARATOR = " > "

# ATX 見出しの行（mdmark が見出しにする行と同じ）
_ATX_HEADING = re.compile(r"^(#{1,6})(?:\s+(.*?))?\s*$")

# 見出し ID から除く文字（文字・数字・_・-・空白のほか）
_SLUG_REMOVE = re.compile(r"[^\w\- ]")

# 文書 ID への参照（](id:{ID}) と ](id:{ID}#{項目})）
_REFERENCE = re.compile(r"\]\(id:([^)#\s]+)(?:#([^)\s]+))?\)")

# 終了コード。1 = 作れない成果物・想定していない例外、2 = 作り始めなかった
_EXIT_FAILED = 1
_EXIT_NOT_STARTED = 2


@dataclass(frozen=True)
class Source:
    """documents[] で変換を持つ行から引いた文書 1 件と、参照の書き換えに使う値。"""

    # 文書の id
    id: str
    # リポジトリ直下からのパス
    path: PurePosixPath
    # visibility が public か
    public: bool
    # overview を除いた項目の（id、name、見出しの深さ）。文書の並び
    items: tuple[tuple[str, str, int], ...]
    # 行の converter が指す converters[].run
    run: tuple[str, ...]


class BuildError(Exception):
    """変換・参照の書き換え・mdmark の build のどれかが失敗した。"""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def _use_utf8(stream: object) -> None:
    """標準出力・標準エラーを UTF-8 にする（Windows 既定のエンコーディングで書かない）。"""
    if isinstance(stream, io.TextIOWrapper):
        stream.reconfigure(encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    """公開の文書を 1 枚の HTML にして出力のフォルダに置き、終了コードで合否を返す。"""
    parser = argparse.ArgumentParser(description="公開の文書を 1 枚の HTML にまとめる")
    parser.add_argument("--out", required=True, type=Path, help="出力のフォルダ")
    args = parser.parse_args(argv)
    out: Path = args.out
    _use_utf8(sys.stdout)
    _use_utf8(sys.stderr)

    try:
        limits = load_limits([BUILD_LIMIT_KEY, CLONE_LIMIT_KEY])
    except SettingsError as error:
        print(error.message, file=sys.stderr)
        return _EXIT_NOT_STARTED
    # 全ての子プロセスで、起動からの上限を共有する
    deadline = start_deadline(limits[BUILD_LIMIT_KEY])

    try:
        root = Path.cwd()
        try:
            rows = load_config(root)
            converters = load_converters(root)
        except ConfigError as error:
            print(error.message, file=sys.stderr)
            return _EXIT_NOT_STARTED

        sources = list_sources(root, rows, converters)
        public = [source for source in sources if source.public]
        if not public:
            print("visibility: public の文書がありません", file=sys.stderr)
            return _EXIT_NOT_STARTED

        # 出力のフォルダは作り直し、失敗した場合は空のまま残す
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)

        with tempfile.TemporaryDirectory() as temp:
            workdir = Path(temp)
            # 公開の文書を全て変換してから参照を書き換える（項目見出しの ID を先に揃える）
            markdowns = {source.id: convert_source(root, source, deadline) for source in public}
            anchors = {
                source.id: item_anchors(markdowns[source.id], source.items) for source in public
            }
            index = {source.id: source for source in sources}
            foreign = resolve_foreign_references(
                public, markdowns, deadline, limits[CLONE_LIMIT_KEY]
            )
            names: list[str] = []
            for source in public:
                text = rewrite_references(markdowns[source.id], source, index, anchors, foreign)
                name = f"{source.id}.md"
                (workdir / name).write_text(text, encoding="utf-8")
                names.append(name)

            config = write_bundle_config(workdir, names)
            print(run_mdmark(config, deadline).rstrip("\n"))
            shutil.copyfile(workdir / OUTPUT_HTML, out / OUTPUT_HTML)
    except (BuildError, LimitExceededError) as error:
        print(error.message, file=sys.stderr)
        return _EXIT_FAILED
    except Exception:  # noqa: BLE001 - 想定していない例外は traceback を出して終了コードで返す
        traceback.print_exc()
        return _EXIT_FAILED
    else:
        return 0


def load_converters(root: Path) -> dict[str, tuple[str, ...]]:
    """project-index.yaml の converters[] を id → run にする。"""
    try:
        doc = load_document((root / CONFIG).read_text(encoding="utf-8"))
    except DocumentError as error:
        message = f"{CONFIG} の {error.line} 行目が読めません: {error.message}"
        raise ConfigError(message) from error
    converters: dict[str, tuple[str, ...]] = {}
    for row in as_list(cast("Mapping[str, object]", doc).get("converters")) or []:
        mapping = as_mapping(row)
        if mapping is None:
            continue
        converter_id = mapping.get("id")
        run = as_list(mapping.get("run"))
        # run が文字列の配列でない行は入れない
        if isinstance(converter_id, str) and run and all(isinstance(arg, str) for arg in run):
            converters[converter_id] = tuple(str(arg) for arg in run)
    return converters


def _items(value: object) -> tuple[tuple[str, str, int], ...]:
    """文書の items[] から、overview を除いた項目の（id、name、見出しの深さ）を引く。"""
    items: list[tuple[str, str, int]] = []
    for element in as_list(value) or []:
        item = as_mapping(element)
        if item is None:
            continue
        item_id = item.get("id")
        name = item.get("name")
        if not isinstance(item_id, str) or item_id == _OVERVIEW_ID or not isinstance(name, str):
            continue
        group = item.get("group")
        levels = group.split(_GROUP_SEPARATOR) if isinstance(group, str) and group.strip() else []
        # 変換のスクリプトは、group の段より 1 つ下の深さを項目の見出しにする
        items.append((item_id, name, min(_ITEM_HEADING + len(levels), _MAX_HEADING)))
    return tuple(items)


def list_sources(
    root: Path,
    rows: Sequence[DocumentRow],
    converters: Mapping[str, tuple[str, ...]],
) -> list[Source]:
    """converter を持つ documents[] の行から文書を読み、参照の書き換えに使う値と並べて返す。"""
    sources: dict[PurePosixPath, Source] = {}
    for row in rows:
        converter = row.get("converter")
        # records の行と、変換のコマンドを引けない行は対象にしない
        if "records" in row or converter is None or converter not in converters:
            continue
        for path in list_row_files(root, row):
            # 同じパスは最初に当たった行で 1 件にする
            if path in sources:
                continue
            try:
                doc = as_mapping(load_safe((root / path).read_text(encoding="utf-8")))
            except YAMLError as error:
                message = f"{path}: 文書の id を読めません"
                raise BuildError(message) from error
            doc_id = doc.get("id") if doc is not None else None
            if doc is None or not isinstance(doc_id, str):
                message = f"{path}: 文書の id を読めません"
                raise BuildError(message)
            sources[path] = Source(
                id=doc_id,
                path=path,
                public=doc.get("visibility") == "public",
                items=_items(doc.get("items")),
                run=converters[converter],
            )
    return list(sources.values())


def convert_source(root: Path, source: Source, deadline: Deadline) -> str:
    """文書 YAML を変換コマンドの標準入力へ渡し、標準出力の Markdown を返す。"""
    text = (root / source.path).read_text(encoding="utf-8")
    try:
        result = run_command(
            source.run,
            deadline=deadline,
            subject=f"{source.path}: 変換が",
            cwd=root,
            stdin=text,
        )
    except FileNotFoundError as error:
        message = f"{source.path}: 変換のコマンド {source.run[0]} がありません"
        raise BuildError(message) from error
    if result.returncode != 0:
        message = (
            f"{source.path}: 変換のスクリプトが終了コード {result.returncode} で失敗しました\n"
            f"{result.stderr}"
        )
        raise BuildError(message)
    return result.stdout


def github_slug(text: str) -> str:
    """見出しの文字から、mdmark と同じ GitHub の規則で ID を作る。"""
    return _SLUG_REMOVE.sub("", text.strip().lower()).replace(" ", "-")


def item_anchors(markdown: str, items: Sequence[tuple[str, str, int]]) -> dict[str, str]:
    """変換した Markdown の見出しを文書の項目と突き合わせ、項目の id → 見出しの ID を返す。"""
    # コードブロック外の見出しを、（深さ、文字、ID）で上から並べる
    headings: list[tuple[int, str, str]] = []
    counts: dict[str, int] = {}
    lines = markdown.splitlines()
    fenced = fenced_positions(lines)
    for position, line in enumerate(lines):
        matched = _ATX_HEADING.match(line) if position not in fenced else None
        if matched is None:
            continue
        text = matched.group(2) or ""
        slug = github_slug(text)
        # 同じ ID の 2 つ目からは -1・-2 を付ける
        if slug in counts:
            counts[slug] += 1
            slug = f"{slug}-{counts[slug]}"
        else:
            counts[slug] = 0
        headings.append((len(matched.group(1)), text, slug))

    # 項目を順に、直前に対応づけた見出しより後で、文字と深さが同じ最初の見出しに対応づける
    anchors: dict[str, str] = {}
    start = 0
    for item_id, name, depth in items:
        for position in range(start, len(headings)):
            level, text, slug = headings[position]
            if level == depth and text == name:
                anchors[item_id] = slug
                start = position + 1
                break
    return anchors


def develop_url(repository: str, path: PurePosixPath) -> str:
    """リポジトリ名とパスから、GitHub で develop のファイルを開く URL を作る。"""
    return f"{GITHUB_OWNER_URL}{repository}/blob/develop/{quote(str(path))}"


def _run_git(source_id: str, args: Sequence[str], deadline: Deadline) -> str:
    """端末の認証情報を使わずに git を起動し、標準出力を返す。"""
    try:
        result = run_command(
            ["git", "-c", "credential.helper=", *args],
            deadline=deadline,
            subject=f"{source_id}: ファイル一覧の取得が",
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
    except FileNotFoundError as error:
        message = "git が PATH にありません"
        raise BuildError(message) from error
    if result.returncode != 0:
        message = (
            f"{source_id}: ファイル一覧を取得できません（git の終了コード {result.returncode}）\n"
            f"{result.stderr}"
        )
        raise BuildError(message)
    return result.stdout


def fetch_source_files(
    source_id: str, workdir: Path, deadline: Deadline, clone_limit: Limit
) -> list[PurePosixPath]:
    """別の配信元の develop を部分的にクローンし、docs/ の下にあるファイルのパスを返す。"""
    url = f"{GITHUB_OWNER_URL}{SOURCE_REPOSITORIES[source_id]}"
    clone = workdir / source_id
    # 履歴とファイルの中身を省き、ファイル一覧のみを取得する
    options = ["--quiet", "--depth", "1", "--filter=blob:none", "--no-checkout"]
    _run_git(
        source_id,
        ["clone", *options, "--branch", "develop", "--", url, str(clone)],
        narrow_deadline(deadline, clone_limit),
    )
    # 日本語のパスを引用符で囲ませないため、NUL 区切りで受け取る
    listing = _run_git(
        source_id,
        ["-C", str(clone), "ls-tree", "-r", "-z", "--name-only", "HEAD", "docs/"],
        deadline,
    )
    return [PurePosixPath(path) for path in listing.split("\0") if path]


def list_document_paths(files: Sequence[PurePosixPath], doc_id: str) -> list[PurePosixPath]:
    """ファイル一覧から、ファイル名が文書の ID に該当する YAML のパスを返す。"""
    name = re.compile(rf"{re.escape(doc_id)}(?:\.[^.]+)?\.yaml")
    return [path for path in files if name.fullmatch(path.name)]


def resolve_foreign_references(
    public: Sequence[Source],
    markdowns: Mapping[str, str],
    deadline: Deadline,
    clone_limit: Limit,
) -> dict[str, str]:
    """公開の文書が参照する別の配信元の文書を、develop にある YAML の URL に対応させる。"""
    urls: dict[str, str] = {}
    # 配信元ごとのファイル一覧。同じ配信元は 1 回だけ取得する
    files: dict[str, list[PurePosixPath]] = {}
    with tempfile.TemporaryDirectory() as temp:
        for source in public:
            for matched in _REFERENCE.finditer(markdowns[source.id]):
                target = matched.group(1)
                other = split_reference(target)
                # 同じ配信元への参照と、解決済みの参照は飛ばす
                if other is None or target in urls:
                    continue
                source_id, doc_id = other
                if source_id not in SOURCE_REPOSITORIES:
                    message = f"{source.path}: 参照先の配信元が一覧にありません: {target}"
                    raise BuildError(message)
                if source_id not in files:
                    files[source_id] = fetch_source_files(
                        source_id, Path(temp), deadline, clone_limit
                    )
                paths = list_document_paths(files[source_id], doc_id)
                if len(paths) != 1:
                    message = (
                        f"{source.path}: 参照先の文書を 1 件に特定できません: "
                        f"{target}（{len(paths)} 件）"
                    )
                    raise BuildError(message)
                urls[target] = develop_url(SOURCE_REPOSITORIES[source_id], paths[0])
    return urls


def rewrite_references(
    markdown: str,
    source: Source,
    sources: Mapping[str, Source],
    anchors: Mapping[str, Mapping[str, str]],
    foreign: Mapping[str, str],
) -> str:
    """Markdown にある文書 ID への参照を、1 枚内のリンクか develop にある YAML の URL に書き換える。"""

    def _replace(matched: re.Match[str]) -> str:
        target_id, item = matched.group(1), matched.group(2)
        # 別の配信元の文書: 解決済みの URL へのリンク（項目は落とす）
        if target_id in foreign:
            return f"]({foreign[target_id]})"
        target = sources.get(target_id)
        if target is None:
            message = f"{source.path}: 参照先の文書がありません: {target_id}"
            raise BuildError(message)
        # 公開しない文書: develop にある YAML へのリンク（項目は落とす）
        if not target.public:
            return f"]({develop_url(repository='knowledge', path=target.path)})"
        # 公開の文書: 項目の見出しがあればその見出しへ、無ければ文書へ（overview は見出しを持たない）
        anchor = anchors.get(target_id, {}).get(item) if item is not None else None
        if anchor is not None:
            return f"](./{target_id}.md#{anchor})"
        return f"](./{target_id}.md)"

    return _REFERENCE.sub(_replace, markdown)


def write_bundle_config(workdir: Path, names: Sequence[str]) -> Path:
    """一時フォルダに、公開の文書を並びのとおりまとめる mdmark の設定を書く。"""
    config = {"build": {"include": list(names), "entry": names[0], "out": OUTPUT_HTML}}
    path = workdir / MDMARK_CONFIG
    # JSON は YAML として読める
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def run_mdmark(config: Path, deadline: Deadline) -> str:
    """mdmark の build を起動し、標準出力を返す。"""
    try:
        result = run_command(
            [
                "npx",
                "-y",
                f"github:shuhei1101/mdmark#{MDMARK_REF}",
                "build",
                "--config",
                str(config),
            ],
            deadline=deadline,
            subject="mdmark の build が",
            cwd=config.parent,
        )
    except FileNotFoundError as error:
        message = "npx が PATH にありません。Node 24 以降を入れてください"
        raise BuildError(message) from error
    if result.returncode != 0:
        message = (
            f"mdmark の build が終了コード {result.returncode} で失敗しました\n{result.stderr}"
        )
        raise BuildError(message)
    # mdmark の警告はそのまま標準エラーへ出す
    if result.stderr:
        sys.stderr.write(result.stderr)
    return result.stdout


if __name__ == "__main__":
    sys.exit(main())
