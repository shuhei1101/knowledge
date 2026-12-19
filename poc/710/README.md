# PoC #710

- `samples.md`: 規約の悪い例・良い例（段落と表のセル）
- `../../scripts/lint/no-noun-no-chain.mjs`: (2) 連体化の「の」の連鎖を数える独自ルール
- `../../scripts/lint/no-suru-noun.mjs`: (3) サ変名詞＋する＋名詞（案 B）
- `sample.py`: 全文書の検査の出力から違反を `random.Random(687)` で 50 件抜き出す
