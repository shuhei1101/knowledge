"""常駐の MCP サーバー・検査のコマンド・使用中のセッションが、索引のキー projects に対応済みかを確認する。"""

from __future__ import annotations

import http.client
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

sys.dont_write_bytecode = True

HOME = Path("/home/shuhei2441")
PLUGINS = HOME / ".claude" / "plugins"
INSTALLED = PLUGINS / "installed_plugins.json"
PLUGIN = "rule-inject@rule-inject"
TRANSCRIPTS = HOME / ".claude-shared" / "projects"
CLONE = HOME / "repo" / "rule-inject" / ".claude" / "worktrees" / "develop"
MCP_URL = "http://127.0.0.1:8783/mcp"
# projects を追加した rule-inject の commit
READY_COMMIT = "84776ccf4d9ea54927b9c185e1c2090a316d9b60"
# user スコープのプラグインが、上の commit へ更新された時刻（2026-12-30 の登録の lastUpdated）
USER_READY_AT = datetime(2026, 12, 30, 6, 56, 34, 752000, tzinfo=UTC)
# ローカルの応答とコマンドの上限（秒）。実測の最大 1 秒の 10 倍
LOCAL_TIMEOUT_SECONDS = 10
# フックの実行の記録にある、セッションが使用中の rule-inject のバージョン（commit の先頭の 12 桁）
HOOK_VERSION = re.compile(
    r'^\S+ \[DEBUG\] Hooks: \S+ \[python3 "[^"]*/rule-inject/rule-inject/([0-9a-f]{12})/hooks/run\.py"',
    re.MULTILINE,
)
RELOAD_COMMAND = "reload-plugins"
ENTRY = {
    "rule": "docs/rule/dev-v-model.yaml",
    "paths": ["**/sample.md"],
    "projects": {"exclude": ["sample"]},
}


def parse_time(text: str) -> datetime:
    """ISO 8601 の時刻を返却する。"""
    return datetime.fromisoformat(text)


def post(body: dict[str, object], session: str | None) -> tuple[str | None, dict[str, object]]:
    """MCP の要求を 1 回送信し、セッションの ID と応答の本体（無ければ空）を返却する。"""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session is not None:
        headers["Mcp-Session-Id"] = session
    request = urllib.request.Request(MCP_URL, json.dumps(body).encode(), headers)
    with urllib.request.urlopen(request, timeout=LOCAL_TIMEOUT_SECONDS) as response:
        text = response.read().decode()
        opened = response.getheader("mcp-session-id")
    # 応答は SSE の `data:` の行か、JSON の 1 行で返る
    for line in text.splitlines():
        payload = line.removeprefix("data:").strip()
        if payload.startswith("{"):
            return opened, json.loads(payload)
    return opened, {}


def is_ready(commit: str) -> bool:
    """rule-inject の commit が、projects を追加した commit を含むかを返却する。"""
    command = ["git", "merge-base", "--is-ancestor", READY_COMMIT, commit]
    done = subprocess.run(
        command, cwd=CLONE, capture_output=True, text=True, timeout=LOCAL_TIMEOUT_SECONDS
    )
    return done.returncode == 0


def check_server() -> tuple[bool, str]:
    """稼働中のサーバーが起動した commit が、projects を追加した commit を含むかを返却する。"""
    client = {"name": "knowledge-reflection", "version": "1"}
    params = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": client}
    call = {"name": "get_server_status", "arguments": {}}
    try:
        session, _ = post(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": params}, None
        )
        post({"jsonrpc": "2.0", "method": "notifications/initialized"}, session)
        _, answer = post(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": call}, session
        )
        commit = answer["result"]["structuredContent"]["commit"]
    except (
        urllib.error.URLError,
        http.client.HTTPException,
        OSError,
        ValueError,
        KeyError,
    ) as error:
        return False, f"{MCP_URL} get_server_status: {error!r}"
    return is_ready(commit), f"commit {commit[:7]}"


