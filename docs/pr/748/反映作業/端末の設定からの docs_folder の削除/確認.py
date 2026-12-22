"""knowledge の `write_api_kinds` に `docs_folder` が無く、ほかの配信元に残っているかを確認する。"""

import sys

sys.dont_write_bytecode = True

from common import SETTINGS, count_others, find_kind  # noqa: E402

lines = SETTINGS.read_text(encoding="utf-8").splitlines(keepends=True)
found, others = len(find_kind(lines)), count_others(lines)
print(f"knowledge の docs_folder: {'failed' if found else 'ok'}（{found} 件）")
print(f"ほかの配信元の docs_folder: {'ok' if others else 'failed'}（{others} 件）")
sys.exit(1 if found or not others else 0)
