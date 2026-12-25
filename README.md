# garden-freecad-adapter

> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-24 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/garden-freecad-adapter/commits/main) · **工程枢纽与生态**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

**吸收（swallow）自 [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp)（MIT, © 2025 Shirokuma）** 的完整能力面，套上本生态的适配器契约与证据纪律。零第三方依赖（Python ≥3.10, stdlib only）。

## 与上游的关系

| 层 | 上游 | 本仓 |
|---|---|---|
| 工具面 | 23 个 `@tool`（AST 机械转录，非人工转述） | `tools/toolmap.py`（含 mutating 分类：13 写 / 10 读，能力代际 `freecad-mcp@2026-12`） |
| FreeCAD 侧引擎 | `addon/FreeCADMCP/rpc_server/*`（XML-RPC、访问策略、IP 过滤、事务回滚、FEM、空间批注、截图） | `vendor/addon/`（原样 vendored，MIT 允许，见 NOTICE） |
| MCP 服务面 | 全量注册（受限模式实测 ~6,186 token） | `tools/server_stdio.py` 只暴露 **2 个元工具**（catalog/invoke，两段式发现，~2k token 路线） |
| 执行纪律 | 上游有 restricted mode/审批概念 | `tools/bridge.py`：写操作强制 `dry_run` 或 `confirm+一次性审批票据`；干跑不触碰状态；拒绝返回 denied 回执而非假装成功 |
| 证据 | 无 | 每次调用产出 `JobReceipt` 形状回执：`artifact_sha256` + `evidence_level`（封顶 `machine_checked`）+ R4 逐字常量 |

## 自检

```
python tools/contracts.py selftest     # 10/10
python tools/toolmap.py selftest       # 8/8
python tools/bridge.py selftest        # 16/16
python tools/server_stdio.py selftest  # 9/9
```

## 诚实边界

- 本机无 FreeCAD：`MockBackend` 承担全部可验证行为；`XmlRpcBackend` 在 RPC 不可达时返回 `NOT_VERIFIED`，不编造结果。真机对接（FreeCAD 安装 + 加载 `vendor/addon`）属下一步。
- `execute_code` 在 mock 后端只放行白名单语句（吸收上游 restricted-mode 思路），任意代码不评测。
- 上游 60 个测试文件未随 vendored addon 搬运（其断言绑定上游包结构）；本仓以 43 项自检覆盖桥层语义，上游回归在真机接入时再对齐。

## 许可

代码 MIT（见 LICENSE）；`vendor/addon/` 版权归上游，见 NOTICE。
