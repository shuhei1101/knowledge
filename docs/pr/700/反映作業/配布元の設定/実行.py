"""AI Monitor の設定の knowledge の行に distribution を追加する（--dry-run は差分の表示まで）。"""

import difflib
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from common import DISTRIBUTION, SETTINGS, source_block  # noqa: E402


def main(argv: list[str]) -> int:
    # 前提確認
    if len(argv) > 1 or (argv and argv[0] != "--dry-run"):
        print("前提確認: failed")
        print(f"受け付けない引数: {argv}", file=sys.stderr)
        return 1
    if not SETTINGS.is_file():
        print("前提確認: failed")
        print(f"{SETTINGS} がありません", file=sys.stderr)
        return 1
    text = SETTINGS.read_text(encoding="utf-8")
    block = source_block(text)
    if block is None:
        print("前提確認: failed")
        print("knowledge の行がありません", file=sys.stderr)
        return 1
    print("前提確認: ok")

    # 計画（--dry-run もここを通る）
    start, end = block
    if "\n  distribution:\n" in text[start:end]:
        print("distribution の追加: skipped")
        return 0
    new = text[:end] + DISTRIBUTION + text[end:]
    sys.stdout.writelines(
        difflib.unified_diff(
            text.splitlines(keepends=True),
            new.splitlines(keepends=True),
            fromfile=str(SETTINGS),
            tofile=str(SETTINGS),
        )
    )
    if argv == ["--dry-run"]:
        print("distribution の追加: changed")
        return 0

    # 適用（検証 → 退避 → 置き換え）
    if new.count("\n  distribution:\n") != text.count("\n  distribution:\n") + 1:
        print("検証: failed")
        return 1
    print("検証: ok")
    backup = SETTINGS.with_name(f"{SETTINGS.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(SETTINGS, backup)
    print(f"退避: ok（{backup}）")
    tmp = SETTINGS.with_name(f"{SETTINGS.name}.tmp")
    tmp.write_text(new, encoding="utf-8")
    tmp.replace(SETTINGS)
    print("distribution の追加: changed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
