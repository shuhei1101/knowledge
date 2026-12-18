# Knowledge

どのプロジェクトでも共通で使用するコーディング規約・テンプレートを配置するリポジトリです。

ドキュメント: [https://shuhei1101.github.io/knowledge/](https://shuhei1101.github.io/knowledge/)

## 使い方

- project-index の配信元に登録すると、どの作業場所からでも dev-docs の画面と project-index の文書 MCP（`source: knowledge`）で文書を検索・取得できる（[knowledge を project-index の配信元に登録する](./docs/guide/導入/guide-setup-docs-mcp.yaml)）
- ノウハウ・単語の対応表・用語集・規約・判定フローチャート・判定表・チェックシート・使い方と、管理用 YAML（`files.yaml`）にある行のメタデータは、許可した作業場所から直コミットで登録できる（同じページの「knowledge へ直コミットできるようにする」）
- ファイルを触った際にヒットする規約を案内させる場合は、rule-inject の索引を適用する（[規約の索引を適用する](./docs/guide/規約の案内/guide-setup-apply-rule-index.yaml)）
- 書き込んだ中身にある AI slop の単語と置き換え先を通知させ、セッション開始時に文体の 5 ルールを注入させる場合は、プラグイン slop-check を追加する（[knowledge のプラグインを入れる](./docs/guide/導入/guide-setup-install-plugin.yaml)）

## 文書の検査

[project-index.yaml](./project-index.yaml) が指す全ての文書に、スキーマの検査と、スキーマで見られない決まり（ID の重複・参照の実在・対応表の `examples` が照合と合うか）の検査を適用します。
対応表のコピー（`plugins/slop-check/hooks/post-tool-use/word-list-ai-slop.json`）が原本と一致するかも確認します。
`.github/workflows/` の workflow ファイルがインターフェース定義と一致するかと、文書の map 図に誤りが無いかも確認します。
検査のスクリプトは [scripts/](./scripts/) にあります。

```bash
uv sync --script scripts/check_all.py
uv run --frozen --script scripts/check_all.py
```

1 行目は初回のみ実行してください。
