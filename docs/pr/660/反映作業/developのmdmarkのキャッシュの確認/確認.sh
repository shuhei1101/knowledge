#!/bin/sh
# develop の ref に mdmark のキャッシュ（mdmark-npx-）があり、検証用のブランチの layer: integration の 1 回目の実行が
# develop の mdmark のキャッシュを復元したことを観測する
set -u
REPO=shuhei1101/knowledge
BRANCH=test-workflow/reflection-660-mdmark
RC=0

KEY=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&per_page=100" --jq '.actions_caches[].key' 2>&1 | grep '^mdmark-npx-' | head -1)
if [ -n "$KEY" ]; then
  echo "develop のキャッシュ mdmark-npx-: ok（$KEY）"
else
  echo "develop のキャッシュ mdmark-npx-: failed"
  RC=1
fi
RUN=$(gh run list --repo "$REPO" --workflow test.yml --branch "$BRANCH" --limit 1 --json databaseId,conclusion --jq '.[0] | "\(.databaseId) \(.conclusion)"' 2>&1)
RUN_ID=${RUN%% *}
case "$RUN" in
  *" success")
    echo "検証用のブランチの実行: ok（actions/runs/$RUN_ID）"
    LINE=$(gh run view "$RUN_ID" --repo "$REPO" --log 2>&1 | grep "Cache restored from key: mdmark-npx-" | head -1)
    if [ -n "$LINE" ]; then
      echo "1 回目の復元 mdmark-npx-: ok"
    else
      echo "1 回目の復元 mdmark-npx-: failed"
      RC=1
    fi ;;
  *)
    echo "検証用のブランチの実行: failed（$RUN）"
    RC=1 ;;
esac
exit $RC
