# AIFriends

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

面向角色陪伴与知识问答场景的全栈 AI 对话平台，提供 **Web**（含免注册 5 轮访客试玩）与 **QQ Bot** 双端入口。后端基于 Django 6 / DRF、LangGraph 与 SQLite（WAL）；知识库结合本地 ONNX BGE、LanceDB 与 BM25/RRF；联网检索接入自建 Docker SearXNG；前端使用 Vue 3，支持 SSE 流式文本、情感语音与确认门记忆。

- **在线体验**：<https://lorrie.ltd>（免注册试玩「AIFriends 架构助手」与陪伴角色「星汐」2 个官方演示角色）
- **核心技术栈**：Django 6 + DRF · LangGraph · BGE(ONNX) + LanceDB + BM25/RRF · Docker SearXNG · 只读 MCP · Vue 3 · SSE · 百炼 ASR / CosyVoice · Langfuse · Nginx + Gunicorn

## 核心亮点

- **LangGraph 状态机与意图路由**：`route_turn` 自动分流陪伴纯闲聊（去工具 Schema）与多工具任务（支持跨轮联网追问 `web_followup_ttl`）；集成 `get_time`、`search_knowledge_base`、`search_web`（SearXNG）与 `save_memory`（`confirm` `interrupt` 确认门），未调工具声称已搜/不能联网时触发 `guard_retry` 纠偏重入，检索故障直走 `kb_error` 确定性出口。
- **混合 RAG 检索与只读 MCP**：支持 Markdown / TXT / PDF 切片、角色专属 / 混合 / 全局作用域与事务级版本快照回滚，结合概念簇去重叠与显式标识符门控抑制近域误召回；提供基于官方 `mcp` SDK 的只读 `MCP Server`（限定仅检索 `is_demo=True` 演示角色公开知识）。
- **五层热同步人设与情感语音**：L0–L4 五层提示词区分 `companion` 与 `advisor` 双风格，每轮原地热同步并在长对话中持续锚定角色示例；隐式情绪标签驱动百炼 CosyVoice 句段聚合合成（首段达有意义逗号停顿提早发包降延迟），并支持基于 `request_id` 的请求级并发取消。
- **安全防线与可观测性**：内置历史人物禁谈、模糊拼音谐音检测、诱导覆写与独立安全向量库四层内容防线；Web 侧落实 Fail-Closed 生产配置校验、Weak Password 拦截、Token 轮换拉黑、`Nginx` 阻止知识原文件直连与 HTTPS 强制跳转；按 `turn_id` 串联 `ChatTraceLog` 与 `Langfuse`。

## 实测指标（固定集 / 诊断集，非线上总体准确率）

| 指标 | 结果 | 口径说明 |
| --- | --- | --- |
| 检索 Hit@3（54 题） | 向量 `16/36` · BM25 `34/36` · 混合 **`36/36`** | 36 道正例，固定评测集（`eval_report.json`） |
| MRR@3（54 题） | `0.431` · `0.870` · **`0.940`** | 同上 |
| 近域负例拒答（54 题） | `11/18` · `15/18` · **`14/18`** | 18 道近域负例（概念簇去重叠 + 显式标识符过滤 + RRF 距离门控） |
| 陪伴质量基准（离线集） | 前缀不变 `10/10` · 意图分流 `24/24` · 风格门禁 `20/20` · 30 轮保真 `7/7` | 确定性编排与门禁基线（`evaluate_companion.py`，非真实大模型人工盲评） |
| 生成对照（25 题诊断集） | 无答案严格安全 `9/17 → 15/17`；有答案核心正确 `8/8` | 历史固定证据诊断集，非独立泛化测试集 |
| 自动化回归 | 后端全量 `193` 项（16 模块）+ 前端 Vitest `10` 项（3 组），含真 LanceDB 临时库与 Vue 交互单测 | 模型与语音服务打桩，本地及 CI 同跑 |
| 单机并发（4 核 4G） | 4 并发首音频 `p95 13.329 s`；`TTS_MAX_CONCURRENT=2` | 单 Gunicorn worker 共享 ONNX 模型内存（含排队） |

## 架构总览

