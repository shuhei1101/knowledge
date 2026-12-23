# design-schemas のタグの作成で、各スクリプトが共有する値と処理（. で読み込む）

# 1 つのスクリプトが行う通信は、最大 3 種類（fetch・ls-remote・push）× 3 回 = 9 回
# 外側のコマンドの待ちの上限 300 秒から余裕 50% を除いた 300 ÷ 1.5 = 200 秒に収める
# 通信 1 回は打ち切り 8 秒 + 強制終了までの 2 秒 = 10 秒、再試行の間隔は最大 (1 + 2) 秒 × 3 種類 = 9 秒で、9 × 10 + 9 = 99 秒
# 打ち切りはハングの検知のみに使用し、実測した git の通信の最大 1.9 秒（2026-12-23 に fetch・ls-remote を 5 回ずつ）の 4 倍を上回る（規約『資源値の決め方』）
LIMIT_SEC=8
KILL_AFTER_SEC=2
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

# タグに含める変更（手順書のスキーマで Markdown を持つ 8 つのキーが contentMediaType: text/markdown を持つ）
has_change() {
  [ "$(git show "$1:schemas/guide.schema.yaml" 2>/dev/null | grep -c 'contentMediaType: text/markdown')" -eq 8 ]
}

# origin にある最新の design-schemas のタグ（取得に失敗したら 1 を返し、タグが無ければ空を出す）
latest_tag() {
  TAGS=$(retry git_net ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*') || return 1
  printf '%s\n' "$TAGS" | head -n 1 | sed 's#.*refs/tags/##'
}

# 手元のタグのうち、メッセージに (#775) を持つタグ
own_tags() {
  for T in $(git tag -l 'design-schemas/v*'); do
    if git tag -l --format='%(contents:subject)' "$T" | grep -qF '(#775)'; then
      echo "$T"
    fi
  done
}
