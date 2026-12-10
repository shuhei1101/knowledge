#!/bin/sh
# マージで動いた develop の cache のジョブの成功と、その実行の後に develop の ref へ保存された Python のキャッシュ（uv-python-）を確かめ、
# develop から作った検証用のブランチで layer: unit と layer: integration を 1 回ずつ起動して、1 回目から develop の Python のキャッシュを復元できることを確かめる。
# 検証用のブランチは終わりに削除する
set -u
REPO=shuhei1101/knowledge
BRANCH=test-workflow/reflection-663-python
LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

# 前提確認
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed"
  echo "受け付ける引数は無しか --dry-run だけです: $*"
  exit 1
fi
PUSH_RUN=$(gh run list --repo "$REPO" --workflow test.yml --branch develop --event push --limit 1 --json databaseId,status,conclusion,createdAt --jq '.[0] | "\(.databaseId) \(.createdAt) \(.status) \(.conclusion)"' 2>&1)
case "$PUSH_RUN" in
  *" completed success") echo "前提確認: ok" ; echo "develop の cache のジョブ: ok（actions/runs/${PUSH_RUN%% *}）" ;;
  *)
    echo "前提確認: failed"
    echo "gh run list --repo $REPO --workflow test.yml --branch develop --event push --limit 1"
    echo "最新の develop への push の実行が成功で終わっていません: $PUSH_RUN"
    exit 1 ;;
esac
PUSH_AT=$(echo "$PUSH_RUN" | cut -d' ' -f2)
KEY=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-&per_page=100" --jq ".actions_caches[] | select(.created_at >= \"$PUSH_AT\") | .key" 2>&1 | head -1)
if [ -n "$KEY" ]; then
  echo "develop のキャッシュ uv-python-: ok（$KEY）"
else
  echo "develop のキャッシュ uv-python-: failed"
  echo "gh api repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-"
  gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-&per_page=100" --jq '.actions_caches[] | "\(.key) \(.created_at)"'
  echo "develop の cache のジョブ（$PUSH_AT に起動）の後に保存された uv-python- のキーがありません"
  exit 1
fi

# 計画（--dry-run もここを通る）
if gh api "repos/$REPO/git/ref/heads/$BRANCH" --silent 2>/dev/null; then
  echo "検証用のブランチ: failed"
  echo "前の実行が残した $BRANCH があります。中身を確かめてから削除してください"
  exit 1
fi
DEVELOP_SHA=$(gh api "repos/$REPO/git/ref/heads/develop" --jq .object.sha)
echo "検証用のブランチ $BRANCH を develop（$DEVELOP_SHA）から作り、layer: unit と layer: integration を起動して、終わりに削除する"
if [ "${1:-}" = "--dry-run" ]; then
  echo "検証用のブランチの作成: changed"
  echo "layer: unit の起動: changed"
  echo "layer: integration の起動: changed"
  echo "検証用のブランチの削除: changed"
  exit 0
fi

# 適用
if ! gh api "repos/$REPO/git/refs" -f ref="refs/heads/$BRANCH" -f sha="$DEVELOP_SHA" --silent 2>"$LOG"; then
  echo "検証用のブランチの作成: failed"
  cat "$LOG"
  exit 1
fi
echo "検証用のブランチの作成: changed"
RC=0
for LAYER in unit integration; do
  RUN_URL=$(gh workflow run test.yml --repo "$REPO" --ref "$BRANCH" -f layer="$LAYER" 2>"$LOG" | grep -o 'https://[^ ]*/actions/runs/[0-9]*')
  if [ -z "$RUN_URL" ]; then
    echo "layer: $LAYER の起動: failed"
    cat "$LOG"
    RC=1
    continue
  fi
  RUN_ID=${RUN_URL##*/}
  n=0
  until gh api "repos/$REPO/actions/runs/$RUN_ID?exclude_pull_requests=true" --silent 2>/dev/null; do
    n=$((n+1)); if [ $n -ge 10 ]; then break; fi; sleep 1
  done
  if gh run watch "$RUN_ID" --repo "$REPO" --interval 19 --exit-status > /dev/null 2>&1; then
    echo "layer: $LAYER の起動: changed（$RUN_URL）"
  else
    echo "layer: $LAYER の起動: failed（$RUN_URL）"
    RC=1
  fi
done
if gh api -X DELETE "repos/$REPO/git/refs/heads/$BRANCH" --silent 2>"$LOG"; then
  echo "検証用のブランチの削除: changed"
else
  echo "検証用のブランチの削除: failed"
  cat "$LOG"
  RC=1
fi
exit $RC
