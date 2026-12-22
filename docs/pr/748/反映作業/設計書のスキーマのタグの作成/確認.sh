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

# この PR の変更を表すマーカー（目次のスキーマが、公開文書を直下に持つフォルダのみ README.mark.md を生成する決まりを持つ）
has_change() {
  git show "$1:schemas/design/index.schema.yaml" 2>/dev/null | grep -qF 'の文書を直下に持つフォルダのみ、`index.yaml` から生成'
}

# origin にある最新の design-schemas のタグ
latest_tag() {
  git ls-remote --tags --refs --sort=-v:refname origin 'design-schemas/v*' | head -n 1 | sed 's#.*refs/tags/##'
}

if ! retry git fetch --quiet origin --tags; then
  echo "origin のタグの取得: failed（git fetch --quiet origin --tags が失敗しました）"
  exit 1
fi
LATEST=$(latest_tag)
if [ -z "$LATEST" ]; then
  echo "最新の design-schemas のタグ: failed（タグがありません）"
  exit 1
fi
if has_change "$LATEST"; then
  echo "最新のタグ $LATEST の目次のスキーマの生成の条件: ok"
else
  echo "最新のタグ $LATEST の目次のスキーマの生成の条件: failed"
  exit 1
fi
