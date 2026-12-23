#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

if ! find_tag; then
  echo "前提確認: failed（origin の design-schemas のタグを取得できません）"
  exit 1
fi
if [ -z "$TAG" ]; then
  echo "コメントの削除: skipped（連絡するタグがありません）"
  exit 0
fi
if ! load_me || ! retry list_own_ids; then
  echo "コメントの削除: failed（gh api repos/$REPO/issues/$ISSUE/comments が失敗しました）"
  exit 1
fi
if [ -z "$IDS" ]; then
  echo "コメントの削除: skipped（$TAG と #775 を記載した自分のコメントがありません）"
  exit 0
fi
# 削除の再試行で 404 にならないよう、毎回の試行で残っている ID を取り直してから削除する
delete_all() {
  list_own_ids || return $?
  for ID in $IDS; do
    gh_net api -X DELETE "repos/$REPO/issues/comments/$ID" || return $?
  done
}
if ! retry delete_all; then
  echo "コメントの削除: failed（gh api -X DELETE repos/$REPO/issues/comments/{ID} が失敗しました）"
  exit 1
fi
echo "コメントの削除: changed"
