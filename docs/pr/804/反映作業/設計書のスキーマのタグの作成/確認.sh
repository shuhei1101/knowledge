#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

if ! retry git_net fetch --quiet origin --tags; then
  echo "origin のタグの取得: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
if ! load_remote_tags; then
  echo "最新の design-schemas のタグ: failed（git ls-remote --tags --refs origin 'design-schemas/v*' が失敗しました）"
  exit 1
fi
LATEST=$(printf '%s\n' "$REMOTE_TAGS" | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
RESULT=0
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST のスキーマ: ok"
else
  echo "最新のタグ $LATEST のスキーマ: failed"
  RESULT=1
fi
DOCUMENTED=$(documented_tag "$LATEST")
if [ -n "$DOCUMENTED" ] && printf '%s\n' "$REMOTE_TAGS" | grep -qxF "$DOCUMENTED" && has_change "$DOCUMENTED"; then
  echo "規約に記載されたタグ $DOCUMENTED: ok"
else
  echo "規約に記載されたタグ: failed（記載: ${DOCUMENTED:-なし}）"
  RESULT=1
fi
exit "$RESULT"
