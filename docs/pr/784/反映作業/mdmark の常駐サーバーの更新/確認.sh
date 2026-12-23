#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/784/反映作業/mdmark の常駐サーバーの更新/common.sh"

run_step "unit $UNIT" systemctl --user show "$UNIT" -p ActiveState --value
STATE=$OUTPUT
if [ "$STATE" != active ]; then
  echo "unit $UNIT: failed（$STATE）"
  exit 1
fi
echo "unit $UNIT: ok（$STATE）"
wait_response "常駐サーバーの応答"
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
