#!/bin/sh
# develop のキャッシュの確認が触る GitHub（Actions のキャッシュ・実行の一覧）へ、読み取りだけでつながるかを確認する
set -u
REPO=shuhei1101/knowledge

if gh auth status > /dev/null 2>&1; then
  echo "gh の認証: ok"
else
  echo "gh の認証: failed"
  gh auth status
  exit 1
fi
if gh api "repos/$REPO/actions/caches?per_page=1" --silent 2>/tmp/reflection-658-err.txt; then
  echo "Actions のキャッシュの一覧: ok"
else
  echo "Actions のキャッシュの一覧: failed"
  echo "gh api repos/$REPO/actions/caches?per_page=1"
  cat /tmp/reflection-658-err.txt
  exit 1
fi
if gh run list --repo "$REPO" --workflow test.yml --limit 1 > /dev/null 2>/tmp/reflection-658-err.txt; then
  echo "test.yml の実行の一覧: ok"
else
  echo "test.yml の実行の一覧: failed"
  echo "gh run list --repo $REPO --workflow test.yml --limit 1"
  cat /tmp/reflection-658-err.txt
  exit 1
fi
