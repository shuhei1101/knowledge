#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run のみ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run のみです）"
  exit 1
fi

# 前提確認: develop にこの PR の squash commit が入っているか
if ! retry git_net fetch --quiet origin develop --tags; then
  echo "前提確認: failed（git fetch --quiet origin develop --tags が失敗しました）"
  exit 1
fi
SHA=$(git log origin/develop --format=%H --grep='(#804)$' -n 1)
if [ -z "$SHA" ]; then
  echo "前提確認: failed（origin/develop に件名が (#804) で終わる commit がありません）"
  exit 1
fi
if ! has_change "$SHA"; then
  echo "前提確認: failed（$SHA のモジュール構成のスキーマに functions、または設定のスキーマの settings[] に default が残っています）"
  exit 1
fi
if ! load_remote_tags; then
  echo "前提確認: failed（git ls-remote --tags --refs origin 'design-schemas/v*' が失敗しました）"
  exit 1
fi
LATEST=$(printf '%s\n' "$REMOTE_TAGS" | head -n 1)
if [ -z "$LATEST" ]; then
  echo "前提確認: failed（origin に design-schemas のタグがありません）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
OWN=$(own_remote_tags)
if [ -n "$OWN" ]; then
  echo "origin にメッセージに (#804) を持つタグ $OWN があります"
  echo "タグの作成: skipped"
  exit 0
fi
# 前の実行が push の前に中断して手元にのみ残ったタグは、作成からやり直す
LOCAL_ONLY=$(own_local_only_tags)
for T in $LOCAL_ONLY; do
  echo "手元にのみある (#804) のタグ $T を削除して作成し直します"
done
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST は記載量の制限の変更を含みます"
  echo "タグの作成: skipped"
  exit 0
fi
# 検査に合格していた設計書が違反になる変更のため、メジャーを上げる
VERSION=${LATEST#design-schemas/v}
TAG="design-schemas/v$((${VERSION%%.*} + 1)).0.0"
echo "$TAG → $SHA"
# 規約とレビュー観点が記載しているバージョンと違うタグを作らない
DOCUMENTED=$(documented_tag "$SHA")
if [ "$TAG" != "$DOCUMENTED" ]; then
  echo "規約に記載されたバージョンとの一致: failed（作成するタグ $TAG・規約の記載 $DOCUMENTED）"
  exit 1
fi
echo "規約に記載されたバージョンとの一致: ok"
if [ "${1:-}" = "--dry-run" ]; then
  echo "タグの作成: changed"
  exit 0
fi

# 適用
for T in $LOCAL_ONLY; do
  git tag -d "$T" > /dev/null
  echo "手元にのみあるタグ $T の削除: changed"
done
# 切り戻しが、この実行で作ったタグのみを見分けられるよう、メッセージに PR の番号を入れる
if git rev-parse -q --verify "refs/tags/$TAG" > /dev/null; then
  echo "タグの作成: failed（手元に origin に無い $TAG が残っています。指す commit: $(git rev-parse "$TAG^{}")）"
  exit 1
fi
git tag -a "$TAG" -m "設計書のスキーマ $TAG (#804)" "$SHA"
# 同じタグの push の繰り返しは、適用済みなら何も変えずに成功する
if ! retry git_net push --quiet origin "refs/tags/$TAG"; then
  # origin に無いタグを手元に残さない
  git tag -d "$TAG" > /dev/null
  echo "タグの作成: failed（git push --quiet origin refs/tags/$TAG が失敗しました）"
  exit 1
fi
echo "タグの作成: changed"
