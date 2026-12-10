#!/usr/bin/env bash
# scripts/_common.py の MDMARK_REF が今指す mdmark の commit を git ls-remote で取得し、GITHUB_OUTPUT に ref と sha を書き出す。
# test.yml の test と cache のジョブの step「mdmark の参照先の commit を取得する」が呼び、mdmark のキャッシュのキーにする。
# ls-remote のパターンは ref の名前の末尾と照合するため、名前が完全に一致する行だけを使用する。
set -euo pipefail
ref=$(sed -n 's/^MDMARK_REF = "\(.*\)"$/\1/p' scripts/_common.py)
if [ -z "$ref" ]; then
  echo "scripts/_common.py に MDMARK_REF がありません" >&2
  exit 1
fi
if [[ "$ref" =~ ^[0-9a-f]{40}$ ]]; then
  sha=$ref
else
  lines=$(git ls-remote https://github.com/shuhei1101/mdmark "refs/heads/$ref" "refs/tags/$ref")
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
