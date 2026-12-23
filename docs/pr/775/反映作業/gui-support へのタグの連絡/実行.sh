#!/bin/sh
set -eu

TAG=design-schemas/v14.3.0
BODY="shuhei1101/knowledge#775 の手順書スキーマ（schemas/guide.schema.yaml）の contentMediaType: text/markdown の指定を含むタグ $TAG を作成しました。"

# 前提確認
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed"
  echo "受け付ける引数は --dry-run のみです: $*"
  exit 1
fi
if [ -z "$(git ls-remote --tags origin "refs/tags/$TAG" | cut -f1)" ]; then
  echo "前提確認: failed"
  echo "git ls-remote --tags origin refs/tags/$TAG"
  echo "origin に $TAG がありません（作業『design-schemas のタグの作成』を先に実行する）"
  exit 1
fi
echo "前提確認: ok"

# 計画
if ! n=$(gh api --paginate repos/shuhei1101/gui-support/issues/311/comments --jq "[.[] | select(.body | contains(\"$TAG\"))] | length" 2>&1); then
  echo "既存のコメントの参照: failed"
  echo "gh api --paginate repos/shuhei1101/gui-support/issues/311/comments"
  echo "$n"
  exit 1
fi
if [ "$(echo "$n" | awk '{s+=$1} END {print s+0}')" -gt 0 ]; then
  echo "コメントの投稿: skipped"
  exit 0
fi
echo "投稿するコメント: $BODY"
if [ "${1:-}" = "--dry-run" ]; then
  echo "コメントの投稿: changed"
  exit 0
fi

# 適用
if ! out=$(gh issue comment 311 --repo shuhei1101/gui-support --body "$BODY" 2>&1); then
  echo "コメントの投稿: failed"
  echo "gh issue comment 311 --repo shuhei1101/gui-support"
  echo "$out"
  exit 1
fi
echo "コメントの投稿: changed"
