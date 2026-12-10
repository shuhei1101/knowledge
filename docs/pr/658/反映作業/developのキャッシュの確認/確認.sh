#!/bin/sh
# develop のキャッシュがあり、検証用のブランチの layer: unit の 1 回目の実行が develop のキャッシュを復元したことを観測する
set -u
REPO=shuhei1101/knowledge
BRANCH=test-workflow/reflection-658-cache
RC=0

CACHES=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&per_page=100" --jq '.actions_caches[].key' 2>&1)
for prefix in setup-uv- uv-python- lint-node-modules-; do
  KEY=$(echo "$CACHES" | grep "^$prefix" | head -1)
  if [ -n "$KEY" ]; then
    echo "develop のキャッシュ $prefix: ok（$KEY）"
  else
    echo "develop のキャッシュ $prefix: failed"
    RC=1
  fi
done
RUN=$(gh run list --repo "$REPO" --workflow test.yml --branch "$BRANCH" --limit 1 --json databaseId,conclusion --jq '.[0] | "\(.databaseId) \(.conclusion)"' 2>&1)
RUN_ID=${RUN%% *}
case "$RUN" in
  *" success")
    echo "検証用のブランチの実行: ok（actions/runs/$RUN_ID）"
    LOGTEXT=$(gh run view "$RUN_ID" --repo "$REPO" --log 2>&1)
    for prefix in setup-uv- uv-python-; do
      LINE=$(echo "$LOGTEXT" | grep "Cache hit for: $prefix" | head -1)
      if [ -n "$LINE" ]; then
        echo "1 回目の復元 $prefix: ok"
      else
        echo "1 回目の復元 $prefix: failed"
        RC=1
      fi
    done ;;
  *)
    echo "検証用のブランチの実行: failed（$RUN）"
    RC=1 ;;
esac
exit $RC
