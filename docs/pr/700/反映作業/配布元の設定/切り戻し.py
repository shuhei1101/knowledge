"""AI Monitor の設定の knowledge の行から、実行で追加した distribution を除く。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from common import DISTRIBUTION, SETTINGS  # noqa: E402


def main() -> int:
    text = SETTINGS.read_text(encoding="utf-8")
    if DISTRIBUTION not in text:
        print("distribution の削除: skipped")
        return 0
    SETTINGS.write_text(text.replace(DISTRIBUTION, "", 1), encoding="utf-8")
    print("distribution の削除: changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
