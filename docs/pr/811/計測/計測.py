"""クローンと git ls-remote の所要時間を計測し、1 回 1 行の TSV に記録する。

単独の実行と、4 件を同時に起動する実行を、ブロックごとに交互に繰り返す。
終了したら、成功・失敗のどちらでも合図のファイルに結果を 1 行で書き込む。

Usage:
# リポジトリの直下で起動する（既定で、処理ごとに単独 600 回・同時 600 回）
python3 docs/pr/811/計測/計測.py --out docs/pr/811/計測/計測結果.tsv --signal docs/pr/811/計測/完了.txt [--blocks 6]
"""

from __future__ import annotations

import argparse
import itertools
import os
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

# 認証なしで取得できる、build_pages.py の参照先のリポジトリ
REPOSITORIES = (
    "alias-inject",
    "dev-docs",
    "mdmark",
    "mindstella",
    "project-index",
    "rule-inject",
    "voice-paste",
)
OWNER_URL = "https://github.com/shuhei1101/"
# scripts/_common.py の MDMARK_REF と同じ値
MDMARK_REF = "v0.17.2"

# 1 ブロックの単独の回数と、同時に起動する組の数・1 組の件数
SINGLE_PER_BLOCK = 100
BATCHES_PER_BLOCK = 25
BATCH_SIZE = 4
# GitHub への短時間の集中を防ぐ、起動の間隔（秒）
INTERVAL_SEC = 1.0
# 計測が止まらないように 1 回を打ち切る時間（秒）。待つ上限の候補の 60 秒より十分に長くする
KILL_SEC = 600.0
# 接続の制限などで失敗が続いた場合に、計測を中止する回数
MAX_CONSECUTIVE_FAILURES = 20

HEADER = "started_at\toperation\tmode\trepository\tseconds\texit_code\tload_avg_1m\tstderr\n"


def run_once(operation: str, mode: str, repository: str) -> tuple[str, bool]:
    """git を 1 回起動して終了までの時間を計り、TSV の行と成否を返却する。"""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    with tempfile.TemporaryDirectory(prefix="clone-measure-") as temp:
        # クローンか、参照先の取得か
        if operation == "clone":
            # build_pages.py の fetch_source_files と同じ引数
            command = [
                *("git", "-c", "credential.helper=", "clone", "--quiet", "--depth", "1"),
                *("--filter=blob:none", "--no-checkout", "--branch", "develop", "--"),
                *(f"{OWNER_URL}{repository}", str(Path(temp) / repository)),
            ]
        else:
            # mdmark_ref.sh と同じ引数
            command = [
                *("git", "ls-remote", f"{OWNER_URL}{repository}"),
                *(f"refs/heads/{MDMARK_REF}", f"refs/tags/{MDMARK_REF}"),
            ]
        load = os.getloadavg()[0]
        started_at = datetime.now(UTC).isoformat(timespec="seconds")
        start = time.monotonic()
        try:
            result = subprocess.run(
                command, env=env, capture_output=True, text=True, timeout=KILL_SEC, check=False
            )
            code, stderr = str(result.returncode), result.stderr
        except subprocess.TimeoutExpired:
            code, stderr = "killed", f"{KILL_SEC} 秒で打ち切った"
        seconds = time.monotonic() - start
    message = " ".join(stderr.split())[:200]
    row = f"{started_at}\t{operation}\t{mode}\t{repository}\t{seconds:.3f}\t{code}\t{load:.1f}\t{message}\n"
    return row, code == "0"


def measure(out: Path, blocks: int) -> str:
    """全ブロックを計測して TSV に書き込み、終了の理由を返却する。"""
    repositories = itertools.cycle(REPOSITORIES)
    failures = 0
    with (
        out.open("w", encoding="utf-8") as file,
        ThreadPoolExecutor(max_workers=BATCH_SIZE) as pool,
    ):
        file.write(HEADER)
        # 1 組の件数の並び。単独は 1 件、同時は BATCH_SIZE 件
        block = [1] * SINGLE_PER_BLOCK + [BATCH_SIZE] * BATCHES_PER_BLOCK
        for size in block * blocks:
            mode = "single" if size == 1 else "parallel"
            for operation in ("clone", "ls-remote"):
                # ls-remote の相手は mdmark のみ
                targets = [
                    next(repositories) if operation == "clone" else "mdmark" for _ in range(size)
                ]
                futures = [pool.submit(run_once, operation, mode, name) for name in targets]
                for future in futures:
                    row, succeeded = future.result()
                    file.write(row)
                    failures = 0 if succeeded else failures + 1
                file.flush()
                # 失敗が続く: 接続の制限の可能性があるため中止する
                if failures >= MAX_CONSECUTIVE_FAILURES:
                    return f"aborted: {failures} 回続けて失敗した"
                time.sleep(INTERVAL_SEC)
    return "completed"


def main() -> int:
    """計測を実行し、合図のファイルに結果を書き込む。"""
    parser = argparse.ArgumentParser(description="git の所要時間を計測する")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--signal", type=Path, required=True)
    parser.add_argument("--blocks", type=int, default=6)
    args = parser.parse_args()
    outcome = "failed: 想定していない例外"
    try:
        outcome = measure(args.out, args.blocks)
    except Exception:
        traceback.print_exc()
    finally:
        # 待っている側が再開できるように、失敗した場合も書き込む
        args.signal.write_text(f"{outcome}\n", encoding="utf-8")
    return 0 if outcome == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
