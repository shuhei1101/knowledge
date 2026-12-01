#!/bin/sh
set -eu

git fetch --quiet origin --tags
LATEST=$(git tag -l 'design-schemas/v*' --sort=-v:refname | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if git show "$LATEST:schemas/design/review_checklist.schema.yaml" 2>/dev/null | grep -q '^        description: 参照するノウハウの文書の ID。$'; then
  echo "最新のタグ $LATEST の確認観点の表の knowhow[].refs の説明: ok"
else
  echo "最新のタグ $LATEST の確認観点の表の knowhow[].refs の説明: failed"
  exit 1
fi
