# ABSORPTION — freecad-mcp 吸收地图（2026-12-22）

吸收对象：neka-nat/freecad-mcp @ main（pushed 2026-12-14），MIT，3,833★。
吸收方式：引擎 vendored（`vendor/addon/`，54 文件原样）+ 工具面 AST 机械转录
（`tools/toolmap.py`）+ 服务面重写（两段式元工具 + 门禁 + 回执）。

## 1. 23 工具处置表

| 工具 | 写性 | 处置 |
|---|---|---|
| create_document / create_object / edit_object / delete_object | 写 | 桥层门禁 + mock 全实现 |
| execute_code | 写 | mock 仅白名单（吸收上游 restricted-mode 思路），任意代码 NOT_VERIFIED |
| execute_code_async / get_task_status / get_async_status | 写/读 | mock 给确定性 queued/absent；真态待 RPC 接入 |
| execute_code_headless | 写 | **未吸收**（依赖本机 FreeCAD 二进制，见 §3 缺口） |
| get_view | 读 | mock 返回 NOT_VERIFIED（不假造像素）；真截图走 addon screencopy |
| insert_part_from_library / get_parts_list | 写/读 | mock 空库；真库待接 |
| get_object / get_objects / list_documents / reload_document | 读/写 | mock 全实现 |
| get_rpc_status | 读 | mock 报代际 `freecad-mcp@2026-12` |
| run_fem_analysis | 写 | mock NOT_VERIFIED（CalculiX 缺席如实报） |
| create/list/propose/delete_spatial_comment, get_current_selection_anchor | 混合 | mock 形状实现；空间语义待真机 |

mutating=13 的判据：改变文档/对象状态、执行代码、或产生外部副作用（下单类）。
读性工具直通，写性工具一律过 `gate_write_op`。

## 2. 上游组件 → 本仓映射

| 上游 | 本仓 | 状态 |
|---|---|---|
| addon/FreeCADMCP/**（含 rpc_server 47.6KB、access_policy、ip_filter、script_transaction、fem_*、view_manager、comments、screencopy） | vendor/addon/ | ✅ 原样吸收 |
| src/freecad_mcp/server.py（23 @tool，46.3KB） | toolmap.py + server_stdio.py | ✅ 面吸收，壳重写（全量注册→2 元工具） |
| src/freecad_mcp/operations/core.py（22.9KB） | bridge.py MockBackend 语义覆盖 | ⚠️ 部分（mock 语义，非逐行移植） |
| src/freecad_mcp/freecad_client.py（XML-RPC 客户端） | bridge.py XmlRpcBackend | ✅ 精简吸收（urllib 版） |
| src/freecad_mcp/headless.py（11.9KB） | — | ❌ 未吸收（需 FreeCAD 二进制，P1） |
| src/freecad_mcp/http_transport.py（HTTP 监听/安全校验） | — | ❌ 未吸收（本层走 stdio，P1 若需远程） |
| tests/（60 文件） | 43 项桥层自检 | ⚠️ 上游回归待真机接入时对齐 |

## 3. 未吸收清单（诚实挂账，P1）

1. headless 执行路径（FreeCAD AppImage/CLI 拉起、超时、取消）；
2. HTTP transport 与其监听安全校验；
3. 上游 60 测试文件的回归对齐（其断言绑定上游包结构，不能盲搬）；
4. GUI 侧真截图/真选择锚点/真空间批注渲染；
5. FEM 真实求解链路（CalculiX）。

## 4. 纪律差异（本仓强于上游处）

- 上游无内容哈希回执 → 本仓每次调用产出 `artifact_sha256`；
- 上游无证据级别 → 本仓封顶 `machine_checked`（`generated`/`executed` 按实际路径），越级构造 ValueError；
- 上游审批依赖 GUI 弹窗策略 → 本仓桥层强制 `confirm + 一次性票据（ttl）`，干跑不触碰状态；
- R4 逐字常量贯穿所有回执。

## 5. 验证记录（2026-12-22）

`contracts 10/10 · toolmap 8/8 · bridge 16/16 · server_stdio 9/9`（合计 43 断言，
本机 Python 3.12 零依赖通过）。工具面提取器输出 23/23，与上游 `operations/__init__.py`
导出清单逐一对账一致。
