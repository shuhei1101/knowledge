#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/mdmark の常駐サーバーの更新/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi
if ! systemctl --user cat "$UNIT" | grep -q 'npx -y github:shuhei1101/mdmark#develop serve'; then
  echo "前提確認: failed（unit $UNIT の起動コマンドが想定と違います）"
  exit 1
fi
CURRENT_SETTINGS=$(settings_version "$SETTINGS")
if [ "$CURRENT_SETTINGS" != "$BEFORE" ] && ! is_target "$CURRENT_SETTINGS"; then
  echo "前提確認: failed（$SETTINGS の version が $BEFORE でも $TARGET 以降でもありません: ${CURRENT_SETTINGS:-なし}）"
  exit 1
fi
read_running
# 応答が無い場合は、前の実行が起動の途中で止まった状態として、起動から再開する
if [ -n "$RUNNING" ] && ! is_before "$RUNNING" && ! is_target "$RUNNING"; then
  echo "前提確認: failed（稼働中のプロセスが $BEFORE でも $TARGET 以降でもありません: $RUNNING）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）: 稼働中のプロセスが名乗るバージョンで、更新の要否を決める
if [ -f "$DROP_IN" ]; then
  DROP_IN_RESULT=changed
  echo "$DROP_IN: 削除する（切り戻しが配置した固定）"
else
  DROP_IN_RESULT="skipped（切り戻しの drop-in はありません）"
fi
if is_target "$RUNNING" && [ "$DROP_IN_RESULT" != changed ]; then
  SERVER_RESULT="skipped（稼働中のプロセスは $RUNNING です）"
else
  SERVER_RESULT=changed
  echo "unit $UNIT の稼働中のプロセス: ${RUNNING:-応答なし}（更新前）→ develop の最新（$TARGET 以降）"
fi
if is_target "$CURRENT_SETTINGS"; then
  SETTINGS_RESULT="skipped（version は $CURRENT_SETTINGS です）"
else
  SETTINGS_RESULT=changed
  echo "$SETTINGS の version: $CURRENT_SETTINGS → $TARGET"
  run_step "端末の設定の計画" npx -y "github:shuhei1101/mdmark#$TARGET" upgrade --settings --plan
  echo "$OUTPUT"
fi
if [ "${1:-}" = "--dry-run" ]; then
  echo "端末の設定の更新: $SETTINGS_RESULT"
  echo "切り戻しの drop-in の削除: $DROP_IN_RESULT"
  echo "常駐サーバーの更新: $SERVER_RESULT"
  exit 0
fi

# 適用: 端末の設定を退避してから上げる
if [ "$SETTINGS_RESULT" = changed ]; then
  run_step "端末の設定の退避" mkdir -p "$SETTINGS_BACKUP_DIR"
  run_step "端末の設定の退避" cp -p "$SETTINGS" "$SETTINGS_BACKUP_DIR/settings.yaml.bak-$(date +%Y%m%d-%H%M%S)-pr796"
  run_step "端末の設定の更新" npx -y "github:shuhei1101/mdmark#$TARGET" upgrade --settings --yes
  run_step "端末の設定の更新" grep -x "version: $TARGET" "$SETTINGS"
fi
echo "端末の設定の更新: $SETTINGS_RESULT"
if [ "$SERVER_RESULT" != changed ]; then
  echo "常駐サーバーの更新: $SERVER_RESULT"
  exit 0
fi

# 適用: 新しいパッケージを取得してから、常駐サーバーを起動し直す（停止は systemd の TimeoutStopSec 90 秒で打ち切られる）
fetch_package develop
if ! is_target "$FETCHED"; then
  echo "パッケージの取得: failed（取得したバージョンは $FETCHED です）"
  exit 1
fi
echo "パッケージの取得: ok（$FETCHED）"
if [ "$DROP_IN_RESULT" = changed ]; then
  run_step "切り戻しの drop-in の削除" rm -f /home/shuhei2441/.config/systemd/user/mdmark-mcp.service.d/rollback-pr796.conf
  run_step "切り戻しの drop-in の削除" systemctl --user daemon-reload
fi
echo "切り戻しの drop-in の削除: $DROP_IN_RESULT"
run_step "常駐サーバーの再起動" systemctl --user restart "$UNIT"
wait_response "常駐サーバーの更新"
if ! is_target "${RUNNING%% *}"; then
  echo "常駐サーバーの更新: failed（稼働中のプロセスは $RUNNING です）"
  exit 1
fi
echo "常駐サーバーの更新: changed（${RUNNING%% *}）"
