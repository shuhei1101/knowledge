#!/bin/sh
set -eu

REPO=shuhei1101/knowledge
OLD="どのプロジェクトでも共通で使うコーディング規約・テンプレートを置くリポジトリ。"

if ! ERR=$(gh repo edit "$REPO" --description "$OLD" 2>&1); then
  echo "repository description の書き戻し: failed"
  echo "gh repo edit $REPO --description \"$OLD\""
  echo "$ERR"
  exit 1
fi
echo "repository description の書き戻し: changed"
