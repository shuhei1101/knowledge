"""登録の一覧・索引・claude のコマンド・rule-inject の取得元を、読み取りのみで確認する。"""

import sys

sys.dont_write_bytecode = True

import _common as common  # noqa: E402

# claude plugin list の実測 1 秒の 10 倍
LIST_TIMEOUT_SECONDS = 10
# ネットワークの応答を待つ下限値
REMOTE_TIMEOUT_SECONDS = 60
LIST_COMMAND = ["claude", "plugin", "list", "--json"]
REMOTE_COMMAND = [
    "git",
    "ls-remote",
    "https://github.com/shuhei1101/rule-inject.git",
    "refs/heads/develop",
]


def main() -> int:
    """対象ごとに結果を出力し、終了コードを返却する。"""
    failed = False
    for name, ok in (
        ("登録の一覧", common.INSTALLED.is_file()),
        ("索引", common.INDEX.is_file()),
    ):
        print(f"{name}: {'ok' if ok else 'failed'}")
        failed = failed or not ok

    # 出力に含まれるはずの文字列が無い場合も、つながっていないと扱う
    for name, command, timeout, expected in (
        ("claude plugin list", LIST_COMMAND, LIST_TIMEOUT_SECONDS, common.PLUGIN),
        ("rule-inject の取得元", REMOTE_COMMAND, REMOTE_TIMEOUT_SECONDS, "refs/heads/develop"),
    ):
        succeeded, output = common.run_command(command, timeout=timeout, cwd=common.PROJECT_DIR)
        if succeeded and expected in output:
            print(f"{name}: ok")
        else:
            print(f"{name}: failed")
            print(" ".join(command))
            print(output)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
