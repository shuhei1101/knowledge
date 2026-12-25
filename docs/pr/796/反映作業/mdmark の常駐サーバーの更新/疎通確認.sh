#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/mdmark の常駐サーバーの更新/common.sh"

run_step "unit $UNIT" systemctl --user show "$UNIT" -p LoadState --value
if [ "$OUTPUT" != loaded ]; then
  echo "unit $UNIT: failed（$OUTPUT）"
  exit 1
fi
echo "unit $UNIT: ok（$(systemctl --user show "$UNIT" -p ActiveState --value)）"
# 前の実行が入れ替えの途中で止まった場合は待ち受けていないため、停止中は失敗にしない
if RUNNING=$(python3 "$PROBE"); then
  echo "常駐サーバーの応答: ok（$RUNNING）"
elif systemctl --user is-active --quiet "$UNIT"; then
  echo "常駐サーバーの応答: failed"
  exit 1
else
  echo "常駐サーバーの応答: ok（停止中）"
fi
run_step "端末の設定" grep '^version: ' "$SETTINGS"
echo "端末の設定: ok（$OUTPUT）"
run_step "npm" npm --version
echo "npm: ok"
# 実行が使用する取得先: 依存は npm の registry、本体は codeload.github.com
run_step "npm の registry" curl -fsS -m 30 "$(npm config get registry)-/ping"
echo "npm の registry: ok"
run_step "本体の取得先" curl -fsSI -m 30 https://codeload.github.com/shuhei1101/mdmark/tar.gz/develop
echo "本体の取得先: ok"
run_step "mdmark のリポジトリ" git ls-remote --exit-code https://github.com/shuhei1101/mdmark refs/heads/develop
echo "mdmark のリポジトリ: ok"
