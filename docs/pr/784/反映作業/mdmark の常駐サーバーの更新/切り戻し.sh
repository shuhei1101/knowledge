#!/bin/sh
set -eu

PROBE="docs/pr/784/反映作業/mdmark の常駐サーバーの更新/probe.py"
UNIT=mdmark-mcp
SETTINGS=/home/shuhei2441/.config/mdmark/settings.yaml
SETTINGS_BACKUP=/home/shuhei2441/.config/mdmark/settings.yaml.bak-reflection-784
PACKAGE=/home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
PACKAGE_BACKUP=/home/shuhei2441/.local/state/knowledge/reflection-784/npx-develop
# 起動を待つ上限（秒）。取得済みのパッケージの起動の実測 5 秒の 10 倍
START_SECONDS=50

if [ ! -f "$SETTINGS_BACKUP" ] && [ ! -d "$PACKAGE_BACKUP" ]; then
  echo "退避したもの: failed（$SETTINGS_BACKUP と $PACKAGE_BACKUP がありません）"
  exit 1
fi
echo "退避したもの: ok"
if [ -f "$SETTINGS_BACKUP" ]; then
  cp -p "$SETTINGS_BACKUP" "$SETTINGS"
  echo "端末の設定の書き戻し: changed"
fi
if [ -d "$PACKAGE_BACKUP" ]; then
  systemctl --user stop "$UNIT"
  rm -rf /home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
  cp -a "$PACKAGE_BACKUP" "$PACKAGE"
  systemctl --user start "$UNIT"
  END=$(($(date +%s) + START_SECONDS))
  until STARTED=$(python3 "$PROBE" 2> /dev/null); do
    if [ "$(date +%s)" -ge "$END" ]; then
      echo "常駐サーバーの書き戻し: failed（$START_SECONDS 秒の間に応答しません）"
      exit 1
    fi
    sleep 1
  done
  echo "常駐サーバーの書き戻し: changed（${STARTED%% *}）"
fi
