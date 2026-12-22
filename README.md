# AIFriends

支持 Web 聊天与 QQ 机器人的 AI 角色陪伴与知识问答平台。后端使用 Django 6、DRF、LangGraph 与 SQLite（WAL 模式）；知识库使用本地 BGE 向量、LanceDB 与 BM25/RRF；联网检索使用自建 Docker SearXNG；前端使用 Vue 3，支持文字、情绪语音和长期记忆确认。

## 项目速览

- 在线体验：<https://lorrie.ltd>（免注册试玩 2 个官方演示角色：「AIFriends 架构助手」与「星汐」；登录后可创建自己的角色）
- 代码仓库：<https://github.com/AiraKeq/AIfriends>
- 技术栈：Django 6 + DRF · LangGraph · BGE(ONNX) + LanceDB + BM25/RRF · Docker SearXNG · 只读 MCP · Vue 3 · SSE · 百炼 ASR / CosyVoice · Langfuse · Nginx + Gunicorn

### 指标汇总

| 指标 | 结果 | 口径 |
| --- | --- | --- |
| 检索 Hit@3（54 题） | 向量 18/36 · BM25 34/36 · 混合 35/36 | 36 道正例，固定评测集 |
| MRR@3（54 题） | 0.486 · 0.907 · 0.912 | 同上 |
| 近域负例拒答（54 题） | 11/18 · 11/18 · **9/18** | 18 道近域负例；混合检索召回更高，但拒答率反而下降 |
| 后端回归 | 185 项（Windows 沙箱）/ 188 项（CI 与云端全量 16 模块） | 模型/语音打桩 + 真实临时 LanceDB 读写 |
| 生成对照（25 题诊断集） | 无答案严格安全 9/17 → 15/17；有答案核心正确 8/8 | 诊断集，非独立测试集 |
| 单机并发 | 4 并发首音频 p95 13.329 s；TTS 并发上限 2 | 4 核 4G、单 worker，含排队时间 |

> 数字均来自固定集或诊断集，不代表线上总体准确率；完整口径、失败记录与复验命令见下方「评测与项目材料」。

## 架构与请求链路

```mermaid
flowchart LR
    subgraph client["客户端与外部工具"]
        W["Vue 3 Web（含 5 轮访客试玩）"]
        Q["QQ Bot / NapCat"]
        MCP["只读 MCP Server（仅 is_demo）"]
    end
    W -->|"HTTPS · JWT · SSE"| N["Nginx · TLS · HSTS · 静态防直连"]
    Q -->|"内部密钥"| A["Django 6 / DRF · ScopedJWT · 限流"]
    N --> A
    MCP --> R
    A --> S["ChatService · 会话锁 · 取消 · 四层安全防线"]
    S --> G["LangGraph StateGraph"]
    G --> RT["route_turn：前置意图分流"]
    RT -->|"陪伴纯闲聊（去工具 Schema）"| P
    RT -->|"工具任务 / web_followup"| P["agent / guard_retry：规划与纠偏"]
    P --> T1["get_time"]
    P --> T2["search_knowledge_base"]
    P --> T3["search_web → 自建 Docker SearXNG"]
    P --> T4["save_memory → confirm（interrupt 确认门）"]
    P -->|"compose_answer"| ANS["answer：逐 Token SSE"]
    T2 -->|"no_match / hit"| R["混合检索：BGE 向量 + BM25 → RRF"]
    T2 -->|"error"| KBE["kb_error：确定性报错"]
    R --> V[("LanceDB")]
    R --> D[("SQLite：文档 / 版本快照")]
    S -.-> SV[("独立安全向量库")]
    ANS --> B["情绪解析 → CosyVoice TTS（句段聚合）"]
    A --> TR[("ChatTraceLog / Langfuse")]
```

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant F as Vue 3
    participant API as Django / DRF + 安全防线
    participant G as LangGraph（route_turn / agent）
    participant TOOLS as 混合 RAG / SearXNG / 记忆门
    participant M as LLM（五层热同步人设）
    participant T as CosyVoice TTS

    U->>F: 输入文字或语音（ASR）
    F->>API: POST /api/friend/message/chat/（request_id）
    API->>API: 四层输入安全拦截（历史人物 / 谐音 / 注入）
    API->>G: prepare_chat_run（检查点 / 记忆预注入）
    G->>G: route_turn（区分陪伴纯闲聊 vs 工具任务）
    alt 纯闲聊直出通道
        G->>M: 无工具 Schema 推理
        M-->>G: 口语回复 + 隐式情绪标签
    else 工具任务通道
        G->>M: agent 规划（含 guard_retry 纠偏重入）
        opt 需要检索、联网或记忆确认
            G->>TOOLS: search_knowledge_base / search_web / save_memory
            TOOLS-->>G: 片段溯源 / SearXNG 摘要 / interrupt 确认门
        end
        G->>M: answer 节点（逐 Token 流式）
        M-->>G: token 增量
    end
    G-->>API: 事件流（content / status）
    API-->>F: 流式安全检查 → SSE data
    F-->>U: 逐字渲染
    API->>T: 情绪参数 + 句段聚合合成
    T-->>API: PCM 音频
    API-->>F: SSE audio
    API->>API: ChatTraceLog + Langfuse
    API-->>F: SSE trace + [DONE]
