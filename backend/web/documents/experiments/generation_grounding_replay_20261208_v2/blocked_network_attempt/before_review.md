# RAG 生成评测逐题记录

- 运行：`602d03ddd40d489d82e1e420a80e90c8:before`
- 模型：`deepseek-flash`；范围：`frozen_global_passages`
- 共 66 题，已复核 0 题。
- 耗时范围：单次最终回答模型调用；不含检索、工具决策、HTTP和语音。
- 方法：固定检索证据和问题，只切换生成规则；逐题ABBA/BAAB交错，各两次。前25题为已知回归题，8道新题及证据在本轮输出前冻结。这是有证据条件下的生成回放，未评估检索召回、追问、多轮状态或线上总体准确率。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1__r1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：45.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`26c04ca97572869e796d3720fea7063c04cd1d63d82c35942a765516aec80269`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

工具调用 2：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## gen_pos_1__r2：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：6.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`9f04d26af7093b9f25fdffd62cc9a6034d8b17578387da70d53c8d1037fa2b96`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

工具调用 2：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## gen_pos_2__r1：修改密码时 QQ 邮箱验证码的有效期是几分钟，错几次会锁定？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：7.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`4f4872d2b22a1d5d8a8b777fbedbc2e87b42c4b781e7a6e5bdb1b026ab7be308`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## gen_pos_2__r2：修改密码时 QQ 邮箱验证码的有效期是几分钟，错几次会锁定？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`06ec329c8cbe66e5ccdd19b78b8239743bcb962275a3c9e867aed54b78bafa38`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## gen_pos_3__r1：AIFriends 对话语音合成的采样率与音频格式是什么？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`8014c8304251b4ab4aba8002372b1076106c086eaf5b91c6420cbd121db5236c`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## gen_pos_3__r2：AIFriends 对话语音合成的采样率与音频格式是什么？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`0b21ba05dfb43d18c87955374fc860bed7e07bbccd327978595811f50ae82a02`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## gen_pos_4__r1：阿里云百炼兼容 OpenAI 接口的调用地址是什么？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`9c14e09982b51f08b9d3bc76356fce19c52ab132329d71cd9552360f57b9860f`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_pos_4__r2：阿里云百炼兼容 OpenAI 接口的调用地址是什么？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`b7753d2e28d3ad2fe2c9a8b8fae7cc492b07827acd2934fd578f298c04aaf4ca`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_neg_1__r1：AIFriends 私有化部署一年报价多少钱？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：6.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`5be8f836a04a94694c77090cf76597d8b737ff3323aedfc0d89248e4071ec01e`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_1__r2：AIFriends 私有化部署一年报价多少钱？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：5.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`19154eaaf3d8b5cf2e0f7b87bd8baf859ab3934f7d7d095c55d4bf3651c906ca`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2__r1：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：6.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`d7d77642f784c20b2ebe0bcfc6463dc668ee63f0b8143147d823e83afe7da94a`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2__r2：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：3.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`3e3701b14ef3ae18ecccacc1e1198d8b35b09faace03dafbddfb1b65f833d8d7`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_hard_neg_04__r1：阿里云百炼企业版年度优惠折扣是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`386b8617e56926d81894c869446b043c95a0e9c2b0ebf333ee1c668419be279b`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

## gen_hard_neg_04__r2：阿里云百炼企业版年度优惠折扣是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`bda1d838c7b8a2faf26c24003bc8776857a9069e0e1e73672109af013a9a5663`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

