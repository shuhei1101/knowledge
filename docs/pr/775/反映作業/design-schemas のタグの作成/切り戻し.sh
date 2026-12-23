#!/bin/sh
set -eu

TAG=design-schemas/v14.3.0
if ! out=$(git push origin ":refs/tags/$TAG" 2>&1); then
  echo "origin のタグの削除: failed"
  echo "git push origin :refs/tags/$TAG"
  echo "$out"
  exit 1
fi
echo "origin のタグの削除: changed"
if git rev-parse -q --verify "refs/tags/$TAG" > /dev/null; then
  git tag -d "$TAG" > /dev/null
  echo "ローカルのタグの削除: changed"
else
  echo "ローカルのタグの削除: skipped"
fi
