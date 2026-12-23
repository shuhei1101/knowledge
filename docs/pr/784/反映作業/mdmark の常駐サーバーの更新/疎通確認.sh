#!/bin/sh
set -eu

PROBE="docs/pr/784/反映作業/mdmark の常駐サーバーの更新/probe.py"
PATH="/home/shuhei2441/.nvm/versions/node/v24.14.0/bin:$PATH"
export PATH

if [ "$(systemctl --user show mdmark-mcp -p LoadState --value)" = loaded ]; then
  echo "unit mdmark-mcp: ok（$(systemctl --user show mdmark-mcp -p ActiveState --value)）"
else
  echo "unit mdmark-mcp: failed"
  exit 1
fi
# 前の実行が入れ替えの途中で止まった場合は待ち受けていないため、停止中は失敗にしない
if RUNNING=$(python3 "$PROBE"); then
  echo "常駐サーバーの応答: ok（$RUNNING）"
elif systemctl --user is-active --quiet mdmark-mcp; then
  echo "常駐サーバーの応答: failed"
  exit 1
else
  echo "常駐サーバーの応答: ok（停止中）"
fi
if grep -q '^version: ' /home/shuhei2441/.config/mdmark/settings.yaml; then
  echo "端末の設定: ok（$(grep '^version: ' /home/shuhei2441/.config/mdmark/settings.yaml)）"
else
  echo "端末の設定: failed"
  exit 1
fi
if npm --version > /dev/null; then
  echo "npm: ok"
else
  echo "npm: failed"
  exit 1
fi
if git ls-remote --exit-code https://github.com/shuhei1101/mdmark refs/heads/develop > /dev/null; then
  echo "mdmark のリポジトリ: ok"
else
  echo "mdmark のリポジトリ: failed"
  exit 1
fi
