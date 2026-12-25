#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/mdmark の常駐サーバーの更新/common.sh"

find_settings_backup
find_package_backup
CURRENT_SETTINGS=$(settings_version "$SETTINGS")
CURRENT_PACKAGE=$(package_version "$PACKAGE")
# 何も変えないうちに、戻せる状態かを全て確認する
if [ "$CURRENT_SETTINGS" != "$BEFORE" ] && { [ "$CURRENT_SETTINGS" != "$TARGET" ] || [ -z "$SETTINGS_BACKUP" ]; }; then
  echo "退避したもの: failed（設定の version は $CURRENT_SETTINGS、$BEFORE の設定のバックアップは ${SETTINGS_BACKUP:-なし}）"
  exit 1
fi
if ! is_before "$CURRENT_PACKAGE" && [ -z "$PACKAGE_BACKUP" ]; then
  echo "退避したもの: failed（パッケージは ${CURRENT_PACKAGE:-なし}、$BEFORE のパッケージのバックアップはなし）"
  exit 1
fi
echo "退避したもの: ok（設定: ${SETTINGS_BACKUP:-なし}、パッケージ: ${PACKAGE_BACKUP:-なし}）"

# 端末の設定は、変更した version の行のみを戻す
if [ "$CURRENT_SETTINGS" = "$BEFORE" ]; then
  echo "端末の設定の書き戻し: skipped"
else
  run_step "端末の設定の書き戻し" sed -i "s/^version: $TARGET\$/version: $BEFORE/" "$SETTINGS"
  run_step "端末の設定の書き戻し" grep -x "version: $BEFORE" "$SETTINGS"
  echo "端末の設定の書き戻し: changed"
fi

if is_before "$CURRENT_PACKAGE"; then
  # パッケージは変更前のまま: 止まっている場合のみ起動する
  if systemctl --user is-active --quiet "$UNIT"; then
    echo "常駐サーバーの書き戻し: skipped"
    exit 0
  fi
else
  run_step "常駐サーバーの停止" systemctl --user stop "$UNIT"
  run_step "今のパッケージの削除" rm -rf /home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
  run_step "退避したパッケージの配置" cp -a "$PACKAGE_BACKUP" "$PACKAGE"
fi
run_step "常駐サーバーの起動" systemctl --user start "$UNIT"
wait_response "常駐サーバーの書き戻し"
if ! is_before "${RUNNING%% *}"; then
  echo "常駐サーバーの書き戻し: failed（稼働中のプロセスは $RUNNING です）"
  exit 1
fi
echo "常駐サーバーの書き戻し: changed（${RUNNING%% *}）"
