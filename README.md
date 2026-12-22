# Knowledge

どのプロジェクトでも共通で使用するコーディング規約・テンプレート・判定フローチャートを、AI エージェントと人が同じ場所から検索・参照できるリポジトリ。

[使い方](./docs/guide/) ・ [導入](./docs/guide/導入/guide-setup-docs-mcp.yaml) ・ [変更履歴](./docs/changelog.yaml)

```mermaid
flowchart LR
  user([利用者])
  agent[AI エージェント]
  docs[(Knowledge の文書)]
  user -->|作業を依頼する| agent
  agent -->|触るファイルに該当する規約を参照する| docs
  user -->|画面で文書を参照する| docs
```

## 主な機能

- [文書を検索・取得する](./docs/guide/導入/guide-setup-docs-mcp.yaml): どの作業場所からでも、dev-docs の画面と文書の MCP で規約を検索・取得できる
- [規約を案内させる](./docs/guide/規約の案内/guide-setup-apply-rule-index.yaml): ファイルを触った際に、そのファイルに該当する規約を AI エージェントへ案内する
- [規約の変更を取り込む](./docs/guide/規約の案内/guide-setup-import-rule-changes.yaml): develop の変更を取り込み、手元の規約を最新にする
- [書き込んだ文章を点検させる](./docs/guide/導入/guide-setup-install-plugin.yaml): 書き込んだ中身にある AI slop の単語と置き換え先を通知し、文体の 5 ルールを注入する

## 仕組み

```mermaid
flowchart LR
  user([利用者])

  subgraph pc[利用者の端末]
    claude[Claude Code]
    ruleinject[rule-inject]
    slop[slop-check]
    pindex[project-index]
    devdocs[dev-docs の画面]
  end

  docs[(Knowledge の文書)]
  admin([Knowledge の管理者])

  user -->|作業を依頼する| claude
  claude -->|ファイルを触る| ruleinject
  ruleinject -->|規約を案内する| claude
  claude -->|書き込む| slop
  claude -->|文書を検索する| pindex
  user -->|画面を開く| devdocs
  devdocs --> pindex
  pindex -->|配信する| docs
  docs ---|規約・テンプレートを更新する| admin
```

## 導入

```bash
claude plugin marketplace add shuhei1101/knowledge
claude plugin install knowledge@knowledge
claude plugin install slop-check@knowledge
```

dev-docs の画面と文書の MCP で参照する手順は [Knowledge を project-index の配信元に登録する](./docs/guide/導入/guide-setup-docs-mcp.yaml) を参照してください。

## ドキュメント

| タブ | 内容 |
| --- | --- |
| [使い方](./docs/guide/) | 機能ごとの手順書 |
| [設計書](./docs/architecture/) | アーキテクチャ図・非機能要件・シナリオ・インターフェース定義・開発コマンド・テスト実行方法 |
| [規約](./docs/rule/) | 規約・テンプレート・判定フローチャート・判定表・チェックシート・ノウハウ |

## ライセンス

[MIT](./LICENSE)
