#!/bin/sh
set -eu

# 一時的な通信エラーに備え、間隔を空けて合計 3 回まで実行する
retry() {
  N=1
  until "$@"; do
    if [ "$N" -ge 3 ]; then
      return 1
    fi
    sleep $((N * 2))
    N=$((N + 1))
  done
}

# この PR の変更を表すマーカー（外部ライブラリのスキーマの version.pinning の説明が、リリース済みの最新のタグへの固定を定める）
has_change() {
  git show "$1:schemas/design/library.schema.yaml" 2>/dev/null | grep -q '^        description: バージョンの固定方法.*リリース済みの最新のタグに固定し'
}

# origin にある最新の design-schemas のタグ
latest_tag() {
  git ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*' | head -n 1 | sed 's#.*refs/tags/##'
}

# 前提確認: 引数は無し（本番）か --dry-run だけ
if [ $# -gt 1 ] || { [ $# -eq 1 ] && [ "$1" != "--dry-run" ]; }; then
  echo "前提確認: failed（引数は無しか --dry-run だけです）"
  exit 1
fi

# 前提確認: develop にこの PR の squash commit が入っているか
if ! retry git fetch --quiet origin develop --tags; then
  echo "前提確認: failed（git fetch --quiet origin develop --tags が失敗しました）"
  exit 1
fi
SHA=$(git log origin/develop --format=%H --grep='(#740)$' -n 1)
if [ -z "$SHA" ]; then
  echo "前提確認: failed（origin/develop に件名が (#740) で終わる commit がありません）"
  exit 1
fi
if ! has_change "$SHA"; then
  echo "前提確認: failed（$SHA の外部ライブラリのスキーマの version.pinning の説明が変わっていません）"
  exit 1
fi
LATEST=$(latest_tag)
if [ -z "$LATEST" ]; then
  echo "前提確認: failed（origin の design-schemas のタグを取得できません）"
  exit 1
fi
echo "前提確認: ok"

# 計画（--dry-run もここを通る）
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST はこの PR の変更を含みます"
  echo "タグの作成: skipped"
  exit 0
fi
# 説明の文言のみの変更で検査の結果を変えないため、パッチを上げる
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

# 適用（切り戻しが、この実行で作ったタグのみを見分けられるよう、メッセージに PR の番号を入れる）
git tag -a "$TAG" -m "設計書のスキーマ $TAG (#740)" "$SHA"
# 同じタグの push の繰り返しは、適用済みなら何も変えずに成功する
if ! retry git push --quiet origin "refs/tags/$TAG"; then
  # origin に無いタグを手元に残さない
  git tag -d "$TAG" > /dev/null
  echo "タグの作成: failed（git push --quiet origin refs/tags/$TAG が失敗しました）"
  exit 1
fi
echo "タグの作成: changed"
