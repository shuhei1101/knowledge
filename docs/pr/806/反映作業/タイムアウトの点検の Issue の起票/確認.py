"""監視対象の全てのリポジトリに、点検の Issue が 1 件ずつあるかを確認する。"""

import sys

sys.dont_write_bytecode = True

from common import CommandError, fail, find_issues, find_merge, load_repos

try:
    merge = find_merge()
except CommandError as error:
    fail("マージの commit", error)
if merge is None:
    fail("マージの commit", "knowledge の develop に、件名が (#806) で終わる commit がありません")
failed = False
for repo in load_repos():
    try:
        issues = find_issues(repo, merge[1])
    except CommandError as error:
        fail(f"{repo} の点検の Issue", error)
    if len(issues) == 1:
        # 1 件: 起票が 1 回のみ適用されている
        print(f"{repo} の点検の Issue: ok（{issues[0]['html_url']}）")
    else:
        # 0 件か 2 件以上: 起票の漏れか重複がある
        failed = True
        print(f"{repo} の点検の Issue: failed（{len(issues)} 件）")
sys.exit(1 if failed else 0)
