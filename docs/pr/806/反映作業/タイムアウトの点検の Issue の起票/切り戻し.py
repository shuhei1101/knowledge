"""この作業が起票した点検の Issue を、対応しない理由で閉じる。"""

import sys

sys.dont_write_bytecode = True

from common import CommandError, fail, find_issues, find_merge, load_repos, read

try:
    merge = find_merge()
except CommandError as error:
    fail("マージの commit", error)
if merge is None:
    fail("マージの commit", "knowledge の develop に、件名が (#806) で終わる commit がありません")
for repo in load_repos():
    try:
        opened = [issue for issue in find_issues(repo, merge[1]) if issue["state"] == "open"]
        if not opened:
            print(f"{repo} の点検の Issue: skipped")
        for issue in opened:
            path = f"repos/{repo}/issues/{issue['number']}"
            # 同じ状態への更新のため、繰り返しても結果は変わらない
            read(["gh", "api", "-X", "PATCH", path, "-f", "state=closed", "-f", "state_reason=not_planned"])
            print(f"{repo} の点検の Issue: changed（{issue['html_url']} を閉じた）")
    except CommandError as error:
        fail(f"{repo} の点検の Issue", error)
