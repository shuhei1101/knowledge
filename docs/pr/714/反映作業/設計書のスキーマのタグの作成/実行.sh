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

# この PR の変更を表すマーカー（配列 $3 が items の前に x-key: name を持つ）
has_x_key() {
  git show "$1:schemas/design/$2.schema.yaml" 2>/dev/null | awk -v key="$3:" '
    $1 == key { inside = 1; next }
    inside && $1 == "items:" { exit }
    inside && $1 == "x-key:" && $2 == "name" { found = 1; exit }
    END { exit !found }
  '
}
has_change() {
  has_x_key "$1" layout children && has_x_key "$1" scenario setup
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
SHA=$(git log origin/develop --format=%H --grep='(#714)$' -n 1)
if [ -z "$SHA" ]; then
  echo "前提確認: failed（origin/develop に件名が (#714) で終わる commit がありません）"
  exit 1
fi
if ! has_change "$SHA"; then
  echo "前提確認: failed（$SHA のフォルダ構成の children かシナリオの setup に x-key: name がありません）"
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
# x-key の指定を追加するのみで既存の設計書は検査に合格したままのため、マイナーを上げる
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

# 適用（切り戻しが、この実行で作ったタグのみを見分けられるよう、メッセージに PR の番号を入れる）
git tag -a "$TAG" -m "設計書のスキーマ $TAG (#714)" "$SHA"
# 同じタグの push の繰り返しは、適用済みなら何も変えずに成功する
if ! retry git push --quiet origin "refs/tags/$TAG"; then
  # origin に無いタグを手元に残さない
  git tag -d "$TAG" > /dev/null
  echo "タグの作成: failed（git push --quiet origin refs/tags/$TAG が失敗しました）"
  exit 1
fi
echo "タグの作成: changed"
