"""子プロセスを期限まで待ち、超えた場合は孫プロセスを含めて停止する。

project-index は、書き込みの検査を打ち切る際に、検査スクリプトのプロセスグループへ SIGTERM を送信する。
子プロセスは別のセッションで動き、この SIGTERM が届かないため、検査スクリプトが受けて停止する。
"""

import os
import signal
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, NoReturn

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sequence
    from pathlib import Path
    from types import FrameType

    from _settings import Limit

# シグナルで終了したことを表す終了コードの起点（128 + シグナルの番号）
_SIGNAL_EXIT_BASE = 128


@dataclass(frozen=True, slots=True, kw_only=True)
class Deadline:
    """待ちの期限。複数の子プロセスが 1 つの上限を共有するため、時刻で持つ。"""

    # 時間切れのエラーに出す上限
    limit: Limit
    # 上限に達する時刻（time.monotonic の値）
    ends_at: float


class LimitExceededError(Exception):
    """子プロセスが期限までに終わらないか、起動する前に期限を過ぎた。"""

    def __init__(self, subject: str, limit: Limit) -> None:
        message = f"{subject} {limit.sec:g} 秒で終わりませんでした（設定: {limit.key}）"
        super().__init__(message)
        self.message = message


def start_deadline(limit: Limit) -> Deadline:
    """呼び出した時刻から上限までの期限を作る。"""
    return Deadline(limit=limit, ends_at=time.monotonic() + limit.sec)


def narrow_deadline(outer: Deadline, limit: Limit) -> Deadline:
    """内側の上限から期限を作り、外側の期限のほうが早い場合は外側の期限を返却する。"""
    inner = start_deadline(limit)
    return min(outer, inner, key=lambda deadline: deadline.ends_at)


def run_command(
    args: Sequence[str],
    *,
    deadline: Deadline,
    subject: str,
    cwd: Path | None = None,
    stdin: str | None = None,
    env: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """コマンドを起動して期限まで待ち、超えた場合は、コマンドが起動したプロセスも含めて停止する。

    SIGTERM のハンドラーを置き換えるため、メインスレッドから呼ぶ。
    """
    remaining = deadline.ends_at - time.monotonic()
    # 残り時間が無い: 起動せずに時間切れにする
    if remaining <= 0:
        raise LimitExceededError(subject, deadline.limit)
    with (
        _exit_on_terminate(),
        subprocess.Popen(  # noqa: S603 - 引数は配列で指定し、シェルを使用しない
            list(args),
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL if stdin is None else subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            # npx・uv が起動したプロセスも、プロセスグループごと停止できるようにする
            start_new_session=True,
        ) as process,
    ):
        try:
            stdout, stderr = process.communicate(stdin, timeout=remaining)
        except subprocess.TimeoutExpired as error:
            _kill_group(process)
            raise LimitExceededError(subject, deadline.limit) from error
        except BaseException:
            # Ctrl+C や SIGTERM は別のセッションの子プロセスに届かないため、ここで停止する
            _kill_group(process)
            raise
    return subprocess.CompletedProcess(list(args), process.returncode, stdout, stderr)


def _kill_group(process: subprocess.Popen[str]) -> None:
    """プロセスグループの全てのプロセスを停止する。"""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        # 既に全て終わっている
        return


@contextmanager
def _exit_on_terminate() -> Generator[None]:
    """SIGTERM を受けると SystemExit を送出する状態にし、終わったら元のハンドラーへ戻す。"""
    previous = signal.signal(signal.SIGTERM, _raise_exit)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)


def _raise_exit(signum: int, _frame: FrameType | None) -> NoReturn:
    """シグナルのハンドラー。後始末を実行できるように、例外で終了する。"""
    raise SystemExit(_SIGNAL_EXIT_BASE + signum)
