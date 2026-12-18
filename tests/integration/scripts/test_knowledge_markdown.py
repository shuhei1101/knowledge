"""文書の Markdown 変換（scripts/knowledge_markdown.py）の結合テスト。"""

import json
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast

from _common import as_list, as_mapping, load_safe

if TYPE_CHECKING:
    from conftest import Completed

# conftest の fixture の型
type RunScript = Callable[..., Completed]

# スキーマを読む配信元。リポジトリ直下の schemas/ を使う
_ROOT = Path(__file__).resolve().parents[3]

# 項目の本文。元の Markdown のまま出ることを確かめる
_BODY_OVERVIEW = "エージェントが書く文章の確認と、語の選び方の決まり。"
_BODY_LABEL = '文章でない所は、IT の分野で定着した語で書く。\n\n<!-- table: {"kind": "data"} -->\n\n| 語 | 例 |\n| --- | --- |\n| 送信 | `送る` |\n\n<!-- /table -->'
_BODY_PRINCIPLE = "対応表に無い語は、[語の選び方](id:flowchart-word-choice) で判断する。"


# 埋め込みマーカーの行と、コードブロック内の同じマーカーを持つ本文
_BODY_EMBED = (
    "<!-- embed: word-list-ai-slop -->\n\n"
    "NG の単語と置き換え先は、対応表に従う。\n\n"
    "```markdown\n<!-- embed: word-list-ai-slop -->\n```"
)

# 埋め込む対応表
_WORD_LIST = _ROOT / "docs" / "word-list" / "word-list-ai-slop.yaml"

# 共通メタデータのスキーマ
_COMMON_SCHEMA = _ROOT / "schemas" / "knowledge-common.schema.yaml"

# 共通メタデータのスキーマを読む rule の文書
_RULE_DOC = "id: a\nkind: rule\nname: 名前\ndescription: 説明\nitems: []\n"


def _embed_rule(body: str) -> str:
    """本文 1 つの項目を持つ規約文書の YAML を作る。"""
    return (
        "id: a\nkind: rule\nname: 規約\ndescription: 説明\n"
        "items:\n  - id: t-01\n    name: 表\n    body: |-\n"
        f"{_indent(body)}\n"
    )


def _indent(text: str) -> str:
    """YAML ブロックの本文として、各行に 6 つの空白を付ける。"""
    return "\n".join(f"      {line}" if line else "" for line in text.split("\n"))


def _split_word_list_table(stdout: str) -> tuple[list[str], str]:
    """変換の出力を、NG・OK 表の各行と、表外の残りに分ける。"""
    before, after = stdout.split("| NG | OK |\n| --- | --- |\n", 1)
    table, rest = after.split("\n\n", 1)
    return table.split("\n"), before + rest


def _word_list_rows(entries: list[dict[str, object]]) -> list[str]:
    """対応表の行にある ng・ok・note から、NG・OK 表の行を作る。セルの | は \\| にする。"""
    rows: list[str] = []
    for entry in entries:
        ok = "・".join(str(word) for word in as_list(entry.get("ok")) or [])
        # note がある行: OK 列の末尾に括弧書きで付ける
        if entry.get("note"):
            ok += f"（{entry['note']}）"
        ng = str(entry["ng"]).replace("|", "\\|")
        ok = ok.replace("|", "\\|")
        rows.append(f"| {ng} | {ok} |")
    return rows


def _leaked_match_values(entries: list[dict[str, object]], stdin: str, outside: str) -> list[str]:
    """照合の値（pattern・allow・examples）のうち、入力文書に無く表外に出た値を返却する。"""
    values: list[str] = []
    for entry in entries:
        examples = as_mapping(entry.get("examples")) or {}
        values += [str(entry["pattern"])] if "pattern" in entry else []
        values += [str(value) for value in as_list(entry.get("allow")) or []]
        values += [str(value) for value in as_list(examples.get("hit")) or []]
        values += [str(value) for value in as_list(examples.get("pass")) or []]
    # 入力の本文に含まれる値は、変換が追加した値でなくても表の外に出るため除く
    return [value for value in values if value not in stdin and value in outside]


