"""配布元の設定の作業が共有する固定値と、設定ファイルの読み取り・knowledge の行の位置。"""

from pathlib import Path

from ruamel.yaml import YAML

# AI Monitor の設定ファイル
SETTINGS = Path.home() / ".config" / "ai-monitor" / "settings.yaml"

# 配布元にする監視対象の projects[].name と、その行の先頭
SOURCE = "knowledge"
SOURCE_LINE = f"- name: {SOURCE}\n"

# 配布元の表示名と、配布先に配置する準拠バージョンのファイル名
DISPLAY_NAME = "knowledge"
COMPLIANCE_FILE = "knowledge-version.ini"


def load(text: str) -> dict:
    """設定ファイルの本文を読み込む（書き戻さない）。"""
    return YAML(typ="safe").load(text)


def targets(data: dict) -> list[str]:
    """配布先にする、配布元を除く監視対象の projects[].name を設定の並びで返す。"""
    return [p["name"] for p in data.get("projects") or [] if p.get("name") and p["name"] != SOURCE]


def distribution(data: dict) -> dict | None:
    """配布元の行の distribution を返す。無ければ None。"""
    project = next((p for p in data.get("projects") or [] if p.get("name") == SOURCE), None)
    return project.get("distribution") if project is not None else None


def source_end(text: str) -> int | None:
    """本文から、配布元の行の終わり（次の行の先頭）の位置を返す。行が無ければ None。"""
    start = text.find(SOURCE_LINE)
    if start < 0:
        return None
    end = text.find("\n- ", start + len(SOURCE_LINE))
    return end + 1 if end >= 0 else len(text)


def block(names: list[str]) -> str:
    """配布元の行の末尾へ追加する distribution の本文。"""
    lines = [
        "  distribution:",
        f"    display_name: {DISPLAY_NAME}",
        f"    compliance_file: {COMPLIANCE_FILE}",
        "    targets:",
        *(f"      - {name}" for name in names),
    ]
    return "\n".join(lines) + "\n"
