"""テスト実行のワークフロー（.github/workflows/test.yml）を対象にした結合テスト。本物の GitHub Actions で起動して確認する。"""

import re
from collections.abc import Callable, Mapping
from pathlib import Path

# 起動する workflow のファイル名
WORKFLOW = "test.yml"

# ログを上げる成果物の名前と、その中のファイル名
ARTIFACT = "test-log"
LOG_FILE = "test.log"

# workflow ファイルにある step の名前。GitHub が追加する step（Set up job 等）は確認しない
STEPS = (
    "ブランチを取得する",
    "uv を入れる",
    "Python のキャッシュを復元する",
    "Node を入れる",
    "lint 道具のキャッシュを復元する",
    "lint 道具を入れる",
    "mdmark 参照先の commit を取得する",
    "mdmark のキャッシュを復元する",
    "層のテストを回す",
    "ログを成果物に上げる",
)

# step「mdmark 参照先の commit を取得する」がログに出す参照先の commit と、step「mdmark のキャッシュを復元する」が復元した際に出す行
_MDMARK_REF_STEP = "mdmark 参照先の commit を取得する"
_MDMARK_CACHE_STEP = "mdmark のキャッシュを復元する"
_MDMARK_SHA = re.compile(r"^sha=([0-9a-f]{40})$")
_MDMARK_RESTORED = "Cache restored from key: mdmark-npx-"

# step「Python のキャッシュを復元する」が uv が入れた Python を復元した際に出す行
_PYTHON_CACHE_STEP = "Python のキャッシュを復元する"
_PYTHON_RESTORED = "Cache restored from key: uv-python-"

# pytest が最終行に出す集計
_SUMMARY = re.compile(r"^=+ .*\d+ (passed|failed).* in [\d.]+s .*=+$", re.MULTILINE)

# pytest がファイルごとに出す結果の行（パスと、テストごとの結果の文字）
_FILE_RESULT = re.compile(r"^(tests/\S+\.py) [.FEsxX]+", re.MULTILINE)

# 検証用のブランチを push する前に、worktree へ適用する変更
type Mutation = Callable[[Path], None]

# 検証用のブランチを作る関数（branch_factory の fixture）
type BranchFactory = Callable[[Mutation | None], str]

# workflow を起動して、実行の ID・結論・step ごとの結論を返却する関数（workflow_runner の fixture）
type WorkflowRunner = Callable[[str, str, Mapping[str, str]], tuple[str, str, dict[str, str]]]

# 成果物内のファイルの本文を返却する関数（artifact_reader の fixture）
type ArtifactReader = Callable[[str, str, str], str]

# 実行にある全ての step のログを返却する関数（run_log_reader の fixture）
type RunLogReader = Callable[[str], str]


def _assert_steps(steps: Mapping[str, str], expected: Mapping[str, str]) -> None:
    """図の step が期待した結論で通り、図に無い step が skipped かを確認する。"""
    for name in STEPS:
        assert steps.get(name) == expected.get(name, "skipped"), name


def _step_lines(log: str, step: str) -> list[str]:
    """`gh run view --log` の出力（ジョブ・step・時刻つきの行）から、step の行にある本文を返却する。"""
    lines: list[str] = []
    for line in log.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3 and parts[1] == step:
            # 本文の前にある時刻（ISO 8601 と空白）を除く
            lines.append(parts[2].split(" ", 1)[-1])
    return lines


def _mdmark_sha(log: str) -> str:
    """step「mdmark 参照先の commit を取得する」がログに出した参照先の commit の SHA を返却する。"""
    for line in _step_lines(log, _MDMARK_REF_STEP):
        match = _MDMARK_SHA.match(line)
        if match is not None:
            return match[1]
    msg = f"step「{_MDMARK_REF_STEP}」のログに sha= の行がありません"
    raise AssertionError(msg)


def _write_failing_test(path: Path) -> None:
    """必ず失敗するテストを 1 件持つファイルを作る。"""
    path.write_text(
        '"""検証用に必ず失敗するテスト。"""\n\n\n'
        "def test_always_fail() -> None:\n"
        '    """必ず失敗する。"""\n'
        "    assert False\n",
        encoding="utf-8",
    )


