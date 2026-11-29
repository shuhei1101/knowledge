#!/bin/sh
set -eu

git fetch --quiet origin --tags
LATEST=$(git tag -l 'design-schemas/v*' --sort=-v:refname | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if git show "$LATEST:schemas/design/agent_flow.schema.yaml" 2>/dev/null | grep -q '^        - per_section$'; then
  echo "最新のタグ $LATEST のエージェントフローの unit の per_section: ok"
else
  echo "最新のタグ $LATEST のエージェントフローの unit の per_section: failed"
  exit 1
fi