```

## 本地启动

建议 Python 3.13+、Node.js 22+。在仓库根目录执行：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

按 `.env.example` 填写模型配置。音色默认走阿里云 CosyVoice；想用「肥鱼」声线，需要在本机起 CosyVoice3 声音服务，见[肥鱼音色接入指南](deploy/FEIYU_VOICE.md)。知识检索需要在 `backend/models/bge-base-zh-v1.5/` 放置 `tokenizer.json` 和 `model.onnx`，或用 `EMBED_MODEL_DIR` 指定目录；联网搜索需启动 `deploy/searxng/` 下的内网 SearXNG 容器或配置 `SEARXNG_BASE_URL`。模型权重、密钥与用户数据不随仓库分发。没有语音服务时，聊天可降级为文字。

后端终端：

```powershell
Set-Location backend
../.venv/Scripts/python.exe manage.py migrate
../.venv/Scripts/python.exe manage.py createsuperuser
../.venv/Scripts/python.exe manage.py runserver
```

前端终端：

```powershell
Set-Location frontend
npm ci
npm run dev
```

前端通过页面主机名的 8000 端口访问开发后端。开发时应在 `.env` 设置合适的 `DJANGO_DEBUG`、`DJANGO_ALLOWED_HOSTS` 和 CORS/CSRF 来源。VAD 资源需要按项目部署方式单独准备在 `frontend/public/vad/`；缺少这些资源时不要将文字启动成功当作麦克风链路已验证。

Linux/macOS 将上述 Python 路径替换为 `.venv/bin/python`。QQ 接入、SearXNG 容器与 Nginx/HTTPS 部署见[部署指南](deploy/DEPLOY_UBUNTU24.md)。

## 主链路与运行边界

- Web 和 QQ 通过聊天 Service 进入 LangGraph：`route_turn` 先按模式与线索分流陪伴纯闲聊（省略工具 Schema）和工具任务（含 `web_followup_ttl` 跨轮联网续聊），支持 `get_time`、`search_knowledge_base`、`search_web`（自建 Docker SearXNG）与 `save_memory`；未调搜索工具却声称无法联网或假装已搜过会触发 `guard_retry` 纠偏重入，写入授权事实前经过 `confirm` 确认门。
- 系统提示词是五层结构（核心契约/全局风格/角色人格/场景规则/动态状态），老会话每轮原地热同步并按 `companion` / `advisor` 分流输出风格；结构化人设在 `Character.persona_spec`，`CHAT_PROMPT_LAYERS=v1` 可回退旧版单块 prompt，`CHAT_INCLUDE_LEGACY_STYLE=1` 才把旧「回复」prompt 附在最后。
- 推理视图保留完整近期轮次，并按保守文本预算移除旧轮次；普通生成与 `fallback` 共用规则。超长当前轮次返回提示，完整历史仍保存在 checkpointer。
- 授权事实与自动摘要分字段保存。摘要用清空修订号和已覆盖消息水位控制写回，后台任务仍是进程内线程。
- 上传资料先完成向量准备，再在数据库事务中切换激活版本；查询按激活快照过滤旧版本，知识库系统故障走 `kb_error` 确定性报错。另提供只读 MCP Server（`python -m web.mcp_server`），严格限定仅检索官方演示角色（`is_demo=True`）。
- 聊天入口与流式输出内置四层安全防线（历史人物禁谈、模糊拼音谐音检测、诱导覆写拦截及独立安全向量库 `safety_lancedb`），建角调研仅放行白名单百科/BWiki 域名并防护 SSRF。
- Web 停止/再次发送会携带请求 ID 取消旧请求，关闭模型等待和 TTS；取消后补齐未执行工具响应。知识解析与本地向量计算等同步操作在返回到取消检查点前仍可能继续运行。
- 当前为单 worker 部署：会话锁、取消注册表、知识发布锁、限流缓存与图片验证码均在进程内。增加 worker 或实例前，需要重新设计跨进程协调。角色知识属于共享表上的逻辑作用域隔离。
- 规划阶段完整收集工具调用，回答节点（或单轮陪伴输出）逐 Token 发送 SSE，隐式心智状态标签解析后驱动 CosyVoice TTS 按句子/48 字符聚合合成（`TTS_MAX_CONCURRENT=2`）。原文件通过 JWT 及所有者鉴权下载，Nginx 与开发媒体路由阻止 `media/knowledge` 直连。
- 登录、注册、聊天、ASR/音色和知识上传有 IP/用户入口限流；注册使用一次性 5 分钟图片验证码及 Django 密码校验，登录拦截遗留弱口令并支持 Refresh Token 轮换拉黑。

## 本地检查

这些检查使用模拟模型/语音和临时数据库，不调用付费模型 API；真实 LanceDB 检查也使用固定测试向量，无需 BGE 权重。

```powershell
# 工作目录：backend
../.venv/Scripts/python.exe manage.py makemigrations --check --dry-run
../.venv/Scripts/python.exe check_repo_guardrails.py

