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
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST の schemas/design/module_file.schema.yaml: ok"
else
  echo "最新のタグ $LATEST の schemas/design/module_file.schema.yaml: failed"
  exit 1
fi
