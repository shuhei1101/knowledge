"""端末の設定を読み取り、knowledge の `write_api_kinds` があるかを確認する。"""

import sys

sys.dont_write_bytecode = True

from common import SETTINGS, kinds_range  # noqa: E402

try:
    first, last, _ = kinds_range(SETTINGS.read_text(encoding="utf-8").splitlines(keepends=True))
except (OSError, ValueError) as error:
    print(f"端末の設定の読み取り: failed\n{error}")
    sys.exit(1)
print(f"端末の設定の読み取り: ok（write_api_kinds は {last - first} 件）")
