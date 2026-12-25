# shellcheck shell=sh disable=SC2034
# 各スクリプトが読み込む、対象の場所と共通の関数

PROBE="docs/pr/796/反映作業/mdmark の常駐サーバーの更新/probe.py"
UNIT=mdmark-mcp
TARGET=v0.17.2
BEFORE=v0.17.1
SETTINGS=/home/shuhei2441/.config/mdmark/settings.yaml
SETTINGS_BACKUP_DIR=/home/shuhei2441/.config/mdmark/bk
# 切り戻しが、unit の起動コマンドを変更前のバージョンのタグに固定するために配置する drop-in
DROP_IN_DIR=/home/shuhei2441/.config/systemd/user/mdmark-mcp.service.d
DROP_IN=/home/shuhei2441/.config/systemd/user/mdmark-mcp.service.d/rollback-pr796.conf
# パッケージの取得の上限（秒）。コマンドの待ちの上限 300 秒から、停止の打ち切り 90 秒・応答を待つ最長 70 秒・ほかの処理の 20 秒を除いた値。空のキャッシュからの取得の実測は 51〜70 秒
FETCH_SECONDS=120
# 応答を待つ上限（秒）。取得済みのパッケージの起動の実測 5 秒の 10 倍
# probe.py の 1 回は最長 20 秒（要求 2 回 × 打ち切り 10 秒）のため、待ちは最長 70 秒になる
START_SECONDS=50
PATH="/home/shuhei2441/.nvm/versions/node/v24.14.0/bin:$PATH"
export PATH

# $1 のバージョン（develop のビルドの + から後ろを除く）が TARGET 以降かを返却する
is_target() {
  [ -n "$1" ] && [ "$(printf '%s\n%s\n' "$TARGET" "${1%%+*}" | sort -V | head -n 1)" = "$TARGET" ]
}

# $1 のバージョン（develop のビルドの + から後ろを除く）が変更前かを返却する
is_before() {
  [ "${1%%+*}" = "$BEFORE" ]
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

# 端末の設定の version を出す
settings_version() {
  sed -n 's/^version: //p' "$1"
}

# この作業の設定のバックアップのうち、version が変更前の最新のものを SETTINGS_BACKUP に入れる（無ければ空）
find_settings_backup() {
  SETTINGS_BACKUP=
  for NAME in $(ls "$SETTINGS_BACKUP_DIR" 2> /dev/null | grep -E '^settings\.yaml\.bak-[0-9]{8}-[0-9]{6}-pr796$' | sort); do
    if [ "$(settings_version "$SETTINGS_BACKUP_DIR/$NAME")" = "$BEFORE" ]; then
      SETTINGS_BACKUP=$SETTINGS_BACKUP_DIR/$NAME
    fi
  done
}

# 稼働中のプロセスが名乗るバージョンを RUNNING に入れる（応答が無ければ空）
read_running() {
  if RUNNING=$(python3 "$PROBE" 2> /dev/null); then
    RUNNING=${RUNNING%% *}
  else
    RUNNING=
  fi
}

# 参照 $1 のパッケージを npx のキャッシュへ取得し、名乗るバージョンを FETCHED に入れる
# npx は起動のたびに参照先を解決し、取得済みのものと違えば取得し直す。先に取得し、起動し直す間の停止を短くする
fetch_package() {
  FETCH_ERROR=$(mktemp)
  END=$(($(date +%s) + FETCH_SECONDS))
  N=1
  until FETCHED=$(timeout -k 10 $((END - $(date +%s))) npx -y "github:shuhei1101/mdmark#$1" --version 2> "$FETCH_ERROR"); do
    if [ "$N" -ge 3 ] || [ $(($(date +%s) + N * 2)) -ge "$END" ]; then
      echo "パッケージの取得: failed"
      echo "実行したコマンド: npx -y github:shuhei1101/mdmark#$1 --version"
      cat "$FETCH_ERROR"
      rm -f "$FETCH_ERROR"
      exit 1
    fi
    sleep $((N * 2))
    N=$((N + 1))
  done
  rm -f "$FETCH_ERROR"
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
