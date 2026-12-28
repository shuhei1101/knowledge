"""workflow の結合テストで共通に使用する fixture。検証用のブランチを push し、gh で workflow を起動して結果を取得する。"""

import json
import re
import time
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from _process import Deadline, LimitExceededError, run_command, start_deadline
from _settings import load_limits

if TYPE_CHECKING:
    import subprocess

# リポジトリの直下
REPO_ROOT = Path(__file__).resolve().parents[3]

# 待つ上限の設定のキー。git・gh の操作 1 回・起動した実行を API で参照できるまで・実行の完了
_COMMAND_LIMIT_KEY = "timeouts.tests.github_command.limit_sec"
_VISIBLE_LIMIT_KEY = "timeouts.tests.workflow_visible.limit_sec"
_RUN_LIMIT_KEY = "timeouts.tests.workflow_run.limit_sec"
_LIMITS = load_limits([_COMMAND_LIMIT_KEY, _VISIBLE_LIMIT_KEY, _RUN_LIMIT_KEY])

# 起動した実行を API で参照できるかを確認する間隔の秒数。テスト実行方法の run_runner と同じ値
_VISIBLE_INTERVAL_SEC = 1

# gh run watch が実行の状態を参照する間隔と、参照に失敗した際に待ち直すまでの秒数。
# GitHub REST API の上限（1 時間 5000 回）を全リポジトリで共有するため、完了を待つ間隔の下限にした 30 秒を使用する。
# 1 回の参照で 3 回呼ぶ（GH_DEBUG=api で実測）ため、1 つの待ちは 1 時間に 3600 ÷ 30 × 3 = 360 回になり、
# runner の層を回す workflow を持つ 7 つのリポジトリが 1 つずつ同時に待っても 2520 回で、
# 安全率 20% を引いた 4000 回に収まる
_POLL_SEC = 30

# gh workflow run が出力する、実行の URL
_RUN_URL = re.compile(r"https://\S+/actions/runs/(\d+)")

# 検証用のブランチを push する前に、worktree へ適用する変更
type Mutation = Callable[[Path], None]


def _run(
    args: list[str], cwd: Path, *, deadline: Deadline | None = None, check: bool = True
) -> subprocess.CompletedProcess[str]:
    """コマンドを起動して終わるまで待つ。check が真なら、0 以外で終われば例外を送出する。"""
    # 期限を省いた場合は、git・gh の操作 1 回の上限で待つ
    result = run_command(
        args,
        deadline=deadline or start_deadline(_LIMITS[_COMMAND_LIMIT_KEY]),
        subject=f"{' '.join(args)} が",
        cwd=cwd,
    )
    if check:
        result.check_returncode()
    return result


@pytest.fixture
def branch_factory(
    request: pytest.FixtureRequest, tmp_path: Path
) -> Iterator[Callable[[Mutation | None], str]]:
    """今の HEAD から検証用のブランチを作って push する関数を返却し、テストの後にブランチと worktree を削除する。"""
    created: list[tuple[str, Path]] = []

    def _create(mutation: Mutation | None = None) -> str:
        # テストの関数名と時刻を含め、同時に回したテストと重ならない名前にする
        stamp = time.strftime("%Y%m%d%H%M%S")
        branch = f"test-workflow/{request.node.name}-{stamp}-{len(created)}"
        worktree = tmp_path / f"worktree-{len(created)}"
        _run(["git", "worktree", "add", "--detach", str(worktree), "HEAD"], REPO_ROOT)
        created.append((branch, worktree))
        # 変更を適用するフローのみ、変更を commit してから push する
        if mutation is not None:
            mutation(worktree)
            _run(["git", "add", "--all"], worktree)
            _run(
                ["git", "commit", "--message", f"test: {request.node.name} を検証する変更"],
                worktree,
            )
        _run(["git", "push", "origin", f"HEAD:refs/heads/{branch}"], worktree)
        return branch

    yield _create
    # テストが失敗しても、作った順の逆にブランチと worktree を削除する
    for branch, worktree in reversed(created):
        _run(["git", "push", "origin", "--delete", branch], REPO_ROOT, check=False)
        _run(["git", "worktree", "remove", "--force", str(worktree)], REPO_ROOT, check=False)


