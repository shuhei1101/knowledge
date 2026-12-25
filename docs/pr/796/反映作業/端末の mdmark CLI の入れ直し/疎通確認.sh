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
# 実行が使用する取得先: 依存は npm の registry、本体は codeload.github.com
run_step "npm の registry" curl -fsS -m 30 "$(npm config get registry)-/ping"
echo "npm の registry: ok"
run_step "本体の取得先" curl -fsSI -m 30 "$SPEC"
echo "本体の取得先: ok（$SPEC）"
run_step "mdmark のタグ $VERSION" git ls-remote --exit-code --tags https://github.com/shuhei1101/mdmark "refs/tags/$VERSION"
echo "mdmark のタグ $VERSION: ok"
