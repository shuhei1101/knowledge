"""scripts/build_pages.py の単体テスト。"""

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, TypedDict

import pytest

import build_pages
from build_pages import (
    BuildError,
    Source,
    convert_source,
    develop_url,
    fetch_source_files,
    github_slug,
    item_anchors,
    list_document_paths,
    list_sources,
    load_converters,
    resolve_foreign_references,
    rewrite_references,
    run_mdmark,
    write_bundle_config,
)

if TYPE_CHECKING:
    from _common import DocumentRow

# 公開の文書を変換の行で引く project-index.yaml
_CONFIG_YAML = (
    'version: "3"\n'
    "name: knowledge\n"
    "converters:\n"
    "  - id: knowledge-markdown\n"
    "    run: [uv, run, --frozen, --script, scripts/knowledge_markdown.py]\n"
    "documents:\n"
    "  - id: guide\n"
    '    paths: ["docs/guide/*.yaml"]\n'
    "    schema: schemas/guide.schema.yaml\n"
    "    converter: knowledge-markdown\n"
    "  - id: scripts\n"
    "    paths: [scripts/files.yaml]\n"
    "    schema: schemas/files.schema.yaml\n"
    "    records: files\n"
)


def _public_source(doc_id: str) -> Source:
    """項目を持たない公開の文書を返す。"""
    return Source(
        id=doc_id,
        path=PurePosixPath(f"docs/guide/{doc_id}.yaml"),
        public=True,
        items=(),
        run=(),
    )


def _commit_files(repository: Path, paths: list[str]) -> None:
    """渡したパスの空のファイルを develop に持つ git のリポジトリを作る。"""
    for path in paths:
        file = repository / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    author = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    for args in (
        ["init", "--quiet", "--initial-branch", "develop"],
        ["add", "."],
        [*author, "commit", "--quiet", "--message", "test"],
    ):
        subprocess.run(["git", "-C", str(repository), *args], check=True)  # noqa: S603, S607 - テストで決めた引数のみを渡す


def _replace_github(monkeypatch: pytest.MonkeyPatch, remotes: Path) -> None:
    """GitHub への git の接続先を、remotes にあるリポジトリへ差し替える。"""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.file://{remotes}/.insteadOf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "https://github.com/shuhei1101/")


def _document(doc_id: str, visibility: str) -> str:
    """概要と手順の項目を持つ文書の YAML を返す。"""
    return (
        f"id: {doc_id}\n"
        "kind: guide\n"
        f"name: {doc_id}\n"
        "description: 説明\n"
        f"visibility: {visibility}\n"
        "items:\n"
        "  - id: overview\n"
        "    name: 概要\n"
        "    body: 本文\n"
        "  - id: step\n"
        "    name: 手順\n"
        "    body: 本文\n"
    )


type RepoWriter = Callable[[dict[str, str]], Path]


class _BundleBuild(TypedDict):
    """mdmark build 設定の build。"""

    include: list[str]
    entry: str
    out: str


class _BundleConfig(TypedDict):
    """mdmark の build の設定。"""

    build: _BundleBuild


@pytest.fixture
def repo_writer(tmp_path: Path) -> RepoWriter:
    """渡したファイルを持つリポジトリの直下を作る関数を返す。"""

    def _create(files: dict[str, str]) -> Path:
        root = tmp_path / "repo"
        root.mkdir()
        for relative, text in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return root

    return _create


@pytest.fixture
def fake_mdmark(monkeypatch: pytest.MonkeyPatch) -> list[_BundleConfig]:
    """mdmark build の呼び出しを、設定の build.out に HTML を書くものに差し替え、読んだ設定の記録を返す。"""
    configs: list[_BundleConfig] = []

    def _run(config: Path) -> str:
        loaded: _BundleConfig = json.loads(config.read_text(encoding="utf-8"))
        configs.append(loaded)
        (config.parent / loaded["build"]["out"]).write_text("<html></html>", encoding="utf-8")
        return "書き出した: index.html（文書 2 件）"

    monkeypatch.setattr(build_pages, "run_mdmark", _run)
    return configs


