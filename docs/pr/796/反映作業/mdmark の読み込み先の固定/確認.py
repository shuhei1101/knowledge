"""リポジトリの mdmark の参照が全て固定するタグを指し、準拠バージョンの記録がそのタグかを確認する。"""

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from common import COMPLIANCE_FILE, pinned, remaining, target_root, target_version  # noqa: E402

# 過去の動作確認の記録（verification）を持つ設計書。記録のバージョンは固定の対象にしない
RECORD_FILE = "docs/library/LIB-137-1.yaml"


def first_match(path: Path, pattern: str) -> str | None:
    """ファイルの行のうち、パターンに最初に一致した値を返却する。"""
    if not path.exists():
        return None
    found = re.search(pattern, path.read_text(encoding="utf-8"), re.M)
    return found.group(1) if found else None


def record_lines(root: Path) -> range:
    """過去の動作確認の記録がある行番号の範囲を返却する。"""
    lines = (root / RECORD_FILE).read_text(encoding="utf-8").splitlines()
    start = lines.index("verification:") + 1
    end = next(no for no in range(start, len(lines)) if re.match(r"\S", lines[no]))
    return range(start, end + 1)


def main(argv: list[str]) -> int:
    """準拠バージョンの記録・参照の定数・設定のバージョン・残りの参照・手作業で判断する参照を観測する。"""
    try:
        root, _ = target_root(argv)
    except ValueError as error:
        print("対象のリポジトリ: failed")
        print(error)
        return 1
    try:
        version = target_version(allow_latest=False)
    except RuntimeError as error:
        print("対象のバージョン: failed")
        print(error)
        return 1
    print(f"対象のバージョン: ok（v{version}）")
    failed = False
    observed = {
        COMPLIANCE_FILE: first_match(root / COMPLIANCE_FILE, r"\A(.*)$"),
        "MDMARK_REF": first_match(root / "scripts/_common.py", r'^MDMARK_REF = "(.*)"$'),
        "mdmark.config.yaml の version": first_match(
            root / "mdmark.config.yaml", r"^version:[ \t]*(\S+)[ \t]*$"
        ),
    }
    for name, value in observed.items():
        ok = value == f"v{version}"
        print(f"{name}: {'ok' if ok else 'failed'}（{value}）")
        failed = failed or not ok
    # 固定するタグ以外を指す参照（過去の動作確認の記録を除く）
    records = record_lines(root)
    try:
        found = remaining(root, version)
    except RuntimeError as error:
        print("mdmark の参照: failed")
        print(error)
        return 1
    rest = [
        line
        for line in found
        if not (line.startswith(f"{RECORD_FILE}:") and int(line.split(":")[1]) in records)
    ]
    for line in rest:
        print(line)
    print(f"mdmark の参照: failed（{len(rest)} 行）" if rest else "mdmark の参照: ok")
    # 書き換えの対象外の参照。残すかを手作業で判断するため、失敗にはしない
    try:
        kept = pinned(root, version)
    except RuntimeError as error:
        print("手作業で判断する参照（commit の ID・integrity）: failed")
        print(error)
        return 1
    for line in kept:
        print(line)
    print(f"手作業で判断する参照（commit の ID・integrity）: ok（{len(kept)} 件）")
    return 1 if failed or rest else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