def _add_failing_test(worktree: Path) -> None:
    """tests/unit/ に必ず失敗するテストを 1 件追加する。"""
    _write_failing_test(worktree / "tests/unit/test_always_fail.py")


def _change_lint_lock_hash(worktree: Path) -> None:
    """scripts/lint/package-lock.json の末尾に改行を追加し、依存の解決を変えずにキャッシュのキーのみを変える。"""
    lock = worktree / "scripts/lint/package-lock.json"
    lock.write_text(lock.read_text(encoding="utf-8") + "\n", encoding="utf-8")


def _add_failing_integration_test(worktree: Path) -> None:
    """tests/integration/scripts/ に必ず失敗するテストを 1 件追加し、lint 道具のキャッシュのキーを変える。"""
    _write_failing_test(worktree / "tests/integration/scripts/test_always_fail.py")
    _change_lint_lock_hash(worktree)


def _remove_lint_lock(worktree: Path) -> None:
    """scripts/lint/package-lock.json を削除し、npm ci を失敗させる。"""
    (worktree / "scripts/lint/package-lock.json").unlink()


def test_normal(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """層の全件が成功し、ログを成果物に上げて成功で終わる（正常系）。"""
    # 準備
    branch = branch_factory(None)

    # 実行
    run_id, conclusion, steps = workflow_runner(WORKFLOW, branch, {"layer": "unit"})

    # 検証
    assert conclusion == "success"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "層のテストを回す": "success",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert _SUMMARY.search(log) is not None


def test_normal_when_integration(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """lint 道具のキャッシュを復元できず、lint 道具を入れてから結合テストの層を全件回し、成功で終わる（正常系）。"""
    # 準備
    branch = branch_factory(_change_lint_lock_hash)

    # 実行
    run_id, conclusion, steps = workflow_runner(WORKFLOW, branch, {"layer": "integration"})

    # 検証
    assert conclusion == "success"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "Node を入れる": "success",
            "lint 道具のキャッシュを復元する": "success",
            "lint 道具を入れる": "success",
            "mdmark 参照先の commit を取得する": "success",
            "mdmark のキャッシュを復元する": "success",
            "層のテストを回す": "success",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert _SUMMARY.search(log) is not None


def test_normal_when_cache_restored(
    branch_factory: BranchFactory,
    workflow_runner: WorkflowRunner,
    artifact_reader: ArtifactReader,
    run_log_reader: RunLogReader,
) -> None:
    """前の実行が保存した lint 道具・mdmark・uv が入れた Python のキャッシュを復元し、lint 道具を入れずに結合テストの層を全件回して成功で終わる（正常系）。"""
    # 準備: 同じブランチで、1 回目の実行がキャッシュを保存する
    branch = branch_factory(_change_lint_lock_hash)
    first_id, first, _ = workflow_runner(WORKFLOW, branch, {"layer": "integration"})
    assert first == "success"

    # 実行
    run_id, conclusion, steps = workflow_runner(WORKFLOW, branch, {"layer": "integration"})

    # 検証
    assert conclusion == "success"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "Node を入れる": "success",
            "lint 道具のキャッシュを復元する": "success",
            "mdmark 参照先の commit を取得する": "success",
            "mdmark のキャッシュを復元する": "success",
            "層のテストを回す": "success",
            "ログを成果物に上げる": "success",
        },
    )
    # 前提: 2 回の実行の間に mdmark の参照先が進んでいない（進んだ場合はキーが変わり、復元しないのが正しい）
    run_log = run_log_reader(run_id)
    first_sha = _mdmark_sha(run_log_reader(first_id))
    assert _mdmark_sha(run_log) == first_sha, (
        "前提を満たしません: 1 回目と 2 回目の実行の間に mdmark の参照先が進みました。テストを回し直してください"
    )
    assert any(
        line.startswith(_MDMARK_RESTORED) for line in _step_lines(run_log, _MDMARK_CACHE_STEP)
    )
    assert any(
        line.startswith(_PYTHON_RESTORED) for line in _step_lines(run_log, _PYTHON_CACHE_STEP)
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert _SUMMARY.search(log) is not None


def test_normal_when_paths_specified(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """指定した 2 つの結合テストのファイルのみを回し、ログを成果物に上げて成功で終わる（正常系）。"""
    # 準備
    branch = branch_factory(_add_failing_integration_test)

    # 実行
    run_id, conclusion, steps = workflow_runner(
        WORKFLOW,
        branch,
        {
            "layer": "integration",
            "paths": "tests/integration/scripts/test_build_style_rules.py tests/integration/scripts/test_build_word_list.py",
        },
    )

    # 検証
    assert conclusion == "success"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "Node を入れる": "success",
            "lint 道具のキャッシュを復元する": "success",
            "lint 道具を入れる": "success",
            "mdmark 参照先の commit を取得する": "success",
            "mdmark のキャッシュを復元する": "success",
            "層のテストを回す": "success",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert _FILE_RESULT.findall(log) == [
        "tests/integration/scripts/test_build_style_rules.py",
        "tests/integration/scripts/test_build_word_list.py",
    ]
    assert _SUMMARY.search(log) is not None


def test_error_when_tests_fail(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """層のテストが 1 件失敗し、ログを成果物に上げて失敗で終わる（異常系）。"""
    # 準備
    branch = branch_factory(_add_failing_test)

    # 実行
    run_id, conclusion, steps = workflow_runner(WORKFLOW, branch, {"layer": "unit"})

    # 検証
    assert conclusion == "failure"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "層のテストを回す": "failure",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert "test_always_fail" in log
    summary = _SUMMARY.search(log)
    assert summary is not None
    assert "failed" in summary[0]


def test_error_when_setup_fails(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner
) -> None:
    """lint 道具のキャッシュを復元できず、lint 道具も入れられず、層のテストを回さずに失敗で終わる（異常系）。"""
    # 準備
    branch = branch_factory(_remove_lint_lock)

    # 実行
    _, conclusion, steps = workflow_runner(WORKFLOW, branch, {"layer": "integration"})

    # 検証
    assert conclusion == "failure"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "Node を入れる": "success",
            "lint 道具のキャッシュを復元する": "success",
            "lint 道具を入れる": "failure",
            "ログを成果物に上げる": "success",
        },
    )


def test_error_when_path_outside_layer(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """結合テスト層以外のパスを指定し、テストを回さずに、理由をログに出して失敗で終わる（異常系）。"""
    # 準備
    branch = branch_factory(_change_lint_lock_hash)

    # 実行
    run_id, conclusion, steps = workflow_runner(
        WORKFLOW,
        branch,
        {
            "layer": "integration",
            "paths": "tests/integration/scripts/test_build_style_rules.py tests/unit/slop-check tests/integration/../unit/slop-check",
        },
    )

    # 検証
    assert conclusion == "failure"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "Node を入れる": "success",
            "lint 道具のキャッシュを復元する": "success",
            "lint 道具を入れる": "success",
            "mdmark 参照先の commit を取得する": "success",
            "mdmark のキャッシュを復元する": "success",
            "層のテストを回す": "failure",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert log.splitlines() == [
        "paths に指定できないパスです: tests/unit/slop-check",
        "paths に指定できないパスです: tests/integration/../unit/slop-check",
    ]


def test_error_when_paths_with_unit(
    branch_factory: BranchFactory, workflow_runner: WorkflowRunner, artifact_reader: ArtifactReader
) -> None:
    """単体テストの層でパスを指定し、テストを回さずに、理由をログに出して失敗で終わる（異常系）。"""
    # 準備
    branch = branch_factory(None)

    # 実行
    run_id, conclusion, steps = workflow_runner(
        WORKFLOW,
        branch,
        {"layer": "unit", "paths": "tests/integration/scripts/test_build_style_rules.py"},
    )

    # 検証
    assert conclusion == "failure"
    _assert_steps(
        steps,
        {
            "ブランチを取得する": "success",
            "uv を入れる": "success",
            "Python のキャッシュを復元する": "success",
            "層のテストを回す": "failure",
            "ログを成果物に上げる": "success",
        },
    )
    log = artifact_reader(run_id, ARTIFACT, LOG_FILE)
    assert log.splitlines() == [
        "paths は layer が integration の場合のみ指定できます: tests/integration/scripts/test_build_style_rules.py"
    ]
