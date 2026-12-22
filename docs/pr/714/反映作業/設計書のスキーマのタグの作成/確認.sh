#!/bin/sh
set -eu

# 一時的な通信エラーに備え、間隔を空けて合計 3 回まで実行する
retry() {
  N=1
  until "$@"; do
    if [ "$N" -ge 3 ]; then
      return 1
    fi
    sleep $((N * 2))
    N=$((N + 1))
  done
}

# この PR の変更を表すマーカー（配列 $3 が items の前に x-key: name を持つ）
has_x_key() {
  git show "$1:schemas/design/$2.schema.yaml" 2>/dev/null | awk -v key="$3:" '
    $1 == key { inside = 1; next }
    inside && $1 == "items:" { exit }
    inside && $1 == "x-key:" && $2 == "name" { found = 1; exit }
    END { exit !found }
  '
}
has_change() {
  has_x_key "$1" layout children && has_x_key "$1" scenario setup
}

# origin にある最新の design-schemas のタグ
latest_tag() {
  git ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*' | head -n 1 | sed 's#.*refs/tags/##'
}

if ! retry git fetch --quiet origin --tags; then
  echo "origin のタグの取得: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
LATEST=$(latest_tag)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST の children と setup の x-key: ok"
else
  echo "最新のタグ $LATEST の children と setup の x-key: failed"
  exit 1
fi