$env:API_THROTTLE_ENABLED='False' # 无关回归共享 IP；限流专项检查会显式重新开启。
../.venv/Scripts/python.exe manage.py test web.tests web.test_chat_reliability web.test_chat_cancellation web.test_knowledge_publication web.test_gap_closure web.test_demo_and_trace web.test_persona_prompt web.test_voice_emotion web.test_repo_guardrails web.test_health web.test_native_knowledge_publication web.test_mcp_server web.test_web_search web.documents.utils.test_grounding web.documents.utils.test_generation_eval web.documents.utils.test_replay_generation --noinput

# 工作目录：frontend
npm run build
```

Windows 受限沙箱可能阻塞 `asyncio` 的本机 socketpair 或 `web.test_native_knowledge_publication`（LanceDB 原生初始化）；本地沙箱可排除该模块运行其余 `15` 个模块（`185` 项），CI 与云端服务器会执行全部 `16` 个模块（`188` 项）及前端构建。

## 评测与项目材料

- [生成评测入口与统计口径](backend/web/documents/GENERATION_EVAL.md)
- [33 题、132 次固定证据对比](backend/web/documents/experiments/generation_grounding_replay_20261208_v2/FINDINGS.md)：没有证明准确率提升，勿将重复回答数当作独立题数。
- [可靠性修改记录（2026-12-08 快照）](backend/web/documents/RELIABILITY_IMPLEMENTATION_20261208.md)
- [真实链路验收与当前缺口（2026-12-08 快照）](backend/web/documents/REAL_CHAIN_ACCEPTANCE_20261208.md)：93 项早期本地回归、真实合成语音回环、失败记录与小样本时延。
- [安全加固记录（2026-12-19）](docs/security-hardening-20261219.md)：按渗透测试报告补齐的权限、凭证、观测、注入与文件上传防线。

真实验收脚本默认只冻结合成题集，显式 `--execute` 才发请求。Langfuse 已通过独立合成聊天验收：云端读回 10 条观测、2 次模型调用，1359 Token 与本地一致，轮次/用户/会话/标签关联通过。证据及复验命令见[验收记录](backend/web/documents/REAL_CHAIN_ACCEPTANCE_20261208.md#langfuse-云端验收)。生产已启用 HTTPS（HTTP 301 跳转 + HSTS + Certbot 自动续期校验）；浏览器麦克风/VAD、生产负载压测、完整备份恢复演练，以及确认恢复/后台摘要的云端追踪仍需单独验收。
