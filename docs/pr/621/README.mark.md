# ブラウザーの API を直接呼ぶモジュールの単体テストを実ブラウザーで回す例外を規約に加える

## 概要

IndexedDB・Web Locks などブラウザーの API を直接呼ぶモジュールの単体テストを、Vitest のブラウザーモードで実ブラウザーの中で回せるようにする。

## 背景

[Issue #620](https://github.com/shuhei1101/knowledge/issues/620) の要望。
[shuhei1101/mindstella#778](https://github.com/shuhei1101/mindstella/pull/778) で、録音の断片を IndexedDB に残し、録音中のタブを Web Locks API で見分けるモジュールを作る。
jsdom には IndexedDB も Web Locks も無く、fake-indexeddb では jsdom の Blob が `{}` に化けるため、このモジュールの単体テストは `@vitest/browser-playwright` で Chromium と WebKit の中で回すと決めた（[確認事項のスレッド](https://github.com/shuhei1101/mindstella/pull/778#discussion_r4757675223)）。
規約『Unit / Component テスト』の `vitest-config-01` は `environment: "jsdom"` だけを定め、規約『テスト戦略』の `test-level-01` は実ブラウザーを使用するのを E2E だけにしている。

## 計画書

| ファイル | 中身 |
| --- | --- |
| [要件](./要件.mark.md) | 要望の整理と変更箇所の由来 |
| [文書](./文書.mark.md) | 規約『Unit / Component テスト』『テスト戦略』の計画書 |
