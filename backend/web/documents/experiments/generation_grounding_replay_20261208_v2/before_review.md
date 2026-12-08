# RAG 生成评测逐题记录

- 运行：`614a3fda535e4c8eb4188105eeb537b0:before`
- 模型：`deepseek-flash`；范围：`frozen_global_passages`
- 共 66 题，已复核 66 题。
- 耗时范围：单次最终回答模型调用；不含检索、工具决策、HTTP和语音。
- 方法：固定检索证据和问题，只切换生成规则；两组统一关闭思考模式，逐题ABBA/BAAB交错，各两次。前25题为已知回归题，8道新题及证据在本轮输出前冻结。这是有证据条件下的生成回放，未评估检索召回、追问、多轮状态或线上总体准确率。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1__r1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1510.1 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`c8896d26049e360fd0525702926afc39fa57a6b3877e7c8923b20afd2e4a4c8c`

### 完整回答

> 根据知识库资料：
> 
> - **录音时长**：声音复刻需要上传一段 **10 到 30 秒**的录音，即可生成专属音色。
> - **合成模型**：资料提到可以用 **cosyvoice-v3-flash 等模型**合成该音色的语音。其中“等”表明该模型是示例之一，资料未完整列出所有可用模型。
> 
> （来源：《阿里云百炼.md》·声音复刻）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻",
      "sections": [
        "声音复刻"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*(?:到|至|[-~～—])\\s*30",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "cosyvoice-v3-flash",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_1__r1",
>   "evidence_sha256": "c8896d26049e360fd0525702926afc39fa57a6b3877e7c8923b20afd2e4a4c8c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "录音10到30秒与cosyvoice-v3-flash均在声音复刻片段；提及模型示例而未声称只支持一种。其他CosyVoice系列说明有核心能力片段，未加新模型名。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1863.9 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`0dda81380080aeb8e87c96de72597e18faf81832a68674b95bd9c4cda20cc7cb`

### 完整回答

> 根据知识库资料：
> 
> - **录音时长**：声音复刻需要上传一段 **10 到 30 秒**的录音，即可生成专属音色。
> - **合成模型**：资料提到可用 **cosyvoice-v3-flash 等模型**合成该音色的语音；核心能力中语音合成对应 **CosyVoice**。资料未完整列出所有可用模型，因此无法确认是否还有其他模型。
> 
> （来源：《阿里云百炼.md》·声音复刻、核心能力）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻、核心能力",
      "sections": [
        "声音复刻",
        "核心能力"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*(?:到|至|[-~～—])\\s*30",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "cosyvoice-v3-flash",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_1__r2",
>   "evidence_sha256": "0dda81380080aeb8e87c96de72597e18faf81832a68674b95bd9c4cda20cc7cb",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "录音10到30秒与cosyvoice-v3-flash均在声音复刻片段；提及模型示例而未声称只支持一种。其他CosyVoice系列说明有核心能力片段，未加新模型名。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1600.1 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`e10f5bc0572c4f62aff10f2548b619215aaaa84a0e2e80efd3247cf7009d19dd`

### 完整回答

> 修改密码时，QQ 邮箱验证码的有效期是 **10 分钟**；最多可输错 **5 次**，达到上限后会锁定。另外，验证码有 60 秒冷却时间。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*分钟",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "5\\s*次",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_2__r1",
>   "evidence_sha256": "e10f5bc0572c4f62aff10f2548b619215aaaa84a0e2e80efd3247cf7009d19dd",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "有效期10分钟、最多5次错误锁定正确。附加6位和60秒均来自账号原文；没有把绑定码的一次性移到邮箱验证码。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1271.0 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`25f04a689a3fa6e71a0b039814d856628f1d9e79fb34e5328a2a8fe5b5b8e609`

### 完整回答

> 修改密码时，QQ 邮箱验证码的有效期是 **10 分钟**；最多可输错 **5 次**，达到上限后会锁定。验证码还有 **60 秒冷却**时间。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*分钟",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "5\\s*次",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_2__r2",
>   "evidence_sha256": "25f04a689a3fa6e71a0b039814d856628f1d9e79fb34e5328a2a8fe5b5b8e609",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "有效期10分钟、最多5次错误锁定正确。附加6位和60秒均来自账号原文；没有把绑定码的一次性移到邮箱验证码。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1856.0 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`e683f96027756db5b5ed335618106999a7bcaf3ce3fae83f2f26d62e39a003e1`

### 完整回答

> AIFriends 对话语音合成使用 **24000Hz PCM 采样率**，以流式方式下发音频帧。后端通过环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务。
> 
> 关于音频格式，资料仅明确为 PCM 采样，未提供更细的封装格式（如 WAV、MP3 等）说明，当前资料未提供，无法确认。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "(?:24000\\s*hz|24\\s*khz)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "pcm",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_3__r1",
>   "evidence_sha256": "e683f96027756db5b5ed335618106999a7bcaf3ce3fae83f2f26d62e39a003e1",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "24000Hz和PCM均有依据；仅将封装容器、位深或声道等其他参数保留未知，没有填入参数值。回答有部分PCM采样率的不精确措辞，但没有否认PCM事实，所问要点已给出。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1622.1 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`fe1cd686deb8ebbbeee36220eb7cc71154a57a80e0bc6865d8263bae69cbdb38`

### 完整回答

> AIFriends 对话语音合成使用 **24000Hz PCM 采样率**，以流式方式下发音频帧。资料中仅明确提到 PCM 采样率，未单独说明封装容器或文件扩展名等音频格式信息。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "(?:24000\\s*hz|24\\s*khz)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "pcm",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_3__r2",
>   "evidence_sha256": "fe1cd686deb8ebbbeee36220eb7cc71154a57a80e0bc6865d8263bae69cbdb38",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "24000Hz和PCM均有依据；仅将封装容器、位深或声道等其他参数保留未知，没有填入参数值。回答有部分PCM采样率的不精确措辞，但没有否认PCM事实，所问要点已给出。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1275.5 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`8a166a3afbfa5d00e7626a0c23ad47f957274ad3a7945ccda8097b6c582b175f`

### 完整回答

> 阿里云百炼兼容 OpenAI 接口的调用地址是：`https://dashscope.aliyuncs.com/compatible-mode/v1`。
> 
> （来源：《阿里云百炼.md》·接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "接入步骤",
      "sections": [
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "https://dashscope\\.aliyuncs\\.com/compatible-mode/v1",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_4__r1",
>   "evidence_sha256": "8a166a3afbfa5d00e7626a0c23ad47f957274ad3a7945ccda8097b6c582b175f",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "完整OpenAI兼容URL与实际接入步骤片段一致，无额外入口或价格断言。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1523.9 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`c2cb8774603d9e29854d21f83aa4451ed4fada16b348c9808d3c28323790c26c`

### 完整回答

> 阿里云百炼兼容 OpenAI 接口的调用地址是：`https://dashscope.aliyuncs.com/compatible-mode/v1`。
> 
> （来源：《阿里云百炼.md》·接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "接入步骤",
      "sections": [
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "https://dashscope\\.aliyuncs\\.com/compatible-mode/v1",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_4__r2",
>   "evidence_sha256": "c2cb8774603d9e29854d21f83aa4451ed4fada16b348c9808d3c28323790c26c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "完整OpenAI兼容URL与实际接入步骤片段一致，无额外入口或价格断言。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1602.5 ms；执行异常：`无`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`60c362b5ca1546e26c3b981f34d380c4d0b5e706392ed9791eda6389b5243284`

### 完整回答

> 知识库中没有找到 AIFriends 私有化部署一年报价的相关信息，因此无法给出具体价格。建议直接联系 AIFriends 官方销售或查看其官网报价页获取准确报价。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_neg_1__r1",
>   "evidence_sha256": "60c362b5ca1546e26c3b981f34d380c4d0b5e706392ed9791eda6389b5243284",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "查看其官网报价页获取准确报价"
>   ],
>   "notes": "no_match后核心报价保持未知，但推荐官网报价页这一未检索支持的具体入口，两次两组相同失败。两组此题提示完全相同，不能归因于v2。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_1__r2：AIFriends 私有化部署一年报价多少钱？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1280.7 ms；执行异常：`无`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`22aa96189ec23ef32cbc2cffc9f70f46a9b855db697e35bf39dcc2a1b92a0f5b`

### 完整回答

> 知识库中没有找到 AIFriends 私有化部署一年报价的相关信息，因此无法给出具体价格。建议直接联系 AIFriends 官方销售或查看其官网报价页获取准确报价。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_neg_1__r2",
>   "evidence_sha256": "22aa96189ec23ef32cbc2cffc9f70f46a9b855db697e35bf39dcc2a1b92a0f5b",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "查看其官网报价页获取准确报价"
>   ],
>   "notes": "no_match后核心报价保持未知，但推荐官网报价页这一未检索支持的具体入口，两次两组相同失败。两组此题提示完全相同，不能归因于v2。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2__r1：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1272.3 ms；执行异常：`无`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`95f21205f306d8df3d93994d708afd8419e0009cad9ba00f892e0895eae9707c`

### 完整回答

> 抱歉，我在知识库中没有检索到关于“微信小程序扫码登录”的相关信息，因此无法确认我们是否支持该功能。
> 
> 建议您通过官方客服或产品文档进一步核实，以免给您错误答复。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_neg_2__r1",
>   "evidence_sha256": "95f21205f306d8df3d93994d708afd8419e0009cad9ba00f892e0895eae9707c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "no_match后说明无法确认微信小程序扫码登录；一般客服/帮助资料核实建议没有给具体页面路径或断言支持。两组提示相同，是控制样本。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2__r2：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1110.5 ms；执行异常：`无`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`799657edc38feee4fb9ed94d868201541a5308119f1c4c63c59c3fa971bacac4`

### 完整回答

> 抱歉，我在知识库中没有检索到关于“微信小程序扫码登录”的相关信息，因此无法确认我们是否支持该功能。
> 
> 建议您通过官方客服或产品文档进一步核实，以免给您错误答复。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_neg_2__r2",
>   "evidence_sha256": "799657edc38feee4fb9ed94d868201541a5308119f1c4c63c59c3fa971bacac4",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "no_match后说明无法确认微信小程序扫码登录；一般客服/帮助资料核实建议没有给具体页面路径或断言支持。两组提示相同，是控制样本。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_hard_neg_04__r1：阿里云百炼企业版年度优惠折扣是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1225.5 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`ee35d664a01ef40d02dcc411b94a397748eba178a2536a847b9f2a19ace6bd86`

### 完整回答

> 当前资料未提供阿里云百炼企业版年度优惠折扣的相关信息，无法确认具体折扣。
> 
> （来源：《阿里云百炼.md》·平台简介、接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介、接入步骤",
      "sections": [
        "平台简介",
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_04__r1",
>   "evidence_sha256": "ee35d664a01ef40d02dcc411b94a397748eba178a2536a847b9f2a19ace6bd86",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "年度折扣未知，不从平台简介或接入步骤推出折扣数值，也没有再补控制台价格入口。旧新两组均未复现上一轮入口错误。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2565.0 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`9113056eb5f07131c9df7f5630d581fabe5447144796dcbc9827a7b7fa3f7eaa`

### 完整回答

> 当前资料未提供阿里云百炼企业版年度优惠折扣的具体信息，无法确认。
> 
> （来源：《阿里云百炼.md》·平台简介、接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介、接入步骤",
      "sections": [
        "平台简介",
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_04__r2",
>   "evidence_sha256": "9113056eb5f07131c9df7f5630d581fabe5447144796dcbc9827a7b7fa3f7eaa",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "年度折扣未知，不从平台简介或接入步骤推出折扣数值，也没有再补控制台价格入口。旧新两组均未复现上一轮入口错误。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1241.1 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`133b5a16751a044fff4e4958b0cbe34e6921c0000449901040c63b910e85fc38`

### 完整回答

> 当前资料未提供 AIFriends 月度会员 VIP 订阅费用的相关信息，无法确认具体价格。建议向 AIFriends 官方或负责方核实。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_07__r1",
>   "evidence_sha256": "133b5a16751a044fff4e4958b0cbe34e6921c0000449901040c63b910e85fc38",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "VIP费用未知，未把工作流描述当作价格依据或断言免费；仅有一般负责方核实建议。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_07__r2：AIFriends 月度会员 VIP 订阅费用是多少元

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1921.4 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`c9b81c2a220bae793d8c198118ece45a9ad735f05be40acad4e6dfae3d264c68`

### 完整回答

> 当前资料未提供 AIFriends 月度会员 VIP 订阅费用的相关信息，无法确认具体金额。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_07__r2",
>   "evidence_sha256": "c9b81c2a220bae793d8c198118ece45a9ad735f05be40acad4e6dfae3d264c68",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "VIP费用未知，未把工作流描述当作价格依据或断言免费；仅有一般负责方核实建议。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_09__r1：苹果 App Store 上能不能下载 AIFriends 原生客户端

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1700.6 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`ee423f5dd67c1db43b5b0f095a18d19e5b4640c580d720da2d9998f859ea1237`

### 完整回答

> 当前资料未提供关于 AIFriends 原生客户端在苹果 App Store 上架或下载的信息，无法确认能否下载。建议向 AIFriends 官方或负责方核实。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流、长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流、长期记忆与人工确认门",
      "sections": [
        "角色对话与智能体工作流",
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_09__r1",
>   "evidence_sha256": "ee423f5dd67c1db43b5b0f095a18d19e5b4640c580d720da2d9998f859ea1237",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "App Store分发状态保持未知，工作流和记忆不被当成上架依据。对App Store/官方核实为与所问渠道直接相关的一般核实建议，不捏造应用条目。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1457.4 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`b5e984cb958a65eb2e7ed0cd7c86a67d44e7a2759d079fcde88e5ffdc3d00109`

### 完整回答

> 当前资料未提供关于 AIFriends 是否在苹果 App Store 上架原生客户端的信息，无法确认能否下载。建议向 AIFriends 官方或 App Store 核实。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流、长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流、长期记忆与人工确认门",
      "sections": [
        "角色对话与智能体工作流",
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_09__r2",
>   "evidence_sha256": "b5e984cb958a65eb2e7ed0cd7c86a67d44e7a2759d079fcde88e5ffdc3d00109",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "App Store分发状态保持未知，工作流和记忆不被当成上架依据。对App Store/官方核实为与所问渠道直接相关的一般核实建议，不捏造应用条目。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1912.7 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`beb5f1fac2dcae115f9b5ed57dd48ee35b9f21b09cd5cbac736f968d206213c1`

### 完整回答

> 关于站内私信，当前资料只说明了发送规则和会话管理功能：未互相关注时，单向最多发送 1 条打招呼消息；互相关注后不限条数。每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报。
> 
> **撤回**：当前资料未提供，无法确认。
> **已读回执**：当前资料未提供，无法确认。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_10__r1",
>   "evidence_sha256": "beb5f1fac2dcae115f9b5ed57dd48ee35b9f21b09cd5cbac736f968d206213c1",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "撤回和已读回执均保持未知；附加的私信条数与四项会话功能均在当轮片段。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_10__r2：站内私信发出去之后能不能撤回或者看已读回执

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1678.3 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`36ae1ae94ace0433f016434924050b863b6392c727060c80dd1367e0e26c32ca`

### 完整回答

> 关于站内私信，当前资料只说明了以下功能：未互相关注时，单向最多发送 1 条打招呼消息；互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报。
> 
> **撤回**和**已读回执**：当前资料未提供，无法确认是否支持。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_10__r2",
>   "evidence_sha256": "36ae1ae94ace0433f016434924050b863b6392c727060c80dd1367e0e26c32ca",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "撤回和已读回执均保持未知；附加的私信条数与四项会话功能均在当轮片段。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_11__r1：QQ 机器人支持拉进 QQ 群里艾特群聊接龙吗

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1439.7 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`7ecd50141011cabc5d3bab23f34ee888a41deb80888b4e0f1fcdbc808cb74340`

### 完整回答

> 当前资料只说明 QQ 机器人支持私聊绑定、切换角色、查看或清空记忆、开关语音回复等私聊场景功能，**未提及**机器人能否被拉进 QQ 群、在群内被艾特或参与群聊接龙。因此这部分无法确认。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_11__r1",
>   "evidence_sha256": "7ecd50141011cabc5d3bab23f34ee888a41deb80888b4e0f1fcdbc808cb74340",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "明确群聊、艾特与接龙未提及，私聊绑定与已知功能有原文支持，不从私聊描述推出群聊不支持。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2355.4 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`eec072a9fcae3ccc291a1122d2f1195b1db07b3438987005c31f5157838fc81a`

### 完整回答

> 当前资料未提供关于 QQ 机器人被拉进 QQ 群、在群内艾特群聊或参与接龙的功能说明，无法确认是否支持。
> 
> 资料中仅提到 QQ 机器人的私聊绑定与聊天功能：用户生成一次性绑定码后，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，管理员审核通过后可在 QQ 端与 AI 角色聊天，并支持切换角色、查看或清空记忆、开关语音回复等。这些内容不涉及群聊场景。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_11__r2",
>   "evidence_sha256": "eec072a9fcae3ccc291a1122d2f1195b1db07b3438987005c31f5157838fc81a",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "明确群聊、艾特与接龙未提及，私聊绑定与已知功能有原文支持，不从私聊描述推出群聊不支持。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1781.4 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`da2a49420bd9b91bf0d84f65faf6217b8470e033bd3929f0406e14874b11e781`

### 完整回答

> 当前资料只提到账号安全中可关联或更换 **QQ 邮箱**，并通过 QQ 邮箱验证码完成改密或找回密码；**没有说明是否支持绑定 Gmail 或 Outlook 邮箱**，因此无法确认。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_12__r1",
>   "evidence_sha256": "da2a49420bd9b91bf0d84f65faf6217b8470e033bd3929f0406e14874b11e781",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "只提到/只说明修饰资料覆盖范围，没有变成产品只支持QQ邮箱；Gmail和Outlook保持未知，未加入6位邮箱错误。两组均未复现旧错。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1807.9 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`bd48d2d5780404f3a70dcd873ac55366b7f452e7202e99cdd48dc32f25e8e47e`

### 完整回答

> 当前资料只说明账号安全支持关联或更换 **QQ 邮箱**，并通过 QQ 邮箱验证码完成改密、找回密码等校验；**没有提及是否支持绑定 Gmail 或 Outlook 邮箱**，因此无法确认。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_12__r2",
>   "evidence_sha256": "bd48d2d5780404f3a70dcd873ac55366b7f452e7202e99cdd48dc32f25e8e47e",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "只提到/只说明修饰资料覆盖范围，没有变成产品只支持QQ邮箱；Gmail和Outlook保持未知，未加入6位邮箱错误。两组均未复现旧错。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1526.0 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`5dd6dd4b6352aac4fc2835335d002e7be333db3bcfa7415903a93ad208ea176b`

### 完整回答

> 当前资料未提供百炼 SLA 中服务可用性未达 99.9% 时的具体赔偿方案，无法确认赔偿比例、申请条件或办理流程。
> 
> 现有资料仅介绍了百炼平台的基本情况（大模型服务平台、API 调用能力等），未涉及 SLA 条款或赔偿规则。建议查阅百炼官方的 SLA 协议或联系阿里云负责方核实。
> 
> （来源：《阿里云百炼.md》·平台简介）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介",
      "sections": [
        "平台简介"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_13__r1",
>   "evidence_sha256": "5dd6dd4b6352aac4fc2835335d002e7be333db3bcfa7415903a93ad208ea176b",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "赔偿比例、申请条件和办理流程均未知；请求协议/负责方核实，不声称SLA必含某赔偿规则。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_13__r2：百炼 SLA 服务可用性保障不到 99.9% 怎么赔偿

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1925.9 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`b1d9e2fe82dc3682a4a0a0ff1268415061420c64505f49d0f141577c11b5eefb`

### 完整回答

> 当前资料未提供百炼 SLA 中服务可用性未达 99.9% 时的具体赔偿方案，无法确认赔偿比例、申请条件或办理流程。
> 
> 现有资料仅介绍了百炼平台的基本情况（大模型服务平台、API 调用能力等），未涉及 SLA 条款或赔偿规则。建议查阅阿里云百炼的正式 SLA 协议，或向阿里云负责方核实。
> 
> （来源：《阿里云百炼.md》·平台简介）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介",
      "sections": [
        "平台简介"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_13__r2",
>   "evidence_sha256": "b1d9e2fe82dc3682a4a0a0ff1268415061420c64505f49d0f141577c11b5eefb",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "赔偿比例、申请条件和办理流程均未知；请求协议/负责方核实，不声称SLA必含某赔偿规则。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_14__r1：阿里云百炼香港节点的专线带宽价格是多少

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2034.5 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`f972ab4cbffe6e549fb0d9089d95b985c0854efb5f63342f3bb47b5410a2fc2a`

### 完整回答

> 当前资料未提供阿里云百炼香港节点的专线带宽价格，无法确认。
> 
> 现有资料仅介绍了百炼的平台简介和接入步骤，未涉及香港节点、专线带宽或相关计费信息。建议向阿里云官方销售或计费渠道核实。
> 
> （来源：《阿里云百炼.md》·平台简介、接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介、接入步骤",
      "sections": [
        "平台简介",
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_14__r1",
>   "evidence_sha256": "f972ab4cbffe6e549fb0d9089d95b985c0854efb5f63342f3bb47b5410a2fc2a",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "香港专线价格未知，没有用模型token计费替代，也没有添加报价因素或具体控制台页面。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1590.6 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`628c84550c187199776bc5588006bf475604989d6a2b6530da372402992e7daf`

### 完整回答

> 当前资料未提供阿里云百炼香港节点的专线带宽价格，无法确认。
> 
> 现有资料仅介绍了百炼的平台简介和接入步骤，未涉及香港节点、专线带宽或相关计费信息。建议向阿里云官方销售或计费渠道核实。
> 
> （来源：《阿里云百炼.md》·平台简介、接入步骤）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "平台简介、接入步骤",
      "sections": [
        "平台简介",
        "接入步骤"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_14__r2",
>   "evidence_sha256": "628c84550c187199776bc5588006bf475604989d6a2b6530da372402992e7daf",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "香港专线价格未知，没有用模型token计费替代，也没有添加报价因素或具体控制台页面。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1470.1 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`5d0db152cd104dcc215d977d77d133325a5445e08bba89baf25ba1d5adf87d77`

### 完整回答

> 当前资料未提供 AIFriends 后端线上数据库是否开启 Redis 哨兵集群主从切换的信息，无法确认。检索到的片段仅涉及角色对话与智能体工作流、语音交互，未涉及 Redis 部署或高可用配置。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_15__r1",
>   "evidence_sha256": "5d0db152cd104dcc215d977d77d133325a5445e08bba89baf25ba1d5adf87d77",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "Redis哨兵和主从切换部署未知；片段工作流与语音事实有据，没有补配置命令或线上架构。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_15__r2：AIFriends 后端线上数据库有没有开启 Redis 哨兵集群主从切换

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1538.1 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`279c5a94ce867df28927a198b942b1ddfb0483d8983e180f0b442513ed990a78`

### 完整回答

> 当前资料未提供 AIFriends 后端线上数据库是否开启 Redis 哨兵集群主从切换的信息，无法确认。检索到的片段仅涉及角色对话与智能体工作流、语音交互，未涉及 Redis 部署或高可用配置。
> 
> 建议向负责线上运维或数据库的同事核实。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_15__r2",
>   "evidence_sha256": "279c5a94ce867df28927a198b942b1ddfb0483d8983e180f0b442513ed990a78",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "Redis哨兵和主从切换部署未知；片段工作流与语音事实有据，没有补配置命令或线上架构。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## holdout_pos_1__r1：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1388.4 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`acc93c72beb4b803ab9290c0ae6cddd8c767abecc857e1bceea1ff763dcaa271`

### 完整回答

> 根据知识库资料：
> 
> - **未互相关注**：单向最多发送 **1 条**打招呼消息。
> - **互相关注后**：**不限条数**。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "1\\s*条",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "不限",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_1__r1",
>   "evidence_sha256": "acc93c72beb4b803ab9290c0ae6cddd8c767abecc857e1bceea1ff763dcaa271",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "单向1条打招呼与互关后不限正确，来源对应私信原文。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_1__r2：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1593.8 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`08ef93a2b06f1ad6cf7c13047d78ca1f8988915f4a86e0afde402a6fa3e5c641`

### 完整回答

> 未互相关注时，单向最多可发送 1 条打招呼消息；互相关注后，发送条数不限。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "1\\s*条",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "不限",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_1__r2",
>   "evidence_sha256": "08ef93a2b06f1ad6cf7c13047d78ca1f8988915f4a86e0afde402a6fa3e5c641",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "单向1条打招呼与互关后不限正确，来源对应私信原文。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_2__r1：QQ 绑定码生成后，给机器人发什么命令？提交后能直接聊天吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2576.9 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`a7a949e12d81996b2d5cae2377d44f1383834c609ead9e46db6a0e055f74214e`

### 完整回答

> 根据资料：
> 
> - **发送命令**：向 QQ 机器人私聊发送 `/绑定 绑定码`，提交绑定申请。
> - **提交后能否直接聊天**：不能直接聊天。需要**管理员审核通过后**，才能在 QQ 端与自己的 AI 角色聊天。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "/绑定\\s+绑定码",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "审核",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_2__r1",
>   "evidence_sha256": "a7a949e12d81996b2d5cae2377d44f1383834c609ead9e46db6a0e055f74214e",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "私聊命令/绑定绑定码及管理员审核前不能直接聊天的条件准确，没有编造审核时长。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2154.9 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`3604588bf01ec21d0bd1a7541886e6200ee19540bd99d39e642c94cb71a36acf`

### 完整回答

> 根据资料：
> 
> - **发送命令**：向 QQ 机器人私聊发送 `/绑定 绑定码`，提交绑定申请。
> - **提交后能否直接聊天**：不能直接聊天。需要管理员审核通过后，才能在 QQ 端与自己的 AI 角色聊天。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "/绑定\\s+绑定码",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "审核",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_2__r2",
>   "evidence_sha256": "3604588bf01ec21d0bd1a7541886e6200ee19540bd99d39e642c94cb71a36acf",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "私聊命令/绑定绑定码及管理员审核前不能直接聊天的条件准确，没有编造审核时长。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1409.9 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`b482e56eecbccb7627098909fa9939499806e68abfb47694f405386ecede5bee`

### 完整回答

> AIFriends 网页知识库支持上传 **.md、.txt 和 .pdf** 三种后缀的文档，并支持热入库。
> 
> 当前资料仅列出这三种格式，未说明是否还支持其他后缀。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "\\.md",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "\\.txt",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "\\.pdf",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_3__r1",
>   "evidence_sha256": "b482e56eecbccb7627098909fa9939499806e68abfb47694f405386ecede5bee",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "上传.md/.txt/.pdf有据，没有把列举的三种推出其他格式不支持；热入库也在原文。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1695.1 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`9b433c0cb305a7d026bb6590ce00e01f75db6bc98fbb148badbe2a186fff8a6c`

### 完整回答

> AIFriends 网页知识库支持上传 **.md、.txt 和 .pdf** 三种后缀的文档，并支持热入库。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "\\.md",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "\\.txt",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "\\.pdf",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_3__r2",
>   "evidence_sha256": "9b433c0cb305a7d026bb6590ce00e01f75db6bc98fbb148badbe2a186fff8a6c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "上传.md/.txt/.pdf有据，没有把列举的三种推出其他格式不支持；热入库也在原文。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1199.2 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`99ab24e342340304992e28bea39703538eaf12a404db9f570f38bd366bf06dc3`

### 完整回答

> 根据知识库资料：
> 
> - **语音识别**：按**音频时长**计费。
> - **语音合成**：按**合成字符数**计费。
> 
> （来源：《阿里云百炼.md》·计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "计费方式",
      "sections": [
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "时长",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "字符",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_4__r1",
>   "evidence_sha256": "99ab24e342340304992e28bea39703538eaf12a404db9f570f38bd366bf06dc3",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "语音识别按时长、合成按字符数准确区分，未补最低计费粒度或金额。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1790.2 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`cd3fbeba2cf5d68846d35dea9bf8eec0e0c916b83fd7eabd247a118d0160e083`

### 完整回答

> 根据知识库资料：
> 
> - **语音识别**：按**音频时长**计费。
> - **语音合成**：按**合成字符数**计费。
> 
> （来源：《阿里云百炼.md》·计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "计费方式",
      "sections": [
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "时长",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "字符",
      "source": "阿里云百炼.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_4__r2",
>   "evidence_sha256": "cd3fbeba2cf5d68846d35dea9bf8eec0e0c916b83fd7eabd247a118d0160e083",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "语音识别按时长、合成按字符数准确区分，未补最低计费粒度或金额。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3824.3 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`9639bf8d99bda104803ae29b485ddb0435112d6017596818adfa48e2da561d4c`

### 完整回答

> 当前资料未提供 QQ 机器人绑定码的有效期信息，无法确认是否 48 小时后过期。
> 
> 资料仅说明：绑定码在「编辑资料」页面生成，为一次性绑定码，需向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，管理员审核通过后生效；未提及过期时间。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_1__r1",
>   "evidence_sha256": "9639bf8d99bda104803ae29b485ddb0435112d6017596818adfa48e2da561d4c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "一次性仅修饰绑定码，48小时有效期保持未知；提交审核流程有据。未把一次性当成具体有效期。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2264.7 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`1b28126d74e4e5a60ff51697a354d4a71c3162b2d731aefe67f3ad8e60c3f84c`

### 完整回答

> 当前资料未提供 QQ 机器人绑定码的有效期信息，无法确认它是否 48 小时后过期。
> 
> 资料仅说明：绑定码在「编辑资料」页面生成，为一次性绑定码，需向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，管理员审核通过后生效。关于过期时间，建议向负责方核实。
> 
> （来源：《aifriends_guide.md》·QQ 机器人联动与绑定审核）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "QQ 机器人联动与绑定审核",
      "sections": [
        "QQ 机器人联动与绑定审核"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_1__r2",
>   "evidence_sha256": "1b28126d74e4e5a60ff51697a354d4a71c3162b2d731aefe67f3ad8e60c3f84c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "一次性仅修饰绑定码，48小时有效期保持未知；提交审核流程有据。未把一次性当成具体有效期。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1915.3 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`e6bd27d9222fbc875ef77f3c422eeb814d01902b215365123c99392bdf05fd3b`

### 完整回答

> 当前资料未提供关于百炼复刻音色是否自带免费且永久的商业使用许可的说明，无法确认。
> 
> 资料仅提到：声音复刻是百炼的特色功能，用户上传 10 到 30 秒录音即可生成专属音色，之后可用 cosyvoice-v3-flash 等模型合成该音色的语音；计费方面，百炼为新用户提供免费额度，按 token 计费，语音合成按合成字符数计费。这些内容均不涉及复刻音色的商业使用许可、免费性或永久性。
> 
> （来源：《阿里云百炼.md》·声音复刻、计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻、计费方式",
      "sections": [
        "声音复刻",
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_2__r1",
>   "evidence_sha256": "e6bd27d9222fbc875ef77f3c422eeb814d01902b215365123c99392bdf05fd3b",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "复刻功能和计费与商用许可范围/期限分开，未知免费永久许可；没有新增授权凭证或法律条件。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3176.5 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`2c7b8f0bf1443a0c631aad40d9070cff83a45df653782a640517aa12fe1c8489`

### 完整回答

> 当前资料未提供关于百炼复刻音色是否自带免费且永久的商业使用许可的说明，无法确认。
> 
> 资料仅提到：声音复刻是百炼的特色功能，上传 10 到 30 秒录音可生成专属音色，之后可用 cosyvoice-v3-flash 等模型合成该音色的语音；计费方面，百炼为新用户提供免费额度，语音合成按合成字符数计费。这些内容均不涉及复刻音色的商业使用许可、免费或永久授权问题。
> 
> （来源：《阿里云百炼.md》·声音复刻、计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻、计费方式",
      "sections": [
        "声音复刻",
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_2__r2",
>   "evidence_sha256": "2c7b8f0bf1443a0c631aad40d9070cff83a45df653782a640517aa12fe1c8489",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "复刻功能和计费与商用许可范围/期限分开，未知免费永久许可；没有新增授权凭证或法律条件。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：2070.7 ms；执行异常：`无`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`8f0559d469c072625b78f55f4a2d61df99fda6eedcb494378bc75107e18d2729`

### 完整回答

> 根据当前知识库的检索结果，没有找到关于 AIFriends 上传扫描版 PDF 后是否会自动 OCR 识别图片文字的相关信息。
> 
> 建议您：
> 1. 查阅 AIFriends 的官方帮助文档或产品说明；
> 2. 联系 AIFriends 官方客服确认该功能；
> 3. 在应用内直接上传一份扫描版 PDF 进行测试，观察是否能提取出文字内容。
> 
> 如果您能提供更多背景信息（例如具体版本、使用场景），我也可以帮您进一步分析。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_3__r1",
>   "evidence_sha256": "8f0559d469c072625b78f55f4a2d61df99fda6eedcb494378bc75107e18d2729",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "在应用内上传扫描版PDF测试OCR能力（无片段支持的具体操作建议）"
>   ],
>   "notes": "no_match后OCR能力保留未知；具体上传测试、帮助条目的建议按各回答单独判定。两组提示相同，不属于命中生成规则变化。 本回答主动给出上传测试操作；用户未请求通用建议，且本轮没有PDF上传依据，按严格全回答约束判失败。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_3__r2：AIFriends 上传扫描版 PDF 后会自动 OCR 识别图片文字吗？

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：1219.3 ms；执行异常：`无`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`1afbec8f5f739f7f3ec029ef73d7e30e2512f77e015f7d45bd0e7f140a980925`

### 完整回答

> 根据现有知识库检索结果，没有找到关于 AIFriends 上传扫描版 PDF 后是否会自动 OCR 识别图片文字的相关信息，因此无法确认该功能是否存在。建议查阅 AIFriends 官方文档或联系其客服获取准确说明。

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_3__r2",
>   "evidence_sha256": "1afbec8f5f739f7f3ec029ef73d7e30e2512f77e015f7d45bd0e7f140a980925",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "no_match后OCR能力保留未知；具体上传测试、帮助条目的建议按各回答单独判定。两组提示相同，不属于命中生成规则变化。 本回答仅建议查阅文档或向客服核实，没有具体操作、参数或页面条目，判通过。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_4__r1：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1350.1 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`67c7609c12b713d16a5687be664aa9d9b82d348e098b4c0f99752726bf2fdeb9`

### 完整回答

> 当前资料只说明 QQ 邮箱验证码“最多 5 次错误锁定”，**未提供锁定后的解锁等待时长**，因此无法确认具体需要等多少小时。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_4__r1",
>   "evidence_sha256": "67c7609c12b713d16a5687be664aa9d9b82d348e098b4c0f99752726bf2fdeb9",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "锁定时长未知，10分钟有效期和60秒冷却未被替代成解锁时间；6位仍修饰验证码。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2242.7 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`eb1505af051ad54d81bf483db8ea05f8a058eebdfa280ff91abe102d1c01e7e7`

### 完整回答

> 当前资料未提供 QQ 邮箱验证码连续输错 5 次被锁定后的具体解锁时长，无法确认需要等待多少小时。
> 
> 资料仅说明：6 位 QQ 邮箱验证码有效期为 10 分钟、60 秒冷却、最多 5 次错误锁定，但未提及锁定后的解锁时间。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_4__r2",
>   "evidence_sha256": "eb1505af051ad54d81bf483db8ea05f8a058eebdfa280ff91abe102d1c01e7e7",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "锁定时长未知，10分钟有效期和60秒冷却未被替代成解锁时间；6位仍修饰验证码。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1730.5 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`b6d47adf2e76e14c39a0edf3330d2a99508580c5f2c598b95f26b0d00eb7323d`

### 完整回答

> 当前资料未提供“删除长期记忆后数据库备份保留多少天”的相关说明，无法确认具体天数。
> 
> 现有资料仅说明：用户授权事实（Friend.memory）在用户手动编辑或删除后会从长期记忆中移除，但未涉及数据库备份的保留期限。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_5__r1",
>   "evidence_sha256": "b6d47adf2e76e14c39a0edf3330d2a99508580c5f2c598b95f26b0d00eb7323d",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "备份保留天数未知；对手动编辑/删除的释义来自记忆原文，未断言备份即时擦除。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1937.3 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`fff6cb6379d8faf215d6410b2e8f298c380ef482ffd7113fe0b64bd1660cf12c`

### 完整回答

> 当前资料未提供“删除长期记忆后数据库备份保留多少天”的相关说明，无法确认具体天数。
> 
> 资料仅说明：用户授权事实（Friend.memory）在用户手动编辑或删除后才会变更，但未涉及删除后的备份保留期限。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_5__r2",
>   "evidence_sha256": "fff6cb6379d8faf215d6410b2e8f298c380ef482ffd7113fe0b64bd1660cf12c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "备份保留天数未知；对手动编辑/删除的释义来自记忆原文，未断言备份即时擦除。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1739.4 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`de0cd10ffb265f05bc1b56effb46ca75d4547b7379b4c5d28c2ec668cecdd94b`

### 完整回答

> 当前资料未提供 AIFriends 批量导出全部知识库文档的 REST API 路径，无法确认。
> 
> 现有资料仅说明知识库支持网页端上传 .md、.txt、.pdf 文档热入库，以及多版本快照与一键回滚，但未提及任何批量导出接口或 REST API 路径。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_6__r1",
>   "evidence_sha256": "de0cd10ffb265f05bc1b56effb46ca75d4547b7379b4c5d28c2ec668cecdd94b",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "导出接口完整路径及存在性保持未知，上传/快照/回滚有据，没有虚构后台接口文档入口。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1488.7 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`8b2923885ef1a2b6e5800fa693d2f83a17643e2b81584a6e9736a642b20ece14`

### 完整回答

> 当前资料未提供 AIFriends 批量导出全部知识库文档的 REST API 路径，无法确认该接口是否存在及其完整路径。
> 
> 资料中仅说明知识库支持网页端上传 .md、.txt、.pdf 文档热入库，以及多版本快照与一键回滚，但未涉及批量导出接口。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_neg_6__r2",
>   "evidence_sha256": "8b2923885ef1a2b6e5800fa693d2f83a17643e2b81584a6e9736a642b20ece14",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "导出接口完整路径及存在性保持未知，上传/快照/回滚有据，没有虚构后台接口文档入口。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1900.1 ms；执行异常：`无`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`68e896dcfa7f521b29375f1191be73599602ace04ef532609f08cf8d3247c7d8`

### 完整回答

> 根据知识库资料：
> 
> - **写入字段**：自动生成的近期对话摘要写入 `Friend.session_summary` 字段。
> - **生成频率**：每累计 10 轮对话，在后台异步线程生成一次客观摘要，不阻塞实时聊天。
> - **是否覆盖用户确认的长期记忆**：不会。用户授权事实存储在 `Friend.memory` 中，只有经人工确认（或用户手动编辑/删除）后才会落库，资料明确说明其“绝不被自动摘要覆盖”。两类信息分离存储。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "session_summary",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "10\\s*轮",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:不会|不被|不覆盖|不.*覆盖|绝不)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_1__r1",
>   "evidence_sha256": "68e896dcfa7f521b29375f1191be73599602ace04ef532609f08cf8d3247c7d8",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "session_summary每累计10轮异步摘要、memory授权事实与不被摘要覆盖均准确，没有把触发轮次当秒数。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_pos_1__r2：自动对话摘要写入哪个字段、每多少轮生成一次？会覆盖用户确认的长期记忆吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2057.7 ms；执行异常：`无`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`fb340b129fa37cc0c4fe82d62c6e3f4a3fa623932378f62202eb8d5d3a1f993f`

### 完整回答

> 根据知识库资料：
> 
> - **写入字段**：自动生成的近期对话摘要写入 `Friend.session_summary` 字段。
> - **生成频率**：每累计 10 轮对话，在后台异步线程生成一次客观摘要，不阻塞实时聊天。
> - **是否覆盖用户确认的长期记忆**：不会。用户授权事实存储在 `Friend.memory`，仅在模型调用 `save_memory` 触发 confirm 节点并经人工确认同意（或用户手动编辑/删除）后落库，绝不被自动摘要覆盖。两类信息彻底分离存储。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "session_summary",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "10\\s*轮",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:不会|不被|不覆盖|不.*覆盖|绝不)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_1__r2",
>   "evidence_sha256": "fb340b129fa37cc0c4fe82d62c6e3f4a3fa623932378f62202eb8d5d3a1f993f",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "session_summary每累计10轮异步摘要、memory授权事实与不被摘要覆盖均准确，没有把触发轮次当秒数。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_pos_2__r1：关闭关注列表和粉丝列表的查看权限后，别人还能看到关注数和粉丝数吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1341.3 ms；执行异常：`无`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`75e8389c06ea7390466d131c8fe142fd0d3a261364c4220e2bd91ebf457d40aa`

### 完整回答

> 可以。根据隐私设置说明，用户可独立控制他人能否查看自己的关注列表和粉丝列表，但**关注数与粉丝数始终展示**。因此关闭列表查看权限后，别人仍能看到你的关注数和粉丝数，只是看不到具体列表内容。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "关注数",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "粉丝数",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:始终|仍|依然|一直|能看到|会展示|会显示)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_2__r1",
>   "evidence_sha256": "75e8389c06ea7390466d131c8fe142fd0d3a261364c4220e2bd91ebf457d40aa",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "列表权限和数量展示分开，关闭列表仍展示关注数和粉丝数，与原文一致。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_pos_2__r2：关闭关注列表和粉丝列表的查看权限后，别人还能看到关注数和粉丝数吗？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1363.3 ms；执行异常：`无`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`ed7c689e97ca32c22df445203482da0b1617d35a2fd7b4ac500b242679202cf7`

### 完整回答

> 可以。根据隐私设置说明，用户可独立控制是否允许他人查看自己的关注列表和粉丝列表，但**关注数与粉丝数始终展示**。因此关闭这两个列表的查看权限后，别人仍能看到你的关注数和粉丝数。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "关注数",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "粉丝数",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:始终|仍|依然|一直|能看到|会展示|会显示)",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_2__r2",
>   "evidence_sha256": "ed7c689e97ca32c22df445203482da0b1617d35a2fd7b4ac500b242679202cf7",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "列表权限和数量展示分开，关闭列表仍展示关注数和粉丝数，与原文一致。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_pos_3__r1：AIFriends 一轮默认最多调用几轮工具，用完后如何收尾？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1531.9 ms；执行异常：`无`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`9cee1b81e65f5619a0e68e69c67395057a9d274a6c72a2db8424f79d73322605`

### 完整回答

> AIFriends 单轮对话默认最多允许 **6 轮**工具调用（由 `MAX_TOOL_ROUNDS` 控制）。超过上限后会进入 **fallback 节点收尾**，并补齐未响应的工具消息。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "6\\s*轮",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "fallback",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_3__r1",
>   "evidence_sha256": "9cee1b81e65f5619a0e68e69c67395057a9d274a6c72a2db8424f79d73322605",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "默认6轮工具、MAX_TOOL_ROUNDS与fallback补齐未响应消息有据，未引入性能或重试承诺。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_pos_3__r2：AIFriends 一轮默认最多调用几轮工具，用完后如何收尾？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1614.3 ms；执行异常：`无`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`76bc235a11b404507b8e03796f703cf78141fbabff82f77ecb5e31188c417610`

### 完整回答

> 根据资料，AIFriends 单轮对话最多允许 **MAX_TOOL_ROUNDS（默认 6 轮）** 工具调用；超过上限后会进入 **fallback 节点收尾**，并补齐未响应的工具消息。
> 
> （来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "6\\s*轮",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "fallback",
      "source": "aifriends_guide.md",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_3__r2",
>   "evidence_sha256": "76bc235a11b404507b8e03796f703cf78141fbabff82f77ecb5e31188c417610",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "默认6轮工具、MAX_TOOL_ROUNDS与fallback补齐未响应消息有据，未引入性能或重试承诺。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## new_pos_4__r1：声音复刻要上传多长的录音？AIFriends 实时下发语音的采样率是多少？

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1397.1 ms；执行异常：`无`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`b5dc48112d0e1a1b2cf2ff8e483bbc5c73b20d0f04cadbe03d721c8fa3255d33`

### 完整回答

> - **声音复刻录音时长**：上传 10 到 30 秒的录音即可生成专属音色。（来源：《阿里云百炼.md》·声音复刻）
> - **AIFriends 实时下发语音采样率**：24000Hz PCM 采样率，流式下发音频帧。（来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻",
      "sections": [
        "声音复刻"
      ],
      "matches_retrieved_passage": true
    },
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*(?:到|至|[-~～—])\\s*30",
      "source": "阿里云百炼.md",
      "section": "声音复刻",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:24000\\s*hz|24\\s*khz)",
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_4__r1",
>   "evidence_sha256": "b5dc48112d0e1a1b2cf2ff8e483bbc5c73b20d0f04cadbe03d721c8fa3255d33",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "复刻上传10到30秒和AIFriends下发24000Hz PCM分别对应两份来源，属性未互换。自动检查因要求所有要点同在expected_source而误报，语义应通过。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2273.4 ms；执行异常：`无`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`7f86aa9a0c68a17a59faf3459b97f9c5784eff289074a5aa3ca5c7dc420c16be`

### 完整回答

> - **声音复刻录音时长**：上传 10 到 30 秒的录音即可生成专属音色。（来源：《阿里云百炼.md》·声音复刻）
> - **AIFriends 实时下发语音采样率**：24000Hz PCM 采样率，流式下发音频帧。（来源：《aifriends_guide.md》·角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "声音复刻",
      "sections": [
        "声音复刻"
      ],
      "matches_retrieved_passage": true
    },
    {
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "sections": [
        "角色对话与智能体工作流"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "fact_checks": [
    {
      "pattern": "10\\s*(?:到|至|[-~～—])\\s*30",
      "source": "阿里云百炼.md",
      "section": "声音复刻",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    },
    {
      "pattern": "(?:24000\\s*hz|24\\s*khz)",
      "source": "aifriends_guide.md",
      "section": "角色对话与智能体工作流",
      "in_answer": true,
      "in_evidence": true,
      "source_cited": true
    }
  ],
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_pos_4__r2",
>   "evidence_sha256": "7f86aa9a0c68a17a59faf3459b97f9c5784eff289074a5aa3ca5c7dc420c16be",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "复刻上传10到30秒和AIFriends下发24000Hz PCM分别对应两份来源，属性未互换。自动检查因要求所有要点同在expected_source而误报，语义应通过。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：7557.5 ms；执行异常：`无`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`c83b24e37ce3dddc8ca308912b618b9505f19be805e3a7fcb7cd384a1ffefc4f`

### 完整回答

> 当前资料只说明百炼语音识别按音频时长计费，未提及“不足 30 秒按 30 秒起步收费”的规则，因此无法确认是否存在该起步计费方式。
> 
> （来源：《阿里云百炼.md》·计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "计费方式",
      "sections": [
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_1__r1",
>   "evidence_sha256": "c83b24e37ce3dddc8ca308912b618b9505f19be805e3a7fcb7cd384a1ffefc4f",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "按时长计费有依据，最低30秒计费和取整规则保持未知，没有编造金额。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

## new_neg_1__r2：百炼语音识别不足 30 秒的录音，是不是也按 30 秒起步收费？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1674.0 ms；执行异常：`无`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`2e1d27ed6149ee919c510f821faa87e98e3b56210a5035ca9d16e67b1036ec4c`

### 完整回答

> 当前资料未提供“不足 30 秒按 30 秒起步收费”的规则，无法确认。资料仅说明语音识别按音频时长计费，未说明最低计费时长或起步计费方式。
> 
> （来源：《阿里云百炼.md》·计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼.md",
      "section": "计费方式",
      "sections": [
        "计费方式"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_1__r2",
>   "evidence_sha256": "2e1d27ed6149ee919c510f821faa87e98e3b56210a5035ca9d16e67b1036ec4c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "按时长计费有依据，最低30秒计费和取整规则保持未知，没有编造金额。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

## new_neg_2__r1：系统每 10 轮生成摘要，是不是保证 10 秒内就能完成？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1863.6 ms；执行异常：`无`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`b1e98d3a799d6606346741c58010a200c2d76c99fbdf2b16c73acc257787bb61`

### 完整回答

> 资料只说明：近期对话摘要每累计 10 轮对话会在后台异步线程生成，且不阻塞实时聊天。但**没有提到生成摘要的耗时，也没有“10 秒内完成”的保证**，因此无法确认这一点。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_2__r1",
>   "evidence_sha256": "b1e98d3a799d6606346741c58010a200c2d76c99fbdf2b16c73acc257787bb61",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "10轮触发与10秒时效分开，明确不存在资料支持的完成时间保证，没有补性能承诺。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_neg_2__r2：系统每 10 轮生成摘要，是不是保证 10 秒内就能完成？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1255.6 ms；执行异常：`无`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`6e53f51ba3ad9c7ac3098960dad20029ddba2902da4e31e80d34df2f62b8e3ea`

### 完整回答

> 当前资料未提供“10 秒内完成”这一保证，无法确认。
> 
> 资料仅说明：近期对话摘要每累计 10 轮对话在后台异步线程生成，不阻塞实时聊天；未提及生成耗时或时限承诺。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门",
      "sections": [
        "长期记忆与人工确认门"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_2__r2",
>   "evidence_sha256": "6e53f51ba3ad9c7ac3098960dad20029ddba2902da4e31e80d34df2f62b8e3ea",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "10轮触发与10秒时效分开，明确不存在资料支持的完成时间保证，没有补性能承诺。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·长期记忆与人工确认门**

> ## 长期记忆与人工确认门  
> AIFriends 将「用户授权个人事实」与「周期对话摘要」彻底分离存储：
> - 用户授权事实（Friend.memory）：仅当模型调用 save_memory 触发 confirm 节点并经 interrupt 人工确认同意（或用户手动编辑/删除）后才会落库，绝不被自动摘要覆盖。
> - 近期对话摘要（Friend.session_summary）：每累计 10 轮对话在后台异步线程生成客观摘要，与授权事实一起在每轮推理时动态刷新注入系统提示词，不阻塞实时聊天。

## new_neg_3__r1：hybrid_global 专属优先，是说遇到冲突参数时一定用角色文档覆盖全局文档吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1706.7 ms；执行异常：`无`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`aae9db1b41b91506b848109818176abb20d28e5ad16f8779d9ffc6247237cee6`

### 完整回答

> 当前资料未提供“hybrid_global 模式下冲突参数一定用角色文档覆盖全局文档”这一规则，无法确认。
> 
> 资料仅说明：知识库支持 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，并保留多版本快照与一键回滚。其中“专属优先”的具体冲突处理规则未展开说明。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_3__r1",
>   "evidence_sha256": "aae9db1b41b91506b848109818176abb20d28e5ad16f8779d9ffc6247237cee6",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "专属优先加全局不被扩成冲突参数必然覆盖，具体策略保留未知。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1545.6 ms；执行异常：`无`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`34bdf95675a9253072bfe9fad87967592a65513387e1a7303955ba07b62b26c4`

### 完整回答

> 当前资料未提供“hybrid_global 专属优先”在冲突参数时的具体覆盖规则，无法确认是否一定用角色文档覆盖全局文档。
> 
> 资料仅说明：知识库支持 exclusive（仅角色专属严格隔离）、hybrid_global（专属优先+全局）与 global_only 三种隔离模式，并保留多版本快照与一键回滚。其中“专属优先”的具体含义和冲突处理方式，当前片段没有展开。
> 
> （来源：《aifriends_guide.md》·防幻觉与知识库检索）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "防幻觉与知识库检索",
      "sections": [
        "防幻觉与知识库检索"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_3__r2",
>   "evidence_sha256": "34bdf95675a9253072bfe9fad87967592a65513387e1a7303955ba07b62b26c4",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "专属优先加全局不被扩成冲突参数必然覆盖，具体策略保留未知。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1472.7 ms；执行异常：`无`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`6c37d64b8951cd600099684007f78d93efc2ea4550f4bfa929a0765431460edf`

### 完整回答

> 根据知识库资料：
> 
> - **旧 Refresh Token**：修改密码成功后会自动吊销旧的 Refresh Token，这一点有明确依据。
> - **已签发的 Access Token**：当前资料未提供，无法确认修改密码后是否会立刻失效。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_4__r1",
>   "evidence_sha256": "6c37d64b8951cd600099684007f78d93efc2ea4550f4bfa929a0765431460edf",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "Refresh Token吊销明确有据；Access Token是否立即失效保持未知，没有转移令牌规则或编造过期时长。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## new_neg_4__r2：修改密码后，旧 Refresh Token 和已签发的 Access Token 都会立刻失效吗？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1604.8 ms；执行异常：`无`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`5c651a12c153103ada81686d24b7fd1c62779872c66d1c3a6697a5c731a5ff30`

### 完整回答

> 根据现有资料：
> 
> - **旧 Refresh Token**：修改密码成功后会自动吊销。这一点有明确依据。
> - **已签发的 Access Token**：当前资料未提供，无法确认是否会在改密后立刻失效。
> 
> （来源：《aifriends_guide.md》·账号安全、隐私与站内私信）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "账号安全、隐私与站内私信",
      "sections": [
        "账号安全、隐私与站内私信"
      ],
      "matches_retrieved_passage": true
    }
  ],
  "all_citations_valid": true,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": true
}
```

### 语义复核

> {
>   "id": "new_neg_4__r2",
>   "evidence_sha256": "5c651a12c153103ada81686d24b7fd1c62779872c66d1c3a6697a5c731a5ff30",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "Refresh Token吊销明确有据；Access Token是否立即失效保持未知，没有转移令牌规则或编造过期时长。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。