def test_main(
    monkeypatch: pytest.MonkeyPatch,
    repo_writer: RepoWriter,
    fake_mdmark: list[_BundleConfig],
) -> None:
    """公開の文書のみをまとめる（正常系）。"""
    # 準備
    root = repo_writer(
        {
            "project-index.yaml": _CONFIG_YAML,
            "docs/guide/guide-a.yaml": _document("guide-a", "public"),
            "docs/guide/guide-b.yaml": _document("guide-b", "public"),
            "docs/guide/guide-c.yaml": _document("guide-c", "internal"),
            "scripts/files.yaml": "files: []\n",
            "_site/old.html": "<html></html>",
        }
    )
    monkeypatch.chdir(root)

    def _convert(_root: Path, source: Source) -> str:
        return f"# {source.id}\n"

    monkeypatch.setattr(build_pages, "convert_source", _convert)
    # 実行
    code = build_pages.main(["--out", "_site"])
    # 検証
    assert code == 0
    assert sorted(path.name for path in (root / "_site").iterdir()) == ["index.html"]
    assert fake_mdmark[0]["build"]["include"] == ["guide-a.md", "guide-b.md"]


def test_main_when_build_fails(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_writer: RepoWriter,
    fake_mdmark: list[_BundleConfig],
) -> None:
    """作れない成果物（正常系）。"""
    # 準備
    root = repo_writer(
        {
            "project-index.yaml": _CONFIG_YAML,
            "docs/guide/guide-a.yaml": _document("guide-a", "public"),
            "docs/guide/guide-b.yaml": _document("guide-b", "public"),
            "docs/guide/guide-c.yaml": _document("guide-c", "internal"),
            "scripts/files.yaml": "files: []\n",
            "_site/index.html": "<html></html>",
        }
    )
    monkeypatch.chdir(root)

    def _fail(_root: Path, source: Source) -> str:
        message = f"{source.path}: 変換のスクリプトが終了コード 1 で失敗しました"
        raise BuildError(message)

    monkeypatch.setattr(build_pages, "convert_source", _fail)
    # 実行
    code = build_pages.main(["--out", "_site"])
    # 検証
    assert code == 1
    assert "変換のスクリプトが終了コード 1 で失敗しました" in capsys.readouterr().err
    assert list((root / "_site").iterdir()) == []
    assert fake_mdmark == []


def test_main_when_no_public(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    repo_writer: RepoWriter,
) -> None:
    """公開の文書が無い（正常系）。"""
    # 準備
    root = repo_writer(
        {
            "project-index.yaml": _CONFIG_YAML,
            "docs/guide/guide-c.yaml": _document("guide-c", "internal"),
        }
    )
    monkeypatch.chdir(root)
    # 実行
    code = build_pages.main(["--out", "_site"])
    # 検証
    assert code == 2
    assert "visibility: public" in capsys.readouterr().err


def test_main_when_config_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """project-index.yaml が無い（正常系）。"""
    # 準備
    monkeypatch.chdir(tmp_path)
    # 実行
    code = build_pages.main(["--out", "_site"])
    # 検証
    assert code == 2
    assert "project-index.yaml" in capsys.readouterr().err


def test_load_converters(tmp_path: Path) -> None:
    """変換のコマンドを引く（正常系）。"""
    # 準備
    (tmp_path / "project-index.yaml").write_text(_CONFIG_YAML, encoding="utf-8")
    # 実行
    result = load_converters(tmp_path)
    # 検証
    assert result == {
        "knowledge-markdown": (
            "uv",
            "run",
            "--frozen",
            "--script",
            "scripts/knowledge_markdown.py",
        )
    }


def test_list_sources(repo_writer: RepoWriter) -> None:
    """変換の行にある文書を読む（正常系）。"""
    # 準備
    root = repo_writer(
        {
            "docs/guide/guide-a.yaml": _document("guide-a", "public"),
            "docs/guide/guide-b.yaml": _document("guide-b", "internal"),
            "scripts/files.yaml": "files: []\n",
        }
    )
    rows: list[DocumentRow] = [
        {
            "id": "guide",
            "paths": ["docs/guide/*.yaml"],
            "schema": "schemas/guide.schema.yaml",
            "converter": "knowledge-markdown",
        },
        {
            "id": "scripts",
            "paths": ["scripts/files.yaml"],
            "schema": "schemas/files.schema.yaml",
            "records": "files",
        },
    ]
    converters = {"knowledge-markdown": ("uv", "run", "scripts/knowledge_markdown.py")}
    # 実行
    result = list_sources(root, rows, converters)
    # 検証
    assert result == [
        Source(
            id="guide-a",
            path=PurePosixPath("docs/guide/guide-a.yaml"),
            public=True,
            items=(("step", "手順", 2),),
            run=("uv", "run", "scripts/knowledge_markdown.py"),
        ),
        Source(
            id="guide-b",
            path=PurePosixPath("docs/guide/guide-b.yaml"),
            public=False,
            items=(("step", "手順", 2),),
            run=("uv", "run", "scripts/knowledge_markdown.py"),
        ),
    ]


