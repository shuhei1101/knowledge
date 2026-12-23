#!/bin/sh
set -eu

NODE_ROOT=/home/shuhei2441/.nvm/versions/node/v24.14.0
PACKAGE_DIR=/home/shuhei2441/.nvm/versions/node/v24.14.0/lib/node_modules/mdmark
BACKUP_DIR=/home/shuhei2441/.local/state/knowledge/reflection-786/mdmark
PATH="$NODE_ROOT/bin:$PATH"
export PATH

# $1 の手順としてコマンドを実行する。失敗したら failed の行・コマンド・出力を出して終える
run_step() {
  STEP=$1
  shift
  if ! OUTPUT=$("$@" 2>&1); then
    echo "$STEP: failed"
    echo "実行したコマンド: $*"
    echo "$OUTPUT"
    exit 1
  fi
}

if [ ! -f "$BACKUP_DIR/dist/cli.js" ]; then
  echo "退避した CLI: failed（$BACKUP_DIR がありません）"
  exit 1
fi
echo "退避した CLI: ok"
run_step "CLI の書き戻し" rm -rf "$PACKAGE_DIR"
run_step "CLI の書き戻し" cp -a "$BACKUP_DIR" "$PACKAGE_DIR"
# 導入の途中で止まった場合に消えたコマンドのリンクを作り直す
if [ ! -e "$NODE_ROOT/bin/mdmark" ]; then
  run_step "CLI の書き戻し" ln -sfn ../lib/node_modules/mdmark/dist/cli.js "$NODE_ROOT/bin/mdmark"
fi
if ! VERSION=$("$NODE_ROOT/bin/mdmark" --version); then
  echo "CLI の書き戻し: failed（$NODE_ROOT/bin/mdmark --version が失敗しました）"
  exit 1
fi
echo "CLI の書き戻し: changed（$VERSION）"
