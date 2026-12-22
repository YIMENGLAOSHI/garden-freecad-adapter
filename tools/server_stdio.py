# -*- coding: utf-8 -*-
"""server_stdio.py — 零依赖 MCP stdio 服务器（吸收版 freecad-mcp 的门面）。

只暴露两个元工具（§2.3 两段式，对照上游全量注册的 token 成本）：
  - cad_catalog(query, limit)  → 发现：返回最小工具面（名称/摘要/写性）
  - cad_invoke(name, args, session_handle, confirm, approval_token, dry_run)
                                → 执行：全部经 bridge 门禁，返回 JobReceipt 形状

协议：JSON-RPC 2.0 over stdio（MCP initialize / tools/list / tools/call 最小子集）。
无第三方依赖；无输入时（EOF）干净退出。

用法::
    python server_stdio.py            # 作为 MCP server 被客户端拉起
    python server_stdio.py selftest   # 协议帧自检（内存管道，无需外部客户端）
"""
from __future__ import annotations

import io
import json
import sys

from bridge import FreecadBridge, MockBackend

PROTOCOL = "2024-11-05"
SERVER_INFO = {"name": "garden-freecad-adapter", "version": "0.1.0"}

TOOLS_LIST = [
    {
        "name": "cad_catalog",
        "description": "Discover FreeCAD-capable tools (two-stage: never dumps the "
                       "full surface into context). Returns name/summary/mutating.",
        "inputSchema": {"type": "object", "properties": {
            "query": {"type": "string", "default": ""},
            "limit": {"type": "integer", "default": 8}},
            "required": []},
    },
    {
        "name": "cad_invoke",
        "description": "Call one discovered tool. Mutating tools require dry_run or "
                       "(confirm=True + one-shot approval_token). Always returns a "
                       "receipt with artifact_sha256 and the R4 disclaimer.",
        "inputSchema": {"type": "object", "properties": {
            "name": {"type": "string"},
            "args": {"type": "object", "default": {}},
            "session_handle": {"type": ["string", "null"], "default": None},
            "confirm": {"type": "boolean", "default": False},
            "approval_token": {"type": ["string", "null"], "default": None},
            "dry_run": {"type": "boolean", "default": False}},
            "required": ["name"]},
    },
]


def handle(req: dict, br: FreecadBridge) -> dict | None:
    rid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    def result(x):
        return {"jsonrpc": "2.0", "id": rid, "result": x}

    def err(code, msg):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}

    if method == "initialize":
        return result({"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                       "serverInfo": SERVER_INFO})
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return result({"tools": TOOLS_LIST})
    if method == "tools/call":
        tool = params.get("name")
        args = params.get("arguments") or {}
        if tool == "cad_catalog":
            out = br.search_tools(args.get("query", ""), int(args.get("limit", 8)))
            return result({"content": [{"type": "text",
                                        "text": json.dumps(out, ensure_ascii=False)}],
                           "isError": False})
        if tool == "cad_invoke":
            r = br.call_tool(args.get("name"), args.get("args"),
                             session_handle=args.get("session_handle"),
                             confirm=bool(args.get("confirm", False)),
                             approval_token=args.get("approval_token"),
                             dry_run=bool(args.get("dry_run", False)))
            return result({"content": [{"type": "text",
                                        "text": json.dumps(r, ensure_ascii=False,
                                                           default=str)}],
                           "isError": r["status"] == "denied"})
        return err(-32602, "unknown tool: %s" % tool)
    if method.startswith("ping"):
        return result({})
    return err(-32601, "method not found: %s" % method)


def run(inp, out, br=None):
    br = br or FreecadBridge(MockBackend())
    for line in inp:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            out.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                  "error": {"code": -32700, "message": "parse error"}}) + "\n")
            continue
        resp = handle(req, br)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False) + "\n")
    out.flush()


def selftest() -> int:
    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params":
                    {"name": "cad_catalog", "arguments": {"query": "screenshot"}}}),
        json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params":
                    {"name": "cad_invoke", "arguments": {"name": "list_documents"}}}),
        json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params":
                    {"name": "cad_invoke", "arguments":
                     {"name": "create_document", "args": {"name": "X"}}}}),  # 无门禁→denied
        json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params":
                    {"name": "no_such", "arguments": {}}}),
        json.dumps({"jsonrpc": "2.0", "id": 7, "method": "bogus/method"}),
    ]
    inp = io.StringIO("\n".join(lines) + "\n")
    out = io.StringIO()
    run(inp, out)
    frames = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
    assert len(frames) == 7, len(frames)                       # notification 无响应，其余 7 个都有
    assert frames[0]["result"]["serverInfo"]["name"] == "garden-freecad-adapter"
    assert [t["name"] for t in frames[1]["result"]["tools"]] == ["cad_catalog", "cad_invoke"]
    cat = json.loads(frames[2]["result"]["content"][0]["text"])
    assert cat[0]["name"] == "get_view"
    assert frames[3]["result"]["isError"] is False
    assert frames[4]["result"]["isError"] is True              # denied 写操作
    r4 = json.loads(frames[4]["result"]["content"][0]["text"])
    assert r4["r4_disclaimer"].startswith("flag is a triage request")
    assert frames[5]["error"]["code"] == -32602                # unknown tool
    assert frames[6]["error"]["code"] == -32601                # unknown method
    print("selftest: 9/9 PASS")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        sys.exit(selftest())
    run(sys.stdin, sys.stdout)
