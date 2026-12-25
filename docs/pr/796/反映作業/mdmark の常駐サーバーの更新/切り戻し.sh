#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/mdmark の常駐サーバーの更新/common.sh"

# 何も変えないうちに、戻せる状態かを確認する
find_settings_backup
CURRENT_SETTINGS=$(settings_version "$SETTINGS")
if [ "$CURRENT_SETTINGS" != "$BEFORE" ] && { [ "$CURRENT_SETTINGS" != "$TARGET" ] || [ -z "$SETTINGS_BACKUP" ]; }; then
  echo "退避したもの: failed（設定の version は $CURRENT_SETTINGS、$BEFORE の設定のバックアップは ${SETTINGS_BACKUP:-なし}）"
  exit 1
fi
echo "退避したもの: ok（設定: ${SETTINGS_BACKUP:-なし}）"
read_running
if is_before "$RUNNING"; then
  SERVER_RESULT="skipped（稼働中のプロセスは $RUNNING です）"
else
  SERVER_RESULT=changed
  # unit の develop の参照では、起動のたびに最新が取得されて戻せないため、変更前のタグのパッケージを使用する
  fetch_package "$BEFORE"
  if ! is_before "$FETCHED"; then
    echo "パッケージの取得: failed（取得したバージョンは $FETCHED です）"
    exit 1
  fi
  echo "パッケージの取得: ok（$FETCHED）"
fi

# 端末の設定は、変更した version の行のみを戻す
if [ "$CURRENT_SETTINGS" = "$BEFORE" ]; then
  echo "端末の設定の書き戻し: skipped"
else
  run_step "端末の設定の書き戻し" sed -i "s/^version: $TARGET\$/version: $BEFORE/" "$SETTINGS"
  run_step "端末の設定の書き戻し" grep -x "version: $BEFORE" "$SETTINGS"
  echo "端末の設定の書き戻し: changed"
fi
if [ "$SERVER_RESULT" != changed ]; then
  echo "常駐サーバーの書き戻し: $SERVER_RESULT"
  exit 0
fi

# 起動コマンドを変更前のタグに固定する drop-in を配置して、起動し直す
run_step "起動コマンドの固定" mkdir -p "$DROP_IN_DIR"
if ! printf "[Service]\nExecStart=\nExecStart=/bin/sh -c 'npx -y github:shuhei1101/mdmark#%s serve'\n" "$BEFORE" > "$DROP_IN"; then
  echo "起動コマンドの固定: failed（$DROP_IN へ書き込めません）"
  exit 1
fi
run_step "起動コマンドの固定" systemctl --user daemon-reload
echo "起動コマンドの固定: changed（$DROP_IN）"
run_step "常駐サーバーの再起動" systemctl --user restart "$UNIT"
wait_response "常駐サーバーの書き戻し"
if ! is_before "${RUNNING%% *}"; then
  echo "常駐サーバーの書き戻し: failed（稼働中のプロセスは $RUNNING です）"
  exit 1
fi
echo "常駐サーバーの書き戻し: changed（${RUNNING%% *}）"
