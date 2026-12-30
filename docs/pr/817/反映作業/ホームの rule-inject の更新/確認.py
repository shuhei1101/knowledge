"""rule-inject の全てのスコープの登録が、作業 PR の rules.yaml を読み込めることを確認する。"""

import sys

sys.dont_write_bytecode = True

import _common as common  # noqa: E402


def main() -> int:
    """登録ごとに結果を出力し、終了コードを返却する。"""
    failed = False
    for entry in common.load_entries():
        readable, detail = common.read_index(entry)
        print(f"{common.label(entry)}: {'ok' if readable else 'failed'}（{detail}）")
        failed = failed or not readable
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
