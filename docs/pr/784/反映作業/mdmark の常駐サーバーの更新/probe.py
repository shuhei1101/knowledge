"""稼働中の mdmark の MCP サーバーへ接続し、名乗るバージョンとツールの数を 1 行で出す。"""

import json
import sys
import urllib.error
import urllib.request

sys.dont_write_bytecode = True

URL = "http://127.0.0.1:8782/mcp"
# 1 回の要求の打ち切り（秒）。応答の実測は 1 秒未満
TIMEOUT_SECONDS = 10


def call(method: str, params: dict[str, object]) -> dict[str, object]:
    """MCP の要求を 1 回送信し、応答の result を返却する。"""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    request = urllib.request.Request(  # noqa: S310 URL は固定値
        URL,
        data=body.encode(),
        headers={
            "content-type": "application/json",
            "accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 URL は固定値
        text = response.read().decode()
    # SSE の data 行に JSON-RPC の応答が入る
    data = next(line[6:] for line in text.splitlines() if line.startswith("data: "))
    return json.loads(data)["result"]


def main() -> int:
    """バージョンとツールの数を出す。接続できなければ終了コード 1 で終える。"""
    try:
        info = call(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "reflection-784", "version": "0"},
            },
        )
        tools = call("tools/list", {})
    except (OSError, StopIteration, KeyError, ValueError) as error:
        print(f"{URL} の応答を取得できません: {error!r}", file=sys.stderr)
        return 1
    print(info["serverInfo"]["version"], len(tools["tools"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
