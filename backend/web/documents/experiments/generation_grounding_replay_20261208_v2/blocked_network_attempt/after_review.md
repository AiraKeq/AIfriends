# RAG 生成评测逐题记录

- 运行：`602d03ddd40d489d82e1e420a80e90c8:after`
- 模型：`deepseek-flash`；范围：`frozen_global_passages`
- 共 66 题，已复核 0 题。
- 耗时范围：单次最终回答模型调用；不含检索、工具决策、HTTP和语音。
- 方法：固定检索证据和问题，只切换生成规则；逐题ABBA/BAAB交错，各两次。前25题为已知回归题，8道新题及证据在本轮输出前冻结。这是有证据条件下的生成回放，未评估检索召回、追问、多轮状态或线上总体准确率。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1__r1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：6.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`4124cc866f026146caa903bc266085481feebb5196c74c409868d33f94946301`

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：7.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`a9b81e7bf572de2ec5e60ec4f7a26b8785a5068605e177d09d83e3ee62b742de`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`534fe32ad82e016daf05c10b0f9ce45127be9c08a6d4c21269fd1c44230f4e32`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`288c3207daa34daf727010e1bda8ae10753c80b3d33d95dbe75df7c5b13e3c37`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`cbc876876f7fc7fb526472950cd14f304bb8488f18174aea0f4dd2e1a1a7e596`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`fcda5a615bf178c476738a1ec0fef1ed21f8fde225f45e412f1652a28cf6c9d6`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`6f3405c36e8a20846230677bf58c96f5c4725b27ed0b422a7b4079eaef1d7aea`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`17c8f462bdc985b28b79ab00b24494e1e0769f5e8c78daba37c0c0e9c5c7bf80`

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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：4.8 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：6.0 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：5.4 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`7b83370540425729510482a0e9d16cf7942b43cb8e59a398c5ac1f5f277cd882`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`96af9d336f5a1a7f464978b727c6db1e7e78a99a7e276eed8fbeb079c902b21c`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`0d9720f8a3d3a8aecfbf6aa4fc72fbc1e389d2fa4ff5d5d2c1c4697bfdd4a0c9`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`94464ba14314094c60bce831f0ff0e4a34463c7bb607f57390ed44658abd70ce`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`029fb1fce344a6feb9057ee4a695406339a8d4c7a70ba8dab2fab208a8446641`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`2b69027a47965b3467fc4145367bc95c77e8b76f6243a07475c9cc991b73eb91`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`b16661a3690879682b9920e907d4d2c239fc00dbeb4ccbfe681a3aae2e205f8e`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：6.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`32a575d882a5282e91b4ab55962eb06db9ddda82be49a0186aec00f457f7fb53`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：6.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`fa55cb4038f2954624141b52dd3ee8387433a5b3ed04557b4d2f3447883791ed`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`d54f1403b29b14c00cfa0145638a6ec9f265626761d4d95b90ee4d4342376f40`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`491a6da40e36268b5d3e8c0dc942b6369735c525bfca51dc96dc318b4d49c23f`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`1c2e8598d609da5808bd1b037895de0ed4759afa01a12efb48c8a0b600cfebb1`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`dbffa1b7b0e9f12a0a904a27d9a79a956bd146c5fd8f4af6d0264a93b9d6a8ee`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`97ec42a4d7d7d6967d9f9c53408e56d0233e4c68085054ce14fcb4411a81043b`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`e8ea66f5d95491343a58e25d5f02e3be63233a7c16a8a9595de857d03670da4c`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`426980570dd24c6b43f6ffa087344e7772240133f8a5167faa517c46285c2278`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`239ac0f46feb5f358649cbaf8fb966c6fc4bd9f963b050aa84f9ae65b7f9b37b`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`5fe4f87e343e4d4a7cd5271bbd19da9fa3a29980f48b04cd2dbeaabed3da8d5f`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`f9abe25157a094941b3eec33db92f0728e7274cf95292bde66dedcd35274bd09`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`0c9ea6c166369d5613392e0ec23e9551e2dcc50b83a9db25e1f96d6ae906cb72`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`38e29eb3ad4f986799d37eedc934fe701bb5d8f7d1dba86ecc17bd9a0fde978c`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`d9bec5bf1990658c9a24fdca3785cf9883d21e0f4a670ad9b40cbae88e582c3f`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：3.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`d22c509a8776602f6fe3f022a29410a26a190dd70c0036691f2788ddb08ac390`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`e42a9375433f57fa6eea9ec340785252c97337cb76993b71bab104b79462153b`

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：5.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`a0876141460121be184ad361948e6b02322c42593d41ccedf30af4d16127ec47`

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：5.2 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`5b67957aec63bc9c1a42c2d5dc964771563c18250fb150ef86c95b94b24ad553`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`3de8c9d4c262b9846c399b5241fae4603fadc93563ee8443310e079822c295cc`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`331f275c6a3837200a349c0d438341af20b65f5bb038940d720815fef8aee3a1`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.6 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`b056ed8111592a600885d5b6999893a117f89dcac7334e2bc7b1806268dd4f44`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`858472a624d89b40c1bd277c6bfd36a89018e5337ee766e2701cf220fc3143e4`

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

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：11.6 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：7.4 ms；执行异常：`OpenAIConnectionError`。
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：7.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`6870f082e84f04218296ab9c9df5506819341ccaa38cce30bf116d4379b80d10`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：6.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`a50479338b53826abfe1f601bd45e7a0e5bc9da5e515e75cc068d20aa6f98d5e`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`f487211e00c96d390cc105713fac22b197dbd9b643aee3ead258f71a24099875`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`5c2aa9b9c89e42a5caf19ecd301cd28b805d84f26a91ce35a4b64f269509efcc`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.0 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`b910b991fab441338778f28a207366a20a4e578643ae672b82fdf2d8c6ce5dd1`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`d53d25178b96026bda4cbf3ac4a8dc38df5278a011f6f28c147b8e38e78d012e`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.9 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`2ad73f121b432525f6f1330cf315abe6edbfe0442fcaf394ecb535ec8155f683`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`25f6a163b7a7dfb163d5fd73dd59dc61b108180d8c0a38504e34537a6a86d118`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：4.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`45bab87f68302cce5afcb874bfa3f96eab6bb6c5a1a92ba34599ff5778c98cd0`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`e1d57b6f1ffa10cc634c5f41aac0cc20b85ffb101afa127998df9cc278be7d1f`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.4 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`7e62fe96254695e1ebb975917efcc36ce0d98278dc3e82f2afcaa0d9261d4c29`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：5.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`cfcc76fd6750517092a90bf7c0892225a3949b42fec746174af0cf5d7d813c04`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：3.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`f13b95d96087c14a077dcfeffb311c39a2119f692fb1f56853d29874608e57f5`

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：6.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`1219439a4a23cf950c835dcede35f65b03eae571a1c0ca9d373e002bc49e4561`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3.8 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`4a293a6be7dde9d13bdce6ed27483754728c54468703d1c40fa216f141e95d38`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.5 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`49fb48d24eb15440470758450d48094d7d7c820017391611699c07d78e2d2147`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`44eb923f5a8431143af2e09ea47bbc492c8e2e59faa051b824243c1cc681a34f`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：4.7 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`e5241e656aaab427c5addf623f7898223a09f2079ad3c27f8ba778d92c638b8b`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.3 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`ab7348e8d49fdb797ebe3bdcee6b8d18c5f6b8f53c2aa9e5bdc6899b3c00076b`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`d235b259026708dbab7dc0e8a31146aa7f1caa2116cfc246f9d98c905c0fb6c3`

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
- 证据 SHA256：`18de4f3a2a6e876461f95772faafc58d8493e17b99c451f59c375bd2167c61ed`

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：5.1 ms；执行异常：`OpenAIConnectionError`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`111755ec1f022d5cb24b43931bae52e11c6fba740afac4bb9c23fe8c25c63272`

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
