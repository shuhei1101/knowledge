# shellcheck shell=sh disable=SC2034
# 実行・確認・切り戻しが読み込む、対象の場所と共通の関数

PROBE="docs/pr/786/反映作業/mdmark の常駐サーバーの更新/probe.py"
UNIT=mdmark-mcp
TARGET=v0.17.1
SETTINGS=/home/shuhei2441/.config/mdmark/settings.yaml
SETTINGS_BACKUP=/home/shuhei2441/.config/mdmark/settings.yaml.bak-reflection-786
# npx が github:shuhei1101/mdmark#develop を入れるフォルダ（名前は指定の文字列のハッシュ）
PACKAGE=/home/shuhei2441/.npm/_npx/a6bc8a7799a3053e
PACKAGE_BACKUP=/home/shuhei2441/.local/state/knowledge/reflection-786/npx-develop
# 応答を待つ上限（秒）。取得済みのパッケージの起動の実測 5 秒の 10 倍
# probe.py の 1 回は最長 20 秒（要求 2 回 × 打ち切り 10 秒）のため、待ちは最長 70 秒で、コマンドの待ちの上限 300 秒に収まる
START_SECONDS=50

# $1 のバージョン（develop のビルドの + から後ろを除く）が TARGET 以降かを返却する
is_target() {
  [ "$(printf '%s\n%s\n' "$TARGET" "${1%%+*}" | sort -V | head -n 1)" = "$TARGET" ]
}

# $1 の手順としてコマンドを実行し、出力を OUTPUT に入れる。失敗したら failed の行・コマンド・出力を出して終える
run_step() {
  STEP=$1
  shift
  if ! OUTPUT=$("$@" 2>&1); then
    echo "$STEP: failed"
    echo "実行したコマンド: $*"
    echo "$OUTPUT"
    exit 1
  fi
}

# $1 の手順として、常駐サーバーが応答するまで上限つきで待ち、バージョンとツールの数を RUNNING に入れる
wait_response() {
  END=$(($(date +%s) + START_SECONDS))
  # 成功したら標準出力、失敗したら標準エラーのみが入る
  until RUNNING=$(python3 "$PROBE" 2>&1); do
    if [ "$(date +%s)" -ge "$END" ]; then
      echo "$1: failed（$START_SECONDS 秒の間に応答を取得できません）"
      echo "実行したコマンド: python3 $PROBE"
      echo "$RUNNING"
      systemctl --user status "$UNIT" --no-pager || true
      exit 1
    fi
    sleep 1
  done
}
