#!/bin/sh
set -eu

if out=$(git ls-remote --tags origin 'refs/tags/design-schemas/*' 2>&1); then
  echo "origin のタグの参照: ok"
else
  echo "origin のタグの参照: failed"
  echo "git ls-remote --tags origin 'refs/tags/design-schemas/*'"
  echo "$out"
  exit 1
fi
if out=$(git ls-remote origin refs/heads/develop 2>&1) && [ -n "$out" ]; then
  echo "origin の develop の参照: ok"
else
  echo "origin の develop の参照: failed"
  echo "git ls-remote origin refs/heads/develop"
  echo "$out"
  exit 1
fi
