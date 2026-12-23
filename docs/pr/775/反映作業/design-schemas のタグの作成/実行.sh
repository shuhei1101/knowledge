#!/bin/sh
set -eu

TAG=design-schemas/v14.3.0
REF=refs/reflection/design-schemas-tag-775

# 前提確認
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed"
  echo "受け付ける引数は --dry-run のみです: $*"
  exit 1
fi
if ! out=$(git fetch --no-tags origin "+refs/heads/develop:$REF" 2>&1); then
  echo "前提確認: failed"
  echo "git fetch --no-tags origin +refs/heads/develop:$REF"
  echo "$out"
  exit 1
fi
SHA=$(git log --format=%H -1 -E --grep='\(#775\)$' "$REF")
if [ -z "$SHA" ]; then
  echo "前提確認: failed"
  echo "git log --format=%H -1 -E --grep='\\(#775\\)\$' $REF"
  echo "origin の develop に PR #775 の squash commit がありません"
  exit 1
fi
echo "前提確認: ok"
echo "squash commit: $SHA"

# 計画
REMOTE=$(git ls-remote --tags origin "refs/tags/$TAG" | cut -f1)
if [ -n "$REMOTE" ]; then
  if [ "$REMOTE" = "$SHA" ]; then
    echo "タグの作成: skipped"
    exit 0
  fi
  echo "タグの作成: failed"
  echo "git ls-remote --tags origin refs/tags/$TAG"
  echo "$TAG は別の commit $REMOTE を指しています"
  exit 1
fi
echo "作成するタグ: $TAG -> $SHA"
if [ "${1:-}" = "--dry-run" ]; then
  echo "タグの作成: changed"
  exit 0
fi

# 適用
if ! git rev-parse -q --verify "refs/tags/$TAG" > /dev/null; then
  git tag "$TAG" "$SHA"
fi
if ! out=$(git push origin "refs/tags/$TAG" 2>&1); then
  echo "タグの作成: failed"
  echo "git push origin refs/tags/$TAG"
  echo "$out"
  exit 1
fi
echo "タグの作成: changed"
