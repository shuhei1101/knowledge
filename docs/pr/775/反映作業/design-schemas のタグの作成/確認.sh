#!/bin/sh
set -eu

TAG=design-schemas/v14.3.0
SHA=$(git ls-remote origin refs/heads/develop > /dev/null && git log --format=%H -1 -E --grep='\(#775\)$' refs/reflection/design-schemas-tag-775 2>/dev/null || true)
REMOTE=$(git ls-remote --tags origin "refs/tags/$TAG" | cut -f1)
echo "origin の $TAG: ${REMOTE:-なし}"
echo "PR #775 の squash commit: ${SHA:-なし}"
if [ -n "$REMOTE" ] && [ "$REMOTE" = "$SHA" ]; then
  echo "タグの指す commit: ok"
else
  echo "タグの指す commit: failed"
  exit 1
fi
