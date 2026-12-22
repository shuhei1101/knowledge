"""配信元 knowledge の行が、rule_index を直コミットできる種類として持つかを観測する。"""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402


def main() -> int:
    """観測した値を出し、どれかが合わなければ 1 を返却する。"""
    try:
        _, row = common.fetch()
    except RuntimeError as error:
        return common.fail("端末の設定の API", str(error))
    kinds = common.write_api_kinds(row)
    registered = common.KIND in kinds
    print(f"{common.TARGET} の writeApiKinds: {'ok' if registered else 'failed'}（{kinds}）")
    # 配信を続けているか
    served = row.get("status")
    serving = served == "serving"
    print(f"{common.TARGET} の状態: {'ok' if serving else 'failed'}（{served}）")
    # 索引のエントリの直コミットを受け付けるか（dryRun）
    try:
        diff = common.check_commit()
    except RuntimeError as error:
        return common.fail("ルール索引の直コミット（dryRun）", str(error))
    print(f"ルール索引の直コミット（dryRun）: ok（{diff}）")
    return 0 if registered and serving else 1


if __name__ == "__main__":
    sys.exit(main())