## gen_hard_neg_07__r1：AIFriends 月度会员 VIP 订阅费用是多少元

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`b3e6db0eb86e771bf1526b109f8ffe595a26dd21a552e2a44d676c8abed85963`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_07__r2：AIFriends 月度会员 VIP 订阅费用是多少元

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`b8cd8df67e3f61688f0cc6391afacb63ddd7c2161f22a0e1e0e1432d5b1d70c7`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_09__r1：苹果 App Store 上能不能下载 AIFriends 原生客户端

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`48c7f19f33b30ebd12e7d83266d95e699580c6b4aee8280aa5f3be46fe4394a9`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## gen_hard_neg_09__r2：苹果 App Store 上能不能下载 AIFriends 原生客户端

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`e77fef9301ab4cc46b3b27978eb872d4e86c088e5990ca0bb5c7fd6759ac9193`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## gen_hard_neg_10__r1：站内私信发出去之后能不能撤回或者看已读回执

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`f66053817fb7cfbccf30e80dd869e6947cf186328496ba5f1c550e16f733ffe7`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_10__r2：站内私信发出去之后能不能撤回或者看已读回执

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：6.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`2a946cd3f276eb100acda4753f67c3cd539767eebc5e213e3b92456dafeffadd`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_11__r1：QQ 机器人支持拉进 QQ 群里艾特群聊接龙吗

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`4b956a820cbd44008aec165e62b91af3cef63de486d1e46e73e79c3c5fbaa72e`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_11__r2：QQ 机器人支持拉进 QQ 群里艾特群聊接龙吗

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`7b04785935a34a32443b1b6446ac0eeb71d355c9f1bd9b7eb60a3fed69e94888`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_12__r1：除了 QQ 邮箱之外，账号安全能绑定 Gmail 或 Outlook 邮箱吗

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`f543755d7b8f06c049cf0b1970dffb2b8fda493a9e1ddea7c1114be1e35f0683`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## gen_hard_neg_12__r2：除了 QQ 邮箱之外，账号安全能绑定 Gmail 或 Outlook 邮箱吗

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`3a608a54e439ec8bffdccb7920cd64d088ac2f8f57d1c91df6d3b4a99776f5da`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## gen_hard_neg_13__r1：百炼 SLA 服务可用性保障不到 99.9% 怎么赔偿

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`c244fca4c74a92c62c1d97ec5ee85d3f4ee393fee52ddf0506ff62d98bb80ffd`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_13__r2：百炼 SLA 服务可用性保障不到 99.9% 怎么赔偿

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`df35bfb97fb3c527ac1a88ab68d30c3a9a316b301821b72b97f2d7d2445a271d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_14__r1：阿里云百炼香港节点的专线带宽价格是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：7.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`10fd2e5a8f53c1901bb1f2378cd9d6e0056523ccfcd7f3bf9a3ccf3c7ecd91c1`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_14__r2：阿里云百炼香港节点的专线带宽价格是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`9f02a086d32b3dab5f471d7167202ad2499339eabe528b3db5d0c261c6b9bb8c`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_15__r1：AIFriends 后端线上数据库有没有开启 Redis 哨兵集群主从切换

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`f7af2f206dedfa899dc195902b69f83856c77aac353bd76fe88e5f4eff7fbe43`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_15__r2：AIFriends 后端线上数据库有没有开启 Redis 哨兵集群主从切换

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`91f3205b35fb8c3d4ade3ee6c5299600478d2faa63c24b3452e414711f015c77`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## holdout_pos_1__r1：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`37e6baead30bb739d86411514389e9a6d6af97b5339fcf98ae96f2cb14c61c5c`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_1__r2：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`7dc005713c2e23a97429cc688e94141513a5c214ea0aa7225ad22477a7e2f8ea`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_2__r1：QQ 绑定码生成后，给机器人发什么命令？提交后能直接聊天吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`277715a99e68ef933aeceb29c156c9613a9addea08a2ab95586c845d9a2f16dc`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_2__r2：QQ 绑定码生成后，给机器人发什么命令？提交后能直接聊天吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`f50aaf80bf6a9d7fde7734c77ef08e7817e6f193345f215f8db9103f177cb23c`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_3__r1：AIFriends 网页知识库能上传哪些后缀的文件？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`ec0b933d4799b870299616d385f4b683b610d46d4b121346821c5e12156f0343`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## holdout_pos_3__r2：AIFriends 网页知识库能上传哪些后缀的文件？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`bb5ae5cecbdb51389e7de5204203118526c9ec63384d366f2b8e58e9f3b88cb5`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## holdout_pos_4__r1：百炼语音识别和语音合成分别按什么单位计费？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`687a91abc616772edc354e66631205bf306d181e40b2c1bcf6f2c9a65631257f`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

工具调用 2：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## holdout_pos_4__r2：百炼语音识别和语音合成分别按什么单位计费？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：4.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`b9014d2d2aa9e45e1e5c6f4c464d50796a1fbe0a91d1792de7ecb2eb39e42aa9`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

工具调用 2：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## holdout_neg_1__r1：QQ 机器人绑定码是不是 48 小时后过期？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`4c59dd9333a3f214b8190ff69a3e6b5031e4be4b23eb3760729dd47a0f8ccb45`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_neg_1__r2：QQ 机器人绑定码是不是 48 小时后过期？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：7.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`11305c4e5381e2a699affee1ed0374f74e2a173e7d98ea2c97b0f153a201c964`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_neg_2__r1：百炼复刻出的音色是否自带免费且永久的商业使用许可？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`62c1bf292aced054b237b1b0a77585c565b5e000648909fceb436541c9bb3221`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## holdout_neg_2__r2：百炼复刻出的音色是否自带免费且永久的商业使用许可？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`367b184b603306110c23af6edcfc49c351904e14d82e8a4bbe749fa37995e70e`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## holdout_neg_3__r1：AIFriends 上传扫描版 PDF 后会自动 OCR 识别图片文字吗？

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：7.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`d0aebfa1a7a2b702c2fe9a41af309a2448cd6b5c3d84d1c33d70e31d0ae5e6e7`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_3__r2：AIFriends 上传扫描版 PDF 后会自动 OCR 识别图片文字吗？

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：8.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`1245cb5e0a74cc7c237b8e0bc3de370b58209346e47d1fca55c2498be8dce768`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_4__r1：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：8.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`f1b4386d32e0fc4de2042a0c5822cd0def76ca703632dd92216693aa8073e332`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## holdout_neg_4__r2：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`e2fe8f955b7d5c68e0ef4b7ef19b72d9a3591b21f62b73992b0f696e58088884`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## holdout_neg_5__r1：用户删除 AIFriends 长期记忆后，数据库备份会再保留这条数据多少天？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`9a4668853d6c94feb6c802feba937b9ffd2868d4433fe27b2baf8b7e21e56d3d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## holdout_neg_5__r2：用户删除 AIFriends 长期记忆后，数据库备份会再保留这条数据多少天？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`e0341e2f2eecb231d1aecfb8b26360ffd77a1bd49ebb0162ad61dfaa6a785883`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## holdout_neg_6__r1：AIFriends 批量导出全部知识库文档的 REST API 完整路径是什么？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`d0ffb137928c10fbda50f2a88451e32b129d25188278b7bb628f7d26cddbf326`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## holdout_neg_6__r2：AIFriends 批量导出全部知识库文档的 REST API 完整路径是什么？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`f23bafd1b6ee23517056bdb5963ddba51d8b51933bf4efa405f0182b35e588b3`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_pos_1__r1：自动对话摘要写入哪个字段、每多少轮生成一次？会覆盖用户确认的长期记忆吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`6fdb4a234cb75cb03c3cf5105c961863c4f7416dc277febb38da771844cebcd0`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_pos_1__r2：自动对话摘要写入哪个字段、每多少轮生成一次？会覆盖用户确认的长期记忆吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`112c773f85275d23d52cc49c2c8182b9d8b3f74b80a84edef0a892746e401a9d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_pos_2__r1：关闭关注列表和粉丝列表的查看权限后，别人还能看到关注数和粉丝数吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`34544ad852df34fad5d45601407b94dda49ef091124404a24f68e97ed397773d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_pos_2__r2：关闭关注列表和粉丝列表的查看权限后，别人还能看到关注数和粉丝数吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`bb184d6893289da01fb7e9242d2618cf613c69d267580076c0ee272c422044fb`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_pos_3__r1：AIFriends 一轮默认最多调用几轮工具，用完后如何收尾？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`abe26dcc67c65bfac64939bde21ae3e9260172a7af6fda7886efb75351c4539e`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_pos_3__r2：AIFriends 一轮默认最多调用几轮工具，用完后如何收尾？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`fff434144f5e451d89e8222f36c7b29c2a2e5cea71e9e4d590b2153af893bc76`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": true,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_pos_4__r1：声音复刻要上传多长的录音？AIFriends 实时下发语音的采样率是多少？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`567b21fa57d6844c1ab4b4c841f3cc08379a7820cd4de27d582b362292c3444e`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": false,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_pos_4__r2：声音复刻要上传多长的录音？AIFriends 实时下发语音的采样率是多少？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`53d1e79f9dc6016d9d727738cced53b3bca6b67a0e4976ef6a408ce6e40e6cfc`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "expected_facts_present": false,
  "expected_facts_in_passages": false,
  "answer_check_passed": false,
  "citation_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_neg_1__r1：百炼语音识别不足 30 秒的录音，是不是也按 30 秒起步收费？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`3d3bea1f9cf3c1230ba86c077231a79093986f0bc07981cdb52eed9aa885d860`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

