#!/bin/sh
set -eu

# shellcheck source=/dev/null
. "docs/pr/796/反映作業/端末の mdmark CLI の入れ直し/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi
find_backup
CURRENT=$(version_of "$PACKAGE_DIR")
if [ -z "$CURRENT" ] && [ -n "$BACKUP" ]; then
  # 前の実行が導入の途中で止まった: 退避済みのため、導入から再開する
  CURRENT="CLI なし（退避済み）"
elif [ "$CURRENT" != "$BEFORE" ] && [ "$CURRENT" != "$VERSION" ]; then
  echo "前提確認: failed（$PACKAGE_DIR の CLI が $BEFORE でも $VERSION でもありません: ${CURRENT:-CLI なし}）"
  exit 1
fi
run_step "前提確認" git ls-remote --exit-code --tags https://github.com/shuhei1101/mdmark "refs/tags/$VERSION"
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
if [ "$CURRENT" = "$VERSION" ]; then
  echo "CLI の入れ直し: skipped（既に $VERSION です）"
  exit 0
fi
echo "$PACKAGE_DIR: $CURRENT → $VERSION"
if [ -n "$BACKUP" ]; then
  BACKUP_RESULT="skipped（退避済み: $BACKUP）"
else
  BACKUP_RESULT=changed
fi
if [ "${1:-}" = "--dry-run" ]; then
  echo "今の CLI の退避: $BACKUP_RESULT"
  echo "CLI の入れ直し: changed"
  exit 0
fi

# 適用: 今の CLI を一時の名前でコピーし、起動を確認してからバックアップの名前にする
if [ "$BACKUP_RESULT" = changed ]; then
  run_step "今の CLI の退避" mkdir -p "$BACKUP_ROOT"
  run_step "今の CLI の退避" rm -rf /home/shuhei2441/.local/state/knowledge/reflection-796/mdmark.tmp
  run_step "今の CLI の退避" cp -a "$PACKAGE_DIR" /home/shuhei2441/.local/state/knowledge/reflection-796/mdmark.tmp
  if [ "$(version_of /home/shuhei2441/.local/state/knowledge/reflection-796/mdmark.tmp)" != "$CURRENT" ]; then
    echo "今の CLI の退避: failed（退避した CLI が $CURRENT を返却しません）"
    exit 1
  fi
  run_step "今の CLI の退避" mv /home/shuhei2441/.local/state/knowledge/reflection-796/mdmark.tmp \
    "$BACKUP_ROOT/mdmark.bak-$(date +%Y%m%d-%H%M%S)-pr796"
fi
echo "今の CLI の退避: $BACKUP_RESULT"

# 適用: 入れ直す（同じ指定の導入は繰り返しても結果が変わらないため、一時的な通信エラーに備えて合計 3 回まで実行する）
N=1
until npm install -g "$SPEC"; do
  if [ "$N" -ge 3 ]; then
    echo "CLI の入れ直し: failed"
    echo "実行したコマンド: npm install -g $SPEC"
    exit 1
  fi
  sleep $((N * 2))
  N=$((N + 1))
done
INSTALLED=$(version_of "$PACKAGE_DIR")
if [ "$INSTALLED" != "$VERSION" ]; then
  echo "CLI の入れ直し: failed（入れ直した CLI のバージョンは ${INSTALLED:-不明} です）"
  exit 1
fi
echo "CLI の入れ直し: changed"
