#!/bin/sh
set -eu

git fetch --quiet origin --tags
LATEST=$(git tag -l 'design-schemas/v*' --sort=-v:refname | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
SCHEMA=$(git show "$LATEST:schemas/design/agent.schema.yaml" 2>/dev/null || true)
if printf '%s\n' "$SCHEMA" | grep -q '^  scope:$' && ! printf '%s\n' "$SCHEMA" | grep -q '^  name:$'; then
  echo "最新のタグ $LATEST のエージェントの定義の識別子のキー scope: ok"
else
  echo "最新のタグ $LATEST のエージェントの定義の識別子のキー scope: failed"
  exit 1
fi
