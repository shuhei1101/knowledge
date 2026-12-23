#!/bin/sh
set -eu

if out=$(gh api repos/shuhei1101/gui-support/issues/311 --jq .state 2>&1); then
  echo "shuhei1101/gui-support#311 の参照: ok（$out）"
else
  echo "shuhei1101/gui-support#311 の参照: failed"
  echo "gh api repos/shuhei1101/gui-support/issues/311 --jq .state"
  echo "$out"
  exit 1
fi
