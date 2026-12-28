"""slop-check の結合テストで共通に使う fixture。フックのスクリプトを子プロセスとして起動する。"""

import json
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

from _process import run_command, start_deadline
from _settings import load_limits

# フックのスクリプト（hooks.json と同じく python3 で起動する）
HOOK = (
    Path(__file__).resolve().parents[3]
    / "plugins"
    / "slop-check"
    / "hooks"
    / "post-tool-use"
    / "slop_check.py"
)

# 起動したフックを待つ上限
_HOOK_LIMIT_KEY = "timeouts.tests.hook.limit_sec"
_HOOK_LIMIT = load_limits([_HOOK_LIMIT_KEY])[_HOOK_LIMIT_KEY]

# 画面への表示を切り替える環境変数（端末の値を子プロセスへ持ち込まないよう、起動のたびに決める）
_SHOW_ADDED_ENV = "SLOP_CHECK_SHOW_ADDED"
# 対応表コピーの場所を指す環境変数（端末の値を子プロセスへ持ち込まないよう、起動のたびに決める）
_WORD_LIST_ENV = "SLOP_CHECK_WORD_LIST"


@dataclass(frozen=True)
class Completed:
    """子プロセスの結果。"""

    exit_code: int
    stdout: str
    stderr: str


type RunHook = Callable[..., Completed]
type PluginFactory = Callable[[Sequence[Mapping[str, object]]], Path]


@pytest.fixture
def run_hook() -> RunHook:
    """標準入力・CLAUDE_PLUGIN_ROOT・SLOP_CHECK_SHOW_ADDED・SLOP_CHECK_WORD_LIST の値を指定してフックを起動する関数を返却する。"""

    def _start(
        stdin: str, plugin_root: Path, show_added: str | None = None, word_list: str | None = None
    ) -> Completed:
        env = {k: v for k, v in os.environ.items() if k not in {_SHOW_ADDED_ENV, _WORD_LIST_ENV}}
        env["CLAUDE_PLUGIN_ROOT"] = str(plugin_root)
        # 値を指定した場合のみ子プロセスへ指定する（None は環境変数が無い端末として起動する）
        if show_added is not None:
            env[_SHOW_ADDED_ENV] = show_added
        if word_list is not None:
            env[_WORD_LIST_ENV] = word_list
        # hooks.json と同じく PATH の python3 で起動する
        result = run_command(
            ["python3", str(HOOK)],
            deadline=start_deadline(_HOOK_LIMIT),
            subject="フックが",
            stdin=stdin,
            env=env,
        )
        return Completed(
            exit_code=result.returncode,
            stdout=result.stdout,
            stderr=result.stderr,
        )

    return _start


@pytest.fixture
def plugin_factory(tmp_path: Path) -> PluginFactory:
    """渡した行を持つ対応表のコピーを置いたプラグインのフォルダを作る関数を返す。"""

    def _create(entries: Sequence[Mapping[str, object]]) -> Path:
        root = tmp_path / "plugin"
        folder = root / "hooks" / "post-tool-use"
        folder.mkdir(parents=True)
        (folder / "word-list-ai-slop.json").write_text(
            json.dumps({"entries": list(entries)}, ensure_ascii=False), encoding="utf-8"
        )
        return root

    return _create
