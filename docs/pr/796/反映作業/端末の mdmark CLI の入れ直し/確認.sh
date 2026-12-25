#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/端末の mdmark CLI の入れ直し/common.sh"

run_step "mdmark --version" "$NODE_ROOT/bin/mdmark" --version
if [ "$OUTPUT" != "$VERSION" ]; then
  echo "mdmark --version: failed（$OUTPUT）"
  exit 1
fi
echo "mdmark --version: ok（$OUTPUT）"
# 書き込みの検査が呼ぶ点検が動くか
if RESULT=$(printf 'x\n' | "$NODE_ROOT/bin/mdmark" check --text - 2>&1); then
  echo "check --text: ok（$RESULT）"
else
  echo "check --text: failed"
  echo "$RESULT"
  exit 1
fi
