#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

if ! TAG=$(find_tag); then
  echo "前提確認: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
if [ -z "$TAG" ]; then
  echo "コメントの削除: skipped（連絡するタグがありません）"
  exit 0
fi
if ! IDS=$(own_comment_ids "$TAG"); then
  echo "コメントの削除: failed（gh api repos/$REPO/issues/$ISSUE/comments が失敗しました）"
  exit 1
fi
if [ -z "$IDS" ]; then
  echo "コメントの削除: skipped（$TAG と #775 を記載した自分のコメントがありません）"
  exit 0
fi
for ID in $IDS; do
  if ! retry gh_net api -X DELETE "repos/$REPO/issues/comments/$ID" > /dev/null; then
    echo "コメントの削除: failed（gh api -X DELETE repos/$REPO/issues/comments/$ID が失敗しました）"
    exit 1
  fi
done
echo "コメントの削除: changed"
