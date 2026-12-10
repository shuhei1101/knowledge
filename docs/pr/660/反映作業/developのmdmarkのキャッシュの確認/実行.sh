#!/bin/sh
# マージで動いた develop の cache のジョブの成功と、develop の ref の mdmark のキャッシュ（mdmark-npx-）を確かめ、
# develop から作った検証用のブランチで layer: integration を 1 回起動して、1 回目から develop の mdmark のキャッシュを復元できることを確かめる。
# 検証用のブランチは終わりに削除する
set -u
REPO=shuhei1101/knowledge
MDMARK_URL=https://github.com/shuhei1101/mdmark
BRANCH=test-workflow/reflection-660-mdmark
LOG=$(mktemp)
trap 'rm -f "$LOG"' EXIT

# 前提確認
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed"
  echo "受け付ける引数は無しか --dry-run だけです: $*"
  exit 1
fi
PUSH_RUN=$(gh run list --repo "$REPO" --workflow test.yml --branch develop --event push --limit 1 --json databaseId,status,conclusion --jq '.[0] | "\(.databaseId) \(.status) \(.conclusion)"' 2>&1)
case "$PUSH_RUN" in
  *" completed success") echo "前提確認: ok" ; echo "develop の cache のジョブ: ok（actions/runs/${PUSH_RUN%% *}）" ;;
  *)
    echo "前提確認: failed"
    echo "gh run list --repo $REPO --workflow test.yml --branch develop --event push --limit 1"
    echo "最新の develop への push の実行が成功で終わっていません: $PUSH_RUN"
    exit 1 ;;
esac
MDMARK_REF=$(gh api "repos/$REPO/contents/scripts/_common.py?ref=develop" --jq .content | base64 -d | sed -n 's/^MDMARK_REF = "\(.*\)"$/\1/p')
MDMARK_SHA=$(git ls-remote "$MDMARK_URL" "refs/heads/$MDMARK_REF" 2>"$LOG" | awk -v r="refs/heads/$MDMARK_REF" '$2 == r {print $1}')
if [ -z "$MDMARK_SHA" ]; then
  echo "mdmark の参照先の commit: failed"
  echo "git ls-remote $MDMARK_URL refs/heads/$MDMARK_REF"
  cat "$LOG"
  exit 1
fi
echo "mdmark の参照先の commit: ok（$MDMARK_REF = $MDMARK_SHA）"
KEY="mdmark-npx-Linux-node24-$MDMARK_SHA"
CACHES=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&per_page=100" --jq '.actions_caches[].key' 2>&1)
if echo "$CACHES" | grep -qx "$KEY"; then
  echo "develop のキャッシュ $KEY: ok"
else
  echo "develop のキャッシュ $KEY: failed"
  echo "gh api repos/$REPO/actions/caches?ref=refs/heads/develop"
  echo "$CACHES"
  echo "mdmark の参照先が develop の cache のジョブの後に進んだときは、develop の cache のジョブを再実行してから叩き直す"
  exit 1
fi

# 計画（--dry-run もここを通る）
if gh api "repos/$REPO/git/ref/heads/$BRANCH" --silent 2>/dev/null; then
  echo "検証用のブランチ: failed"
  echo "前の実行が残した $BRANCH があります。中身を確かめてから削除してください"
  exit 1
fi
DEVELOP_SHA=$(gh api "repos/$REPO/git/ref/heads/develop" --jq .object.sha)
echo "検証用のブランチ $BRANCH を develop（$DEVELOP_SHA）から作り、layer: integration を起動して、終わりに削除する"
if [ "${1:-}" = "--dry-run" ]; then
  echo "検証用のブランチの作成: changed"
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
RUN_URL=$(gh workflow run test.yml --repo "$REPO" --ref "$BRANCH" -f layer=integration 2>"$LOG" | grep -o 'https://[^ ]*/actions/runs/[0-9]*')
if [ -z "$RUN_URL" ]; then
  echo "layer: integration の起動: failed"
  cat "$LOG"
  RC=1
else
  RUN_ID=${RUN_URL##*/}
  n=0
  until gh api "repos/$REPO/actions/runs/$RUN_ID?exclude_pull_requests=true" --silent 2>/dev/null; do
    n=$((n+1)); if [ $n -ge 10 ]; then break; fi; sleep 1
  done
  if gh run watch "$RUN_ID" --repo "$REPO" --interval 19 --exit-status > /dev/null 2>&1; then
    echo "layer: integration の起動: changed（$RUN_URL）"
  else
    echo "layer: integration の起動: failed（$RUN_URL）"
    RC=1
  fi
fi
if gh api -X DELETE "repos/$REPO/git/refs/heads/$BRANCH" --silent 2>"$LOG"; then
  echo "検証用のブランチの削除: changed"
else
  echo "検証用のブランチの削除: failed"
  cat "$LOG"
  RC=1
fi
exit $RC
