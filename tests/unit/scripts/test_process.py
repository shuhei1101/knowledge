"""scripts/_process.py の単体テスト。"""

import os
import signal
import subprocess
import sys
import time
from typing import TYPE_CHECKING

import pytest

import _process
from _process import (
    Deadline,
    LimitExceededError,
    narrow_deadline,
    run_command,
    start_deadline,
)
from _settings import REPO_ROOT, Limit

if TYPE_CHECKING:
    from pathlib import Path

# プロセスの状態が変わるまで待つ上限と、確認する間隔の秒数
_WAIT_SEC = 10
_POLL_SEC = 0.05

# 起動した子プロセスの ID を第 1 引数のファイルに記載し、終わるまで待つシェルのコマンド
_SPAWN = 'sleep 300 & echo $! > "$1.tmp"; mv "$1.tmp" "$1"; wait'

# 第 1 引数のファイルに子プロセスの ID を記載するコマンドを、run_command で待つ Python のコマンド
_RUNNER = (
    "import sys\n"
    "from _process import run_command, start_deadline\n"
    "from _settings import Limit\n"
    "run_command(['sh', '-c', sys.argv[2], 'sh', sys.argv[1]],"
    " deadline=start_deadline(Limit(key='k', sec=300.0)), subject='待ちが')\n"
)


def _limit(sec: float) -> Limit:
    """キーを固定した上限を作る。"""
    return Limit(key="timeouts.test.limit_sec", sec=sec)


def _is_alive(pid: int) -> bool:
    """プロセスがあるかを返却する。"""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def _wait_gone(pid: int) -> bool:
    """プロセスが無くなるまで待ち、無くなったかを返却する。"""
    end = time.monotonic() + _WAIT_SEC
    while _is_alive(pid) and time.monotonic() < end:
        time.sleep(_POLL_SEC)
    return not _is_alive(pid)


def _wait_pid(path: Path) -> int:
    """ファイルに ID が記載されるまで待ち、ID を返却する。"""
    end = time.monotonic() + _WAIT_SEC
    while not path.exists() and time.monotonic() < end:
        time.sleep(_POLL_SEC)
    return int(path.read_text(encoding="utf-8"))


def _fixed_clock() -> float:
    """time.monotonic の差し替え。"""
    return 100.0


def test_start_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """今の時刻に上限を加える（正常系）。"""
    # 準備
    monkeypatch.setattr(_process.time, "monotonic", _fixed_clock)
    # 実行
    result = start_deadline(_limit(10.0))
    # 検証
    assert result == Deadline(limit=_limit(10.0), ends_at=110.0)


def test_narrow_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """内側の期限のほうが早い（正常系）。"""
    # 準備
    monkeypatch.setattr(_process.time, "monotonic", _fixed_clock)
    outer = Deadline(limit=_limit(600.0), ends_at=200.0)
    # 実行
    result = narrow_deadline(outer, _limit(10.0))
    # 検証
    assert result == Deadline(limit=_limit(10.0), ends_at=110.0)


def test_narrow_deadline_when_outer_earlier(monkeypatch: pytest.MonkeyPatch) -> None:
    """外側の期限のほうが早い（正常系）。"""
    # 準備
    monkeypatch.setattr(_process.time, "monotonic", _fixed_clock)
    outer = Deadline(limit=_limit(600.0), ends_at=105.0)
    # 実行
    result = narrow_deadline(outer, _limit(10.0))
    # 検証
    assert result == outer


def test_run_command(tmp_path: Path) -> None:
    """終了コードと出力を返却する（正常系）。"""
    # 準備
    code = (
        "import os, sys\n"
        "sys.stdout.reconfigure(encoding='utf-8')\n"
        "sys.stdin.reconfigure(encoding='utf-8')\n"
        "print(sys.stdin.read())\n"
        "print(os.getcwd())\n"
        "print(os.environ['KNOWLEDGE_TEST'])\n"
        "print('warn', file=sys.stderr)\n"
        "sys.exit(3)\n"
    )
    # 実行
    result = run_command(
        [sys.executable, "-c", code],
        deadline=start_deadline(_limit(60.0)),
        subject="確認が",
        cwd=tmp_path,
        stdin="日本語",
        env={**os.environ, "KNOWLEDGE_TEST": "value"},
    )
    # 検証
    assert result.returncode == 3
    assert result.stdout.splitlines() == ["日本語", str(tmp_path), "value"]
    assert result.stderr == "warn\n"


def test_run_command_when_limit_exceeded(tmp_path: Path) -> None:
    """孫プロセスを含めて停止する（異常系）。"""
    # 準備
    pid_file = tmp_path / "pid"
    # 実行・検証
    with pytest.raises(
        LimitExceededError,
        match=r"^待ちが 0\.5 秒で終わりませんでした（設定: timeouts\.test\.limit_sec）$",
    ):
        run_command(
            ["sh", "-c", _SPAWN, "sh", str(pid_file)],
            deadline=start_deadline(_limit(0.5)),
            subject="待ちが",
        )
    assert _wait_gone(_wait_pid(pid_file))


def test_run_command_when_no_time_left(tmp_path: Path) -> None:
    """残り時間が無い（異常系）。"""
    # 準備
    marker = tmp_path / "marker"
    deadline = Deadline(limit=_limit(10.0), ends_at=time.monotonic() - 1)
    # 実行・検証
    with pytest.raises(LimitExceededError, match="待ちが 10 秒で終わりませんでした"):
        run_command(["touch", str(marker)], deadline=deadline, subject="待ちが")
    assert not marker.exists()


def test_run_command_when_terminated(tmp_path: Path) -> None:
    """SIGTERM を受けると孫プロセスを含めて停止する（正常系）。"""
    # 準備
    pid_file = tmp_path / "pid"
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "scripts")}
    # 実行
    with subprocess.Popen(  # noqa: S603 - テストで決めた引数のみを指定する
        [sys.executable, "-c", _RUNNER, str(pid_file), _SPAWN], env=env
    ) as process:
        pid = _wait_pid(pid_file)
        process.send_signal(signal.SIGTERM)
        code = process.wait(timeout=_WAIT_SEC)
    # 検証
    assert code == 143
    assert _wait_gone(pid)


def test_run_command_when_command_missing() -> None:
    """SIGTERM のハンドラーを元に戻す（正常系）。"""
    # 準備
    before = signal.getsignal(signal.SIGTERM)
    # 実行・検証
    with pytest.raises(FileNotFoundError):
        run_command(
            ["knowledge-no-such-command"], deadline=start_deadline(_limit(10.0)), subject="待ちが"
        )
    assert signal.getsignal(signal.SIGTERM) == before
