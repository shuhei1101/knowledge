# 設計書のスキーマのタグの作成で、各スクリプトが共有する値と処理（. で読み込む）

# 通信 1 回の上限は、ネットワークの応答を待つ上限の下限値 60 秒（実測した git の通信の最大 1.9 秒の 3 倍より長い）
# スクリプト全体の上限は、外側のコマンドの待ちの上限 600 秒から余裕 50% を除いた 600 ÷ 1.5 = 400 秒
# 再試行を含む通信は全体の上限の残り時間に収め、残り時間が無くなったら再試行しない
LIMIT_SEC=60
KILL_AFTER_SEC=2
TOTAL_SEC=400
ATTEMPTS=3
DEADLINE=$(($(date +%s) + TOTAL_SEC))

# 上限つきで git の通信を 1 回実行する
git_net() {
  LEFT=$((DEADLINE - $(date +%s) - KILL_AFTER_SEC))
  if [ "$LEFT" -le 0 ]; then
    echo "全体の上限 ${TOTAL_SEC} 秒（common.sh の TOTAL_SEC）に達しました" >&2
    return 1
  fi
  if [ "$LEFT" -gt "$LIMIT_SEC" ]; then
    LEFT=$LIMIT_SEC
  fi
  RC=0
  timeout -k "$KILL_AFTER_SEC" "$LEFT" git "$@" || RC=$?
  if [ "$RC" -eq 124 ] || [ "$RC" -eq 137 ]; then
    echo "git $1 が ${LEFT} 秒（common.sh の LIMIT_SEC・TOTAL_SEC）で終わりません" >&2
  fi
  return "$RC"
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

# タグに含める変更（インターフェース定義の記載例 2 が .venv をキャッシュせず、enable-cache: false を指定していない）
has_change() {
  CONTENT=$(git show "$1:schemas/design/interface.schema.yaml" 2>/dev/null) || return 1
  printf '%s\n' "$CONTENT" | grep -qF '`.venv` はキャッシュしない' || return 1
  ! printf '%s\n' "$CONTENT" | grep -qF 'enable-cache: false'
}

# origin にある design-schemas のタグの名前を、バージョンの降順で REMOTE_TAGS に入れる（取得に失敗したら 1 を返す）
load_remote_tags() {
  LIST=$(retry git_net ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*') || return 1
  REMOTE_TAGS=$(printf '%s\n' "$LIST" | sed -n 's#.*refs/tags/##p')
}

# 名前がメッセージに (#836) を持つ手元のタグか
is_own_tag() {
  git tag -l --format='%(contents:subject)' "$1" | grep -qF '(#836)'
}

# origin にもある、メッセージに (#836) を持つタグ（load_remote_tags と fetch --tags の後に呼ぶ）
own_remote_tags() {
  for T in $REMOTE_TAGS; do
    if is_own_tag "$T"; then
      echo "$T"
    fi
  done
}

# 手元にのみある、メッセージに (#836) を持つタグ（load_remote_tags の後に呼ぶ）
own_local_only_tags() {
  for T in $(git tag -l 'design-schemas/v*'); do
    if is_own_tag "$T" && ! printf '%s\n' "$REMOTE_TAGS" | grep -qxF "$T"; then
      echo "$T"
    fi
  done
}