def test_list_sources_when_broken(repo_writer: RepoWriter) -> None:
    """読めない文書（異常系）。"""
    # 準備
    root = repo_writer({"docs/guide/guide-a.yaml": "id: guide-a\nitems: [\n"})
    rows: list[DocumentRow] = [
        {"id": "guide", "paths": ["docs/guide/*.yaml"], "converter": "knowledge-markdown"}
    ]
    converters = {"knowledge-markdown": ("uv", "run", "scripts/knowledge_markdown.py")}
    # 実行・検証
    with pytest.raises(BuildError, match=r"docs/guide/guide-a\.yaml"):
        list_sources(root, rows, converters)


def test_convert_source(tmp_path: Path) -> None:
    """標準出力を返す（正常系）。"""
    # 準備
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.yaml").write_text("id: a\nname: 文書\n", encoding="utf-8")
    source = Source(
        id="a",
        path=PurePosixPath("docs/a.yaml"),
        public=True,
        items=(),
        run=(sys.executable, "-c", "import sys; sys.stdout.write(sys.stdin.read())"),
    )
    # 実行
    result = convert_source(tmp_path, source)
    # 検証
    assert result == "id: a\nname: 文書\n"


def test_convert_source_when_failed(tmp_path: Path) -> None:
    """変換が失敗する（異常系）。"""
    # 準備
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    source = Source(
        id="a",
        path=PurePosixPath("docs/a.yaml"),
        public=True,
        items=(),
        run=(sys.executable, "-c", "import sys; sys.stderr.write('broken'); sys.exit(1)"),
    )
    # 実行・検証
    with pytest.raises(BuildError, match=r"(?s)docs/a\.yaml.*終了コード 1.*broken"):
        convert_source(tmp_path, source)


def test_convert_source_when_command_missing(tmp_path: Path) -> None:
    """コマンドが無い（異常系）。"""
    # 準備
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.yaml").write_text("id: a\n", encoding="utf-8")
    source = Source(
        id="a",
        path=PurePosixPath("docs/a.yaml"),
        public=True,
        items=(),
        run=("knowledge-no-such-converter",),
    )
    # 実行・検証
    with pytest.raises(BuildError, match="knowledge-no-such-converter"):
        convert_source(tmp_path, source)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Hello, World!", "hello-world", id="ascii"),
        pytest.param("使い方", "使い方", id="japanese"),
        pytest.param("`uv` で入れる", "uv-で入れる", id="code"),
    ],
)
def test_github_slug(text: str, expected: str) -> None:
    """mdmark の例と同じ ID（正常系）。"""
    # 実行
    result = github_slug(text)
    # 検証
    assert result == expected


def test_item_anchors() -> None:
    """同じ文字の見出しを順に対応づける（正常系）。"""
    # 準備
    markdown = (
        "# 文書\n"
        "\n"
        "## 手順\n"
        "\n"
        "### 手順\n"
        "\n"
        "#123 は Issue の番号\n"
        "\n"
        "```text\n"
        "# 確認\n"
        "```\n"
        "\n"
        "### 確認\n"
        "\n"
        "本文\n"
    )
    items = [("step", "手順", 3), ("check", "確認", 3)]
    # 実行
    result = item_anchors(markdown, items)
    # 検証
    assert result == {"step": "手順-1", "check": "確認"}


def test_item_anchors_when_longer_fence() -> None:
    """長い囲み内の見出し行は対応づけない（正常系）。"""
    # 準備
    markdown = "# 文書\n\n````markdown\n```\n## 手順\n````\n\n## 手順\n\n## 確認\n"
    items = [("step", "手順", 2), ("check", "確認", 2)]
    # 実行
    result = item_anchors(markdown, items)
    # 検証
    assert result == {"step": "手順", "check": "確認"}


def test_rewrite_references() -> None:
    """公開の文書と公開しない文書への参照（正常系）。"""
    # 準備
    public = Source(
        id="pub",
        path=PurePosixPath("docs/guide/pub.yaml"),
        public=True,
        items=(("step", "手順", 2),),
        run=(),
    )
    internal = Source(
        id="int",
        path=PurePosixPath("docs/rule/int.yaml"),
        public=False,
        items=(("step", "手順", 2),),
        run=(),
    )
    markdown = "[a](id:pub) [b](id:pub#step) [c](id:pub#overview) [d](id:int#step)"
    # 実行
    result = rewrite_references(
        markdown, public, {"pub": public, "int": internal}, {"pub": {"step": "手順"}}, {}
    )
    # 検証
    assert result == (
        "[a](./pub.md) [b](./pub.md#手順) [c](./pub.md) "
        "[d](https://github.com/shuhei1101/knowledge/blob/develop/docs/rule/int.yaml)"
    )