def test_normal(run_script: RunScript) -> None:
    """規約を、group の階層を見出しにした Markdown にする（正常系）。"""
    # 準備
    stdin = (
        "id: convention-writing-style\n"
        "kind: rule\n"
        "name: 文章の書き方\n"
        "description: 文章の確認表と語の選び方を定める。\n"
        "items:\n"
        "  - id: overview\n"
        "    name: 概要\n"
        "    body: |-\n"
        f"{_indent(_BODY_OVERVIEW)}\n"
        "  - id: word-choice-01\n"
        "    group: 語の選び方\n"
        "    name: 文章でない所の語の選び方\n"
        "    body: |-\n"
        f"{_indent(_BODY_LABEL)}\n"
        "  - id: word-choice-principle-01\n"
        "    group: 語の選び方 > 原則\n"
        "    name: 対応表に無い語の判断\n"
        "    body: |-\n"
        f"{_indent(_BODY_PRINCIPLE)}\n"
        "  - id: word-choice-principle-02\n"
        "    group: 語の選び方 > 原則\n"
        "    name: 語の選び方の原則表\n"
        "    body: 原則の表\n"
        "related:\n"
        "  - to: flowchart-word-choice\n"
        "    type: references\n"
        "    when: 迷った場合\n"
        "  - to: convention-keep-existing-text\n"
        "    type: see_also\n"
        "    when: 既存の文書を編集する場合\n"
    )
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    lines = result.stdout.split("\n")
    # 「## 語の選び方」から「### 原則」までの間に、別の ## の見出しが無い
    between = result.stdout.split("\n## 語の選び方\n", 1)[1].split("\n### 原則\n", 1)[0]
    related = result.stdout.split("## 関連\n", 1)[1]
    assert result.exit_code == 0
    assert result.stdout.startswith("# 文章の書き方\n")
    assert "\n## " not in between
    assert lines.count("### 原則") == 1
    assert _BODY_OVERVIEW in result.stdout
    assert _BODY_LABEL in result.stdout
    assert _BODY_PRINCIPLE in result.stdout
    assert [line for line in related.split("\n") if line.startswith("- ")] == [
        "- [flowchart-word-choice](id:flowchart-word-choice)（references）: 迷った場合",
        "- [convention-keep-existing-text](id:convention-keep-existing-text)（see_also）: 既存の文書を編集する場合",
    ]


def test_normal_when_kind_specific_keys(run_script: RunScript, tmp_path: Path) -> None:
    """種類に固有のキーを、スキーマの title を見出しにした節で出す（正常系）。"""
    # 準備: 固有キーの title を持つ種類のスキーマと共通メタデータのスキーマを、配信元の schemas/ に配置する
    (tmp_path / "schemas").mkdir()
    shutil.copy(_COMMON_SCHEMA, tmp_path / "schemas" / "knowledge-common.schema.yaml")
    # arguments の要素は $defs を $ref で指し、scenes は中にあるキーの title を持つ
    (tmp_path / "schemas" / "sample.schema.yaml").write_text(
        "properties:\n"
        "  arguments:\n"
        "    title: 引数\n"
        "    items:\n"
        "      $ref: '#/$defs/argument'\n"
        "  preconditions:\n"
        "    title: 事前条件\n"
        "  scenes:\n"
        "    title: 使用する場面\n"
        "    properties:\n"
        "      fits:\n"
        "        title: 有効な場面\n"
        "  level:\n"
        "    title: 確信度\n"
        "    enum: [high, low]\n"
        "$defs:\n"
        "  argument:\n"
        "    properties:\n"
        "      name:\n"
        "        title: 引数名\n"
        "      description:\n"
        "        title: 説明\n",
        encoding="utf-8",
    )
    shutil.copy(_ROOT / "project-index.yaml", tmp_path / "project-index.yaml")
    stdin = (
        "id: text-review\n"
        "kind: sample\n"
        "name: 文章の点検\n"
        "description: 文章を点検する。\n"
        "arguments:\n"
        "  - name: target\n"
        "    description: 点検する範囲\n"
        "preconditions:\n"
        "  - 作業ツリーがある\n"
        "  - 規約を読める\n"
        "scenes:\n"
        "  fits:\n"
        "    - 配信の冒頭\n"
        "    - 話題の切り替え\n"
        "level: low\n"
        "items:\n"
        "  - id: overview\n"
        "    name: 概要\n"
        "    body: スキルの概要\n"
    )
    # 実行
    result = run_script("knowledge_markdown", tmp_path, stdin)
    # 検証
    assert result.exit_code == 0
    assert '## 引数\n\n<!-- table: {"kind": "data"} -->\n\n' in result.stdout
    assert "| target | 点検する範囲 |" in result.stdout
    assert "## 事前条件\n\n- 作業ツリーがある\n- 規約を読める\n" in result.stdout
    # 表の列名は $defs 要素のスキーマが持つ title
    assert "| 引数名 | 説明 |" in result.stdout
    # オブジェクト内の配列は、キーの title を出す行と 1 段下げた要素の箇条書き
    assert "## 使用する場面\n\n- 有効な場面\n  - 配信の冒頭\n  - 話題の切り替え\n" in result.stdout
    # 列挙は値のまま
    assert "## 確信度\n\nlow\n" in result.stdout
    # JSON 文字列の値が出ない
    assert '["' not in result.stdout
    assert '{"' not in result.stdout.replace('<!-- table: {"kind": "data"} -->', "")


