#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi
if ! TAG=$(find_tag); then
  echo "前提確認: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
if [ -z "$TAG" ]; then
  echo "前提確認: failed（手順書のスキーマの contentMediaType を含む design-schemas のタグがありません。作業『design-schemas のタグの作成』を先に実行する）"
  exit 1
fi
SHA=$(git rev-parse "$TAG^{}")
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
posted() {
  IDS=$(own_comment_ids "$TAG") || return 2
  [ -n "$IDS" ]
}
RC=0
posted || RC=$?
if [ "$RC" -eq 2 ]; then
  echo "既存のコメントの参照: failed（gh api repos/$REPO/issues/$ISSUE/comments が失敗しました）"
  exit 1
fi
if [ "$RC" -eq 0 ]; then
  echo "コメントの投稿: skipped（$TAG と #775 を記載したコメントがあります）"
  exit 0
fi
BODY="> from: planner

shuhei1101/knowledge#774 の \`$TAG\` を作成しました（[$SHA](https://github.com/shuhei1101/knowledge/commit/$SHA)、作業 PR shuhei1101/knowledge#775）。\`schemas/guide.schema.yaml\` の \`lead\`・\`mechanism.diagram\`・\`mechanism.body\`・\`prerequisites[].description\`・\`steps[].body\`・\`tips[].body\`・\`troubleshooting[].problem\`・\`troubleshooting[].solution\` が \`contentMediaType: text/markdown\` を持ちます。"
echo "--- /dev/null"
echo "+++ $REPO#$ISSUE のコメント"
printf '%s\n' "$BODY" | sed 's/^/+/'
if [ "${1:-}" = "--dry-run" ]; then
  echo "コメントの投稿: changed"
  exit 0
fi

# 適用。投稿は冪等でないため、再試行の前に投稿済みかを再判定する
post() {
  RC=0
  posted || RC=$?
  [ "$RC" -ne 2 ] || return 1
  [ "$RC" -eq 0 ] || gh_net issue comment "$ISSUE" --repo "$REPO" --body "$BODY" > /dev/null
}
if ! retry post; then
  echo "コメントの投稿: failed（gh issue comment $ISSUE --repo $REPO が失敗しました）"
  exit 1
fi
echo "コメントの投稿: changed"