def check_validator() -> tuple[bool, str]:
    """索引のエントリの検査のコマンドが、projects を持つエントリを違反にしないかを返却する。"""
    command = ["rule-inject-validate-entry", "--index", "rules.yaml"]
    try:
        done = subprocess.run(
            command,
            input=json.dumps(ENTRY),
            capture_output=True,
            text=True,
            timeout=LOCAL_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, repr(error)
    output = (done.stdout + done.stderr).strip()
    return done.returncode == 0 and output == "[]", f"違反 {output}"


def is_running(session: dict[str, object]) -> bool:
    """セッションの記録が指すプロセスが、現在も動いているかを返却する。"""
    try:
        stat = Path(f"/proc/{session['pid']}/stat").read_text(encoding="utf-8")
    except OSError:
        return False
    # 起動時刻は 22 番目の項目。プロセス名が空白を含みうるため、`)` の後ろから数える
    return stat.rpartition(")")[2].split()[19] == str(session["procStart"])


def running_sessions() -> Iterator[dict[str, object]]:
    """端末のプラグインを共有するアカウントの、現在も動いているセッションを返却する。"""
    for folder in sorted(HOME.glob(".claude*")):
        if (folder / "plugins").resolve() != PLUGINS.resolve():
            continue
        for path in sorted(folder.glob("sessions/*.json")):
            session = json.loads(path.read_text(encoding="utf-8"))
            if is_running(session):
                yield session


def loaded_at(session: dict[str, object]) -> datetime:
    """セッションがプラグインを最後に読み込んだ時刻（起動か、成功した `/reload-plugins`）を返却する。"""
    latest = datetime.fromtimestamp(int(str(session["startedAt"])) / 1000, tz=UTC)
    for path in TRANSCRIPTS.glob(f"*/{session['sessionId']}.jsonl"):
        with path.open(encoding="utf-8") as lines:
            for line in lines:
                # 該当しうる行のみを解析する
                if RELOAD_COMMAND not in line or "Reloaded:" not in line:
                    continue
                row = json.loads(line)
                run = row.get("commandRun") or {}
                if row.get("subtype") == "local_command" and run.get("command") == RELOAD_COMMAND:
                    latest = max(latest, parse_time(row["timestamp"]))
    return latest


def used_version(session: dict[str, object]) -> str | None:
    """デバッグの記録を持つセッションが、最後にフックを実行した rule-inject のバージョンを返却する。"""
    args = Path(f"/proc/{session['pid']}/cmdline").read_text(encoding="utf-8").split("\0")
    if "--debug-file" not in args:
        return None
    log = Path(args[args.index("--debug-file") + 1])
    if not log.is_file():
        return None
    versions = HOOK_VERSION.findall(log.read_text(encoding="utf-8", errors="replace"))
    return versions[-1] if versions else None


def ready_at(cwd: str, entries: list[dict[str, str]]) -> datetime:
    """そのフォルダで起動したセッションが使用するプラグインの、対応済みになった時刻を返却する。"""
    updated = [
        parse_time(entry["lastUpdated"])
        for entry in entries
        if entry["scope"] != "user" and entry.get("projectPath") == cwd
    ]
    return max([USER_READY_AT, *updated])


def check_sessions() -> tuple[bool, str]:
    """更新前のプラグインを読み込んだまま動いているセッションの一覧を返却する。"""
    entries = json.loads(INSTALLED.read_text(encoding="utf-8"))["plugins"][PLUGIN]
    total = direct = 0
    old: list[str] = []
    for session in running_sessions():
        total += 1
        loaded = loaded_at(session)
        version = used_version(session)
        # バージョンを取得できるセッションはその値で、できないセッションは読み込みの時刻で判定する
        if version is not None:
            direct += 1
            ready = is_ready(version)
        else:
            ready = loaded >= ready_at(str(session["cwd"]), entries)
        if not ready:
            old.append(
                f"  pid {session['pid']}・tmux {session.get('tmux', '-')}・状態 {session.get('status', '-')}"
                f"・バージョン {version or '不明'}・読み込み {loaded:%Y-%m-%dT%H:%M:%SZ}・{session['cwd']}"
            )
    # 1 件も見つからない場合は、記録の場所か書式の変更として失敗にする
    summary = (
        f"動いているセッション {total} 件（バージョンで判定 {direct} 件・時刻で判定 {total - direct} 件）"
        f"・更新前のプラグインのセッション {len(old)} 件"
    )
    return total > 0 and not old, "\n".join([summary, *old])


def main() -> int:
    """対象ごとに結果を出力し、終了コードを返却する。"""
    failed = False
    for name, check in (
        ("常駐の MCP サーバー", check_server),
        ("rule-inject-validate-entry", check_validator),
        ("使用中のセッション", check_sessions),
    ):
        ok, detail = check()
        print(f"{name}: {'ok' if ok else 'failed'}")
        print(detail)
        failed = failed or not ok
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