def _dispatch(workflow: str, branch: str, inputs: Mapping[str, str]) -> str:
    """workflow を workflow_dispatch で起動し、出力にある URL の末尾から実行の ID を返却する。"""
    fields = [arg for name, value in inputs.items() for arg in ("-f", f"{name}={value}")]
    result = _run(["gh", "workflow", "run", workflow, "--ref", branch, *fields], REPO_ROOT)
    match = _RUN_URL.search(result.stdout + result.stderr)
    assert match is not None, (
        f"gh workflow run の出力に実行の URL がありません: {result.stdout}{result.stderr}"
    )
    return match[1]


def _wait_visible(run_id: str) -> None:
    """起動直後の実行を API で参照できるまで待ち、上限までに参照できなければテストを失敗にする。"""
    deadline = start_deadline(_LIMITS[_VISIBLE_LIMIT_KEY])
    while True:
        result = _run(
            [
                "gh",
                "api",
                f"repos/{{owner}}/{{repo}}/actions/runs/{run_id}?exclude_pull_requests=true",
            ],
            REPO_ROOT,
            check=False,
        )
        # 参照できた: gh run watch を呼べる
        if result.returncode == 0:
            return
        # 上限を過ぎた: 失敗で終える
        if time.monotonic() >= deadline.ends_at:
            subject = f"実行 {run_id} の参照が"
            raise LimitExceededError(subject, deadline.limit)
        # まだ参照できない: 間隔を空けてもう一度試す
        time.sleep(_VISIBLE_INTERVAL_SEC)


def _watch(run_id: str) -> tuple[str, dict[str, str]]:
    """実行が終わるまで待ち、実行の結論と step 名ごとの結論を返却する。"""
    deadline = start_deadline(_LIMITS[_RUN_LIMIT_KEY])
    while True:
        # 異常系のフローは 0 以外で終わるため、終了コードでは失敗にせず、結論で確認する
        _run(
            ["gh", "run", "watch", run_id, "--exit-status", "--interval", str(_POLL_SEC)],
            REPO_ROOT,
            deadline=deadline,
            check=False,
        )
        result = _run(
            ["gh", "run", "view", run_id, "--json", "status,conclusion,jobs"],
            REPO_ROOT,
            check=False,
        )
        # 参照できて終わっていた: 結論と step を返却する
        if result.returncode == 0:
            data = json.loads(result.stdout)
            if data["status"] == "completed":
                break
        # gh run watch が実行の終わる前に戻ったか、GitHub の API が一時的に失敗した: 上限まで待ち直す
        # 上限を過ぎた場合は、次の gh run watch が起動せずに時間切れになる
        time.sleep(_POLL_SEC)
    steps = {
        str(step["name"]): str(step["conclusion"]) for job in data["jobs"] for step in job["steps"]
    }
    return str(data["conclusion"]), steps


@pytest.fixture
def workflow_runner() -> Callable[[str, str, Mapping[str, str]], tuple[str, str, dict[str, str]]]:
    """workflow を起動して終わるまで待ち、実行の ID・結論・step ごとの結論を返却する関数を返却する。"""

    def _start(
        workflow: str, branch: str, inputs: Mapping[str, str]
    ) -> tuple[str, str, dict[str, str]]:
        run_id = _dispatch(workflow, branch, inputs)
        _wait_visible(run_id)
        conclusion, steps = _watch(run_id)
        return run_id, conclusion, steps

    return _start


@pytest.fixture
def artifact_reader(tmp_path: Path) -> Callable[[str, str, str], str]:
    """実行の成果物を一時フォルダへ取得し、中にあるファイルの本文を返却する関数を返却する。"""

    def _read(run_id: str, artifact: str, file_name: str) -> str:
        destination = tmp_path / f"artifact-{run_id}"
        _run(["gh", "run", "download", run_id, "-n", artifact, "-D", str(destination)], REPO_ROOT)
        return (destination / file_name).read_text(encoding="utf-8")

    return _read


@pytest.fixture
def run_log_reader() -> Callable[[str], str]:
    """実行にある全ての step のログ（`gh run view --log` の出力）を返却する関数を返却する。"""

    def _read(run_id: str) -> str:
        return _run(["gh", "run", "view", run_id, "--log"], REPO_ROOT).stdout

    return _read