def test_normal_when_knowhow(run_script: RunScript) -> None:
    """ノウハウの文書を、ノウハウ用スキーマの title を見出しにしたセクションで出す（正常系）。"""
    # 準備: リポジトリの project-index.yaml と schemas/knowhow.schema.yaml で変換する
    stdin = (_ROOT / "docs" / "knowhow" / "knowhow-design-site-genre.yaml").read_text(
        encoding="utf-8"
    )
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    assert result.exit_code == 0
    assert result.stdout.startswith("# サイトジャンルの雰囲気からデザイン候補を出し分ける\n")
    assert "\n## 従う必要\n\nreference\n" in result.stdout
    assert "\n## 使用する場面\n" in result.stdout
    assert "\n## 実例\n" in result.stdout
    assert "\n## 裏付け\n" in result.stdout
    assert "\n## 確信度\n\nlow\n" in result.stdout
    assert (
        "| 地域・行政 | 装飾を配置せず、高いコントラストと太いフォーカス枠 | GOV |" in result.stdout
    )


def test_error_when_schema_missing(run_script: RunScript) -> None:
    """kind のスキーマが無ければ変換せずに終わる（異常系）。"""
    # 準備
    stdin = "id: a\nkind: missing\nname: A\ndescription: A の文書\n"
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "schemas/missing.schema.yaml" in result.stderr


def test_error_when_invalid_yaml(run_script: RunScript) -> None:
    """読めない入力は変換せずに終わる（異常系）。"""
    # 準備
    stdin = "items:\n  - id: a\n    name: [\n"
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    assert result.exit_code == 1
    assert " 行目: YAML として読めません" in result.stderr


def test_normal_when_embed_marker(run_script: RunScript) -> None:
    """項目本文の埋め込みマーカーを、ID の対応表から作る NG・OK 表に置き換える（正常系）。"""
    # 準備
    word_list = cast("dict[str, object]", load_safe(_WORD_LIST.read_text(encoding="utf-8")))
    entries = cast("list[dict[str, object]]", word_list["entries"])
    stdin = _embed_rule(_BODY_EMBED)
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    table, outside = _split_word_list_table(result.stdout)
    assert result.exit_code == 0
    assert table == _word_list_rows(entries)
    assert result.stdout.count("<!-- embed: word-list-ai-slop -->") == 1
    assert "```markdown\n<!-- embed: word-list-ai-slop -->\n```" in result.stdout
    assert _leaked_match_values(entries, stdin, outside) == []


def test_normal_when_embed_target_missing(run_script: RunScript) -> None:
    """ID の対応表が無いマーカーは、変換を失敗させずに展開できない理由を出す（正常系）。"""
    # 実行
    result = run_script("knowledge_markdown", _ROOT, _embed_rule("<!-- embed: missing -->"))
    # 検証
    assert result.exit_code == 0
    assert "> [!WARNING]\n> 埋め込めません: missing の対応表がありません" in result.stdout


