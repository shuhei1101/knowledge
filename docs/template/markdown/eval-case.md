# eval-case.md

**公開範囲**: public / internal

**タグ**

<!-- table: {"kind": "data"} -->
| タグの名前 | 主題 |
| --- | --- |
| {タグの名前} | true / false |
<!-- /table -->

**別名**

- {別名}

<!-- table: {"kind": "plain"} -->
| 項目 | 値 |
| --- | --- |
| 照合条件 | {照合条件} |
| 概要 | {概要} |
| 用途 | tune / holdout |
<!-- /table -->

**採点する観点**

<!-- table: {"kind": "data"} -->
| 観点の id | 採点基準の上書き | このケースのみの観点 |
| --- | --- | --- |
| {観点の id} | score: 0 / 0.25 / 0.5 / 0.75 / 1、description: {様子} | visibility: public / internal、aliases: ['{別名}']、inject_when: {照合条件}、title: {表示名}、method: rule / llm / human、tags: ['{タグ}']、question: {質問}、rubric: [{'score': '0 / 0.25 / 0.5 / 0.75 / 1', 'description': '{様子}'}]、pass: 0 / 0.25 / 0.5 / 0.75 / 1、check: {'function': '{関数}', 'args': {}, 'gate': 'true / false'} |
<!-- /table -->
