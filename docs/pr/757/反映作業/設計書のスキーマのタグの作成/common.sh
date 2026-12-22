# 設計書のスキーマのタグの作成で、各スクリプトが共有する値と処理（. で読み込む）

# 1 つのスクリプトが行う通信は、最大 3 種類 × 3 回 = 9 回
# 外側のコマンドの待ちの上限 300 秒から余裕 50% を除いた 300 ÷ 1.5 = 200 秒に収める
# 再試行の間隔は最大 (1 + 2) 秒 × 3 種類 = 9 秒のため、通信 1 回は (200 - 9) ÷ 9 ≒ 21 秒以内にする
# 打ち切り 15 秒 + 強制終了までの 5 秒 = 20 秒で収まり、実測した git の通信の最大 2.4 秒（2026-12-22 に fetch・ls-remote を 5 回ずつ）を上回る
# ハングの検知のみに使用する（規約『資源値の決め方』）
LIMIT_SEC=15
KILL_AFTER_SEC=5
ATTEMPTS=3

# 上限つきで git の通信を 1 回実行する
git_net() {
  timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" git "$@"
}

# 一時的な通信エラーに備え、指数バックオフ（1 秒・2 秒を上限とするジッター）で合計 ATTEMPTS 回まで実行する
retry() {
  N=1
  MAX=1
  until "$@"; do
    if [ "$N" -ge "$ATTEMPTS" ]; then
      return 1
    fi
    sleep "$(awk -v max="$MAX" -v seed="$$$N" 'BEGIN { srand(seed); print rand() * max }')"
    N=$((N + 1))
    MAX=$((MAX * 2))
  done
}

# タグに含める変更（テスト実行方法のスキーマの examples にある gh run watch が、全て --interval 30 を持つ）
has_change() {
  WATCHES=$(git show "$1:schemas/design/test_procedure.schema.yaml" 2>/dev/null | grep -oE 'gh run watch "\$run_id"( --interval [0-9]+)?') || return 1
  ! printf '%s\n' "$WATCHES" | grep -qv -- ' --interval 30$'
}

# origin にある最新の design-schemas のタグ
latest_tag() {
  TAGS=$(retry git_net ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*') || return 1
  printf '%s\n' "$TAGS" | head -n 1 | sed 's#.*refs/tags/##'
}
