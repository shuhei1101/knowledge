"""scripts/ の結合テストで共通に使う fixture。入口のスクリプトを子プロセスとして起動する。"""

import json
import os
import shlex
import textwrap
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

from _process import run_command, start_deadline
from _settings import CONFIG_ENV, load_limits

# リポジトリ直下と、入口スクリプトの置き場所
REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = REPO_ROOT / "scripts"

# 起動したスクリプト・uv を待つ上限
_SCRIPT_LIMIT_KEY = "timeouts.tests.script.limit_sec"
_SCRIPT_LIMIT = load_limits([_SCRIPT_LIMIT_KEY])[_SCRIPT_LIMIT_KEY]

# プロセスが無くなるまで待つ上限と、確認する間隔の秒数
_GONE_SEC = 10
_POLL_SEC = 0.05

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


@dataclass(frozen=True)
class HangingNpx:
    """終わらない子プロセスを起動して待つ npx。"""

    # PATH の先頭に配置するフォルダ
    bin_dir: Path
    # 起動した子プロセスの ID を記載するファイル
    pid_file: Path

    def is_child_gone(self) -> bool:
        """起動した子プロセスが無くなるまで待ち、無くなったかを返却する。"""
        pid = int(self.pid_file.read_text(encoding="utf-8"))
        end = time.monotonic() + _GONE_SEC
        while _is_alive(pid) and time.monotonic() < end:
            time.sleep(_POLL_SEC)
        return not _is_alive(pid)


type RunScript = Callable[..., Completed]
type SetLimit = Callable[[str, float], Path]
type RepoFactory = Callable[[Mapping[str, str]], Path]
type ReplaceGithub = Callable[[Mapping[str, Sequence[str]]], None]
type TagRepository = Callable[[Path, str], None]


def _is_alive(pid: int) -> bool:
    """プロセスがあるかを返却する。"""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _run(command: Sequence[str], cwd: Path, stdin: str, path: str) -> Completed:
    """コマンドを子プロセスで起動し、終了を待って結果を返す。"""
    env = {**os.environ, "PATH": path}
    started = time.monotonic()
    result = run_command(
        command,
        deadline=start_deadline(_SCRIPT_LIMIT),
        subject=f"{' '.join(command)} が",
        cwd=cwd,
        stdin=stdin,
        env=env,
    )
    return Completed(
        exit_code=result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
        elapsed_sec=time.monotonic() - started,
    )


@pytest.fixture(scope="session")
def uv_cache_dir() -> str:
    """実行した人の uv キャッシュの場所を、XDG_CACHE_HOME を差し替える前に uv から取得する。"""
    result = run_command(
        ["uv", "cache", "dir"], deadline=start_deadline(_SCRIPT_LIMIT), subject="uv cache dir が"
    )
    result.check_returncode()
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
        result = run_command(
            ["git", "-C", str(repository), *args],
            deadline=start_deadline(_SCRIPT_LIMIT),
            subject=f"git {' '.join(args)} が",
        )
        result.check_returncode()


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
        result = run_command(
            ["git", "-C", str(root), "tag", tag],
            deadline=start_deadline(_SCRIPT_LIMIT),
            subject="git tag が",
        )
        result.check_returncode()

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


@pytest.fixture
def set_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SetLimit:
    """上限 1 つを上書きする設定ファイルを KNOWLEDGE_CONFIG で指定し、そのパスを返却する関数を返却する。"""

    def _set(key: str, sec: float) -> Path:
        # . でつないだキーを入れ子のマッピングに変換する（JSON は YAML として読み込める）
        data: object = sec
        for part in reversed(key.split(".")):
            data = {part: data}
        path = tmp_path / "limits.yaml"
        path.write_text(json.dumps(data), encoding="utf-8")
        monkeypatch.setenv(CONFIG_ENV, str(path))
        return path

    return _set


@pytest.fixture
def hanging_npx(tmp_path: Path) -> HangingNpx:
    """終わらない子プロセスを起動して待つ npx を配置する。"""
    bin_dir = tmp_path / "hanging-bin"
    bin_dir.mkdir()
    pid_file = tmp_path / "npx-child.pid"
    npx = bin_dir / "npx"
    npx.write_text(
        f"#!/bin/sh\nsleep 300 &\necho $! > {shlex.quote(str(pid_file))}\nwait\n", encoding="utf-8"
    )
    npx.chmod(0o755)
    return HangingNpx(bin_dir=bin_dir, pid_file=pid_file)
