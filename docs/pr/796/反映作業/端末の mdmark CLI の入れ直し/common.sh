# shellcheck shell=sh disable=SC2034
# 各スクリプトが読み込む、対象の場所と共通の関数

VERSION=v0.17.2
BEFORE=v0.17.1
SPEC=https://codeload.github.com/shuhei1101/mdmark/tar.gz/v0.17.2
NODE_ROOT=/home/shuhei2441/.nvm/versions/node/v24.14.0
PACKAGE_DIR=/home/shuhei2441/.nvm/versions/node/v24.14.0/lib/node_modules/mdmark
BACKUP_ROOT=/home/shuhei2441/.local/state/knowledge/reflection-796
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

# $1 のフォルダの CLI が名乗るバージョンを出す。CLI が無い・起動しない場合は何も出さない
version_of() {
  node "$1/dist/cli.js" --version 2> /dev/null || true
}

# この作業のバックアップのうち、変更前のバージョンの CLI を持つ最新のものを BACKUP に入れる（無ければ空）
find_backup() {
  BACKUP=
  for NAME in $(ls "$BACKUP_ROOT" 2> /dev/null | grep -E '^mdmark\.bak-[0-9]{8}-[0-9]{6}-pr796$' | sort); do
    if [ "$(version_of "$BACKUP_ROOT/$NAME")" = "$BEFORE" ]; then
      BACKUP=$BACKUP_ROOT/$NAME
    fi
  done
}
