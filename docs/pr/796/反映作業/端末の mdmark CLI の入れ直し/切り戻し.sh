#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/端末の mdmark CLI の入れ直し/common.sh"

find_backup
if [ -z "$BACKUP" ]; then
  echo "退避した CLI: failed（$BACKUP_ROOT に $BEFORE のバックアップがありません）"
  exit 1
fi
echo "退避した CLI: ok（$BACKUP）"
CURRENT=$(version_of "$PACKAGE_DIR")
if [ "$CURRENT" = "$BEFORE" ]; then
  echo "CLI の書き戻し: skipped（既に $BEFORE です）"
  exit 0
fi
# 適用の後に別のバージョンへ変わった CLI は戻さない。CLI が無い場合は、導入の途中で止まっているため書き戻す
if [ -n "$CURRENT" ] && [ "$CURRENT" != "$VERSION" ]; then
  echo "CLI の書き戻し: failed（今の CLI は $CURRENT で、この作業で入れた $VERSION ではありません）"
  exit 1
fi
run_step "CLI の書き戻し" rm -rf /home/shuhei2441/.nvm/versions/node/v24.14.0/lib/node_modules/mdmark
run_step "CLI の書き戻し" cp -a "$BACKUP" "$PACKAGE_DIR"
# 導入の途中で止まった場合に消えたコマンドのリンクを作り直す
if [ ! -e "$NODE_ROOT/bin/mdmark" ]; then
  run_step "CLI の書き戻し" ln -sfn ../lib/node_modules/mdmark/dist/cli.js "$NODE_ROOT/bin/mdmark"
fi
run_step "CLI の書き戻し" "$NODE_ROOT/bin/mdmark" --version
if [ "$OUTPUT" != "$BEFORE" ]; then
  echo "CLI の書き戻し: failed（$OUTPUT）"
  exit 1
fi
echo "CLI の書き戻し: changed（$OUTPUT）"
