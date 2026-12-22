"""rule-inject の全ての登録が、作業 PR の rules.yaml を読めることを確認する。"""

import sys

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

failed = False
for entry in reg.load_entries():
    readable, detail = reg.read_index(entry)
    print(f"{reg.label(entry)}: {'ok' if readable else 'failed'}（{detail}）")
    failed = failed or not readable
sys.exit(1 if failed else 0)
