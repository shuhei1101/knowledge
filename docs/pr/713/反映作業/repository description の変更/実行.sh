#!/bin/sh
set -eu

REPO=shuhei1101/knowledge
NEW="どのプロジェクトでも共通で使用するコーディング規約・テンプレート・判定フローチャートを、AI エージェントと人が同じ場所から検索・参照できるリポジトリ。"

# 前提確認
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed"
  exit 1
fi
if ! grep -qxF "$NEW" README.md; then
  echo "前提確認: failed"
  echo "README.md に一言「$NEW」がありません"
  exit 1
fi
if ! CURRENT=$(gh repo view "$REPO" --json description -q .description 2>&1); then
  echo "前提確認: failed"
  echo "gh repo view $REPO --json description"
  echo "$CURRENT"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
if [ "$CURRENT" = "$NEW" ]; then
  echo "repository description の変更: skipped"
  exit 0
fi
echo "--- repository description（$REPO）"
echo "+++ repository description（$REPO）"
echo "-$CURRENT"
echo "+$NEW"
if [ "${1:-}" = "--dry-run" ]; then
  echo "repository description の変更: changed"
  exit 0
fi

# 適用
if ! ERR=$(gh repo edit "$REPO" --description "$NEW" 2>&1); then
  echo "repository description の変更: failed"
  echo "gh repo edit $REPO --description \"$NEW\""
  echo "$ERR"
  exit 1
fi
echo "repository description の変更: changed"
