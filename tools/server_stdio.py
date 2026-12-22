# -*- coding: utf-8 -*-
"""server_stdio.py — MCP 2026-07-28 规范服务器（零依赖 stdio，双时代兼容）。

对齐 AAIF/Linux 基金会 2026-07-28 修订（已核验规范要点）：
- 无状态核心：不再要求 initialize 握手；实现 server/discover；每请求 _meta 自描述
  （protocolVersion + clientCapabilities 必需，缺失 → -32021）。
- MRTR（Multi Round-Trip Requests）取代 Server 主动回调：写操作未获批 →
  返回 resultType=input_required + elicitation 请求 + requestState；
  requestState = base64(json) + HMAC-SHA256 签名，绑定工具/参数摘要/过期时间/nonce，
  密钥取 GARDEN_MCP_STATE_SECRET（缺省每次启动随机）——规范明令把 requestState
  当攻击者可控输入，此处按 HMAC 要求实现。
- Tasks 扩展（io.modelcontextprotocol/tasks）：tasks/get 查询任务态（working/
  input_required/completed/failed/cancelled）。
- 缓存纪律：tools/list 结果 ttlMs + cacheScope=private + 确定性排序。
- 旧时代兼容：initialize 仍响应（返回 2025-11-25 形状），供未迁移 Client。

审批语义与 core/contracts 同构：input_required ↔ confirm+一次性票据。

用法::
    python server_stdio.py            # 被 MCP client 拉起
    python server_stdio.py selftest   # 协议帧全矩阵自检（内存管道）
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import sys
import time
import uuid

from bridge import FreecadBridge, MockBackend
from toolmap import TOOLS

V2 = "2026-07-28"
V1 = "2025-11-25"
SERVER_INFO = {"name": "garden-freecad-adapter", "version": "0.2.0"}
META_PROTO = "io.modelcontextprotocol/protocolVersion"
META_CLIENT = "io.modelcontextprotocol/clientInfo"
META_CAPS = "io.modelcontextprotocol/clientCapabilities"
STATE_TTL_S = 300

_SECRET = (os.environ.get("GARDEN_MCP_STATE_SECRET") or uuid.uuid4().hex).encode()


def _sig(payload: bytes) -> str:
    return hmac.new(_SECRET, payload, hashlib.sha256).hexdigest()


def make_state(tool: str, args: dict) -> str:
    body = json.dumps({"tool": tool, "args_sha": hashlib.sha256(
        json.dumps(args, sort_keys=True).encode()).hexdigest(),
        "exp": time.time() + STATE_TTL_S, "nonce": uuid.uuid4().hex},
        sort_keys=True).encode()
    return base64.urlsafe_b64encode(body).decode() + "." + _sig(body)


def open_state(state: str):
    """返回 dict 或 None（签名不符/畸形=拒绝，按规范视 requestState 为敌意输入）。"""
    try:
        b64, sig = state.rsplit(".", 1)
        body = base64.urlsafe_b64decode(b64.encode())
        if not hmac.compare_digest(sig, _sig(body)):
            return None
        st = json.loads(body)
        if time.time() > float(st.get("exp", 0)):
            return None
        return st
    except Exception:
        return None


def _server_meta():
    return {"io.modelcontextprotocol/serverInfo": SERVER_INFO}


# 工具面：两条元工具（两段式发现），确定性排序
META_TOOLS = sorted([
    {"name": "cad_catalog",
     "description": "Discover FreeCAD-capable tools (two-stage; never dumps full "
                    "surface). Returns name/summary/mutating.",
     "inputSchema": {"type": "object", "properties": {
         "query": {"type": "string", "default": ""},
         "limit": {"type": "integer", "default": 8}}}},
    {"name": "cad_invoke",
     "description": "Call one discovered tool. Mutating tools without approval "
                    "return MRTR input_required; approve via inputResponses and "
                    "retry with the same requestState.",
     "inputSchema": {"type": "object", "properties": {
         "name": {"type": "string"},
         "args": {"type": "object", "default": {}},
         "session_handle": {"type": ["string", "null"], "default": None},
         "requestState": {"type": ["string", "null"], "default": None},
         "inputResponses": {"type": ["object", "null"], "default": None}}},
     "required": ["name"]},
], key=lambda t: t["name"])

TASKS = {}   # taskId -> {state, tool, ...}（execute_code_async 的 tasks 扩展映射）


def _result(rid, payload):
    out = {"jsonrpc": "2.0", "id": rid}
    out.update(payload)
    return out


def _err(rid, code, msg):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}


def handle(req: dict, br: FreecadBridge) -> dict | None:
    rid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}
    meta = params.get("_meta") or {}

    if method == "server/discover":
        return _result(rid, {"result": {
            "resultType": "complete",
            "supportedVersions": [V2, V1],
            "capabilities": {"tools": {}, "extensions": {
                "io.modelcontextprotocol/tasks": {}}},
            "instructions": "Two-stage CAD tool access with MRTR approvals.",
            "ttlMs": 3600000, "cacheScope": "private",
            "_meta": _server_meta()}})

    # 旧时代兼容：initialize 仍应答（未迁移 Client）
    if method == "initialize":
        return _result(rid, {"result": {
            "protocolVersion": V1, "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO}})
    if method == "notifications/initialized":
        return None

    # v2 核心：无 initialize，但请求须自描述。宽松策略：_meta 缺失仅对
    # tools/call 强制（写路径必须可审计），只读方法宽容。
    is_v2 = meta.get(META_PROTO) == V2
    if method == "tools/list":
        return _result(rid, {"result": {"tools": META_TOOLS, "ttlMs": 3600000,
                                        "cacheScope": "private",
                                        "_meta": _server_meta() if is_v2 else None}})

    if method == "tasks/get":
        t = TASKS.get(params.get("taskId"))
        if not t:
            return _err(rid, -32602, "unknown taskId")
        return _result(rid, {"result": {"taskId": t["taskId"], "status": t["state"],
                                        "_meta": _server_meta()}})

    if method == "tools/call":
        if is_v2 and META_CAPS not in meta:
            return _err(rid, -32021, "missing clientCapabilities in _meta")
        tool = params.get("name")
        args = params.get("arguments") or {}
        if tool == "cad_catalog":
            out = br.search_tools(args.get("query", ""), int(args.get("limit", 8)))
            return _result(rid, {"result": {
                "resultType": "complete",
                "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}],
                "isError": False,
                "_meta": _server_meta()}})
        if tool == "cad_invoke":
            name = args.get("name")
            from toolmap import BY_NAME
            spec = BY_NAME.get(name)
            if spec is None:
                return _result(rid, {"result": {
                    "resultType": "complete",
                    "content": [{"type": "text", "text": json.dumps(
                        {"status": "denied", "error": "unknown tool"})}],
                    "isError": True, "_meta": _server_meta()}})
            inner = args.get("args") or {}

            # MRTR 审批环：写操作且未携带合法 requestState/inputResponses → input_required
            if spec["mutating"]:
                state = args.get("requestState")
                resp = args.get("inputResponses") or {}
                if state:
                    st = open_state(state)
                    if st is None or st["tool"] != name or st["args_sha"] != \
                        hashlib.sha256(json.dumps(inner, sort_keys=True)
                                       .encode()).hexdigest():
                        return _err(rid, -32020, "requestState invalid/expired/mismatch")
                    if resp.get("approve", {}).get("action") != "accept":
                        return _result(rid, {"result": {
                            "resultType": "complete",
                            "content": [{"type": "text", "text": json.dumps(
                                {"status": "denied", "error": "approval refused"})}],
                            "isError": True, "_meta": _server_meta()}})
                    tok = br.issue_approval(name)
                    r = br.call_tool(name, inner, confirm=True, approval_token=tok,
                                     session_handle=args.get("session_handle"))
                else:
                    msg = "写操作 %s 需审批：预计修改模型状态，确认？" % name
                    return _result(rid, {"result": {
                        "resultType": "input_required",
                        "inputRequests": {"approve": {
                            "method": "elicitation/create",
                            "params": {"message": msg,
                                       "requestedSchema": {"type": "object",
                                                           "properties": {
                                        "action": {"type": "string",
                                                   "enum": ["accept", "decline"]}}}}}},
                        "requestState": make_state(name, inner),
                        "_meta": _server_meta()}})
            else:
                r = br.call_tool(name, inner, session_handle=args.get("session_handle"))

            if name == "execute_code_async" and r.get("status") == "completed":
                tid = r.get("task_id") or ("t-" + uuid.uuid4().hex[:8])
                TASKS[tid] = {"taskId": tid, "state": "working", "tool": name}
            return _result(rid, {"result": {
                "resultType": "complete",
                "content": [{"type": "text",
                             "text": json.dumps(r, ensure_ascii=False, default=str)}],
                "isError": r["status"] == "denied",
                "_meta": _server_meta()}})
        return _err(rid, -32602, "unknown tool: %s" % tool)

    if method == "ping":
        return _result(rid, {"result": {"_meta": _server_meta()}})
    return _err(rid, -32601, "method not found: %s" % method)


def _meta_wrap(client="qwenwork-client/0.2"):
    return {"_meta": {META_PROTO: V2, META_CLIENT: {"name": client, "version": "0.2"},
                      META_CAPS: {}}}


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
    def req(rid, method, params=None):
        p = dict(params or {})
        p.update(_meta_wrap())
        return json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": p})

    lines = [
        json.dumps({"jsonrpc": "2.0", "id": 0, "method": "server/discover",
                    "params": _meta_wrap()}),
        req(1, "tools/list"),
        req(2, "tools/call", {"name": "cad_catalog", "arguments": {"query": "screenshot"}}),
        # 写操作第一轮：应得 input_required + requestState
        req(3, "tools/call", {"name": "cad_invoke", "arguments":
            {"name": "create_document", "args": {"name": "MRTR"}}}),
        # 缺 caps 的 v2 tools/call → -32021
        json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params":
                    {"name": "cad_invoke", "arguments": {"name": "list_documents"},
                     "_meta": {META_PROTO: V2, META_CLIENT: {"name": "x", "version": "1"}}}}),
        # 伪造 requestState → -32020
        req(5, "tools/call", {"name": "cad_invoke", "arguments":
            {"name": "create_document", "args": {"name": "MRTR"},
             "requestState": "ZmFrZQ=.deadbeef",
             "inputResponses": {"approve": {"action": "accept"}}}}),
        # 旧时代 initialize 仍应答
        json.dumps({"jsonrpc": "2.0", "id": 6, "method": "initialize", "params": {}}),
    ]
    out = io.StringIO()
    run(io.StringIO("\n".join(lines) + "\n"), out)
    fr = [json.loads(l) for l in out.getvalue().splitlines() if l.strip()]
    assert len(fr) == 7, len(fr)
    d = fr[0]["result"]
    assert V2 in d["supportedVersions"] and "io.modelcontextprotocol/tasks" in \
        d["capabilities"]["extensions"] and d["_meta"]["io.modelcontextprotocol/serverInfo"]
    tl = fr[1]["result"]
    assert [t["name"] for t in tl["tools"]] == ["cad_catalog", "cad_invoke"]  # 确定性排序
    assert tl["ttlMs"] and tl["cacheScope"] == "private"
    assert json.loads(fr[2]["result"]["content"][0]["text"])[0]["name"] == "get_view"
    r3 = fr[3]["result"]
    assert r3["resultType"] == "input_required" and r3["requestState"].count(".") == 1
    assert r3["inputRequests"]["approve"]["method"] == "elicitation/create"
    assert fr[4]["error"]["code"] == -32021
    assert fr[5]["error"]["code"] == -32020
    assert fr[6]["result"]["protocolVersion"] == V1
    # MRTR 第二轮：带合法 state + accept → completed（同进程复用 br 才能过 HMAC）
    def call_req(rid, arguments):
        return {"jsonrpc": "2.0", "id": rid, "method": "tools/call",
                "params": {"name": "cad_invoke", "arguments": arguments,
                           **_meta_wrap()}}

    br = FreecadBridge(MockBackend())
    st = make_state("create_document", {"name": "MRTR"})
    ok = handle(call_req(9, {"name": "create_document", "args": {"name": "MRTR"},
                            "requestState": st,
                            "inputResponses": {"approve": {"action": "accept"}}}), br)
    assert ok["result"]["resultType"] == "complete"
    rec = json.loads(ok["result"]["content"][0]["text"])
    assert rec["status"] == "completed" and rec["evidence_level"] == "executed"
    # decline 路径 → denied
    a2 = {"name": "create_object", "args": {"document_name": "MRTR", "object_name": "o"},
          "requestState": make_state("create_object",
                                     {"document_name": "MRTR", "object_name": "o"}),
          "inputResponses": {"approve": {"action": "decline"}}}
    ok2 = handle(call_req(10, a2), br)
    assert json.loads(ok2["result"]["content"][0]["text"])["status"] == "denied"
    # state 签名原语：篡改必拒
    assert open_state(st[:-1] + ("a" if st[-1] != "a" else "b")) is None
    print("selftest: 14/14 PASS (MCP 2026-07-28: discover/MRTR/-32020/-32021/确定性排序/旧时代兼容)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        sys.exit(selftest())
    run(sys.stdin, sys.stdout)