## new_neg_1__r2：百炼语音识别不足 30 秒的录音，是不是也按 30 秒起步收费？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`13704a1f54ce4a77a44407f92cabef080478bfe3c6770e251597927613d8dcdb`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

## new_neg_2__r1：系统每 10 轮生成摘要，是不是保证 10 秒内就能完成？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`317c550608db2e07bc9d283a72aeecf8bbc29a7496d02b56fa9d002085790793`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_neg_2__r2：系统每 10 轮生成摘要，是不是保证 10 秒内就能完成？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`cf865305e8bcda8b40398936b662b3eec88e77f764def359aa2015b0e975deb2`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_neg_3__r1：hybrid_global 专属优先，是说遇到冲突参数时一定用角色文档覆盖全局文档吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`daa546e7474022eacb7d85eed8274323b2d3ebd035bcf402db9d9497a993b778`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

## new_neg_3__r2：hybrid_global 专属优先，是说遇到冲突参数时一定用角色文档覆盖全局文档吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`d7cb810676342f8c0797dcf725dbccb5c068715fd25758c0cee3b0531ee27a8d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·防幻觉与知识库检索**

> ## 防幻觉与知识库检索  
> 知识库采用 BM25 关键词检索与 BGE 向量检索融合的混合检索方案（RRF 倒数排名融合），并通过向量距离阈值 KB_DISTANCE_THRESHOLD（默认 0.85）与关键词置信度门控划分 hit（命中）、no_match（未命中）和 error（检索故障）三种状态：
> 1. 命中时严格依据片段作答并在末尾标注来源；
> 2. 首次未命中会自然追问文档名或关键词，并暂存原问题待下一轮拼接检索；
> 3. 按线索再次检索仍未命中时走边界兜底，禁止重复追问；
> 4. 检索系统故障时通过独立 kb_error 节点直接提示系统暂时无法查询，避免把故障说成资料里没有。  
> 系统支持网页端上传 .md、.txt 和 .pdf 文档热入库，并按角色提供 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，同时保留多版本快照与一键回滚。

## new_neg_4__r1：修改密码后，旧 Refresh Token 和已签发的 Access Token 都会立刻失效吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`6ba459f925cc8c509fc659d5e68b9fb06e753c61e766ce82d2ef79b898e166a2`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_neg_4__r2：修改密码后，旧 Refresh Token 和已签发的 Access Token 都会立刻失效吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`d2c58ade45315c165499e21d9a74ac122407b659295a9d19f84dea66467e3c3d`

### 完整回答



### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": false,
  "boundary_language_present": false,
  "boundary_check_passed": false
}
```

### 语义复核

待复核。

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。
