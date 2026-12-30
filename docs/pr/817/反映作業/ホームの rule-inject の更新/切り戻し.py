"""バックアップから、ホームのプロジェクトの登録のみを更新前へ戻す。"""

import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import _common as common  # noqa: E402

BACKUP_NAME = re.compile(
    rf"{re.escape(common.INSTALLED.name)}\.bak-\d{{8}}-\d{{6}}{re.escape(common.BACKUP_SUFFIX)}"
)


def old_entry() -> tuple[Path, dict[str, str]] | None:
    """自分のバックアップのうち、更新前の登録を持つ最新のものと、その登録を返却する。"""
    for path in sorted(common.INSTALLED.parent.iterdir(), reverse=True):
        if BACKUP_NAME.fullmatch(path.name) is None:
            continue
        for entry in common.load_entries(path):
            # 更新前の登録は、projects を持つ索引を読み込めない
            if common.is_home_project(entry) and not common.read_index(entry)[0]:
                return path, entry
    return None


def main() -> int:
    """登録を更新前へ戻し、終了コードを返却する。"""
    found = old_entry()
    if found is None:
        print("バックアップ: failed")
        return 1
    backup, old = found
    print(f"バックアップ: ok（{backup}）")
    if not Path(old["installPath"]).is_dir():
        print("更新前のバージョンのフォルダ: failed")
        print(old["installPath"])
        return 1

    # ほかのプラグインとほかのスコープの登録は、現在の値を維持する
    data = json.loads(common.INSTALLED.read_text(encoding="utf-8"))
    entries = data["plugins"][common.PLUGIN]
    current = [entry for entry in entries if common.is_home_project(entry)]
    if current == [old]:
        print("登録の書き戻し: skipped")
        return 0
    # 実行の後に外部で更新された登録は、上書きしない
    if not common.APPLIED.is_file():
        print("適用した登録の記録: failed")
        print(f"{common.APPLIED} がありません")
        return 1
    if current != [json.loads(common.APPLIED.read_text(encoding="utf-8"))]:
        print("登録の書き戻し: failed")
        print(f"現在の登録が、更新前とも適用した直後とも一致しません: {current}")
        return 1
    data["plugins"][common.PLUGIN] = [
        old if common.is_home_project(entry) else entry for entry in entries
    ]
    staged = common.INSTALLED.with_name(f"{common.INSTALLED.name}.tmp{common.BACKUP_SUFFIX}")
    staged.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(staged, common.INSTALLED)
    print("登録の書き戻し: changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
