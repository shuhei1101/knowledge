"""登録の一覧・索引・claude のコマンドを、読み取りだけで確認する。"""

import subprocess
import sys

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

# claude plugin list の実測 1 秒の 10 倍
LIST_TIMEOUT_SECONDS = 10

failed = False
for name, ok in (
    ("登録の一覧", reg.INSTALLED.is_file()),
    ("索引", reg.INDEX.is_file()),
):
    print(f"{name}: {'ok' if ok else 'failed'}")
    failed = failed or not ok

listed = subprocess.run(
    ["claude", "plugin", "list", "--json"],
    cwd=reg.PROJECT_DIR,
    capture_output=True,
    text=True,
    timeout=LIST_TIMEOUT_SECONDS,
    check=False,
)
if listed.returncode == 0 and reg.PLUGIN in listed.stdout:
    print("claude plugin list: ok")
else:
    print("claude plugin list: failed")
    print(listed.stderr)
    failed = True
sys.exit(1 if failed else 0)
