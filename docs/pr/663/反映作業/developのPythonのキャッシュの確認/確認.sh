#!/bin/sh
# develop の ref に develop の test.yml のハッシュのキーの Python のキャッシュ（uv-python-）があり、検証用のブランチの layer: unit と layer: integration の 1 回目の実行が
# develop の Python のキャッシュを復元したことを観測する
set -u
REPO=shuhei1101/knowledge
BRANCH=test-workflow/reflection-663-python
RC=0

# hashFiles('.github/workflows/test.yml') と同じく、develop の test.yml の SHA-256 のダイジェストの SHA-256 をキーにする
HASH=$(gh api "repos/$REPO/contents/.github/workflows/test.yml?ref=develop" --jq .content | base64 -d | python3 -c 'import hashlib, sys; print(hashlib.sha256(hashlib.sha256(sys.stdin.buffer.read()).digest()).hexdigest())')
KEY="uv-python-Linux-$HASH"
if gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-&per_page=100" --jq '.actions_caches[].key' 2>&1 | grep -qx "$KEY"; then
  echo "develop のキャッシュ $KEY: ok"
else
  echo "develop のキャッシュ $KEY: failed"
  RC=1
fi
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
