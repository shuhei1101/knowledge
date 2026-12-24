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
FOUND=0
for TAG in $(git tag -l 'design-schemas/v*'); do
  if git tag -l --format='%(contents:subject)' "$TAG" | grep -qF '(#790)'; then
    if ! retry delete_remote "$TAG"; then
      echo "タグ $TAG の削除: failed（origin のタグを削除できません）"
      exit 1
    fi
    git tag -d "$TAG" > /dev/null
    echo "タグ $TAG の削除: changed"
    FOUND=1
  fi
done
if [ "$FOUND" -eq 0 ]; then
  echo "タグの削除: skipped（メッセージに (#790) を持つタグがありません）"
fi
