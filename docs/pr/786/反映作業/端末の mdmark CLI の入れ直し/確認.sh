#!/bin/sh
set -eu

PATH="/home/shuhei2441/.nvm/versions/node/v24.14.0/bin:$PATH"
export PATH

VERSION=$(mdmark --version)
if [ "$VERSION" != "v0.17.1" ]; then
  echo "mdmark --version: failed（$VERSION）"
  exit 1
fi
echo "mdmark --version: ok（$VERSION）"
# 書き込みの検査が呼ぶ点検が動くか
if RESULT=$(printf 'x\n' | mdmark check --text -); then
  echo "check --text: ok（$RESULT）"
else
  echo "check --text: failed"
  echo "$RESULT"
  exit 1
fi
