#!/bin/sh
set -eu

NODE_ROOT=/home/shuhei2441/.nvm/versions/node/v24.14.0
PACKAGE_DIR=/home/shuhei2441/.nvm/versions/node/v24.14.0/lib/node_modules/mdmark
BACKUP_ROOT=/home/shuhei2441/.local/state/knowledge/reflection-786
BACKUP_DIR=/home/shuhei2441/.local/state/knowledge/reflection-786/mdmark
VERSION=v0.17.1
SPEC=https://codeload.github.com/shuhei1101/mdmark/tar.gz/v0.17.1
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

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi
if [ -f "$PACKAGE_DIR/dist/cli.js" ]; then
  if ! CURRENT=$(node "$PACKAGE_DIR/dist/cli.js" --version); then
    echo "前提確認: failed（mdmark --version が失敗しました）"
    exit 1
  fi
elif [ -f "$BACKUP_DIR/dist/cli.js" ]; then
  # 前の実行が導入の途中で止まった: 退避済みのため、導入から再開する
  CURRENT="CLI なし（退避済み）"
else
  echo "前提確認: failed（$PACKAGE_DIR に mdmark の CLI がありません）"
  exit 1
fi
if ! git ls-remote --exit-code --tags https://github.com/shuhei1101/mdmark refs/tags/$VERSION > /dev/null; then
  echo "前提確認: failed（mdmark のタグ $VERSION を取得できません）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
if [ "$CURRENT" = "$VERSION" ]; then
  echo "CLI の入れ直し: skipped（既に $VERSION です）"
  exit 0
fi
echo "$PACKAGE_DIR: $CURRENT → $VERSION"
# 退避済みなら、最初に退避したものを残す
if [ -d "$BACKUP_DIR" ]; then
  BACKUP_RESULT="skipped（退避済み）"
else
  BACKUP_RESULT=changed
fi
if [ "${1:-}" = "--dry-run" ]; then
  echo "今の CLI の退避: $BACKUP_RESULT"
  echo "CLI の入れ直し: changed"
  exit 0
fi

# 適用: 今の CLI を退避する
if [ "$BACKUP_RESULT" = changed ]; then
  run_step "今の CLI の退避" mkdir -p "$BACKUP_ROOT"
  run_step "今の CLI の退避" rm -rf "$BACKUP_ROOT/mdmark.tmp"
  run_step "今の CLI の退避" cp -a "$PACKAGE_DIR" "$BACKUP_ROOT/mdmark.tmp"
  if [ "$(node "$BACKUP_ROOT/mdmark.tmp/dist/cli.js" --version)" != "$CURRENT" ]; then
    echo "今の CLI の退避: failed（退避した CLI が $CURRENT を返却しません）"
    exit 1
  fi
  run_step "今の CLI の退避" mv "$BACKUP_ROOT/mdmark.tmp" "$BACKUP_DIR"
fi
echo "今の CLI の退避: $BACKUP_RESULT"

# 適用: 入れ直す（同じ指定の導入の繰り返しは結果が変わらないため、一時的な通信エラーに備えて合計 3 回まで実行する）
N=1
until npm install -g "$SPEC"; do
  if [ "$N" -ge 3 ]; then
    echo "CLI の入れ直し: failed（npm install -g $SPEC が失敗しました）"
    exit 1
  fi
  sleep $((N * 2))
  N=$((N + 1))
done
run_step "CLI の入れ直し" node "$PACKAGE_DIR/dist/cli.js" --version
# 標準エラーの警告を含めずに、バージョンのみを比べる
INSTALLED=$(node "$PACKAGE_DIR/dist/cli.js" --version 2> /dev/null)
if [ "$INSTALLED" != "$VERSION" ]; then
  echo "CLI の入れ直し: failed（mdmark --version が $INSTALLED を返却しました）"
  exit 1
fi
echo "CLI の入れ直し: changed"
