# AIFriends

支持Web聊天与QQ机器人的AI角色陪伴应用。后端使用Django、LangGraph和SQLite；知识库使用本地BGE向量、LanceDB与BM25/RRF；前端使用Vue 3，支持文字、语音和记忆确认。

## 项目速览

- 在线体验：<https://lorrie.ltd>（免注册试玩，3 个演示角色；登录后可创建自己的角色）
- 代码仓库：<https://github.com/AiraKeq/AIfriends>
- 技术栈：Django 5 + DRF · LangGraph · BGE(ONNX) + LanceDB + BM25/RRF · Vue 3 · SSE · 百炼 ASR / CosyVoice · Langfuse · Nginx + Gunicorn · MCP

### 指标汇总

| 指标 | 结果 | 口径 |
| --- | --- | --- |
| 检索 Hit@3（54 题） | 向量 18/36 · BM25 34/36 · 混合 35/36 | 36 道正例，固定评测集 |
| MRR@3（54 题） | 0.486 · 0.907 · 0.912 | 同上 |
| 近域负例拒答（54 题） | 11/18 · 11/18 · **9/18** | 18 道近域负例；混合检索召回更高，但拒答率反而下降 |
| 本地回归 | 179 项（CI 全量） | 模型/语音打桩 + 真实临时 LanceDB 读写；含 MCP 协议与只读边界 |
| 生成对照（25 题诊断集） | 无答案严格安全 9/17 → 15/17；有答案核心正确 8/8 | 诊断集，非独立测试集 |
| 单机并发 | 4 并发首音频 p95 13.329 s；TTS 并发上限 2 | 4 核 4G、单 worker，含排队时间 |

> 数字均来自固定集或诊断集，不代表线上总体准确率；完整口径、失败记录与复验命令见下方「评测与项目材料」。

## 架构与请求链路

```mermaid
flowchart LR
    subgraph client["客户端"]
        W["Vue 3 Web"]
        Q["QQ Bot / NapCat"]
    end
    W -->|"JWT · SSE"| N["Nginx · TLS · 静态资源"]
    Q -->|"内部密钥"| N
    N --> A["Django REST · ScopedJWT · 限流"]
    A --> S["ChatService · 会话锁 · 取消注册表"]
    S --> G["LangGraph Agent"]
    G --> P["规划节点：工具调用"]
    P --> T1["get_time"]
    P --> T2["search_knowledge_base"]
    P --> T3["save_memory → 确认门 interrupt"]
    G --> ANS["回答节点：逐 Token SSE"]
    ANS --> B["TTS 聚合：句末标点 / 48 字符"]
    T2 --> R["混合检索：BGE 向量 + BM25 → RRF"]
    R --> V[("LanceDB")]
    R --> D[("SQLite：文档 / 版本")]
    A --> TR[("ChatTraceLog / Langfuse")]
```

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant F as Vue 3
    participant API as Django / DRF
    participant G as LangGraph
    participant KB as 混合检索
    participant M as 模型
    participant T as TTS

    U->>F: 输入文字或语音
    F->>API: POST /api/friend/message/chat/（request_id）
    API->>G: prepare_chat_run（检查点 / 记忆预注入）
    G->>M: 规划节点
    alt 需要知识
        G->>KB: search_knowledge_base
        KB-->>G: 片段 + 来源 / 版本
    end
    G->>M: 回答节点（流式）
    M-->>G: token 增量
    G-->>API: 事件流（content / status）
    API-->>F: SSE data:
    F-->>U: 逐字渲染
    API->>T: 句段聚合合成
    T-->>API: PCM 音频
    API-->>F: SSE audio
    API->>API: ChatTraceLog + Langfuse
    API-->>F: SSE trace + [DONE]
