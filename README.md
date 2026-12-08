# AIFriends

支持Web聊天与QQ机器人的AI角色陪伴应用。后端使用Django、LangGraph和SQLite；知识库使用本地BGE向量、LanceDB与BM25/RRF；前端使用Vue 3，支持文字、语音和记忆确认。

## 本地启动

建议Python 3.13+、Node.js 22+。在仓库根目录执行：

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

按`.env.example`填写模型配置。知识检索需要在`backend/models/bge-base-zh-v1.5/`放置`tokenizer.json`和`model.onnx`，或用`EMBED_MODEL_DIR`指定目录。模型权重、密钥与用户数据不随仓库分发。没有语音服务时，聊天可降级为文字。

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
- 推理视图保留完整近期轮次，并按保守文本预算移除旧轮次；普通生成与fallback共用规则。超长当前轮次返回提示，完整历史仍保存在checkpointer。
- 授权事实与自动摘要分字段保存。摘要用清空修订号和已覆盖消息水位控制写回，后台任务仍是进程内线程。
- 上传资料先完成向量准备，再在数据库事务中切换激活版本；查询按激活快照过滤旧版本。向量清理失败会留告警，可重建清理。
- Web停止/再次发送会携带请求ID取消旧请求，关闭模型等待和TTS；取消后补齐未执行工具响应。知识解析与本地向量计算等同步操作在返回到取消检查点前仍可能继续运行。
- 当前为单worker部署：会话锁、取消注册表、知识发布锁均在进程内。增加worker或实例前，需要重新设计跨进程协调。角色知识属于共享表上的逻辑作用域隔离。
- 工具规划阶段完整收集，最终回答节点逐Token发送SSE，TTS按句子/48字符聚合。原文件通过JWT及所有者鉴权下载，Nginx与开发媒体路由阻止`media/knowledge`直连。
- 登录、注册、聊天、ASR/音色和知识上传有IP/用户入口限流；注册使用一次性5分钟图片验证码及Django密码校验。限流和验证码依赖单worker进程缓存；图片验证码仅为基础防刷。
- `hybrid_global`中通过相关性门槛的角色资料优先，全局资料补充；完整文档版本与分片ID进入追踪记录。聊天、确认恢复、后台摘要通过`turn_id`关联，缺少供应商用量时显式标记。
- 默认语音识别使用百炼Qwen ASR，TTS使用CosyVoice；`TTS_MAX_CONCURRENT=2`限制本机TTS并发。排队会增加首音频延迟，不代表已具备大规模容量。

## 本地检查

这些检查使用模拟模型/语音和临时数据库，不调用付费模型API；真实LanceDB检查也使用固定测试向量，无需BGE权重。

```powershell
# 工作目录：backend
$env:API_THROTTLE_ENABLED='False' # 无关回归共享IP；限流专项检查会显式重新开启。
../.venv/Scripts/python.exe manage.py test web.tests web.test_chat_reliability web.test_chat_cancellation web.test_knowledge_publication web.test_native_knowledge_publication web.test_gap_closure web.documents.utils.test_grounding web.documents.utils.test_generation_eval web.documents.utils.test_replay_generation --noinput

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

真实验收脚本默认只冻结合成题集，显式`--execute`才发请求。Langfuse已通过独立合成聊天验收：云端读回10条观测、2次模型调用，1359 Token与本地一致，轮次/用户/会话/标签关联通过。证据及复验命令见[验收记录](backend/web/documents/REAL_CHAIN_ACCEPTANCE_20261208.md#langfuse-云端验收)。浏览器麦克风/VAD、线上TLS、生产负载、完整备份恢复，以及确认恢复/后台摘要的云端追踪仍需单独验收。