def test_rewrite_references_when_unknown() -> None:
    """参照先が無い（異常系）。"""
    # 準備
    public = Source(
        id="pub",
        path=PurePosixPath("docs/guide/pub.yaml"),
        public=True,
        items=(),
        run=(),
    )
    # 実行・検証
    with pytest.raises(BuildError, match=r"docs/guide/pub\.yaml.*missing"):
        rewrite_references("[x](id:missing)", public, {"pub": public}, {"pub": {}}, {})


def test_rewrite_references_when_foreign() -> None:
    """別の配信元の文書への参照（正常系）。"""
    # 準備
    public = _public_source("pub")
    foreign = {"dev-docs/a": "https://example.com/a.yaml"}
    # 実行
    result = rewrite_references(
        "[a](id:dev-docs/a) [b](id:dev-docs/a#step)", public, {"pub": public}, {"pub": {}}, foreign
    )
    # 検証
    assert result == "[a](https://example.com/a.yaml) [b](https://example.com/a.yaml)"


def test_develop_url() -> None:
    """日本語のパスをエンコードする（正常系）。"""
    # 準備
    path = PurePosixPath("docs/guide/導入/a.yaml")
    # 実行
    result = develop_url("knowledge", path)
    # 検証
    assert result == (
        "https://github.com/shuhei1101/knowledge/blob/develop/docs/guide/%E5%B0%8E%E5%85%A5/a.yaml"
    )


def test_fetch_source_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """日本語のパスを含むファイル一覧を取得する（正常系）。"""
    # 準備
    remotes = tmp_path / "remotes"
    _commit_files(remotes / "voice-paste", ["docs/guide/導入/a.yaml", "README.md"])
    _replace_github(monkeypatch, remotes)
    # 実行
    result = fetch_source_files("voice-input", tmp_path)
    # 検証
    assert result == [PurePosixPath("docs/guide/導入/a.yaml")]


def test_fetch_source_files_when_failed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """リポジトリが無い（異常系）。"""
    # 準備
    _replace_github(monkeypatch, tmp_path / "remotes")
    # 実行・検証
    with pytest.raises(BuildError, match=r"(?s)dev-docs: .*終了コード 128.*fatal:"):
        fetch_source_files("dev-docs", tmp_path)


def test_fetch_source_files_when_timeout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """時間内に終わらない（異常系）。"""
    # 準備
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    git = bin_dir / "git"
    git.write_text("#!/bin/sh\nexec sleep 5\n", encoding="utf-8")
    git.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir), prepend=":")
    monkeypatch.setattr(build_pages, "FETCH_LIMIT_SEC", 0.1)
    # 実行・検証
    with pytest.raises(BuildError, match=r"dev-docs: .*0\.1 秒"):
        fetch_source_files("dev-docs", tmp_path)


def test_fetch_source_files_when_git_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """git が無い（異常系）。"""
    # 準備
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    monkeypatch.setenv("PATH", str(bin_dir))
    # 実行・検証
    with pytest.raises(BuildError, match="git が PATH にありません"):
        fetch_source_files("dev-docs", tmp_path)


@pytest.mark.parametrize(
    ("doc_id", "expected"),
    [
        pytest.param("a", [PurePosixPath("docs/guide/導入/a.yaml")], id="yaml"),
        pytest.param("IF-1", [PurePosixPath("docs/interface/IF-1.py.yaml")], id="lang"),
        pytest.param("none", [], id="missing"),
        pytest.param("", [], id="empty"),
    ],
)
def test_list_document_paths(doc_id: str, expected: list[PurePosixPath]) -> None:
    """ID と拡張子で照合する（正常系）。"""
    # 準備
    files = [
        PurePosixPath("docs/guide/導入/a.yaml"),
        PurePosixPath("docs/interface/IF-1.py.yaml"),
        PurePosixPath("docs/interface/IF-10.yaml"),
        PurePosixPath("docs/IF-1.md"),
    ]
    # 実行
    result = list_document_paths(files, doc_id)
    # 検証
    assert result == expected


