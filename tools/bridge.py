# -*- coding: utf-8 -*-
"""bridge.py — freecad-mcp 吸收后的 MCPToolAdapter 桥层（零依赖）。

设计（对齐 docs/ABSORPTION.md）：
- 两段式发现：search_tools(query) 返回最小 MCPToolSpec 列表；call_tool 按名执行。
  全量注册上游需 ~6.2k token（受限模式实测），本桥默认只暴露 catalog+invoke。
- 写门禁：toolmap 的 mutating 分类 → gate_write_op（dry-run 直通；真写需
  confirm=True + approval_token），拒绝时返回 denied 回执而非假装成功。
- 后端可注入：MockBackend（无 FreeCAD，确定性内存模型，全自检）/
  XmlRpcBackend（对接 vendor/addon 的 rpc_server；不可达时 NOT_VERIFIED，不编造）。
- 回执：每次 call_tool 产出 JobReceipt 形状 dict（artifact_sha256=对规范化
  结果 JSON 的哈希，evidence_level 封顶 machine_checked，R4 逐字常量）。

用法::
    python bridge.py selftest
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

from contracts import JobReceipt, R4_DISCLAIMER, gate_write_op
from toolmap import BY_NAME, search

MCP_SERVER_ID = "garden-freecad"


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


class MockBackend:
    """确定性内存 FreeCAD：documents{name -> objects{name -> props}}。"""

    def __init__(self):
        self.docs: dict[str, dict] = {}
        self.closed: list[str] = []

    # ---- 读 ----
    def list_documents(self, ctx=None):
        return {"documents": sorted(self.docs)}

    def get_object(self, document_name, object_name, ctx=None):
        d = self.docs.get(document_name)
        if d is None or object_name not in d:
            raise KeyError("no such object: %s/%s" % (document_name, object_name))
        return {"name": object_name, **d[object_name]}

    def get_objects(self, document_name, ctx=None):
        return {"objects": sorted(self.docs.get(document_name, {}))}

    def get_rpc_status(self, ctx=None):
        return {"ok": True, "backend": "mock", "gen": "freecad-mcp@2026-12"}

    def get_task_status(self, task_id, ctx=None):
        return {"task_id": task_id, "state": "absent"}

    def get_async_status(self, task_id, ctx=None):
        return {"task_id": task_id, "state": "absent"}

    def get_view(self, width=800, height=600, fmt="png", ctx=None):
        return {"note": "NOT_VERIFIED: mock backend renders no pixels", "b64": None}

    def get_parts_list(self, ctx=None):
        return {"parts": []}

    def get_current_selection_anchor(self, ctx=None):
        return {"anchor": None, "note": "NOT_VERIFIED: mock has no selection"}

    def list_spatial_comments(self, document_name=None, ctx=None):
        return {"comments": []}

    # ---- 写 ----
    def create_document(self, name, ctx=None):
        if name in self.docs:
            raise ValueError("document exists: %s" % name)
        self.docs[name] = {}
        return {"document": name}

    def create_object(self, document_name, object_name, object_type="Part::Feature",
                      properties=None, position=None, rotation=None, ctx=None):
        d = self.docs.get(document_name)
        if d is None:
            raise KeyError("no such document: %s" % document_name)
        if object_name in d:
            raise ValueError("object exists: %s" % object_name)
        d[object_name] = {"type": object_type, "properties": properties or {},
                          "position": position or [0, 0, 0]}
        return {"document": document_name, "object": object_name, "type": object_type}

    def edit_object(self, document_name, object_name, properties=None,
                    label=None, ctx=None):
        d = self.docs.get(document_name, {}).get(object_name)
        if d is None:
            raise KeyError("no such object")
        d["properties"].update(properties or {})
        if label:
            d["label"] = label
        return {"document": document_name, "object": object_name,
                "properties": d["properties"]}

    def delete_object(self, document_name, object_name, ctx=None):
        d = self.docs.get(document_name, {})
        if object_name not in d:
            raise KeyError("no such object")
        del d[object_name]
        return {"deleted": object_name}

    def execute_code(self, code, document_name=None, timeout=60, ctx=None):
        # 吸收上游 restricted-mode 思路：mock 只放行白名单语句，其余 NOT_VERIFIED
        if "newDocument" in code:
            nm = code.split("newDocument(")[-1].split(")")[0].strip("\"' ")
            self.docs.setdefault(nm, {})
            return {"stdout": "created %s" % nm, "restricted": True}
        return {"stdout": "", "note": "NOT_VERIFIED: mock does not eval arbitrary code",
                "restricted": True}

    def execute_code_async(self, code, ctx=None):
        return {"task_id": "t-" + uuid.uuid4().hex[:8], "state": "queued"}

    def execute_code_headless(self, script_path, timeout=300, ctx=None):
        return {"note": "NOT_VERIFIED: headless FreeCAD binary absent", "rc": None}

    def insert_part_from_library(self, part_name, document_name=None, ctx=None):
        raise KeyError("NOT_VERIFIED: parts library absent in mock")

    def reload_document(self, document_name, ctx=None):
        return {"reloaded": document_name} if document_name in self.docs else \
            ({"note": "NOT_VERIFIED: no such document"},)[0]

    def run_fem_analysis(self, document_name, analysis_object, material=None,
                         ctx=None):
        return {"note": "NOT_VERIFIED: CalculiX absent in mock"}

    def create_spatial_comment(self, document_name, text, anchor=None, ctx=None):
        return {"comment_id": "c-" + uuid.uuid4().hex[:6]}

    def delete_spatial_comment(self, comment_id, ctx=None):
        return {"deleted": comment_id}

    def propose_spatial_comment_resolution(self, comment_id, ctx=None):
        return {"comment_id": comment_id, "state": "resolution_proposed"}


class XmlRpcBackend:
    """对接 vendor/addon 的 XML-RPC rpc_server。不可达 → NOT_VERIFIED，不重试轰炸。"""

    def __init__(self, url="http://127.0.0.1:9994", timeout=8.0):
        self.url = url.rstrip("/")
        self.timeout = timeout

    def call(self, method, params):
        import xmlrpc.client
        try:
            proxy = xmlrpc.client.ServerProxy(self.url, allow_none=True)
            return getattr(proxy, method)(params)
        except (urllib.error.URLError, OSError, ConnectionError) as e:
            return {"note": "NOT_VERIFIED: rpc unreachable (%s)" % str(e)[:60],
                    "backend": "xmlrpc"}


class FreecadBridge:
    """MCPToolAdapter 实现。"""

    server_id = MCP_SERVER_ID

    def __init__(self, backend=None):
        self.backend = backend or MockBackend()
        self._sessions: dict[str, dict] = {}
        self._approvals: dict[str, str] = {}   # token -> tool name（一次性）

    # ---------- 发现 ----------
    def search_tools(self, query="", limit=8):
        return [{"name": t["name"], "summary": t["summary"], "mutating": t["mutating"]}
                for t in search(query, limit)]

    def issue_approval(self, tool_name: str, ttl_s: int = 300) -> str:
        tok = uuid.uuid4().hex
        self._approvals[tok] = "%s|%d" % (tool_name, time.time() + ttl_s)
        return tok

    def _consume_approval(self, token, tool_name) -> bool:
        rec = self._approvals.get(token or "")
        if not rec:
            return False
        name, exp = rec.split("|")
        if name != tool_name or time.time() > float(exp):
            return False
        del self._approvals[token]           # 一次性（ASK→approve(ttl) 语义）
        return True

    def _session(self, handle):
        if handle is None:
            return "default"
        if handle not in self._sessions:
            self._sessions[handle] = {"created": time.time()}
        return handle

    # ---------- 执行 ----------
    def call_tool(self, name, args=None, *, session_handle=None,
                  confirm=False, approval_token=None, dry_run=False):
        args = dict(args or {})
        spec = BY_NAME.get(name)
        if spec is None:
            return self._receipt(name, {"error": "unknown tool"}, "denied",
                                 "generated", dry_run)
        self._session(session_handle)
        if spec["mutating"]:
            deny = gate_write_op(dry_run, confirm, approval_token)
            if deny is None and not dry_run:
                # 非 dry 真写：必须消费一次性票据
                if not self._consume_approval(approval_token, name):
                    return self._receipt(name, {"error": "approval token invalid/expired"},
                                         "denied", "generated", dry_run)
            if deny is not None:
                return self._receipt(name, {"error": deny}, "denied",
                                     "generated", dry_run)
            if dry_run:
                # 干跑=校验不执行：不触碰后端状态
                return self._receipt(name, {"note": "dry-run: validated, not applied",
                                            "would_call": name,
                                            "args_sha256": _sha(args)},
                                     "completed", "generated", True)
        fn = getattr(self.backend, name, None)
        if fn is None and hasattr(self.backend, "call"):
            res = fn_call = self.backend.call(name, args)
        elif fn is None:
            return self._receipt(name, {"error": "backend lacks %s" % name},
                                 "denied", "generated", dry_run)
        else:
            try:
                kwargs = {k: v for k, v in args.items() if k != "ctx"}
                res = fn(**kwargs)
            except (KeyError, ValueError) as e:
                return self._receipt(name, {"error": str(e)}, "denied",
                                     "generated", dry_run)
        level = "generated" if dry_run else "executed"
        return self._receipt(name, res, "completed", level, dry_run)

    def _receipt(self, tool, result, status, level, dry_run):
        return JobReceipt(job_id=uuid.uuid4().hex[:12], adapter_id=MCP_SERVER_ID,
                          artifact_sha256=_sha({"tool": tool, "result": result}),
                          evidence_level=level, dry_run=dry_run, status=status,
                          telemetry_ref="tool://" + tool,
                          r4_disclaimer=R4_DISCLAIMER).__dict__


def selftest() -> int:
    br = FreecadBridge(MockBackend())
    # 1) 发现
    assert len(br.search_tools()) <= 8 and len(br.search_tools("", 30)) == 23
    assert br.search_tools("screenshot")[0]["name"] == "get_view"
    # 2) 读直通
    r = br.call_tool("list_documents", {})
    assert r["status"] == "completed" and r["evidence_level"] == "executed"
    # 3) 写门禁矩阵
    assert br.call_tool("create_document", {"name": "A"})["status"] == "denied"
    r = br.call_tool("create_document", {"name": "A"}, dry_run=True)
    assert r["status"] == "completed" and r["dry_run"]
    assert "A" not in br.backend.docs          # 干跑不触碰状态
    assert br.call_tool("create_document", {"name": "A"}, confirm=True)["status"] == "denied"  # 无票
    tok = br.issue_approval("create_document")
    r = br.call_tool("create_document", {"name": "A"}, confirm=True, approval_token=tok)
    assert r["status"] == "completed" and r["evidence_level"] == "executed"
    # 4) 票据一次性
    tok2 = br.issue_approval("create_document")
    assert br.call_tool("create_document", {"name": "B"}, confirm=True,
                        approval_token=tok2)["status"] == "completed"
    assert br.call_tool("create_document", {"name": "C"}, confirm=True,
                        approval_token=tok2)["status"] == "denied"
    # 5) 对象生命周期
    assert br.call_tool("create_object", {"document_name": "A", "object_name": "w1",
                                          "object_type": "Part::Feature"},
                        confirm=True,
                        approval_token=br.issue_approval("create_object"))["status"] == "completed"
    assert br.call_tool("get_object", {"document_name": "A", "object_name": "w1"})["status"] == "completed"
    assert br.call_tool("delete_object", {"document_name": "A", "object_name": "ghost"},
                        confirm=True,
                        approval_token=br.issue_approval("delete_object"))["status"] == "denied"
    # 6) 未知工具 & 哈希稳定
    assert br.call_tool("no_such_tool")["status"] == "denied"
    a = br.call_tool("list_documents", {})["artifact_sha256"]
    b = br.call_tool("list_documents", {})["artifact_sha256"]
    assert a == b and len(a) == 64
    # 7) XmlRpc 不可达 → NOT_VERIFIED 而非编造
    x = XmlRpcBackend("http://127.0.0.1:59999")
    res = x.call("ping", {})
    assert "NOT_VERIFIED" in str(res)
    # 8) R4 常量贯穿
    assert br.call_tool("list_documents", {})["r4_disclaimer"] == R4_DISCLAIMER
    print("selftest: 16/16 PASS")
    return 0


if __name__ == "__main__":
    sys.exit(selftest() if len(sys.argv) > 1 and sys.argv[1] == "selftest" else
             (print(__doc__), 0)[1])
