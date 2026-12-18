"""AI Monitor の設定の knowledge の行が、knowledge を除く全ての監視対象を distribution.targets に持つかを確認する。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from common import SETTINGS, distribution, load, targets  # noqa: E402


def main() -> int:
    data = load(SETTINGS.read_text(encoding="utf-8"))
    current = distribution(data)
    actual = list(current.get("targets") or []) if current is not None else []
    print(f"knowledge の distribution.targets: {', '.join(actual) or '（無し）'}")
    if actual and actual == targets(data):
        print("配布先の一致: ok")
        return 0
    print("配布先の一致: failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
