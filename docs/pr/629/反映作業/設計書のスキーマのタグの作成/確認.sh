#!/bin/sh
set -eu

git fetch --quiet origin --tags
LATEST=$(git tag -l 'design-schemas/v*' --sort=-v:refname | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if git show "$LATEST:schemas/design/interface.schema.yaml" 2>/dev/null | grep -q 'common.schema.yaml#/\$defs/test_file'; then
  echo "最新のタグ $LATEST のインターフェース定義の test_file の共通の型: ok"
else
  echo "最新のタグ $LATEST のインターフェース定義の test_file の共通の型: failed"
  exit 1
fi
