#!/bin/sh
# develop の mdmark のキャッシュの確認が触る GitHub（Actions のキャッシュ・実行の一覧）と mdmark のリポジトリへ、読み取りだけでつながるかを確認する
set -u
REPO=shuhei1101/knowledge
MDMARK_URL=https://github.com/shuhei1101/mdmark
ERR=$(mktemp)
trap 'rm -f "$ERR"' EXIT

if gh auth status > /dev/null 2>&1; then
  echo "gh の認証: ok"
else
  echo "gh の認証: failed"
  gh auth status
  exit 1
fi
if gh api "repos/$REPO/actions/caches?per_page=1" --silent 2>"$ERR"; then
  echo "Actions のキャッシュの一覧: ok"
else
  echo "Actions のキャッシュの一覧: failed"
  echo "gh api repos/$REPO/actions/caches?per_page=1"
  cat "$ERR"
  exit 1
fi
if gh run list --repo "$REPO" --workflow test.yml --limit 1 > /dev/null 2>"$ERR"; then
  echo "test.yml の実行の一覧: ok"
else
  echo "test.yml の実行の一覧: failed"
  echo "gh run list --repo $REPO --workflow test.yml --limit 1"
  cat "$ERR"
  exit 1
fi
if git ls-remote "$MDMARK_URL" refs/heads/develop > /dev/null 2>"$ERR"; then
  echo "mdmark の参照先: ok"
else
  echo "mdmark の参照先: failed"
  echo "git ls-remote $MDMARK_URL refs/heads/develop"
  cat "$ERR"
  exit 1
fi