def test_error_when_word_list_unreadable(run_script: RunScript, tmp_path: Path) -> None:
    """対応表のファイルが読めなければ変換せずに終わる（異常系）。"""
    # 準備
    shutil.copytree(_ROOT / "schemas", tmp_path / "schemas")
    shutil.copy(_ROOT / "project-index.yaml", tmp_path / "project-index.yaml")
    (tmp_path / "docs" / "word-list").mkdir(parents=True)
    (tmp_path / "docs" / "word-list" / "broken.yaml").write_text(
        "entries:\n  - ng: [\n", encoding="utf-8"
    )
    # 実行
    result = run_script("knowledge_markdown", tmp_path, _embed_rule("<!-- embed: x -->"))
    # 検証
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "docs/word-list/broken.yaml の " in result.stderr
    assert " 行目が読めません" in result.stderr


def test_normal_when_common_key_added(run_script: RunScript, tmp_path: Path) -> None:
    """共通メタデータのスキーマに追加したキーを、変換を修正せずに本文に出さない（正常系）。"""
    # 準備: リポジトリの schemas/ を写し、共通のメタデータに owner を追加する
    shutil.copytree(_ROOT / "schemas", tmp_path / "schemas")
    common_path = tmp_path / "schemas" / "knowledge-common.schema.yaml"
    # $defs・metadata・properties の 3 段マッピングの下に、プロパティのスキーマが並ぶ
    common = cast(
        "dict[str, dict[str, dict[str, dict[str, object]]]]",
        load_safe(common_path.read_text(encoding="utf-8")),
    )
    common["$defs"]["metadata"]["properties"]["owner"] = {"type": "string", "title": "所有者"}
    # JSON は YAML として読めるため、そのまま書き出す
    common_path.write_text(json.dumps(common, ensure_ascii=False), encoding="utf-8")
    stdin = _RULE_DOC + "owner: 所有者の値\n"
    # 実行
    result = run_script("knowledge_markdown", tmp_path, stdin)
    # 検証
    assert result.exit_code == 0
    assert "所有者" not in result.stdout
    assert "owner" not in result.stdout


def test_error_when_common_schema_unreadable(run_script: RunScript, tmp_path: Path) -> None:
    """共通メタデータのスキーマが無ければ、何も出力せずに理由を標準エラーへ出す（異常系）。"""
    # 準備: リポジトリの schemas/ を写し、共通メタデータのスキーマのみを削除する
    shutil.copytree(_ROOT / "schemas", tmp_path / "schemas")
    (tmp_path / "schemas" / "knowledge-common.schema.yaml").unlink()
    # 実行
    result = run_script("knowledge_markdown", tmp_path, _RULE_DOC)
    # 検証
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "schemas/knowledge-common.schema.yaml" in result.stderr


# 手順書の構成図と補足
_GUIDE_DIAGRAM = "<!-- map -->\n\n```mermaid\nflowchart LR\n  user([利用者])\n```\n\n<!-- /map -->"
_GUIDE_MECHANISM_BODY = "- 補足の行"


def _guide_block(text: str) -> str:
    """YAML の mechanism.diagram のブロックの本文として、各行に 4 つの空白を付ける。"""
    return "\n".join(f"    {line}" if line else "" for line in text.split("\n"))


def _guide_title(key: str) -> str:
    """リポジトリの手順書のスキーマから、キーの title を引く。"""
    schema = cast(
        "dict[str, object]", load_safe((_ROOT / "schemas" / "guide.schema.yaml").read_text())
    )
    properties = cast("dict[str, dict[str, object]]", schema["properties"])
    return str(properties[key]["title"])


def _guide_item_title(key: str, child: str) -> str:
    """リポジトリの手順書のスキーマから、配列の要素のキーの title を引く。"""
    schema = cast(
        "dict[str, object]", load_safe((_ROOT / "schemas" / "guide.schema.yaml").read_text())
    )
    properties = cast("dict[str, dict[str, object]]", schema["properties"])
    items = cast("dict[str, dict[str, dict[str, object]]]", properties[key]["items"])
    return str(items["properties"][child]["title"])


