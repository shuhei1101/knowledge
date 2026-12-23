#!/bin/sh
set -eu

. "$(dirname "$0")/common.sh"

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi

# 前提確認: develop にこの PR の squash commit が入っているか
if ! retry git_net fetch --quiet origin develop --tags; then
  echo "前提確認: failed（git fetch --quiet origin develop --tags が失敗しました）"
  exit 1
fi
SHA=$(git log origin/develop --format=%H --grep='(#781)$' -n 1)
if [ -z "$SHA" ]; then
  echo "前提確認: failed（origin/develop に件名が (#781) で終わる commit がありません）"
  exit 1
fi
if ! has_change "$SHA"; then
  echo "前提確認: failed（$SHA の schemas/prompt.schema.yaml が引数の入れ子項目（mcp_arg）を持ちません）"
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
  echo "origin にメッセージに (#781) を持つタグ $OWN があります"
  echo "タグの作成: skipped"
  exit 0
fi
# 前の実行が push の前に中断して手元にのみ残ったタグは、作成からやり直す
LOCAL_ONLY=$(own_local_only_tags)
for T in $LOCAL_ONLY; do
  echo "手元にのみある (#781) のタグ $T を削除して作成し直します"
done
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST はプロンプトのスキーマの引数の入れ子項目（mcp_arg）を含みます"
  echo "タグの作成: skipped"
  exit 0
fi
# 任意キーの追加で記載できる値が増え、既存の YAML は検査を通ったままのため、マイナーを上げる
VERSION=${LATEST#design-schemas/v}
MAJOR=${VERSION%%.*}
REST=${VERSION#*.}
MINOR=${REST%%.*}
TAG="design-schemas/v$MAJOR.$((MINOR + 1)).0"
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
git tag -a "$TAG" -m "プロンプトのスキーマ $TAG (#781)" "$SHA"
# 同じタグの push の繰り返しは、適用済みなら何も変えずに成功する
if ! retry git_net push --quiet origin "refs/tags/$TAG"; then
  # origin に無いタグを手元に残さない
  git tag -d "$TAG" > /dev/null
  echo "タグの作成: failed（git push --quiet origin refs/tags/$TAG が失敗しました）"
  exit 1
fi
echo "タグの作成: changed"
