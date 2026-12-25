"""稼働中の mdmark の MCP サーバーへ接続し、名乗るバージョンとツールの数を 1 行で出す。"""

import json
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True

URL = "http://127.0.0.1:8782/mcp"
# 1 回の要求の打ち切り（秒）。応答の実測は 1 秒未満
TIMEOUT_SECONDS = 10
# 失敗したときに出す応答の先頭の文字数
HEAD_CHARS = 300


def call(method: str, params: dict[str, object]) -> dict[str, object]:
    """MCP の要求を 1 回送信し、応答の result を返却する。"""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    request = urllib.request.Request(
        URL,
        data=body.encode(),
        headers={
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        status = response.status
        text = response.read().decode()
    # SSE の data 行に JSON-RPC の応答が入る
    data = next((line[6:] for line in text.splitlines() if line.startswith("data: ")), "")
    try:
        return json.loads(data)["result"]
    except (KeyError, ValueError) as error:
        message = f"{method}: HTTP {status}・応答の先頭: {text[:HEAD_CHARS]!r}"
        raise RuntimeError(message) from error


def main() -> int:
    """バージョンとツールの数を出す。接続できなければ終了コード 1 で終える。"""
    try:
        info = call(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "reflection-796", "version": "0"},
            },
        )
        tools = call("tools/list", {})
    except urllib.error.HTTPError as error:
        # 4xx・5xx: 状態と応答の先頭を出す
        head = error.read().decode(errors="replace")[:HEAD_CHARS]
        print(f"{URL}: HTTP {error.code}・応答の先頭: {head!r}", file=sys.stderr)
        return 1
    except (OSError, RuntimeError) as error:
        # 接続できない（HTTP の状態なし）か、応答を読み取れない
        print(f"{URL} の応答を取得できません: {error!r}", file=sys.stderr)
        return 1
    print(info["serverInfo"]["version"], len(tools["tools"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
