#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/786/反映作業/mdmark の常駐サーバーの更新/common.sh"

if [ ! -f "$SETTINGS_BACKUP" ] && [ ! -d "$PACKAGE_BACKUP" ]; then
  echo "退避したもの: failed（$SETTINGS_BACKUP と $PACKAGE_BACKUP がありません）"
  exit 1
fi
echo "退避したもの: ok"
if [ -f "$SETTINGS_BACKUP" ]; then
  run_step "端末の設定の書き戻し" cp -p "$SETTINGS_BACKUP" "$SETTINGS"
  echo "端末の設定の書き戻し: changed"
fi
if [ -d "$PACKAGE_BACKUP" ]; then
  run_step "常駐サーバーの停止" systemctl --user stop "$UNIT"
  run_step "今のパッケージの削除" rm -rf /home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
  run_step "退避したパッケージの配置" cp -a "$PACKAGE_BACKUP" "$PACKAGE"
  run_step "常駐サーバーの起動" systemctl --user start "$UNIT"
  wait_response "常駐サーバーの書き戻し"
  echo "常駐サーバーの書き戻し: changed（${RUNNING%% *}）"
elif ! systemctl --user is-active --quiet "$UNIT"; then
  # 退避の前に止まった場合: パッケージは元のままのため、起動のみを行う
  run_step "常駐サーバーの起動" systemctl --user start "$UNIT"
  wait_response "常駐サーバーの起動"
  echo "常駐サーバーの起動: changed（${RUNNING%% *}）"
fi
