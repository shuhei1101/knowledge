#!/bin/sh
set -eu

PROBE="docs/pr/784/反映作業/mdmark の常駐サーバーの更新/probe.py"
TARGET=v0.17.0
SETTINGS=/home/shuhei2441/.config/mdmark/settings.yaml

is_target() {
  [ "$(printf '%s\n%s\n' "$TARGET" "${1%%+*}" | sort -V | head -n 1)" = "$TARGET" ]
}

STATE=$(systemctl --user show mdmark-mcp -p ActiveState --value)
if [ "$STATE" != active ]; then
  echo "unit mdmark-mcp: failed（$STATE）"
  exit 1
fi
echo "unit mdmark-mcp: ok（$STATE）"
if ! RUNNING=$(python3 "$PROBE"); then
  echo "常駐サーバーの応答: failed"
  exit 1
fi
if ! is_target "${RUNNING%% *}" || [ "${RUNNING##* }" -eq 0 ]; then
  echo "常駐サーバーのバージョン: failed（${RUNNING%% *}・ツール ${RUNNING##* } 件）"
  exit 1
fi
echo "常駐サーバーのバージョン: ok（${RUNNING%% *}・ツール ${RUNNING##* } 件）"
CURRENT=$(sed -n 's/^version: //p' "$SETTINGS")
if ! is_target "$CURRENT"; then
  echo "端末の設定の version: failed（$CURRENT）"
  exit 1
fi
echo "端末の設定の version: ok（$CURRENT）"
