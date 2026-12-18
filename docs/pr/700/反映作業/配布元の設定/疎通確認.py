"""AI Monitor の設定ファイルと、その knowledge の行を参照できるかを確認する。"""

import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))

from common import SETTINGS, source_block  # noqa: E402


def main() -> int:
    if not SETTINGS.is_file():
        print("設定ファイル: failed")
        print(f"{SETTINGS} がありません", file=sys.stderr)
        return 1
    print("設定ファイル: ok")
    if source_block(SETTINGS.read_text(encoding="utf-8")) is None:
        print("knowledge の行: failed")
        return 1
    print("knowledge の行: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
