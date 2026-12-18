"""AI Monitor の設定ファイルを読み込み、配布元の行と配布先の候補を参照できるかを確認する。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))


def main() -> int:
    try:
        from common import SETTINGS, load, source_end, targets
    except ImportError as error:
        print("ruamel.yaml の読み込み: failed")
        print(error, file=sys.stderr)
        return 1
    print("ruamel.yaml の読み込み: ok")
    if not SETTINGS.is_file():
        print("設定ファイル: failed")
        print(f"{SETTINGS} がありません", file=sys.stderr)
        return 1
    text = SETTINGS.read_text(encoding="utf-8")
    data = load(text)
    print("設定ファイル: ok")
    if source_end(text) is None:
        print("knowledge の行: failed")
        return 1
    print("knowledge の行: ok")
    if not targets(data):
        print("配布先の候補: failed")
        return 1
    print("配布先の候補: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