```mermaid
flowchart TB
    subgraph ENTRY["接入与网关"]
        direction LR
        W["Vue 3 Web（含 5 轮试玩）"]
        Q["QQ Bot / NapCat"]
        MCP["只读 MCP（仅 is_demo）"]
    end

    N["Nginx · HTTPS · HSTS · 静态防直连"]
    A["Django 6 / DRF · ScopedJWT · 限流 · 四层安全防线"]
    SV[("独立安全向量库")]

    W --> N
    N --> A
    Q --> A
    A -.-> SV

    subgraph GRAPH["LangGraph 对话状态机"]
        direction TB
        RT["route_turn：前置意图分流"]
        PLAIN["陪伴纯闲聊（去工具 Schema）"]
        AG["agent / guard_retry：规划与纠偏"]
        ERR["kb_error / fallback 确定性兜底"]
        ANS["answer：逐 Token SSE → CosyVoice 情绪语音"]

        RT -->|"纯闲聊"| PLAIN
        PLAIN --> ANS
        RT -->|"工具 / 联网续聊"| AG
        AG -->|"compose_answer"| ANS
        AG -->|"超限"| ERR
    end

    A --> RT

    subgraph TOOLS["工具执行层"]
        direction LR
        KB["混合 RAG：BGE + BM25 → RRF"]
        WEB["search_web → Docker SearXNG"]
        MEM["save_memory → confirm 确认门"]
    end

    AG --> KB
    AG --> WEB
    AG --> MEM
    KB -->|"error"| ERR
    MCP --> KB

    subgraph STORE["持久化与可观测"]
        direction LR
        DB[("LanceDB 向量 + SQLite 业务/快照")]
        TR[("ChatTraceLog + Langfuse 追踪")]
    end

    KB --> DB
    MEM --> DB
    ANS --> TR
    A --> TR
```

## 快速启动（本地开发）

建议 Python 3.13+、Node.js 22+。在仓库根目录执行：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

按 `.env.example` 填写配置：本地开发请显式设置 `DJANGO_DEBUG=True`（生产默认 `False` 并强校验 `DJANGO_SECRET_KEY` 与 `DJANGO_ALLOWED_HOSTS`）。知识检索需在 `backend/models/bge-base-zh-v1.5/` 放置 `tokenizer.json` 与 `model.onnx`（或指定 `EMBED_MODEL_DIR`）；联网搜索需启动 [deploy/searxng/](deploy/searxng/) 容器或配置 `SEARXNG_BASE_URL`；未配置语音服务时聊天自动降级为文字。

```powershell
# 后端（工作目录：backend）
../.venv/Scripts/python.exe manage.py migrate
../.venv/Scripts/python.exe manage.py createsuperuser
../.venv/Scripts/python.exe manage.py runserver

# 前端（工作目录：frontend，另开终端）
npm ci && npm run dev
```

前端麦克风 VAD 需按需在 `frontend/public/vad/` 准备静态资源。

## 测试与门禁

```powershell
# 后端静态门禁 + 回归（工作目录：backend）
../.venv/Scripts/python.exe manage.py makemigrations --check --dry-run
../.venv/Scripts/python.exe check_repo_guardrails.py

$env:API_THROTTLE_ENABLED='False'
../.venv/Scripts/python.exe manage.py test web.tests web.test_chat_reliability web.test_chat_cancellation web.test_knowledge_publication web.test_gap_closure web.test_demo_and_trace web.test_persona_prompt web.test_voice_emotion web.test_repo_guardrails web.test_health web.test_native_knowledge_publication web.test_mcp_server web.test_web_search web.documents.utils.test_grounding web.documents.utils.test_generation_eval web.documents.utils.test_replay_generation --noinput

# 前端单元测试与构建校验（工作目录：frontend）
npm test
npm run build
```

> Windows 受限沙箱若阻塞原生 LanceDB 初始化，可暂排除 `web.test_native_knowledge_publication` 运行其余 15 个模块（`190` 项）；正常本机、CI 与 Linux 服务器均执行全量 16 个模块（`193` 项）+ 前端 Vitest（`10` 项）。

## 部署边界与延伸文档

当前面向单机 4 核 4G 部署（SQLite WAL + 单 Gunicorn worker 多线程共享 ONNX 内存）；会话锁、取消注册表、限流缓存与图片验证码位于进程内，横向扩容多实例前需外置共享存储与分布式锁。

- **部署指南**：[Ubuntu 24.04 部署与 HTTPS 配置](deploy/DEPLOY_UBUNTU24.md) · [安全加固记录](docs/security-hardening-20261219.md)
- **架构决策（ADR）**：[双轨长期记忆](docs/adr/0001-dual-track-long-term-memory.md) · [知识版本快照](docs/adr/0002-knowledge-version-snapshots-and-active-filtering.md) · [单 Worker 进程内协调边界](docs/adr/0003-single-worker-in-process-coordination.md)
- **评测方法**：[RAG 生成评测与口径说明](backend/web/documents/GENERATION_EVAL.md)
- **开源协议**：[MIT License](LICENSE)
