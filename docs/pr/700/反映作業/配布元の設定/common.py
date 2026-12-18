"""配布元の設定の作業が共有する固定値と、設定ファイルの knowledge の行の読み取り。"""

from pathlib import Path

# AI Monitor の設定ファイル
SETTINGS = Path.home() / ".config" / "ai-monitor" / "settings.yaml"

# 配布元にする監視対象の行の先頭
SOURCE_LINE = "- name: knowledge\n"

# knowledge の行へ追加する distribution（配布先は knowledge を除く監視対象）
DISTRIBUTION = """  distribution:
    display_name: knowledge
    compliance_file: knowledge-version.ini
    targets:
      - ai-monitor
      - aituber
      - gui-support
      - voice-paste
      - project-index
      - mindstella
      - observability
      - claude-balancer
      - rule-inject
      - alias-inject
      - dev-docs
      - shuhdev-gateway
      - mdmark
      - media-transcript
"""


def source_block(text: str) -> tuple[int, int] | None:
    """設定ファイルの本文から、knowledge の行の開始と終了（次の行の先頭）の位置を返す。無ければ None。"""
    start = text.find(SOURCE_LINE)
    if start < 0:
        return None
    end = text.find("\n- ", start + len(SOURCE_LINE))
    return start, (end + 1 if end >= 0 else len(text))
