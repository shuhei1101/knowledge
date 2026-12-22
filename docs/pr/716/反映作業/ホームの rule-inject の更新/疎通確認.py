"""登録の一覧・索引・claude のコマンド・rule-inject の取得元を、読み取りだけで確認する。"""

import sys

sys.dont_write_bytecode = True

import registration as reg  # noqa: E402

# claude plugin list の実測 1 秒の 10 倍
LIST_TIMEOUT_SECONDS = 10
# git ls-remote の実測 0.55 秒の 10 倍を切り上げた値
REMOTE_TIMEOUT_SECONDS = 6
LIST_COMMAND = ["claude", "plugin", "list", "--json"]
REMOTE_COMMAND = ["git", "ls-remote", "https://github.com/shuhei1101/rule-inject.git", "refs/heads/develop"]

failed = False
for name, ok in (
    ("登録の一覧", reg.INSTALLED.is_file()),
    ("索引", reg.INDEX.is_file()),
):
    print(f"{name}: {'ok' if ok else 'failed'}")
    failed = failed or not ok

# 出力に含まれるはずの文字列が無いときも、つながっていないと扱う
for name, command, timeout, expected in (
    ("claude plugin list", LIST_COMMAND, LIST_TIMEOUT_SECONDS, reg.PLUGIN),
    ("rule-inject の取得元", REMOTE_COMMAND, REMOTE_TIMEOUT_SECONDS, "refs/heads/develop"),
):
    succeeded, output = reg.run_command(command, timeout=timeout, cwd=reg.PROJECT_DIR)
    if succeeded and expected in output:
        print(f"{name}: ok")
    else:
        print(f"{name}: failed")
        print(" ".join(command))
        print(output)
        failed = True
sys.exit(1 if failed else 0)
