"""scripts/ の結合テストで共通に使う fixture。入口のスクリプトを子プロセスとして起動する。"""

import os
import subprocess
import textwrap
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

# リポジトリ直下と、入口スクリプトの置き場所
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = REPO_ROOT / "scripts"

# 子プロセスを待つ上限の秒数。スクリプトが持つ処理時間の上限（20 秒）に、起動と lint CLI の起動（WSL の /mnt/c で 1 回 50 秒前後）の時間を加えた値
_WAIT_SEC = 120

# リポジトリの拡張したメタスキーマ
META_SCHEMA = (Path(__file__).resolve().parents[3] / "schemas/meta.schema.yaml").read_text(
    encoding="utf-8"
)

# 規約文書のスキーマが $ref で指す共通スキーマ
COMMON_SCHEMA = textwrap.dedent(
    """\
    $schema: https://json-schema.org/draft/2020-12/schema
    title: 共通
    $defs:
      metadata:
        type: object
        required:
          - id
          - kind
          - name
          - description
        properties:
          id:
            type: string
          kind:
            type: string
          name:
            type: string
          description:
            type: string
          items:
            type: array
    """
)

# 規約文書のスキーマ
RULE_SCHEMA = textwrap.dedent(
    """\
    $schema: https://json-schema.org/draft/2020-12/schema
    title: 規約
    allOf:
      - $ref: knowledge-common.schema.yaml#/$defs/metadata
    properties:
      kind:
        const: rule
    """
)

# 規約文書を docs/rule/ から引き、文書の違反検査も当てる project-index.yaml
CONFIG_YAML = textwrap.dedent(
    """\
    version: "3"
    name: knowledge
    validators:
      - id: knowledge-checks
        run: [uv, run, --frozen, --script, scripts/knowledge_checks.py]
        on: [write]
    documents:
      - id: rule
        paths:
          - docs/rule/*.yaml
        schema: schemas/rule.schema.yaml
        validators:
          - knowledge-checks
    """
)


@dataclass(frozen=True)
class Completed:
    """子プロセスの結果。"""

    exit_code: int
    stdout: str
    stderr: str
    elapsed_sec: float


type RunScript = Callable[..., Completed]
type RepoFactory = Callable[[Mapping[str, str]], Path]
type ReplaceGithub = Callable[[Mapping[str, Sequence[str]]], None]
type TagRepository = Callable[[Path, str], None]


def _run(command: Sequence[str], cwd: Path, stdin: str, path: str) -> Completed:
    """コマンドを子プロセスで起動し、終了を待って結果を返す。"""
    env = {**os.environ, "PATH": path}
    started = time.monotonic()
    result = subprocess.run(  # noqa: S603 - 引数は配列で渡し、シェルを通さない
        command,
        cwd=cwd,
        input=stdin.encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=_WAIT_SEC,
        check=False,
    )
    return Completed(
        exit_code=result.returncode,
        stdout=result.stdout.decode("utf-8"),
        stderr=result.stderr.decode("utf-8"),
        elapsed_sec=time.monotonic() - started,
    )


@pytest.fixture(scope="session")
def uv_cache_dir() -> str:
    """実行した人の uv キャッシュの場所を、XDG_CACHE_HOME を差し替える前に uv から取得する。"""
    result = subprocess.run(
        ["uv", "cache", "dir"],  # noqa: S607 - uv は PATH から起動する
        capture_output=True,
        encoding="utf-8",
        timeout=_WAIT_SEC,
        check=True,
    )
    return result.stdout.strip()


@pytest.fixture(autouse=True)
def _isolate_cache_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, uv_cache_dir: str) -> None:
    """子プロセスの XDG_CACHE_HOME を一時フォルダにし、実行した人の索引キャッシュを作らない。"""
    # uv も XDG_CACHE_HOME の下をキャッシュに使用するため、uv キャッシュの場所は元のまま固定する
    monkeypatch.setenv("UV_CACHE_DIR", uv_cache_dir)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))


