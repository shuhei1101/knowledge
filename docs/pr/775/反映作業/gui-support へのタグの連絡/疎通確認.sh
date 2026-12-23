#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

if retry gh_net api "repos/$REPO/issues/$ISSUE" --jq .state; then
  echo "$REPO#$ISSUE の参照: ok（$(cat "$GH_OUT")）"
else
  echo "$REPO#$ISSUE の参照: failed（gh api repos/$REPO/issues/$ISSUE が失敗しました）"
  exit 1
fi
if retry git_net ls-remote --tags --refs origin 'design-schemas/*' > /dev/null 2>&1; then
  echo "origin のタグの一覧: ok"
else
  echo "origin のタグの一覧: failed（git ls-remote --tags --refs origin 'design-schemas/*' が失敗しました）"
  exit 1
fi
