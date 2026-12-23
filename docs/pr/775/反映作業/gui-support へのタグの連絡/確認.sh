#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

if ! find_tag || [ -z "$TAG" ]; then
  echo "連絡するタグ: failed（手順書のスキーマの contentMediaType を含む design-schemas のタグが origin にありません）"
  exit 1
fi
if ! load_me || ! retry list_own_ids; then
  echo "$REPO#$ISSUE のコメント: failed（gh api が失敗しました）"
  exit 1
fi
if [ -n "$IDS" ]; then
  echo "$REPO#$ISSUE の $TAG を記載したコメント: ok（$(echo $IDS)）"
else
  echo "$REPO#$ISSUE の $TAG を記載したコメント: failed"
  exit 1
fi
