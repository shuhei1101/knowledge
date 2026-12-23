#!/bin/sh
set -eu

TAG=design-schemas/v14.3.0
n=$(gh api --paginate repos/shuhei1101/gui-support/issues/311/comments --jq "[.[] | select(.body | contains(\"$TAG\"))] | length" | awk '{s+=$1} END {print s+0}')
echo "$TAG を記載したコメントの数: $n"
if [ "$n" -gt 0 ]; then
  echo "タグの連絡: ok"
else
  echo "タグの連絡: failed"
  exit 1
fi