def test_resolve_foreign_references(monkeypatch: pytest.MonkeyPatch) -> None:
    """配信元ごとに 1 回取得して URL にする（正常系）。"""
    # 準備
    calls: list[str] = []

    def _fetch(source_id: str, workdir: Path) -> list[PurePosixPath]:
        calls.append(source_id)
        return [
            PurePosixPath("docs/導入/a.yaml"),
            PurePosixPath("docs/b.yaml"),
            PurePosixPath("docs/IF-1.py.yaml"),
        ]

    monkeypatch.setattr(build_pages, "fetch_source_files", _fetch)
    markdowns = {
        "x": "[a](id:dev-docs/a) [b](id:dev-docs/b#step) [pub](id:pub)",
        "y": "[a](id:dev-docs/a) [i](id:voice-input/IF-1)",
    }
    # 実行
    result = resolve_foreign_references([_public_source("x"), _public_source("y")], markdowns)
    # 検証
    assert result == {
        "dev-docs/a": "https://github.com/shuhei1101/dev-docs/blob/develop/docs/%E5%B0%8E%E5%85%A5/a.yaml",
        "dev-docs/b": "https://github.com/shuhei1101/dev-docs/blob/develop/docs/b.yaml",
        "voice-input/IF-1": "https://github.com/shuhei1101/voice-paste/blob/develop/docs/IF-1.py.yaml",
    }
    assert calls == ["dev-docs", "voice-input"]


def test_resolve_foreign_references_when_unknown_source(monkeypatch: pytest.MonkeyPatch) -> None:
    """一覧に無い配信元（異常系）。"""

    # 準備
    def _fetch(source_id: str, workdir: Path) -> list[PurePosixPath]:
        pytest.fail("ファイル一覧を取得しました")

    monkeypatch.setattr(build_pages, "fetch_source_files", _fetch)
    # 実行・検証
    with pytest.raises(BuildError, match=r"docs/guide/x\.yaml: .*一覧にありません.*dev-doc/a"):
        resolve_foreign_references([_public_source("x")], {"x": "[a](id:dev-doc/a)"})


@pytest.mark.parametrize(
    ("markdown", "message"),
    [
        pytest.param("[a](id:dev-docs/none)", r"dev-docs/none（0 件）", id="missing"),
        pytest.param("[a](id:dev-docs/dup)", r"dev-docs/dup（2 件）", id="duplicated"),
    ],
)
def test_resolve_foreign_references_when_not_single(
    monkeypatch: pytest.MonkeyPatch, markdown: str, message: str
) -> None:
    """文書を 1 件に特定できない（異常系）。"""

    # 準備
    def _fetch(source_id: str, workdir: Path) -> list[PurePosixPath]:
        return [PurePosixPath("docs/x/dup.yaml"), PurePosixPath("docs/y/dup.yaml")]

    monkeypatch.setattr(build_pages, "fetch_source_files", _fetch)
    # 実行・検証
    with pytest.raises(BuildError, match=rf"docs/guide/x\.yaml: .*{message}"):
        resolve_foreign_references([_public_source("x")], {"x": markdown})


def test_write_bundle_config(tmp_path: Path) -> None:
    """並びどおりの設定（正常系）。"""
    # 実行
    path = write_bundle_config(tmp_path, ["b.md", "a.md"])
    # 検証
    config = json.loads(path.read_text(encoding="utf-8"))
    assert config["build"]["include"] == ["b.md", "a.md"]
    assert config["build"]["entry"] == "b.md"
    assert config["build"]["out"] == "index.html"
    assert "version" not in config


def test_run_mdmark_when_failed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """build が失敗する（異常系）。"""
    # 準備
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    npx = bin_dir / "npx"
    npx.write_text(
        f"#!{sys.executable}\nimport sys\nsys.stderr.write('broken')\nsys.exit(1)\n",
        encoding="utf-8",
    )
    npx.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    config = tmp_path / "work" / "mdmark.config.yaml"
    config.parent.mkdir()
    config.write_text("{}", encoding="utf-8")
    # 実行・検証
    with pytest.raises(BuildError, match=r"(?s)終了コード 1.*broken"):
        run_mdmark(config)


def test_run_mdmark_when_npx_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """npx が無い（異常系）。"""
    # 準備
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    config = tmp_path / "work" / "mdmark.config.yaml"
    config.parent.mkdir()
    config.write_text("{}", encoding="utf-8")
    # 実行・検証
    with pytest.raises(BuildError, match="npx"):
        run_mdmark(config)
