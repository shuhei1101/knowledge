"""AI Monitor の設定の knowledge の行が distribution.targets を持つかを確認する。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from common import SETTINGS, source_block  # noqa: E402


def main() -> int:
    text = SETTINGS.read_text(encoding="utf-8")
    block = source_block(text)
    part = text[block[0] : block[1]] if block is not None else ""
    if "\n  distribution:\n" in part and "\n    targets:\n" in part:
        print("knowledge の distribution.targets: ok")
        return 0
    print("knowledge の distribution.targets: failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