@pytest.fixture
def run_script() -> RunScript:
    """入口のスクリプトを project-index・CI と同じ `uv run --frozen --script` で起動する関数を返す。"""

    def _start(
        name: str,
        cwd: Path,
        stdin: str = "",
        *,
        args: Sequence[str] = (),
        path_prefix: Path | None = None,
        script_dir: Path = SCRIPTS,
        path: str | None = None,
    ) -> Completed:
        # path を指定した場合は、子プロセスの PATH をその値のみにする
        if path is None:
            path = os.environ.get("PATH", "")
        # 差し替えのコマンドを置いたフォルダは PATH の先頭に置く
        if path_prefix is not None:
            path = os.pathsep.join([str(path_prefix), path])
        command = ["uv", "run", "--frozen", "--script", str(script_dir / f"{name}.py"), *args]
        return _run(command, cwd, stdin, path)

    return _start


@pytest.fixture
def repo_factory(tmp_path: Path) -> RepoFactory:
    """schemas/ と project-index.yaml と、渡した文書を持つリポジトリの直下を作る関数を返す。"""

    def _create(files: Mapping[str, str]) -> Path:
        root = tmp_path / "repo"
        (root / "schemas").mkdir(parents=True)
        (root / "docs").mkdir()
        (root / "schemas" / "knowledge-common.schema.yaml").write_text(
            COMMON_SCHEMA, encoding="utf-8"
        )
        (root / "schemas" / "rule.schema.yaml").write_text(RULE_SCHEMA, encoding="utf-8")
        (root / "schemas" / "meta.schema.yaml").write_text(META_SCHEMA, encoding="utf-8")
        (root / "project-index.yaml").write_text(CONFIG_YAML, encoding="utf-8")
        # 渡したファイルで既定のファイルを上書きできる
        for relative, text in files.items():
            file = root / relative
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")
        return root

    return _create


def _commit_all(repository: Path) -> None:
    """フォルダの全てのファイルを develop に持つ git のリポジトリを作る。"""
    author = ["-c", "user.name=test", "-c", "user.email=test@example.com"]
    for args in (
        ["init", "--quiet", "--initial-branch", "develop"],
        ["add", "."],
        [*author, "commit", "--quiet", "--message", "test"],
    ):
        subprocess.run(["git", "-C", str(repository), *args], timeout=_WAIT_SEC, check=True)  # noqa: S603, S607 - テストで決めた引数のみを渡す


def _commit_files(repository: Path, paths: Sequence[str]) -> None:
    """渡したパスの空のファイルを develop に持つ git のリポジトリを作る。"""
    for path in paths:
        file = repository / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    _commit_all(repository)


@pytest.fixture
def tag_repository() -> TagRepository:
    """フォルダの今の内容をコミットし、タグを付ける関数を返す。"""

    def _tag(root: Path, tag: str) -> None:
        _commit_all(root)
        subprocess.run(["git", "-C", str(root), "tag", tag], timeout=_WAIT_SEC, check=True)  # noqa: S603, S607 - テストで決めた引数のみを渡す

    return _tag


@pytest.fixture
def replace_github(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ReplaceGithub:
    """GitHub への git の接続先を、渡したリポジトリのみを持つ一時フォルダへ差し替える関数を返す。"""

    def _replace(repositories: Mapping[str, Sequence[str]]) -> None:
        remotes = tmp_path / "remotes"
        for name, paths in repositories.items():
            _commit_files(remotes / name, paths)
        monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
        monkeypatch.setenv("GIT_CONFIG_KEY_0", f"url.file://{remotes}/.insteadOf")
        monkeypatch.setenv("GIT_CONFIG_VALUE_0", "https://github.com/shuhei1101/")
        # npx が取得する mdmark は元の接続先のままにする（git は長く一致する指定を優先する）
        mdmark = "https://github.com/shuhei1101/mdmark"
        monkeypatch.setenv("GIT_CONFIG_KEY_1", f"url.{mdmark}.insteadOf")
        monkeypatch.setenv("GIT_CONFIG_VALUE_1", mdmark)

    return _replace
