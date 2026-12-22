"""rule-inject の更新に使用するものへ、読み取りだけでつながるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import subprocess

import common

commit = common.read_commit()
if commit is None:
    print("プロジェクトの登録: failed")
    raise SystemExit(1)
print(f"プロジェクトの登録: ok（{commit}）")

common.is_supported(commit)
print("commit の照合: ok")

for name, command in (
    ("claude の CLI", ["claude", "--version"]),
    ("rule-inject のリポジトリ", ["git", "-C", common.CLONE, "ls-remote", "origin", "develop"]),
):
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        print(f"{name}: failed")
        print(command, result.stderr.strip())
        raise SystemExit(1)
    print(f"{name}: ok")
