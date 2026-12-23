#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi
if ! find_tag; then
  echo "前提確認: failed（origin の design-schemas のタグを取得できません）"
  exit 1
fi
if [ -z "$TAG" ]; then
  echo "前提確認: failed（手順書のスキーマの contentMediaType を含む design-schemas のタグが origin にありません。作業『design-schemas のタグの作成』を先に実行する）"
  exit 1
fi
SHA=$(git rev-parse "$TAG^{}")
if ! load_me; then
  echo "前提確認: failed（gh api user が失敗しました）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
if ! retry list_own_ids; then
  echo "既存のコメントの参照: failed（gh api repos/$REPO/issues/$ISSUE/comments が失敗しました）"
  exit 1
fi
if [ -n "$IDS" ]; then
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

# 適用。投稿は冪等でないため、毎回の試行で投稿の前に投稿済みかを 1 回の通信で再判定する
POSTED=0
post() {
  list_own_ids || return $?
  if [ -n "$IDS" ]; then
    return 0
  fi
  gh_net issue comment "$ISSUE" --repo "$REPO" --body "$BODY" || return $?
  POSTED=1
}
if ! retry post; then
  echo "コメントの投稿: failed（gh issue comment $ISSUE --repo $REPO が失敗しました）"
  exit 1
fi
if [ "$POSTED" -eq 1 ]; then
  echo "コメントの投稿: changed"
else
  echo "コメントの投稿: skipped（再試行の前の再判定で、投稿済みのコメントを確認しました）"
fi
