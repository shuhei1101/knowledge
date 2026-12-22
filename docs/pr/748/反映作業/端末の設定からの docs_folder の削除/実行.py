"""端末の設定で、knowledge の `write_api_kinds` から `docs_folder` を削除する。"""

import difflib
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True

from common import BACKUP_NAME, KIND, SETTINGS, count_others, find_kind  # noqa: E402

STEP = "docs_folder の削除"


def run_git(args: list[str]) -> str:
    """git を実行する。一時的な通信エラーに備え、間隔を空けて合計 3 回まで試す。"""
    error = ""
    for attempt in range(1, 4):
        try:
            result = subprocess.run(
                ["git", *args], capture_output=True, text=True, timeout=60, check=False
            )
        except subprocess.TimeoutExpired:
            error = "60 秒で終わりませんでした"
        else:
            if result.returncode == 0:
                return result.stdout
            error = result.stderr
        if attempt < 3:
            time.sleep(attempt * 2)
    raise RuntimeError(f"git {' '.join(args)}\n{error}")


def kind_in_develop() -> bool:
    """origin/develop の配信設定に種類 `docs_folder` が残っているかを返す。"""
    ref = "refs/reflection/pr748"
    run_git(["fetch", "--quiet", "--force", "origin", f"develop:{ref}"])
    return KIND in run_git(["show", f"{ref}:project-index.yaml"])


def main() -> int:
    """前提確認 → 計画 → 適用の順に実行する。"""
    if sys.argv[1:] not in ([], ["--dry-run"]):
        print("前提確認: failed（引数は無しか --dry-run だけです）")
        return 1
    dry_run = bool(sys.argv[1:])
    try:
        text = SETTINGS.read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        found = find_kind(lines)
        remains = kind_in_develop()
    except (OSError, ValueError, RuntimeError) as error:
        print(f"前提確認: failed\n{error}")
        return 1
    if len(found) > 1:
        print(f"前提確認: failed（docs_folder が {len(found)} 件あります）")
        return 1
    if remains and not dry_run:
        print(
            "前提確認: failed（origin/develop の project-index.yaml に docs_folder が残っています）"
        )
        return 1
    if remains:
        print("前提確認: missing（マージ前のため origin/develop に docs_folder が残っている）")
    else:
        print("前提確認: ok")

    # 計画（--dry-run もここを通る）
    if not found:
        print(f"{STEP}: skipped")
        return 0
    new_lines = [line for i, line in enumerate(lines) if i != found[0]]
    sys.stdout.writelines(difflib.unified_diff(lines, new_lines, str(SETTINGS), str(SETTINGS), n=2))
    if find_kind(new_lines) or count_others(new_lines) != count_others(lines):
        print("検証: failed")
        return 1
    print("検証: ok")
    if dry_run:
        print(f"{STEP}: changed")
        return 0

    # 適用（退避 → 一時ファイル → 置き換え）
    shutil.copy2(SETTINGS, BACKUP_NAME)
    handle, temporary = tempfile.mkstemp(dir=SETTINGS.parent)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.writelines(new_lines)
    shutil.copymode(SETTINGS, temporary)
    if SETTINGS.read_text(encoding="utf-8") != text:
        os.unlink(temporary)
        print(f"{STEP}: failed（計画の後に設定が書き換わりました）")
        return 1
    os.replace(temporary, SETTINGS)
    print(f"退避: ok（{BACKUP_NAME}）")
    print(f"{STEP}: changed")
    return 0


sys.exit(main())
