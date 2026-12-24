#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

# origin のタグを削除する。再試行で二重に削除しないよう、残っているかを先に確認する
delete_remote() {
  REMAINS=$(git_net ls-remote --tags --refs origin "refs/tags/$1") || return 1
  [ -z "$REMAINS" ] || git_net push --quiet origin ":refs/tags/$1"
}

if ! retry git_net fetch --quiet origin --tags; then
  echo "origin のタグの取得: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
if ! load_remote_tags; then
  echo "origin のタグの一覧: failed（git ls-remote --tags --refs origin 'design-schemas/v*' が失敗しました）"
  exit 1
fi
OWN="$(own_remote_tags) $(own_local_only_tags)"
OWN=$(echo $OWN)
if [ -z "$OWN" ]; then
  echo "タグの削除: skipped（メッセージに (#794) を持つタグがありません）"
  exit 0
fi
for TAG in $OWN; do
  if ! retry delete_remote "$TAG"; then
    echo "タグ $TAG の削除: failed（origin のタグを削除できません）"
    exit 1
  fi
  git tag -d "$TAG" > /dev/null 2>&1 || true
  echo "タグ $TAG の削除: changed"
done
