# -*- coding: utf-8 -*-
"""toolmap.py — 吸收自 neka-nat/freecad-mcp（MIT, © 2025 Shirokuma）的完整工具面。

本清单由 AST 提取器从上游 server.py HEAD=main(2026-12-14 推送) 机械转录生成，
非人工转述；mutating 分类见 docs/ABSORPTION.md。协议代际字段 gen 用于
对齐 B1/B2/B3 破坏性变更纪律（能力申报含版本维度）。"""
from __future__ import annotations

UPSTREAM = {
    "repo": "neka-nat/freecad-mcp",
    "license": "MIT",
    "copyright": "Copyright (c) 2025 Shirokuma (k tanaka)",
    "observed_pushed": "2026-12-14",
    "stars_at_audit": 3833,
}

GEN = "freecad-mcp@2026-12"  # 能力代际（对齐 Speckle 2026.9 同类纪律）

TOOLS: list[dict] = [
    {'name': 'create_document', 'summary': 'Create a new document in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'name', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'create_object', 'summary': 'Create a new object in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'obj_type', 'type': 'str'}, {'name': 'obj_name', 'type': 'str'}, {'name': 'analysis_name', 'type': 'str | None'}, {'name': 'obj_properties', 'type': 'dict[str, Any] | None'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'edit_object', 'summary': 'Edit an object in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'obj_name', 'type': 'str'}, {'name': 'obj_properties', 'type': 'dict[str, Any]'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'delete_object', 'summary': 'Delete an object in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'obj_name', 'type': 'str'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'execute_code_async', 'summary': 'Execute Python code in FreeCAD without waiting for completion.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'code', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'execute_code_headless', 'summary': 'Run a FreeCAD Python script in a separate headless `freecadcmd` process.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'code', 'type': 'str'}, {'name': 'timeout', 'type': 'PositiveTimeout'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_task_status', 'summary': 'Poll a timed-out GUI operation without waiting for the GUI thread.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'task_id', 'type': 'str | None'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_async_status', 'summary': 'Report the state of background jobs started by execute_code_async.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'job_id', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'execute_code', 'summary': 'Execute arbitrary Python code in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'code', 'type': 'str'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}, {'name': 'timeout', 'type': 'PositiveTimeout | None'}, {'name': 'rollback', 'type': 'bool'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_view', 'summary': 'Get a screenshot of the active view.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'view_name', 'type': 'ViewName'}, {'name': 'width', 'type': 'int | None'}, {'name': 'height', 'type': 'int | None'}, {'name': 'focus_object', 'type': 'str | None'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'insert_part_from_library', 'summary': 'Insert a part from the parts library addon.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'relative_path', 'type': 'str'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_objects', 'summary': 'Get all objects in a document.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_object', 'summary': 'Get an object from a document.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'obj_name', 'type': 'str'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_parts_list', 'summary': 'Get the list of parts in the parts library addon.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'reload_document', 'summary': 'Close and re-open a document to pick up external file changes.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'list_documents', 'summary': 'Get the list of open documents in FreeCAD.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_rpc_status', 'summary': 'Get RPC and FreeCAD GUI-dispatch health.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'run_fem_analysis', 'summary': 'Run the CalculiX solver on an existing Fem::FemAnalysis container and return summary results.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'analysis_name', 'type': 'str'}, {'name': 'timeout', 'type': 'FemTimeout'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'create_spatial_comment', 'summary': 'Create spatial feedback in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'text', 'type': 'str'}, {'name': 'anchor', 'type': 'dict[str, Any] | None'}, {'name': 'kind', 'type': "Literal['edit_request', 'approval']"}, {'name': 'author', 'type': 'str'}, {'name': 'thread_id', 'type': 'str | None'}, {'name': 'capture_thumbnail', 'type': 'bool'}, {'name': 'include_screenshot', 'type': 'bool'}, {'name': 'view_name', 'type': 'ViewName'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'list_spatial_comments', 'summary': 'List spatial feedback comments for a FreeCAD document.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'status', 'type': "Literal['open', 'resolution_proposed', 'resolved'] | None"}, {'name': 'object_name', 'type': 'str | None'}, {'name': 'include_resolved', 'type': 'bool'}, {'name': 'thread_id', 'type': 'str | None'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'propose_spatial_comment_resolution', 'summary': 'Mark a comment as resolution_proposed. A user must confirm final resolution in FreeCAD.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'comment_id', 'type': 'str'}, {'name': 'resolution_note', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'delete_spatial_comment', 'summary': 'Delete a spatial feedback comment.', 'mutating': True, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}, {'name': 'comment_id', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
    {'name': 'get_current_selection_anchor', 'summary': 'Return the current FreeCAD selection as a reusable spatial comment anchor.', 'mutating': False, 'params': [{'name': 'ctx', 'type': 'Context'}, {'name': 'doc_name', 'type': 'str'}], 'gen': 'freecad-mcp@2026-12'},
]

BY_NAME = {t["name"]: t for t in TOOLS}


def search(query: str, limit: int = 8) -> list[dict]:
    """两段式发现（§2.3：全量注册 104k tok vs 按需 2k tok）。"""
    q = (query or "").lower().split()
    if not q:
        return TOOLS[:limit]
    scored = []
    for t in TOOLS:
        hay = (t["name"] + " " + t["summary"]).lower()
        score = sum(3 if w in t["name"] else 1 for w in q if w in hay)
        if score:
            scored.append((score, t))
    scored.sort(key=lambda x: -x[0])
    return [t for _, t in scored[:limit]]


def selftest() -> int:
    assert len(TOOLS) == 23, len(TOOLS)
    assert sum(1 for t in TOOLS if t["mutating"]) == 13
    assert len(BY_NAME) == 23
    r = search("screenshot view")
    assert r and r[0]["name"] == "get_view", r[0]["name"]
    r2 = search("create object")
    assert r2 and r2[0]["name"] == "create_object" and r2[0]["mutating"]
    assert any(t["name"] == "get_object" for t in r2)  # 读工具允许在列，mutating 由桥层门禁
    assert BY_NAME["execute_code"]["mutating"] and not BY_NAME["get_rpc_status"]["mutating"]
    assert all(t["gen"] == GEN for t in TOOLS)
    assert UPSTREAM["license"] == "MIT"
    print("selftest: 8/8 PASS")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(selftest() if len(sys.argv) > 1 and sys.argv[1] == "selftest" else 0)
