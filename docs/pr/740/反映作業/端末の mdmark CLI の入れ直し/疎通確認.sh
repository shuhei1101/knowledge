#!/bin/sh
set -eu

NODE_ROOT=/home/shuhei2441/.nvm/versions/node/v24.14.0
PATH="$NODE_ROOT/bin:$PATH"
export PATH

if VERSION=$(mdmark --version); then
  echo "端末の mdmark の CLI: ok（$VERSION）"
else
  echo "端末の mdmark の CLI: failed"
  exit 1
fi
if npm --version > /dev/null; then
  echo "npm: ok"
else
  echo "npm: failed"
  exit 1
fi
if git ls-remote --exit-code --tags https://github.com/shuhei1101/mdmark refs/tags/v0.16.0 > /dev/null; then
  echo "mdmark のタグ v0.16.0: ok"
else
  echo "mdmark のタグ v0.16.0: failed"
  exit 1
fi
