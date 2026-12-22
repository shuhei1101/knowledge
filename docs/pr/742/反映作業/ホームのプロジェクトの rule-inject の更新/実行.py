"""ホームのプロジェクトに登録された rule-inject を、最新のバージョンへ更新する。"""

import sys

sys.dont_write_bytecode = True

import shutil

import common

arguments = sys.argv[1:]
if arguments not in ([], ["--dry-run"]):
    print("前提確認: failed")
    print(f"受け付けない引数: {arguments}")
    raise SystemExit(1)
commit = common.read_commit()
if commit is None:
    print("前提確認: failed")
    print("ホームのプロジェクトに rule-inject の登録が無い")
    raise SystemExit(1)
print("前提確認: ok")

if common.is_supported(commit):
    print(f"rule-inject の更新: skipped（{commit}）")
    raise SystemExit(0)

command = ["claude", "plugin", "update", common.PLUGIN, "--scope", "project"]
print(f"対象: {common.INSTALLED} の {common.PROJECT} の行")
print(f"今の commit: {commit}")
print(f"実行するコマンド: {' '.join(command)}（作業ディレクトリ {common.PROJECT}）")
if arguments:
    print("rule-inject の更新: changed")
    raise SystemExit(0)

shutil.copy2(common.INSTALLED, common.BACKUP)
print("登録のバックアップ: changed")
for attempt in range(1, common.ATTEMPTS + 1):
    _, detail = common.run(command, common.UPDATE_TIMEOUT, common.PROJECT)
    # 失敗・タイムアウトの後も更新が済んでいる場合があるため、終了コードではなく登録の commit で判定する
    after = common.read_commit()
    if after is not None and common.is_supported(after):
        print(f"rule-inject の更新: changed（{after}）")
        raise SystemExit(0)
    if attempt < common.ATTEMPTS:
        common.wait_before_retry(attempt, detail)
print("rule-inject の更新: failed")
print(detail)
print(f"更新後の commit: {after}")
raise SystemExit(1)
