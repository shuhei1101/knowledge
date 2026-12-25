#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/mdmark の常駐サーバーの更新/common.sh"
CACHE=/home/shuhei2441/.local/state/knowledge/reflection-796/npm-cache
NEW=/home/shuhei2441/.local/state/knowledge/reflection-796/npm-cache/_npx/a6bc8a7799a3053e
# 取得の上限（秒）。コマンドの待ちの上限 300 秒から、停止の打ち切り 90 秒・応答を待つ最長 70 秒・ほかの処理の 20 秒を除いた値。空のキャッシュからの取得の実測は 51〜70 秒
FETCH_SECONDS=120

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
find_package_backup
CURRENT_PACKAGE=$(package_version "$PACKAGE")
if [ -z "$CURRENT_PACKAGE" ] && [ -n "$PACKAGE_BACKUP" ]; then
  # 前の実行が入れ替えの途中で止まった: 退避済みのため、取得からやり直す
  :
elif ! is_before "$CURRENT_PACKAGE" && ! is_target "$CURRENT_PACKAGE"; then
  echo "前提確認: failed（$PACKAGE の mdmark が $BEFORE でも $TARGET 以降でもありません: ${CURRENT_PACKAGE:-なし}）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）: 稼働中のプロセスが名乗るバージョンで、更新の要否を決める
if RUNNING=$(python3 "$PROBE" 2> /dev/null); then
  RUNNING=${RUNNING%% *}
else
  RUNNING=
fi
if is_target "$RUNNING"; then
  SERVER_RESULT="skipped（稼働中のプロセスは $RUNNING です）"
else
  SERVER_RESULT=changed
  echo "unit $UNIT の稼働中のプロセス: ${RUNNING:-応答なし}（更新前）→ $TARGET 以降"
  echo "$PACKAGE: ${CURRENT_PACKAGE:-なし（退避済み）} → $TARGET 以降"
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

if is_target "$CURRENT_PACKAGE"; then
  # パッケージは更新済みで、稼働中のプロセスのみが更新前: 入れ替えずに起動し直す
  run_step "常駐サーバーの再起動" systemctl --user restart "$UNIT"
else
  # 稼働中のサーバーに触れずに、一時の npm キャッシュへ新しいパッケージを取得する
  run_step "一時の npm キャッシュの用意" mkdir -p "$STATE"
  run_step "一時の npm キャッシュの用意" rm -rf /home/shuhei2441/.local/state/knowledge/reflection-796/npm-cache
  END=$(($(date +%s) + FETCH_SECONDS))
  N=1
  until FETCHED=$(npm_config_cache="$CACHE" timeout -k 10 $((END - $(date +%s))) \
    npx -y github:shuhei1101/mdmark#develop --version 2> "$STATE/fetch.err"); do
    if [ "$N" -ge 3 ] || [ $(($(date +%s) + N * 2)) -ge "$END" ]; then
      echo "パッケージの取得: failed"
      echo "実行したコマンド: npm_config_cache=$CACHE npx -y github:shuhei1101/mdmark#develop --version"
      cat "$STATE/fetch.err"
      exit 1
    fi
    sleep $((N * 2))
    N=$((N + 1))
  done
  if ! is_target "$FETCHED" || [ ! -d "$NEW" ]; then
    echo "パッケージの取得: failed（取得したバージョンは $FETCHED、フォルダは $NEW）"
    exit 1
  fi
  echo "パッケージの取得: changed（$FETCHED）"

  # 止めて、取得済みのパッケージを入れ替えて起動する（停止は systemd の TimeoutStopSec 90 秒で打ち切られる）
  # 途中で失敗したら止まったまま終える。もう一度実行すると取得からやり直し、切り戻しでも起動できる
  run_step "常駐サーバーの停止" systemctl --user stop "$UNIT"
  if is_before "$CURRENT_PACKAGE"; then
    run_step "今のパッケージの退避" mv "$PACKAGE" "$STATE/npx-develop.bak-$(date +%Y%m%d-%H%M%S)-pr796"
  else
    # 退避済み: 前の実行が残した起動しないパッケージのみを削除する
    run_step "今のパッケージの削除" rm -rf /home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
  fi
  run_step "新しいパッケージの配置" mv "$NEW" "$PACKAGE"
  run_step "常駐サーバーの起動" systemctl --user start "$UNIT"
fi
wait_response "常駐サーバーの更新"
if ! is_target "${RUNNING%% *}"; then
  echo "常駐サーバーの更新: failed（稼働中のプロセスは $RUNNING です）"
  exit 1
fi
run_step "一時の npm キャッシュの削除" rm -rf /home/shuhei2441/.local/state/knowledge/reflection-796/npm-cache
echo "常駐サーバーの更新: changed（${RUNNING%% *}）"
