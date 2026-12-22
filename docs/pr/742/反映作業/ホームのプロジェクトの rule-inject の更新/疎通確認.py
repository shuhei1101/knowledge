"""rule-inject の更新に使用するものへ、読み取りだけでつながるかを確認する。"""

import sys

sys.dont_write_bytecode = True

import common

commit = common.read_commit()
if commit is None:
    print("プロジェクトの登録: failed")
    raise SystemExit(1)
print(f"プロジェクトの登録: ok（{commit}）")

common.is_supported(commit)
print("commit の照合: ok")

for name, command, timeout, attempts in (
    ("claude の CLI", ["claude", "--version"], common.LOCAL_TIMEOUT, 1),
    (
        "rule-inject のリポジトリ",
        ["git", "-C", common.CLONE, "ls-remote", "origin", "develop"],
        common.LS_REMOTE_TIMEOUT,
        common.ATTEMPTS,
    ),
):
    for attempt in range(1, attempts + 1):
        code, detail = common.run(command, timeout)
        if code == 0:
            print(f"{name}: ok")
            break
        if attempt < attempts:
            common.wait_before_retry(attempt, detail)
    else:
        print(f"{name}: failed")
        print(detail)
        raise SystemExit(1)
