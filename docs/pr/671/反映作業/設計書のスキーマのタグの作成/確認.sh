#!/bin/sh
set -eu

git fetch --quiet origin --tags
LATEST=$(git tag -l 'design-schemas/v*' --sort=-v:refname | head -n 1)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if git show "$LATEST:schemas/design/config.schema.yaml" 2>/dev/null | grep -qx ' *- key: telemetry.otlp_endpoint'; then
  echo "最新のタグ $LATEST の設定の examples の telemetry.otlp_endpoint: ok"
else
  echo "最新のタグ $LATEST の設定の examples の telemetry.otlp_endpoint: failed"
  exit 1
fi
