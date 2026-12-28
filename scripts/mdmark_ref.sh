#!/usr/bin/env bash
# scripts/_common.py の MDMARK_REF が今指す mdmark の commit を git ls-remote で取得し、GITHUB_OUTPUT に ref と sha を書き出す。
# test.yml で test ジョブと cache ジョブの step「mdmark 参照先の commit を取得する」が呼び、mdmark キャッシュのキーにする。
# git ls-remote を待つ上限（秒）は環境変数 MDMARK_REF_TIMEOUT_SEC で上書きする。既定はネットワークの応答を待つ下限値の 60 秒。
# 手元の端末での git ls-remote の実測 1,199 回の p99.9 は 14.5 秒（最大 14.5 秒）で、60 秒は 3 倍の 43.4 秒より長い。
# ls-remote のパターンは ref 名の末尾と照合するため、名前が完全に一致する行のみを使用する。
set -euo pipefail
ref=$(sed -n 's/^MDMARK_REF = "\(.*\)"$/\1/p' scripts/_common.py)
if [ -z "$ref" ]; then
  echo "scripts/_common.py に MDMARK_REF がありません" >&2
  exit 1
fi
if [[ "$ref" =~ ^[0-9a-f]{40}$ ]]; then
  sha=$ref
else
  limit=${MDMARK_REF_TIMEOUT_SEC:-60}
  lines=$(timeout -k 30 "$limit" git ls-remote https://github.com/shuhei1101/mdmark "refs/heads/$ref" "refs/tags/$ref") || {
    code=$?
    # 124 と 137 は、timeout が打ち切った場合の終了コード
    if [ "$code" -eq 124 ] || [ "$code" -eq 137 ]; then
      echo "mdmark の参照先の取得が $limit 秒で終わりませんでした（環境変数: MDMARK_REF_TIMEOUT_SEC）" >&2
    fi
    exit "$code"
  }
  branch=$(awk -v r="refs/heads/$ref" '$2 == r {print $1}' <<< "$lines")
  tag=$(awk -v r="refs/tags/$ref^{}" '$2 == r {print $1}' <<< "$lines")
  if [ -z "$tag" ]; then
    tag=$(awk -v r="refs/tags/$ref" '$2 == r {print $1}' <<< "$lines")
  fi
  if [ -n "$branch" ] && [ -n "$tag" ] && [ "$branch" != "$tag" ]; then
    echo "MDMARK_REF=$ref がブランチ（$branch）とタグ（$tag）の両方に一致し、commit が 1 つに決まりません" >&2
    exit 1
  fi
  sha=${branch:-$tag}
  if [ -z "$sha" ]; then
    echo "MDMARK_REF=$ref に一致するブランチもタグもありません" >&2
    echo "$lines" >&2
    exit 1
  fi
fi
echo "ref=$ref"
echo "sha=$sha"
echo "ref=$ref" >> "$GITHUB_OUTPUT"
echo "sha=$sha" >> "$GITHUB_OUTPUT"
