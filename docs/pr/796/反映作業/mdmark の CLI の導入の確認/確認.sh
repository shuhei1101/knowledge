#!/bin/sh
set -eu

PATH="/home/shuhei2441/.nvm/versions/node/v24.14.0/bin:$PATH"
export PATH

if ! CLI=$(command -v mdmark); then
  echo "mdmark の CLI: failed（PATH に mdmark がありません）"
  exit 1
fi
echo "mdmark の CLI: ok（$CLI・$(mdmark --version)）"
# mermaid のコードブロックの無い map を渡し、書き込みを止める点検が動くかを確認する
if RESULT=$(printf '<!-- map -->\n\nx\n\n<!-- /map -->\n' | mdmark check --text - 2>&1); then
  CODE=0
else
  CODE=$?
fi
if [ "$CODE" -eq 1 ] && printf '%s\n' "$RESULT" | grep -q ': map_invalid: '; then
  echo "図のずれの点検: ok（map_invalid・終了コード 1）"
else
  echo "図のずれの点検: failed（終了コード $CODE）"
  echo "実行したコマンド: mdmark check --text -"
  echo "$RESULT"
  exit 1
fi
