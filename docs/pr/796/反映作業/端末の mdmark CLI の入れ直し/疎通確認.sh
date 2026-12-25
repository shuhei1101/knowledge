#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/端末の mdmark CLI の入れ直し/common.sh"

find_backup
CURRENT=$(version_of "$PACKAGE_DIR")
if [ -n "$CURRENT" ]; then
  echo "端末の mdmark の CLI: ok（$CURRENT）"
elif [ -n "$BACKUP" ]; then
  # 前の実行が導入の途中で止まった: バックアップがあり、実行を再開できる
  echo "端末の mdmark の CLI: ok（CLI なし。バックアップは $BACKUP）"
else
  echo "端末の mdmark の CLI: failed"
  exit 1
fi
run_step "npm" npm --version
echo "npm: ok"
run_step "mdmark のタグ $VERSION" git ls-remote --exit-code --tags https://github.com/shuhei1101/mdmark "refs/tags/$VERSION"
echo "mdmark のタグ $VERSION: ok"
