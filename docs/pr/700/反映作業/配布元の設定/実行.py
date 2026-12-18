"""AI Monitor の設定の knowledge の行に distribution を追加する（--dry-run は追加する行の表示まで）。

配布先は、実行した時点の設定の projects[] のうち knowledge を除く全ての name にする。
"""

import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))


def main(argv: list[str]) -> int:
    # 前提確認
    if len(argv) > 1 or (argv and argv[0] != "--dry-run"):
        print("前提確認: failed")
        print(f"受け付けない引数: {argv}", file=sys.stderr)
        return 1
    try:
        from common import SETTINGS, block, distribution, load, source_end, targets
    except ImportError as error:
        print("前提確認: failed")
        print(error, file=sys.stderr)
        return 1
    if not SETTINGS.is_file():
        print("前提確認: failed")
        print(f"{SETTINGS} がありません", file=sys.stderr)
        return 1
    text = SETTINGS.read_text(encoding="utf-8")
    data = load(text)
    end = source_end(text)
    names = targets(data)
    if end is None or not names:
        print("前提確認: failed")
        print("knowledge の行か、配布先の候補がありません", file=sys.stderr)
        return 1
    print("前提確認: ok")

    # 計画（--dry-run もここを通る）
    current = distribution(data)
    if current is not None:
        # 既にある distribution は書き換えない（配布先が違えば止めて人が確かめる）
        if list(current.get("targets") or []) == names:
            print("distribution の追加: skipped")
            return 0
        print("distribution の追加: failed")
        print(f"既にある distribution の配布先が違います: {current.get('targets')}", file=sys.stderr)
        return 1
    added = block(names)
    new = text[:end] + added + text[end:]
    # 追加する行のみを出す（設定ファイルの他の行は出さない）
    print(f"--- {SETTINGS}")
    print(f"+++ {SETTINGS}")
    sys.stdout.write("".join(f"+{line}\n" for line in added.splitlines()))
    if argv == ["--dry-run"]:
        print("distribution の追加: changed")
        return 0

    # 適用（検証 → 退避 → 置き換え）
    reread = distribution(load(new))
    if reread is None or list(reread.get("targets") or []) != names:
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
    print("続けて MCP reload_settings を呼び、戻り値の反映しなかった項目に projects[].distribution が無いことを確認する")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
