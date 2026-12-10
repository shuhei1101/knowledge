#!/bin/sh
# develop の ref に Python のキャッシュ（uv-python-）があり、検証用のブランチの layer: unit と layer: integration の 1 回目の実行が
# develop の Python のキャッシュを復元したことを観測する
set -u
REPO=shuhei1101/knowledge
BRANCH=test-workflow/reflection-663-python
RC=0

KEY=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-&per_page=100" --jq '.actions_caches[].key' 2>&1 | head -1)
case "$KEY" in
  uv-python-*) echo "develop のキャッシュ uv-python-: ok（$KEY）" ;;
  *) echo "develop のキャッシュ uv-python-: failed（$KEY）" ; RC=1 ;;
esac
RUNS=$(gh run list --repo "$REPO" --workflow test.yml --branch "$BRANCH" --limit 2 --json databaseId,conclusion --jq '.[] | "\(.databaseId) \(.conclusion)"' 2>&1)
if [ "$(echo "$RUNS" | grep -c ' success$')" -ne 2 ]; then
  echo "検証用のブランチの 2 件の実行: failed"
  echo "$RUNS"
  exit 1
fi
for RUN_ID in $(echo "$RUNS" | cut -d' ' -f1); do
  echo "検証用のブランチの実行: ok（actions/runs/$RUN_ID）"
  if gh run view "$RUN_ID" --repo "$REPO" --log 2>&1 | grep -q "Cache restored from key: uv-python-"; then
    echo "1 回目の復元 uv-python-（actions/runs/$RUN_ID）: ok"
  else
    echo "1 回目の復元 uv-python-（actions/runs/$RUN_ID）: failed"
    RC=1
  fi
done
exit $RC
