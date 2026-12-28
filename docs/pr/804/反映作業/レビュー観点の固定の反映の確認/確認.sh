#!/bin/sh
set -eu

# 通信 1 回の打ち切り 20 秒 × 3 回 + 間隔 2 秒 × 2 回 = 64 秒で、コマンドの待ちの上限 300 秒から余裕 50% を除いた 200 秒に収まる
N=1
until BODY=$(timeout -k 2 20 gh api -H 'Accept: application/vnd.github.raw+json' 'repos/shuhei1101/ai-monitor/contents/docs/phase/PH-3038-39.yaml?ref=develop'); do
  if [ "$N" -ge 3 ]; then
    echo "フェーズ『レビュー』の取得: failed（gh api repos/shuhei1101/ai-monitor/contents/docs/phase/PH-3038-39.yaml?ref=develop が失敗しました）"
    exit 1
  fi
  N=$((N + 1))
  sleep 2
done
echo "フェーズ『レビュー』の取得: ok"

if printf '%s\n' "$BODY" | grep -qF 'design-schemas/v16.0.1'; then
  echo "観点の取得のタグの指定: ok"
else
  echo "観点の取得のタグの指定: failed（design-schemas/v16.0.1 の記載がありません）"
  exit 1
fi
