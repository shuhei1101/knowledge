# 種別とSchema

種別の Schema を読み込み、種別の一覧と `$ref` の解決先を持つ。

**ID**: MOD-1

## 構成図

### 全体

**図**

<!-- map -->

<!-- map: {"title": "図"} -->

```mermaid
flowchart LR
  resolver["種別の解決"] -.-> registry["種別の一覧"]
  registry -.-> loader["Schema の読み込み"]
```

<!-- /map -->

<!-- /map -->

## 補足

### 依存の決まり

**依存の決まり**

- 種別の解決は、Schema の読み込みを直接呼ばない
- ほかの分類からは、種別の解決のみを呼ぶ