```

## 本地启动

建议Python 3.13+、Node.js 22+。在仓库根目录执行：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

按`.env.example`填写模型配置。音色默认走阿里云 CosyVoice；想用「肥鱼」声线，需要在本机起 CosyVoice3 声音服务，见[肥鱼音色接入指南](deploy/FEIYU_VOICE.md)。知识检索需要在`backend/models/bge-base-zh-v1.5/`放置`tokenizer.json`和`model.onnx`，或用`EMBED_MODEL_DIR`指定目录。模型权重、密钥与用户数据不随仓库分发。没有语音服务时，聊天可降级为文字。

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

前端通过页面主机名的8000端口访问开发后端。开发时应在`.env`设置合适的`DJANGO_DEBUG`、`DJANGO_ALLOWED_HOSTS`和CORS/CSRF来源。VAD资源需要按项目部署方式单独准备在`frontend/public/vad/`；缺少这些资源时不要将文字启动成功当作麦克风链路已验证。

Linux/macOS将上述Python路径替换为`.venv/bin/python`。QQ接入和Nginx/systemd部署见[部署指南](deploy/DEPLOY_UBUNTU24.md)。

## 主链路与运行边界

- Web和QQ通过聊天Service进入LangGraph，模型自主决定时间、知识检索和记忆工具；写入授权事实前经过确认门。
- 系统提示词是五层结构（核心契约/全局风格/角色人格/场景规则/动态状态）：结构化人设在 Character.persona_spec，CHAT_PROMPT_LAYERS=v1 可回退旧版单块 prompt，CHAT_INCLUDE_LEGACY_STYLE=1 才把旧「回复」prompt 附在最后。
- 推理视图保留完整近期轮次，并按保守文本预算移除旧轮次；普通生成与fallback共用规则。超长当前轮次返回提示，完整历史仍保存在checkpointer。
- 授权事实与自动摘要分字段保存。摘要用清空修订号和已覆盖消息水位控制写回，后台任务仍是进程内线程。
- 上传资料先完成向量准备，再在数据库事务中切换激活版本；查询按激活快照过滤旧版本。向量清理失败会留告警，可重建清理。
- Web停止/再次发送会携带请求ID取消旧请求，关闭模型等待和TTS；取消后补齐未执行工具响应。知识解析与本地向量计算等同步操作在返回到取消检查点前仍可能继续运行。
- 当前为单worker部署：会话锁、取消注册表、知识发布锁均在进程内。增加worker或实例前，需要重新设计跨进程协调。角色知识属于共享表上的逻辑作用域隔离。
- 工具规划阶段完整收集，最终回答节点逐Token发送SSE，TTS按句子/48字符聚合。原文件通过JWT及所有者鉴权下载，Nginx与开发媒体路由阻止`media/knowledge`直连。
- 登录、注册、聊天、ASR/音色和知识上传有IP/用户入口限流；注册使用一次性5分钟图片验证码及Django密码校验。限流和验证码依赖单worker进程缓存；图片验证码仅为基础防刷。
- `hybrid_global`中通过相关性门槛的角色资料优先，全局资料补充；完整文档版本与分片ID进入追踪记录。聊天、确认恢复、后台摘要通过`turn_id`关联，缺少供应商用量时显式标记。
- 默认语音识别使用百炼Qwen ASR，TTS使用CosyVoice；`TTS_MAX_CONCURRENT=2`限制本机TTS并发。排队会增加首音频延迟，不代表已具备大规模容量。
- 另提供独立的只读 MCP Server（官方 `mcp` Python SDK 2.x，stdio）：暴露 `get_time`、`list_demo_characters`、`search_knowledge_base`，知识库边界只允许官方演示角色（`is_demo=True`）的专属资料，不读取私有/全局知识库、不提供写工具；内部聊天仍使用 LangChain Function Calling。

## MCP Server（只读演示知识库）

`backend/web/mcp_server.py` 把时间、官方演示角色清单和公开知识库检索封装为只读 MCP 工具，供支持 stdio 的 MCP Host 接入。工具清单、只读边界、启动方式和协议测试见 [MCP Server 说明](docs/mcp-server.md)。

```powershell
cd backend
../.venv/Scripts/python.exe -m web.mcp_server
```

Linux/macOS 使用 `../.venv/bin/python -m web.mcp_server`。

## 本地检查

这些检查使用模拟模型/语音和临时数据库，不调用付费模型API；真实LanceDB检查也使用固定测试向量，无需BGE权重。

```powershell
# 工作目录：backend
$env:API_THROTTLE_ENABLED='False' # 无关回归共享IP；限流专项检查会显式重新开启。
../.venv/Scripts/python.exe manage.py test web.tests web.test_chat_reliability web.test_chat_cancellation web.test_knowledge_publication web.test_gap_closure web.test_demo_and_trace web.test_persona_prompt web.test_voice_emotion web.test_repo_guardrails web.test_health web.test_native_knowledge_publication web.test_mcp_server web.documents.utils.test_grounding web.documents.utils.test_generation_eval web.documents.utils.test_replay_generation --noinput

# 工作目录：frontend
npm run build
```

Windows受限沙箱可能阻塞asyncio的本机socketpair或LanceDB原生初始化；在正常本机终端运行上述检查。CI会执行同一组后端检查及前端构建。

## 评测与项目材料

- [生成评测入口与统计口径](backend/web/documents/GENERATION_EVAL.md)
- [33题、132次固定证据对比](backend/web/documents/experiments/generation_grounding_replay_20261208_v2/FINDINGS.md)：没有证明准确率提升，勿将重复回答数当作独立题数。
- [项目与面经复查](backend/web/documents/PROJECT_INTERVIEW_GAP_REVIEW_20261208.md)
- [本轮可靠性修改及验证范围](backend/web/documents/RELIABILITY_IMPLEMENTATION_20261208.md)
- [真实链路验收与当前缺口](backend/web/documents/REAL_CHAIN_ACCEPTANCE_20261208.md)：93项本地回归、真实合成语音回环、失败记录与小样本时延。
- [安全加固记录（2026-12-19）](docs/security-hardening-20261219.md)：按渗透测试报告补齐的权限、凭证、观测、注入与文件上传防线。
- [只读 MCP Server](docs/mcp-server.md)：官方 SDK v2、stdio、三个只读工具与演示角色作用域边界。

真实验收脚本默认只冻结合成题集，显式`--execute`才发请求。Langfuse已通过独立合成聊天验收：云端读回10条观测、2次模型调用，1359 Token与本地一致，轮次/用户/会话/标签关联通过。证据及复验命令见[验收记录](backend/web/documents/REAL_CHAIN_ACCEPTANCE_20261208.md#langfuse-云端验收)。浏览器麦克风/VAD、线上TLS、生产负载、完整备份恢复，以及确认恢复/后台摘要的云端追踪仍需单独验收。
