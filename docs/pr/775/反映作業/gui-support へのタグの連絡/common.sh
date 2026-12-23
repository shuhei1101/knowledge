# gui-support へのタグの連絡で、各スクリプトが共有する値と処理（. で読み込む）

REPO=shuhei1101/gui-support
ISSUE=311

# 1 つのスクリプトが行う通信は、最大 4 種類（fetch・コメントの一覧・投稿・投稿前の再判定）× 3 回 = 12 回
# 外側のコマンドの待ちの上限 300 秒から余裕 50% を除いた 300 ÷ 1.5 = 200 秒に収める
# 通信 1 回は打ち切り 8 秒 + 強制終了までの 2 秒 = 10 秒、再試行の間隔は最大 (1 + 2) 秒 × 4 種類 = 12 秒で、12 × 10 + 12 = 132 秒
# 打ち切りはハングの検知のみに使用し、実測した通信の最大（git 1.9 秒・gh 0.6 秒。2026-12-23 に 5 回・3 回）の 4 倍を上回る（規約『資源値の決め方』）
# GitHub のレートリミットの回復を待つ上限は、残りの 200 - 132 = 68 秒から 60 秒とし、超えるときは待たずに止める
LIMIT_SEC=8
KILL_AFTER_SEC=2
ATTEMPTS=3
RATE_WAIT_MAX_SEC=60

git_net() {
  timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" git "$@"
}

# 上限つきで gh を 1 回実行する。レートリミット（HTTP 403 / 429）で失敗したら、回復の時刻まで RATE_WAIT_MAX_SEC 秒以内なら待って 1 を返し、超えるなら回復の時刻を出して 2 を返す
gh_net() {
  ERR=$(mktemp)
  if timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" gh "$@" 2> "$ERR"; then
    rm -f "$ERR"
    return 0
  fi
  if grep -qiE 'HTTP (403|429)|rate limit' "$ERR"; then
    RESET=$(gh api rate_limit --jq .resources.core.reset 2>/dev/null || echo 0)
    WAIT=$((RESET - $(date +%s)))
    if [ "$WAIT" -gt "$RATE_WAIT_MAX_SEC" ]; then
      echo "GitHub のレートリミット: 回復の時刻 $(date -d "@$RESET" '+%Y-%m-%d %H:%M:%S %Z') まで待てません" >&2
      rm -f "$ERR"
      return 2
    fi
    [ "$WAIT" -le 0 ] || sleep "$WAIT"
  fi
  cat "$ERR" >&2
  rm -f "$ERR"
  return 1
}

# 指数バックオフ（1 秒・2 秒を上限とするジッター）で合計 ATTEMPTS 回まで実行する。待てないレートリミット（2）では再試行しない
retry() {
  N=1
  MAX=1
  while :; do
    RC=0
    "$@" || RC=$?
    if [ "$RC" -eq 0 ]; then
      return 0
    fi
    if [ "$RC" -eq 2 ] || [ "$N" -ge "$ATTEMPTS" ]; then
      return 1
    fi
    sleep "$(awk -v max="$MAX" -v seed="$$$N" 'BEGIN { srand(seed); print rand() * max }')"
    N=$((N + 1))
    MAX=$((MAX * 2))
  done
}

# 手順書のスキーマの contentMediaType を含むか
has_change() {
  [ "$(git show "$1:schemas/guide.schema.yaml" 2>/dev/null | grep -c 'contentMediaType: text/markdown')" -eq 8 ]
}

# 連絡するタグ。メッセージに (#775) を持つタグ、無ければ変更を含む最も古いタグ（取得に失敗したら 1 を返す）
find_tag() {
  retry git_net fetch --quiet origin --tags || return 1
  for T in $(git tag -l 'design-schemas/v*'); do
    if git tag -l --format='%(contents:subject)' "$T" | grep -qF '(#775)'; then
      echo "$T"
      return 0
    fi
  done
  for T in $(git tag -l --sort=v:refname 'design-schemas/v*'); do
    if has_change "$T"; then
      echo "$T"
      return 0
    fi
  done
}

# 投稿者が自分で、本文にタグと #775 を記載したコメントの ID（取得に失敗したら 1 を返す）
own_comment_ids() {
  ME=$(retry gh_net api user --jq .login) || return 1
  retry gh_net api --paginate "repos/$REPO/issues/$ISSUE/comments" \
    --jq ".[] | select(.user.login == \"$ME\" and (.body | contains(\"$1\")) and (.body | contains(\"#775\"))) | .id"
}
