#!/bin/sh
set -eu

NODE_ROOT=/home/shuhei2441/.nvm/versions/node/v24.14.0
BACKUP_DIR=/home/shuhei2441/.local/state/knowledge/reflection-740/mdmark
PATH="$NODE_ROOT/bin:$PATH"
export PATH

if VERSION=$("$NODE_ROOT/bin/mdmark" --version 2> /dev/null); then
  echo "端末の mdmark の CLI: ok（$VERSION）"
elif [ -f "$BACKUP_DIR/dist/cli.js" ]; then
  # 前の実行が導入の途中で止まった: 退避した CLI があり、実行を再開できる
  echo "端末の mdmark の CLI: ok（CLI なし。退避済み）"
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
