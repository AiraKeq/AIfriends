# AIFriends 工程防线与规则对照表

本仓库的架构约定尽量由程序检查（架构约束 / 静态门禁 / 行为测试）自动兜底，不靠长篇文字祈祷。
改完代码提交前，在本地跑与 [.github/workflows/checks.yml](./.github/workflows/checks.yml) 一致的命令：

```powershell
# 1. 静态门禁与迁移一致性
cd backend
python manage.py makemigrations --check --dry-run
python check_repo_guardrails.py

# 2. 后端回归（Windows 沙箱外含原生 LanceDB 发布测试；沙箱内可先排除 web.test_native_knowledge_publication）
python manage.py test web.tests web.test_chat_reliability web.test_chat_cancellation web.test_knowledge_publication web.test_gap_closure web.test_demo_and_trace web.test_persona_prompt web.test_voice_emotion web.test_repo_guardrails web.test_health web.test_massive_memory web.test_native_knowledge_publication web.test_mcp_server web.test_web_search web.test_redis_integration web.test_postgres_integration web.documents.utils.test_grounding web.documents.utils.test_generation_eval web.documents.utils.test_replay_generation --noinput

# 3. 前端修改后构建校验
cd ../frontend
npm run build
```

## 规则与强制校验对照表

| 规则 / 常见踩坑 | 强制校验机制（代码 / 门禁 / 测试） | 依据与说明 |
| :--- | :--- | :--- |
| **禁止裸 `except:` 吞掉真实异常** | `check_repo_guardrails.py: find_bare_excepts`（AST 静态报错） | 历史多次在视图中静默吞掉查询与中断错误，改用精确异常元组 |
| **新增测试文件不得被 CI 遗漏** | `check_repo_guardrails.py: check_ci_test_coverage` | `checks.yml` 曾漏掉 `test_voice_emotion` 等新模块，现在漏列即红灯 |
| **自定义管理命令目录必须有 `__init__.py`** | `check_repo_guardrails.py: check_management_packages` | `web/management/commands` 曾缺包初始化导致命令不可发现 |
| **人设规则必须含情感、禁用旧概率与粗口词** | `check_repo_guardrails.py: check_persona_and_graph_invariants` + `web.test_persona_prompt` | 防止退回 `30%/60%概率`、生硬短词模板或脏字泄漏进 TTS |
| **老好友会话必须热同步最新五层提示词与 `persona_spec`** | `graph.py: inference_view` 调用 `build_layered_prompt` + `test_existing_checkpoint_hot_reloads_updated_persona_and_style` | 避免 `checkpoints.sqlite3` 旧 `SystemMessage` 锁死人设改动 |
| **测试不得被共享全局限流缓存误伤 `429`** | `backend/settings.py` 在 `test` 运行时默认关闭全局限流；限流用例靠 `@override_settings(API_THROTTLE_ENABLED=True)` 独立开启 | 修复连续测试下 `LocMemCache` 跨用例污染导致的偶发失败 |
| **知识库故障必须明确报错，不能说成“资料里没有”** | `graph.py: kb_error` 确定性出口 + `web.test_chat_reliability` / `web.test_grounding` | 严格区分 `no_match` 与 `error` |
| **本地 Ollama 必须走 `ChatOllama` 原生接口** | `graph.py: _build_llm`（识别 `11434` 自动切原生客户端） | Ollama OpenAI 兼容层不稳返回 `tool_calls` |
| **建角/编辑页面前端表单需遵守主题语义与组件拆分** | `.agents/skills/frontend-component-styling/SKILL.md` + `npm run build` | `PersonaSpecField.vue` 与父页解耦，禁用硬编码主题色 |
| **单一聊天主链路约定** | `web/api_urls.py`、`api_views.py`、`llm.py` 旧通道已下线清理 | 所有对话与提示词统一归口 `web/views/friend/message/chat/` + `web/persona.py` |