def test_normal_when_guide(run_script: RunScript) -> None:
    """使い方の手順書を、見出しの無い冒頭リードと各セクションの並びにする（正常系）。"""
    # 準備
    stdin = (
        "id: guide-a\n"
        "kind: guide\n"
        "name: 手順の名前\n"
        "description: 検索用の概要文。\n"
        "lead: 冒頭リードの文です。\n"
        "mechanism:\n"
        "  diagram: |-\n"
        f"{_guide_block(_GUIDE_DIAGRAM)}\n"
        f"  body: '{_GUIDE_MECHANISM_BODY}'\n"
        "prerequisites:\n"
        "  - item: uv\n"
        "    description: 入っている\n"
        "  - item: git\n"
        "    description: 入っている\n"
        "steps:\n"
        "  - body: 1 つ目の手順。\n"
        "  - body: |-\n"
        "      2 つ目の手順。\n"
        "      続きの文。\n"
        "\n"
        "      ```bash\n"
        "      uv sync\n"
        "      ```\n"
        "  - body: 3 つ目の手順。\n"
        "tips:\n"
        "  - title: 1 つ目の Tip\n"
        "    body: Tip の本文 1。\n"
        "  - title: 2 つ目の Tip\n"
        "    body: Tip の本文 2。\n"
        "troubleshooting:\n"
        "  - problem: 動かない\n"
        "    solution: 起動する\n"
        "  - problem: 開かない\n"
        "    solution: 再接続する\n"
        "related:\n"
        "  - to: guide-b\n"
        "    type: references\n"
        "    when: 続けて実行する場合\n"
    )
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    blocks = result.stdout.split("\n\n")
    headings = [line for line in result.stdout.split("\n") if line.startswith("## ")]
    steps = result.stdout.split(f"## {_guide_title('steps')}\n\n", 1)[1].split("\n\n## ", 1)[0]
    assert result.exit_code == 0
    assert blocks[0] == "# 手順の名前"
    assert blocks[1] == "冒頭リードの文です。"
    assert "検索用の概要文。" not in result.stdout
    assert headings == [
        f"## {_guide_title('mechanism')}",
        f"## {_guide_title('prerequisites')}",
        f"## {_guide_title('steps')}",
        f"## {_guide_title('tips')}",
        f"## {_guide_title('troubleshooting')}",
        "## 関連",
    ]
    assert f"{_GUIDE_DIAGRAM}\n\n{_GUIDE_MECHANISM_BODY}" in result.stdout
    item, description = (
        _guide_item_title("prerequisites", "item"),
        _guide_item_title("prerequisites", "description"),
    )
    assert (
        f"| {item} | {description} |\n| --- | --- |\n| uv | 入っている |\n| git | 入っている |"
        in (result.stdout)
    )
    problem, solution = (
        _guide_item_title("troubleshooting", "problem"),
        _guide_item_title("troubleshooting", "solution"),
    )
    assert (
        f"| {problem} | {solution} |\n| --- | --- |\n| 動かない | 起動する |\n| 開かない | 再接続する |"
        in (result.stdout)
    )
    assert steps.startswith(
        "1. 1 つ目の手順。\n\n2. 2 つ目の手順。\n   続きの文。\n\n   ```bash\n   uv sync\n   ```\n\n3. 3 つ目の手順。"
    )
    assert (
        "### 1 つ目の Tip\n\nTip の本文 1。\n\n### 2 つ目の Tip\n\nTip の本文 2。" in result.stdout
    )


def test_normal_when_guide_optional_sections_empty(run_script: RunScript) -> None:
    """手順書の任意のキーが無いか 0 件なら、そのセクションを描かない（正常系）。"""
    # 準備
    diagram = _guide_block(_GUIDE_DIAGRAM)
    stdin = (
        "id: guide-a\n"
        "kind: guide\n"
        "name: 手順の名前\n"
        "description: 検索用の概要文。\n"
        "lead: 冒頭リードの文です。\n"
        "mechanism:\n"
        "  diagram: |-\n"
        f"{diagram}\n"
        "prerequisites: []\n"
        "steps:\n"
        "  - body: 手順。\n"
    )
    # 実行
    result = run_script("knowledge_markdown", _ROOT, stdin)
    # 検証
    headings = [line for line in result.stdout.split("\n") if line.startswith("## ")]
    mechanism = result.stdout.split(f"## {_guide_title('mechanism')}\n\n", 1)[1].split(
        "\n\n## ", 1
    )[0]
    assert result.exit_code == 0
    assert headings == [f"## {_guide_title('mechanism')}", f"## {_guide_title('steps')}"]
    assert mechanism == _GUIDE_DIAGRAM
    assert "\n\n\n" not in result.stdout
