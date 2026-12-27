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
SHA=$(git log origin/develop --format=%H --grep='(#798)$' -n 1)
if [ -z "$SHA" ]; then
  echo "前提確認: failed（origin/develop に件名が (#798) で終わる commit がありません）"
  exit 1
fi
if ! has_change "$SHA"; then
  echo "前提確認: failed（$SHA のテスト実行方法のスキーマの test_selector の使用先に、道具が失敗した場合の記載がありません）"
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
  echo "origin にメッセージに (#798) を持つタグ $OWN があります"
  echo "タグの作成: skipped"
  exit 0
fi
# 前の実行が push の前に中断して手元にのみ残ったタグは、作成からやり直す
LOCAL_ONLY=$(own_local_only_tags)
for T in $LOCAL_ONLY; do
  echo "手元にのみある (#798) のタグ $T を削除して作成し直します"
done
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST は test_selector の使用先の変更を含みます"
  echo "タグの作成: skipped"
  exit 0
fi
# 説明と決まりのみの変更で検査の結果を変えないため、パッチを上げる
VERSION=${LATEST#design-schemas/v}
MAJOR=${VERSION%%.*}
REST=${VERSION#*.}
MINOR=${REST%%.*}
PATCH=${REST#*.}
TAG="design-schemas/v$MAJOR.$MINOR.$((PATCH + 1))"
echo "$TAG → $SHA"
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
git tag -a "$TAG" -m "設計書のスキーマ $TAG (#798)" "$SHA"
# 同じタグの push の繰り返しは、適用済みなら何も変えずに成功する
if ! retry git_net push --quiet origin "refs/tags/$TAG"; then
  # origin に無いタグを手元に残さない
  git tag -d "$TAG" > /dev/null
  echo "タグの作成: failed（git push --quiet origin refs/tags/$TAG が失敗しました）"
  exit 1
fi
echo "タグの作成: changed"
