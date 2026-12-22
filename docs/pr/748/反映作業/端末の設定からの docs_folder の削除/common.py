"""端末の設定から knowledge の `write_api_kinds` にある `docs_folder` を探す共通の処理。"""

import re
from pathlib import Path

SETTINGS = Path("/home/shuhei2441/.config/project-index/settings.yaml")
# 退避したファイルの場所を切り戻しへ伝える記録
BACKUP_NAME = SETTINGS.with_name("settings.yaml.bak-pr748")
KIND = "docs_folder"


def kinds_range(lines: list[str]) -> tuple[int, int, str]:
    """knowledge の行の `write_api_kinds` の要素の範囲（始まり・終わりの次）と字下げを返す。"""
    starts = [i for i, line in enumerate(lines) if re.match(r"- id: knowledge\s*$", line)]
    if len(starts) != 1:
        raise ValueError(f"id が knowledge の行が 1 件ではありません（{len(starts)} 件）")
    end = next(
        (i for i in range(starts[0] + 1, len(lines)) if re.match(r"\S", lines[i])), len(lines)
    )
    heads = [i for i in range(starts[0], end) if lines[i].strip() == "write_api_kinds:"]
    if len(heads) != 1:
        raise ValueError(f"write_api_kinds のキーが 1 件ではありません（{len(heads)} 件）")
    first = heads[0] + 1
    matched = re.match(r"(\s*)- ", lines[first])
    if matched is None:
        raise ValueError("write_api_kinds に要素がありません")
    indent = matched.group(1)
    last = first
    while last < end and lines[last].startswith(f"{indent}- "):
        last += 1
    return first, last, indent


def find_kind(lines: list[str]) -> list[int]:
    """knowledge の `write_api_kinds` のうち `docs_folder` の行の位置を返す。"""
    first, last, indent = kinds_range(lines)
    return [i for i in range(first, last) if lines[i].rstrip("\n") == f"{indent}- {KIND}"]


def count_others(lines: list[str]) -> int:
    """knowledge 以外にある `docs_folder` の行の数を返す。"""
    total = sum(1 for line in lines if line.strip() == f"- {KIND}")
    return total - len(find_kind(lines))
