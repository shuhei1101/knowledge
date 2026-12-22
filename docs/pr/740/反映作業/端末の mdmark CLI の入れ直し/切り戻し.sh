#!/bin/sh
set -eu

PACKAGE_DIR=/home/shuhei2441/.nvm/versions/node/v24.14.0/lib/node_modules/mdmark
BACKUP_DIR=/home/shuhei2441/.local/state/knowledge/reflection-740/mdmark
PATH="/home/shuhei2441/.nvm/versions/node/v24.14.0/bin:$PATH"
export PATH

if [ ! -f "$BACKUP_DIR/dist/cli.js" ]; then
  echo "退避した CLI: failed（$BACKUP_DIR がありません）"
  exit 1
fi
echo "退避した CLI: ok"
rm -rf "$PACKAGE_DIR"
cp -a "$BACKUP_DIR" "$PACKAGE_DIR"
echo "CLI の書き戻し: changed（$(mdmark --version)）"
