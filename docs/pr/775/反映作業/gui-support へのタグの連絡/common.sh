# gui-support へのタグの連絡で、各スクリプトが共有する値と処理（. で読み込む）

REPO=shuhei1101/gui-support
ISSUE=311

# 通信の最大の回数（再試行は retry の 1 層のみ。retry の中の関数は通信を 1 回ずつ行う）
#   実行.sh: fetch 3・ls-remote 3・api user 3・コメントの一覧 3・投稿 3 × (再判定 1 + 投稿 1) = 21 回
# 外側のコマンドの待ちの上限 300 秒から余裕 50% を除いた 300 ÷ 1.5 = 200 秒に収める
# 通信 1 回は打ち切り 5 秒 + 強制終了までの 1 秒 = 6 秒、再試行の間隔は最大 (1 + 2) 秒 × 5 種類 = 15 秒で、21 × 6 + 15 = 141 秒
# 打ち切りはハングの検知のみに使用し、実測した通信の最大（git 1.9 秒・gh 0.6 秒。2026-12-23 に 5 回・3 回）の 2.5 倍を上回る（規約『資源値の決め方』）
# GitHub のレートリミットの回復を待つ時間（回復の時刻の取得を含む）は、スクリプト全体の合計で 200 - 141 = 59 秒以内の 55 秒とし、超えるときは待たずに止める
LIMIT_SEC=5
KILL_AFTER_SEC=1
ATTEMPTS=3
RATE_WAIT_TOTAL_MAX_SEC=55
RATE_WAITED_SEC=0

# gh の出力は、変数の更新を保つためにコマンド置換を使用せず、このファイルへ記載する
GH_OUT=$(mktemp)
GH_ERR=$(mktemp)
trap 'rm -f "$GH_OUT" "$GH_ERR"' EXIT

git_net() {
  timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" git "$@"
}

# 上限つきで gh を 1 回実行し、標準出力を GH_OUT に記載する。
# レートリミット（HTTP 403 / 429）で失敗したら、待ちの合計が上限に収まる場合は回復の時刻まで待って 1 を返し、収まらない場合は回復の時刻を出して 2 を返す
gh_net() {
  if timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" gh "$@" > "$GH_OUT" 2> "$GH_ERR"; then
    return 0
  fi
  cat "$GH_ERR" >&2
  if ! grep -qiE 'HTTP (403|429)|rate limit' "$GH_ERR"; then
    return 1
  fi
  START=$(date +%s)
  RESET=$(timeout -k "$KILL_AFTER_SEC" "$LIMIT_SEC" gh api rate_limit --jq .resources.core.reset 2>/dev/null) || RESET=
  if [ -z "$RESET" ]; then
    echo "GitHub のレートリミット: 回復の時刻を取得できません" >&2
    return 2
  fi
  NOW=$(date +%s)
  WAIT=$((RESET - NOW))
  [ "$WAIT" -ge 0 ] || WAIT=0
  if [ $((RATE_WAITED_SEC + NOW - START + WAIT)) -gt "$RATE_WAIT_TOTAL_MAX_SEC" ]; then
    echo "GitHub のレートリミット: 回復の時刻 $(date -d "@$RESET" '+%Y-%m-%d %H:%M:%S %Z') まで待てません" >&2
    return 2
  fi
  sleep "$WAIT"
  RATE_WAITED_SEC=$((RATE_WAITED_SEC + $(date +%s) - START))
  return 1
}

# 指数バックオフ（1 秒・2 秒を上限とするジッター）で合計 ATTEMPTS 回まで実行する。待てないレートリミット（2）では再試行しない
retry() {
  RETRY_N=1
  RETRY_MAX=1
  while :; do
    RETRY_RC=0
    "$@" || RETRY_RC=$?
    if [ "$RETRY_RC" -eq 0 ]; then
      return 0
    fi
    if [ "$RETRY_RC" -eq 2 ] || [ "$RETRY_N" -ge "$ATTEMPTS" ]; then
      return 1
    fi
    sleep "$(awk -v max="$RETRY_MAX" -v seed="$$$RETRY_N" 'BEGIN { srand(seed); print rand() * max }')"
    RETRY_N=$((RETRY_N + 1))
    RETRY_MAX=$((RETRY_MAX * 2))
  done
}

# 手順書のスキーマの contentMediaType を含むか
has_change() {
  [ "$(git show "$1:schemas/guide.schema.yaml" 2>/dev/null | grep -c 'contentMediaType: text/markdown')" -eq 8 ]
}

# 連絡するタグを TAG に入れる。origin にあるタグのうち、メッセージに (#775) を持つタグ、無ければ変更を含む最も古いタグ（取得に失敗したら 1 を返す）
find_tag() {
  TAG=
  retry git_net fetch --quiet origin --tags || return 1
  LIST=$(retry git_net ls-remote --tags --refs --sort=v:refname origin 'design-schemas/v*') || return 1
  REMOTE_TAGS=$(printf '%s\n' "$LIST" | sed -n 's#.*refs/tags/##p')
  for T in $REMOTE_TAGS; do
    if git tag -l --format='%(contents:subject)' "$T" | grep -qF '(#775)'; then
      TAG=$T
      return 0
    fi
  done
  for T in $REMOTE_TAGS; do
    if has_change "$T"; then
      TAG=$T
      return 0
    fi
  done
}

# 自分のログイン名を ME に入れる（取得に失敗したら 1 を返す）
load_me() {
  retry gh_net api user --jq .login || return 1
  ME=$(cat "$GH_OUT")
}

# 投稿者が自分で、本文に TAG と #775 を記載したコメントの ID を IDS に入れる。通信は 1 回で、gh_net の終了コードを返す
list_own_ids() {
  gh_net api --paginate "repos/$REPO/issues/$ISSUE/comments" \
    --jq ".[] | select(.user.login == \"$ME\" and (.body | contains(\"$TAG\")) and (.body | contains(\"#775\"))) | .id" || return $?
  IDS=$(cat "$GH_OUT")
}
