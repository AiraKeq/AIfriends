# 只读 MCP Server

AIFriends 通过官方 Python SDK（`mcp==2.4.0`，`MCPServer`，stdio）提供一个只读 MCP Server，把站内的时间查询、官方演示角色和公开知识库检索接入任意 MCP Host。内部聊天主链路仍使用 LangChain Function Calling；MCP 是独立的互操作入口，不改变原有 LangGraph 工具调用与权限边界。

## 工具

| 工具 | 作用 | 边界 |
| --- | --- | --- |
| `get_time` | 返回本地时间字符串 | 只读、无副作用 |
| `list_demo_characters` | 列出官方演示角色的 `id`、名称、简介 | 只查询 `Character.is_demo=True` |
| `search_knowledge_base` | 检索指定官方演示角色的公开知识库，返回来源、小节、版本和正文片段 | 查询按 `Character.is_demo=True` 校验；只传入该角色自身的作用域，不包含 `global` 或用户私有角色 |

三个工具都带 MCP `readOnlyHint` 标注；知识库检索限制 `query` 最多 400 字、`top_k` 为 1–5，并只返回公开片段字段（不返回内部向量距离、BM25 分数、chunk 标识等排序信号）。异常只返回通用错误信息，不把内部堆栈或数据泄漏给调用方。

## 启动

```powershell
cd backend
../.venv/Scripts/python.exe -m web.mcp_server
```

Linux/macOS 使用 `../.venv/bin/python -m web.mcp_server`。MCP 客户端以 stdio 方式启动这个进程：stdout 只承载协议帧，Django 初始化日志写 stderr；进程不监听网络端口。

MCP Host（例如支持 stdio MCP Server 的桌面客户端）里的等价配置是：

```json
{
  "mcpServers": {
    "aifriends": {
      "command": "<仓库路径>/.venv/Scripts/python.exe",
      "args": ["-m", "web.mcp_server"],
      "cwd": "<仓库路径>/backend"
    }
  }
}
```

Linux/macOS 把 `command` 换成 `<仓库路径>/.venv/bin/python`。本机开发首次安装依赖用 `pip install -r backend/requirements.txt`。

## 为什么不直接把主聊天改成 MCP Client

当前主链路对延迟、取消、确认门、Token 预算和进程内会话锁有紧密控制，直接替换成跨进程工具调用会引入额外延迟和故障面。先用只读 MCP Server 把公开能力标准化暴露出去，验证工具发现、参数校验、只读边界和协议测试；后续若接入外部 MCP 工具，应单独做超时、认证、审计和失败降级，不复用这里的只读边界。

MCP Server 只通过 stdio 在本机使用；没有面向公网监听。如果以后要远程暴露，需要单独加认证、TLS、限流和网络隔离，不能直接把它当作公开 HTTP 服务。

## 测试

`web.test_mcp_server` 覆盖：

- 通过 SDK 内存 `Client` 走真实 `tools/list` 与 `tools/call` 协议；
- 工具清单恰好是三个只读工具、带 `readOnlyHint`，不暴露 `save_memory` 等写工具；
- 参数约束（`query`/`character_id`/`top_k`）、空白查询拦截和异常脱敏；
- 检索作用域强制为单个 `is_demo` 角色，`global` 和私有角色不会进入 `allowed_scopes`；
- 非演示角色或不存在角色直接 `not_found`，不触发检索；
- 返回片段只保留来源、小节、版本、正文等公开字段。

用官方 SDK v2 而不是 2025 年的 v1 `FastMCP` 教程，是因为 v1 的 `mcp.server.fastmcp` 在 v2 已移除，入口改为 `mcp.server.MCPServer`，协议也升级到 2026-07-28（SDK 同时兼容旧版客户端）。
