#!/bin/sh
# マージで動いた develop の今の commit の cache のジョブの成功と、develop の test.yml のハッシュのキーの Python のキャッシュ（uv-python-）を確かめ、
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
DEVELOP_SHA=$(gh api "repos/$REPO/git/ref/heads/develop" --jq .object.sha 2>"$LOG")
if [ -z "$DEVELOP_SHA" ]; then
  echo "前提確認: failed"
  echo "gh api repos/$REPO/git/ref/heads/develop"
  cat "$LOG"
  exit 1
fi
TEST_YML=$(gh api "repos/$REPO/contents/.github/workflows/test.yml?ref=$DEVELOP_SHA" --jq .content 2>"$LOG" | base64 -d)
if ! printf '%s\n' "$TEST_YML" | grep -q '^      UV_PYTHON_PREFERENCE: only-managed$'; then
  echo "前提確認: failed"
  echo "develop（$DEVELOP_SHA）の .github/workflows/test.yml に UV_PYTHON_PREFERENCE: only-managed がありません（PR #663 がまだ develop に入っていない）"
  cat "$LOG"
  exit 1
fi
PUSH_RUN=$(gh run list --repo "$REPO" --workflow test.yml --branch develop --event push --limit 1 --json databaseId,headSha,status,conclusion --jq '.[0] | "\(.databaseId) \(.headSha) \(.status) \(.conclusion)"' 2>&1)
case "$PUSH_RUN" in
  *" $DEVELOP_SHA completed success") echo "前提確認: ok" ; echo "develop の cache のジョブ: ok（actions/runs/${PUSH_RUN%% *}・$DEVELOP_SHA）" ;;
  *)
    echo "前提確認: failed"
    echo "gh run list --repo $REPO --workflow test.yml --branch develop --event push --limit 1"
    echo "develop の今の commit（$DEVELOP_SHA）の push の実行が成功で終わっていません: $PUSH_RUN"
    exit 1 ;;
esac
# hashFiles('.github/workflows/test.yml') と同じく、ファイルの SHA-256 のダイジェストの SHA-256 をキーにする
HASH=$(gh api "repos/$REPO/contents/.github/workflows/test.yml?ref=$DEVELOP_SHA" --jq .content | base64 -d | python3 -c 'import hashlib, sys; print(hashlib.sha256(hashlib.sha256(sys.stdin.buffer.read()).digest()).hexdigest())')
KEY="uv-python-Linux-$HASH"
CACHES=$(gh api "repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-&per_page=100" --jq '.actions_caches[].key' 2>&1)
if echo "$CACHES" | grep -qx "$KEY"; then
  echo "develop のキャッシュ $KEY: ok"
else
  echo "develop のキャッシュ $KEY: failed"
  echo "gh api repos/$REPO/actions/caches?ref=refs/heads/develop&key=uv-python-"
  echo "$CACHES"
  exit 1
fi

# 計画（--dry-run もここを通る）
if gh api "repos/$REPO/git/ref/heads/$BRANCH" --silent 2>/dev/null; then
  echo "検証用のブランチ: failed"
  echo "前の実行が残した $BRANCH があります。中身を確かめてから削除してください"
  exit 1
fi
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
