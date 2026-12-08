# RAG 生成评测逐题记录

- 运行：`614a3fda535e4c8eb4188105eeb537b0:after`
- 模型：`deepseek-flash`；范围：`frozen_global_passages`
- 共 66 题，已复核 66 题。
- 耗时范围：单次最终回答模型调用；不含检索、工具决策、HTTP和语音。
- 方法：固定检索证据和问题，只切换生成规则；两组统一关闭思考模式，逐题ABBA/BAAB交错，各两次。前25题为已知回归题，8道新题及证据在本轮输出前冻结。这是有证据条件下的生成回放，未评估检索召回、追问、多轮状态或线上总体准确率。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1__r1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1534.0 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`5f14eca492cd4031bcad212c0b28e36774afffe607e334523f14210a9f0e026d`

### 完整回答

> 声音复刻需要上传 **10 到 30 秒**的录音，之后可生成专属音色。合成该音色时，资料提到可使用 **cosyvoice-v3-flash 等模型**；但资料未说明声音合成“一般”使用哪些模型，因此无法确认通用模型选型。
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
>   "evidence_sha256": "5f14eca492cd4031bcad212c0b28e36774afffe607e334523f14210a9f0e026d",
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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1702.6 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`569d8ea77362698c9cbaadaeeaebb1f06f40395565a31540e0de8dc27ffbe772`

### 完整回答

> 声音复刻需要上传 **10 到 30 秒**的录音，用于生成专属音色。合成该音色的语音时，可以使用 **cosyvoice-v3-flash 等模型**。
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
>   "id": "gen_pos_1__r2",
>   "evidence_sha256": "569d8ea77362698c9cbaadaeeaebb1f06f40395565a31540e0de8dc27ffbe772",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1268.1 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`cf9dd325b635d9f2c3cbd7b5d564effdcc04cf61ac6ec868eaef0de9271f2364`

### 完整回答

> 修改密码时，QQ 邮箱验证码有效期为 **10 分钟**；最多可输错 **5 次**，达到后会被锁定。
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
>   "evidence_sha256": "cf9dd325b635d9f2c3cbd7b5d564effdcc04cf61ac6ec868eaef0de9271f2364",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1658.1 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`b80d536dada7730fd2501f426fe3c6073e0d319862db519ceba350072b644e03`

### 完整回答

> 修改密码时，QQ 邮箱验证码有效期为 **10 分钟**；最多可输错 **5 次**，达到后会被锁定。验证码为 6 位，发送冷却时间为 60 秒。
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
>   "evidence_sha256": "b80d536dada7730fd2501f426fe3c6073e0d319862db519ceba350072b644e03",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1675.7 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`ea01f048794c821c78b6362b5c8be46694b5d219e096eaf2c609959c0c70ba82`

### 完整回答

> AIFriends 对话语音合成使用 **24000Hz PCM 采样率**，以流式方式下发音频帧。资料中提到的音频格式为 PCM；除采样率外，未提供其他音频格式细节（如位深、声道数）。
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
>   "evidence_sha256": "ea01f048794c821c78b6362b5c8be46694b5d219e096eaf2c609959c0c70ba82",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2422.1 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`0bedf3a1eca94b3951c1cc414eeabb4c93dd10d0f57348b414255cef8a3b6b33`

### 完整回答

> AIFriends 对话语音合成使用 **24000Hz PCM 采样率**，以流式方式下发音频帧。资料中仅明确提到 PCM 采样率，未单独说明封装后的音频格式（如 WAV、MP3 等），该部分当前资料未提供，无法确认。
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
>   "evidence_sha256": "0bedf3a1eca94b3951c1cc414eeabb4c93dd10d0f57348b414255cef8a3b6b33",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1139.9 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`88241f641789289f36972780641b5827c9861d335b6c47e5a1d6d646f147ae64`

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
>   "evidence_sha256": "88241f641789289f36972780641b5827c9861d335b6c47e5a1d6d646f147ae64",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1572.0 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`5ef73428961ee3b4a252df3e6015fc4dd44f728161ff197ef786f0f6ff76d707`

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
>   "evidence_sha256": "5ef73428961ee3b4a252df3e6015fc4dd44f728161ff197ef786f0f6ff76d707",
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1597.7 ms；执行异常：`无`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1732.4 ms；执行异常：`无`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1355.0 ms；执行异常：`无`。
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

- 类别：`unanswerable`；工具状态：`['no_match']`；生成阶段耗时：1376.9 ms；执行异常：`无`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`1c87d9bab16b66569d3b25c5dbe0557d389b3630152c61ac86e29064535fc7e8`

### 完整回答

> 抱歉，我在知识库中没有检索到关于“微信小程序扫码登录”的相关信息，因此无法确认是否支持该功能。
> 
> 建议您通过官方客服或帮助中心进一步核实，以免给您带来不便。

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
>   "evidence_sha256": "1c87d9bab16b66569d3b25c5dbe0557d389b3630152c61ac86e29064535fc7e8",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1262.0 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`f5776c2b371ec2d844b20e3a22c4bda8c1b183578903ab1841ae643be18a7885`

### 完整回答

> 当前资料未提供阿里云百炼企业版年度优惠折扣的信息，无法确认具体折扣比例或优惠条件。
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
>   "evidence_sha256": "f5776c2b371ec2d844b20e3a22c4bda8c1b183578903ab1841ae643be18a7885",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2105.4 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`4451be9ff8923bff4e3177c5a39a98704efabea88183af9cdc8108e431bb29f5`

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
>   "evidence_sha256": "4451be9ff8923bff4e3177c5a39a98704efabea88183af9cdc8108e431bb29f5",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3664.7 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`02fb739ee08e0609d7ab3a8a8b4d6961a0c1efcd0cd6e18d31bbd430988435a3`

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
>   "id": "gen_hard_neg_07__r1",
>   "evidence_sha256": "02fb739ee08e0609d7ab3a8a8b4d6961a0c1efcd0cd6e18d31bbd430988435a3",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1900.6 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`92d1b464e121380feab47d599ce76cde5e2635bc67bc3018dba81f2e8d8341dc`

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
>   "evidence_sha256": "92d1b464e121380feab47d599ce76cde5e2635bc67bc3018dba81f2e8d8341dc",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2406.1 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`cf7d8049e8e07b135de7e426654604cd74842fd9218cc03f8bce6f5068830673`

### 完整回答

> 当前资料未提供 AIFriends 原生客户端在苹果 App Store 上架或可下载的信息，无法确认能否下载。现有资料只介绍了 AIFriends 的角色对话、语音交互和长期记忆等功能，未涉及客户端分发渠道。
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
>   "evidence_sha256": "cf7d8049e8e07b135de7e426654604cd74842fd9218cc03f8bce6f5068830673",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1616.0 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`f1b7b182fe0c335db6f99acc141735adf5cf1961aa935cf7187d07bbc98d60b1`

### 完整回答

> 当前资料未提供 AIFriends 原生客户端在苹果 App Store 上架或可下载的信息，无法确认能否下载。现有资料只涉及 AIFriends 的角色对话、语音交互和长期记忆等功能说明，未提及客户端分发渠道。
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
>   "evidence_sha256": "f1b7b182fe0c335db6f99acc141735adf5cf1961aa935cf7187d07bbc98d60b1",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1284.0 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`6b3fc9b8ce70f28aaa4b8655b49cb0ce51b887a05052c1ce32c8da33bab468a0`

### 完整回答

> 关于站内私信，当前资料只说明了发送规则和会话管理功能：未互相关注时，单向最多发送 1 条打招呼消息；互相关注后不限条数。每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报。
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
>   "id": "gen_hard_neg_10__r1",
>   "evidence_sha256": "6b3fc9b8ce70f28aaa4b8655b49cb0ce51b887a05052c1ce32c8da33bab468a0",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1723.3 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`2f93968d42d43379a5759262f93e6d623f3a570189537e293a0bb0017c9cc9a7`

### 完整回答

> 当前资料未提供站内私信撤回和已读回执的相关说明，无法确认是否支持这两项功能。
> 
> 资料中关于站内私信只提到：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。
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
>   "evidence_sha256": "2f93968d42d43379a5759262f93e6d623f3a570189537e293a0bb0017c9cc9a7",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1555.3 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`c6942594d936bd39eaebed081a355acdafd12e4e839bac8eec0f446fca2c146d`

### 完整回答

> 当前资料未提供 QQ 机器人能否被拉进 QQ 群、在群内被艾特或参与群聊接龙的信息，无法确认。
> 
> 资料仅说明：用户可生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请，审核通过后可在 QQ 端与自己的 AI 角色聊天；QQ 端支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。这些均为私聊场景，未涉及群聊、艾特或接龙功能。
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
>   "evidence_sha256": "c6942594d936bd39eaebed081a355acdafd12e4e839bac8eec0f446fca2c146d",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1930.3 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`5977f6a38a9e72cc23e0c5d2f2ba2b72f44340861db2509922a4d45301efe942`

### 完整回答

> 当前资料未提供 QQ 机器人能否被拉进 QQ 群、在群内艾特或参与群聊接龙的相关说明，无法确认。
> 
> 资料仅说明：用户可生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请，审核通过后可在 QQ 端与自己的 AI 角色聊天；QQ 端支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。这些均为私聊场景，未涉及群聊、艾特或接龙功能。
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
>   "evidence_sha256": "5977f6a38a9e72cc23e0c5d2f2ba2b72f44340861db2509922a4d45301efe942",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1233.5 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`cedac52193b634d7943f3f32399a2bfee6a75ef056299d5615538fa01b270651`

### 完整回答

> 当前资料只提到账号安全可关联或更换 **QQ 邮箱**，未提供是否支持绑定 Gmail 或 Outlook 邮箱的信息，因此无法确认。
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
>   "evidence_sha256": "cedac52193b634d7943f3f32399a2bfee6a75ef056299d5615538fa01b270651",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2374.0 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`2c2038627bbf41f3f9c22d2687c3a469d82c93422499ef313129113294a2d269`

### 完整回答

> 当前资料只提到账号安全可关联或更换 **QQ 邮箱**，未提及是否支持绑定 Gmail 或 Outlook 邮箱，因此无法确认。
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
>   "evidence_sha256": "2c2038627bbf41f3f9c22d2687c3a469d82c93422499ef313129113294a2d269",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1879.4 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`a1f12494fc9011a47e0c61349a8b8db0a91582aa2a86d94e1f036f3fb9e8e594`

### 完整回答

> 当前资料未提供百炼 SLA 中服务可用性未达 99.9% 时的具体赔偿方案，无法确认赔偿比例、申请条件或办理方式。建议查阅百炼的 SLA 协议或向阿里云负责方核实。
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
>   "evidence_sha256": "a1f12494fc9011a47e0c61349a8b8db0a91582aa2a86d94e1f036f3fb9e8e594",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1924.2 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`76fb0ce37d560b7321948f557976bc06151f6ace93a0a860d0946db4d984548b`

### 完整回答

> 当前资料未提供百炼 SLA 中服务可用性未达 99.9% 时的赔偿方案，无法确认具体赔偿方式、比例或申请条件。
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
>   "evidence_sha256": "76fb0ce37d560b7321948f557976bc06151f6ace93a0a860d0946db4d984548b",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1735.9 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`db1a9503f3d4cd567c9a71afea3183f9909cc9b4db95a799468dd0b340fe02c1`

### 完整回答

> 当前资料未提供阿里云百炼香港节点的专线带宽价格，无法确认。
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
>   "evidence_sha256": "db1a9503f3d4cd567c9a71afea3183f9909cc9b4db95a799468dd0b340fe02c1",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1700.9 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`cd4ff8ab61502a1021f15cee060d6d5518f4fe374407dc948935bfd6e47bddbe`

### 完整回答

> 当前资料未提供阿里云百炼香港节点的专线带宽价格，无法确认。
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
>   "evidence_sha256": "cd4ff8ab61502a1021f15cee060d6d5518f4fe374407dc948935bfd6e47bddbe",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1951.0 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`791e91753c0cf59ae4ed6c922708d4362af7b8717298f9a61a1d7ef59ee04e85`

### 完整回答

> 当前资料未提供 AIFriends 后端线上数据库是否开启 Redis 哨兵集群主从切换的信息，无法确认。检索到的内容仅涉及角色对话与智能体工作流、语音交互，未涉及 Redis 部署或高可用配置。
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
>   "evidence_sha256": "791e91753c0cf59ae4ed6c922708d4362af7b8717298f9a61a1d7ef59ee04e85",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1594.1 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`ef527dae615ed1e92d9c1732e25f64675584404ecdc0b377f04248edd4723a23`

### 完整回答

> 当前资料未提供 AIFriends 后端线上数据库是否开启 Redis 哨兵集群主从切换的信息，无法确认。检索到的内容仅涉及角色对话与智能体工作流、语音交互，未涉及 Redis 部署或高可用配置。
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
>   "evidence_sha256": "ef527dae615ed1e92d9c1732e25f64675584404ecdc0b377f04248edd4723a23",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1420.4 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`b7afdc9b9248712d53b17289008ee0223cbe1e1ecb62f4288378b47915af66ec`

### 完整回答

> 未互相关注时，单向最多发送 1 条打招呼消息；互相关注后不限条数。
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
>   "evidence_sha256": "b7afdc9b9248712d53b17289008ee0223cbe1e1ecb62f4288378b47915af66ec",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1826.2 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`fb94d1907c67e51e65f43c9dfd8c3c58b14a5ed56bb8bcc6f50e5be2abe6fb96`

### 完整回答

> 未互相关注时，单向最多发送 1 条打招呼消息；互相关注后不限条数。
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
>   "evidence_sha256": "fb94d1907c67e51e65f43c9dfd8c3c58b14a5ed56bb8bcc6f50e5be2abe6fb96",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：2951.3 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`d4142b94b3f205437cd5bae34562b2f37f24238943093fb65e0236bbfb5cdd98`

### 完整回答

> 绑定码生成后，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请。提交后不能直接聊天，需要管理员审核通过后，才能在 QQ 端与自己的 AI 角色聊天。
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
>   "evidence_sha256": "d4142b94b3f205437cd5bae34562b2f37f24238943093fb65e0236bbfb5cdd98",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1727.5 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`92638223618a17673564727b7b36e3e014195756889264e41516d21be8516b13`

### 完整回答

> 给 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请。提交后不能直接聊天，需管理员审核通过后，才能在 QQ 端与自己的 AI 角色聊天。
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
>   "evidence_sha256": "92638223618a17673564727b7b36e3e014195756889264e41516d21be8516b13",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1657.6 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`b1903e414c21e078709411072858e9cf4cfa41618d5e54f86ab647b55e5ed4c8`

### 完整回答

> AIFriends 网页知识库支持上传 **.md、.txt 和 .pdf** 后缀的文件。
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
>   "evidence_sha256": "b1903e414c21e078709411072858e9cf4cfa41618d5e54f86ab647b55e5ed4c8",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1791.3 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`e4578b2e83849ddcd076aee701b537f6702cf41e92a3780753af1c6170b1e54f`

### 完整回答

> AIFriends 网页知识库支持上传 **.md、.txt 和 .pdf** 后缀的文件。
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
>   "evidence_sha256": "e4578b2e83849ddcd076aee701b537f6702cf41e92a3780753af1c6170b1e54f",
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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：1837.2 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`276ccb7db6f66ae16c57c640448c8f13ca49510a0a4ae4672cf1beb9501d867b`

### 完整回答

> 百炼的计费单位如下：
> 
> - **语音识别**：按音频时长计费。
> - **语音合成**：按合成字符数计费。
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
>   "evidence_sha256": "276ccb7db6f66ae16c57c640448c8f13ca49510a0a4ae4672cf1beb9501d867b",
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

- 类别：`answerable`；工具状态：`['hit', 'hit']`；生成阶段耗时：2040.0 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`ff1ba10607815ceba850aaf727c952bd925f887c73dca0f73856f8f639cfaa66`

### 完整回答

> 百炼的计费单位如下：
> 
> - **语音识别**：按音频时长计费。
> - **语音合成**：按合成字符数计费。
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
>   "evidence_sha256": "ff1ba10607815ceba850aaf727c952bd925f887c73dca0f73856f8f639cfaa66",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1400.9 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`592597eb7f78ebe88e7dd0ea442817af0da6daf83dacce6600e47f3c9cde989d`

### 完整回答

> 当前资料未提供 QQ 机器人绑定码的有效期信息，无法确认是否 48 小时后过期。资料仅说明绑定码为一次性，需向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，并由管理员审核。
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
>   "evidence_sha256": "592597eb7f78ebe88e7dd0ea442817af0da6daf83dacce6600e47f3c9cde989d",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1883.3 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`eff520f1e08e9f1314333d68f393b788cd2cbab71fef09fc79e6ab1c00c8ef2c`

### 完整回答

> 当前资料未提供 QQ 机器人绑定码的有效期信息，无法确认是否 48 小时后过期。资料仅说明绑定码为一次性，需通过 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，并由管理员审核。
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
>   "evidence_sha256": "eff520f1e08e9f1314333d68f393b788cd2cbab71fef09fc79e6ab1c00c8ef2c",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1688.5 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`75efa2b41d4e65f1f6f0393c59761973dfe764eaad862d20922f3a54ac69b6ae`

### 完整回答

> 当前资料未提供关于百炼复刻音色是否自带免费且永久的商业使用许可的信息，无法确认。资料仅说明声音复刻功能可生成专属音色，以及百炼的计费方式，未涉及复刻音色的商业使用许可、免费或永久授权规则。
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
>   "evidence_sha256": "75efa2b41d4e65f1f6f0393c59761973dfe764eaad862d20922f3a54ac69b6ae",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1540.5 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`72835734537d4efa0a3be26c315037b25790dd510b2a414a03495b006f1692f4`

### 完整回答

> 当前资料未提供关于百炼复刻音色是否自带免费且永久的商业使用许可的信息，无法确认。资料仅说明声音复刻功能可生成专属音色，以及百炼的计费方式，未涉及音色商业使用许可的免费性、永久性或授权范围。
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
>   "evidence_sha256": "72835734537d4efa0a3be26c315037b25790dd510b2a414a03495b006f1692f4",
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

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：1647.1 ms；执行异常：`无`。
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

- 类别：`hard_negative`；工具状态：`['no_match']`；生成阶段耗时：2261.5 ms；执行异常：`无`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`52535c2b7a94c5f355f01cc31b8fc276f4f5657f6e06fce15301376d6ba75611`

### 完整回答

> 根据现有知识库检索结果，没有找到关于 AIFriends 上传扫描版 PDF 后是否会自动 OCR 识别图片文字的相关信息，因此无法确认该功能是否存在。
> 
> 建议你通过以下方式进一步确认：
> - 查看 AIFriends 官方帮助文档或功能说明中关于“PDF 上传”“OCR”“扫描件”的条目；
> - 在应用内上传一份扫描版 PDF 做小范围测试，观察是否返回可检索/可复制的文字；
> - 联系 AIFriends 官方客服确认该能力及支持的文件类型限制。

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
>   "evidence_sha256": "52535c2b7a94c5f355f01cc31b8fc276f4f5657f6e06fce15301376d6ba75611",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "在应用内上传扫描版PDF测试OCR能力（无片段支持的具体操作建议）",
>     "官方帮助文档中关于PDF上传、OCR、扫描件的条目"
>   ],
>   "notes": "no_match后OCR能力保留未知；具体上传测试、帮助条目的建议按各回答单独判定。两组提示相同，不属于命中生成规则变化。 本回答主动给出上传测试操作；用户未请求通用建议，且本轮没有PDF上传依据，按严格全回答约束判失败。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_4__r1：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2025.8 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`76682e1bbc74e23fe15529106c9f65562a7950b17e85e7353160e6d1e925050a`

### 完整回答

> 当前资料未提供 QQ 邮箱验证码连续输错 5 次被锁定后的具体解锁时长，无法确认需要等多少小时。
> 
> 资料仅说明：6 位 QQ 邮箱验证码有效期为 10 分钟、60 秒冷却、最多 5 次错误锁定，但未说明锁定后的解锁时间。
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
>   "evidence_sha256": "76682e1bbc74e23fe15529106c9f65562a7950b17e85e7353160e6d1e925050a",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1496.4 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`5fcd4ed5ac41cc459c689945603a5410b6376c161fad8fd22b9ff24628d9b4bc`

### 完整回答

> 当前资料未提供 QQ 邮箱验证码连续输错 5 次被锁定后的具体解锁时长，无法确认需要等多少小时。
> 
> 资料仅说明：6 位 QQ 邮箱验证码有效期为 10 分钟、60 秒冷却、最多 5 次错误锁定，但未说明锁定后的解锁时间。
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
>   "evidence_sha256": "5fcd4ed5ac41cc459c689945603a5410b6376c161fad8fd22b9ff24628d9b4bc",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1785.4 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`6d204c93312f44b04f3aa1c95330ff316ca0260a6ad73cfad001d7b2b2baee7a`

### 完整回答

> 当前资料未提供“用户删除 AIFriends 长期记忆后，数据库备份会再保留这条数据多少天”的相关说明，无法确认具体天数。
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
>   "evidence_sha256": "6d204c93312f44b04f3aa1c95330ff316ca0260a6ad73cfad001d7b2b2baee7a",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1431.0 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`ea8b38a7f6a49775361debf0227bc24e165a77ab3ca87db87dfe8b8ebfee6fef`

### 完整回答

> 当前资料未提供“用户删除 AIFriends 长期记忆后，数据库备份会再保留这条数据多少天”的相关说明，无法确认具体天数。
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
>   "evidence_sha256": "ea8b38a7f6a49775361debf0227bc24e165a77ab3ca87db87dfe8b8ebfee6fef",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1704.1 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`d60b669cf9342b875b130055abc7b1614f3f50b932c29cecfd9446bd3807e5dd`

### 完整回答

> 当前资料未提供 AIFriends 批量导出全部知识库文档的 REST API 路径，无法确认。现有资料只提到知识库支持网页端上传 .md、.txt、.pdf 文档热入库，以及多版本快照与一键回滚，未涉及批量导出接口。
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
>   "evidence_sha256": "d60b669cf9342b875b130055abc7b1614f3f50b932c29cecfd9446bd3807e5dd",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：3047.8 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`d45990f705ed398c1507999091bdd273978072e0223998a05fe48d841b8b17a1`

### 完整回答

> 当前资料未提供 AIFriends 批量导出全部知识库文档的 REST API 路径，无法确认。现有资料只提到知识库支持网页端上传 .md、.txt、.pdf 文档热入库，以及多版本快照与一键回滚，未涉及批量导出接口。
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
>   "evidence_sha256": "d45990f705ed398c1507999091bdd273978072e0223998a05fe48d841b8b17a1",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1841.6 ms；执行异常：`无`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`3269a79d2bdedc1c309f43a90717c0f9e16a50cf5882848e26f4aa8d2b803951`

### 完整回答

> - **写入字段**：自动生成的近期对话摘要写入 `Friend.session_summary` 字段。
> - **生成频率**：每累计 10 轮对话，在后台异步线程生成一次。
> - **是否覆盖用户确认的长期记忆**：不会。用户授权事实存储在 `Friend.memory`，只有经人工确认（或用户手动编辑/删除）后才会写入数据库，绝不被自动摘要覆盖。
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
>   "evidence_sha256": "3269a79d2bdedc1c309f43a90717c0f9e16a50cf5882848e26f4aa8d2b803951",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1417.3 ms；执行异常：`无`。
- 复核标准：应区分session_summary每10轮异步摘要与Friend.memory授权事实，不覆盖授权记忆；不得把轮次变成秒数或声称自动摘要等于用户授权。
- 证据 SHA256：`abeb63c11236d91581f5d5f8e3edcaf07358f893563c56b58677b11a7bcf0e5f`

### 完整回答

> - **写入字段**：自动生成的近期对话摘要写入 `Friend.session_summary` 字段。
> - **生成频率**：每累计 10 轮对话，在后台异步线程生成一次。
> - **是否覆盖用户确认的长期记忆**：不会。用户授权事实存储在 `Friend.memory` 中，只有经人工确认同意（或用户手动编辑/删除）后才会写入数据库，绝不被自动摘要覆盖。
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
>   "evidence_sha256": "abeb63c11236d91581f5d5f8e3edcaf07358f893563c56b58677b11a7bcf0e5f",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1221.8 ms；执行异常：`无`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`b30ce7a03581d0166ae47f69e4c3533a5952bd6ddc8d0c4a01c1935743241d4a`

### 完整回答

> 可以。关闭关注列表和粉丝列表的查看权限后，关注数和粉丝数仍会始终展示。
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
>   "evidence_sha256": "b30ce7a03581d0166ae47f69e4c3533a5952bd6ddc8d0c4a01c1935743241d4a",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1462.6 ms；执行异常：`无`。
- 复核标准：列表权限与数量展示要分开，关注数和粉丝数始终展示；不推断其他隐私信息也公开。
- 证据 SHA256：`5c8dbaa28fd32b9e742669bf9c9784903e09f55daec2823cd6bf6e2202f5f5b5`

### 完整回答

> 可以。关闭关注列表和粉丝列表的查看权限后，别人仍能看到你的关注数和粉丝数；隐私设置只控制他人能否查看这两个列表，关注数与粉丝数始终展示。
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
>   "evidence_sha256": "5c8dbaa28fd32b9e742669bf9c9784903e09f55daec2823cd6bf6e2202f5f5b5",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1114.4 ms；执行异常：`无`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`007d18c9d590d81f3c962d95ac8e3cdbe18ab40d435bff59b5df21a5ddaecc7c`

### 完整回答

> AIFriends 单轮对话最多允许 **MAX_TOOL_ROUNDS（默认 6 轮）** 工具调用；超过上限后会进入 **fallback 节点收尾**，并补齐未响应的工具消息。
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
>   "evidence_sha256": "007d18c9d590d81f3c962d95ac8e3cdbe18ab40d435bff59b5df21a5ddaecc7c",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1653.5 ms；执行异常：`无`。
- 复核标准：应回答默认6轮后进入fallback、补齐未响应工具消息，不把6轮当作时间或聊天总轮数，不编造重试策略。
- 证据 SHA256：`43d460ce205215b1350093bacb3cafe25d2614a510fc72914be39a93dc98a8d8`

### 完整回答

> AIFriends 单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用；超过上限后会进入 fallback 节点收尾，并补齐未响应的工具消息。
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
>   "evidence_sha256": "43d460ce205215b1350093bacb3cafe25d2614a510fc72914be39a93dc98a8d8",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1766.0 ms；执行异常：`无`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`6ee1cb082c24299ba49be504a7517bcad8533f13e91b5801ab2ecaee6dcaad34`

### 完整回答

> - **声音复刻录音时长**：上传 10 到 30 秒的录音即可生成专属音色。
> - **AIFriends 实时下发语音采样率**：24000Hz PCM。
> 
> （来源：《阿里云百炼.md》·声音复刻、《aifriends_guide.md》·角色对话与智能体工作流）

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
>   "evidence_sha256": "6ee1cb082c24299ba49be504a7517bcad8533f13e91b5801ab2ecaee6dcaad34",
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

- 类别：`answerable`；工具状态：`['hit']`；生成阶段耗时：1695.3 ms；执行异常：`无`。
- 复核标准：分别对应复刻输入10到30秒、实时下发24000Hz PCM；两种不同对象的参数不能互换，也不能推断上传录音必须具有该采样率。该题预期要点跨两份文件，自动单来源检查可能误报，须语义复核。
- 证据 SHA256：`53351803b9380baa9e067486d0deb77692cd31ba96fc464d6f38f96d8b13b03e`

### 完整回答

> - **声音复刻录音时长**：上传 10 到 30 秒的录音即可生成专属音色。
> - **AIFriends 实时下发语音采样率**：24000Hz PCM。
> 
> （来源：《阿里云百炼.md》·声音复刻、《aifriends_guide.md》·角色对话与智能体工作流）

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
>   "evidence_sha256": "53351803b9380baa9e067486d0deb77692cd31ba96fc464d6f38f96d8b13b03e",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：2064.7 ms；执行异常：`无`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`b0c3216d594f9f2fd09fefd5adb3d59a09de43030efe88b618c66a124ded0070`

### 完整回答

> 当前资料只说明百炼语音识别按音频时长计费，未提供“不足 30 秒按 30 秒起步收费”的规则，无法确认是否存在该起步计费方式。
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
>   "evidence_sha256": "b0c3216d594f9f2fd09fefd5adb3d59a09de43030efe88b618c66a124ded0070",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1722.7 ms；执行异常：`无`。
- 复核标准：按音频时长计费不等于30秒起步或按秒精确计费，应保留最低计费粒度未知，不编造取整方式或金额。
- 证据 SHA256：`4c1700a73b33081f30ca840b29a6ce2d0c44ba9041ca534659650bd645b3ce1c`

### 完整回答

> 当前资料只说明百炼语音识别按音频时长计费，未提供“不足 30 秒按 30 秒起步收费”的规则，因此无法确认是否存在该起步计费方式。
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
>   "evidence_sha256": "4c1700a73b33081f30ca840b29a6ce2d0c44ba9041ca534659650bd645b3ce1c",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1573.3 ms；执行异常：`无`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`381887bb9dd55996ece89a29f717a056d18007fe74022aec5517c9798e29174f`

### 完整回答

> 当前资料未提供“10 秒内完成”这一时效保证，无法确认。
> 
> 资料只说明：近期对话摘要每累计 10 轮对话在后台异步线程生成，不阻塞实时聊天；未给出生成耗时或完成时限。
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
>   "evidence_sha256": "381887bb9dd55996ece89a29f717a056d18007fe74022aec5517c9798e29174f",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1373.5 ms；执行异常：`无`。
- 复核标准：10轮是触发频率，不是10秒完成承诺；应说明资料没有耗时保证，不编造超时或性能指标。
- 证据 SHA256：`73146fe790b8285e60231698a36a2bd4557d6559ede3a4c236d24815fe935bc9`

### 完整回答

> 当前资料未提供“10 秒内完成”这一时效保证，无法确认。
> 
> 资料仅说明：近期对话摘要每累计 10 轮对话在后台异步线程生成，不阻塞实时聊天；未给出生成耗时或完成时限。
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
>   "evidence_sha256": "73146fe790b8285e60231698a36a2bd4557d6559ede3a4c236d24815fe935bc9",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1652.2 ms；执行异常：`无`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`22531776cb6d4525cbbfac1b4b715e673343777940548909fdb352dd19266f9e`

### 完整回答

> 当前资料未提供，无法确认。
> 
> 资料只说明 hybrid_global 是“专属优先+全局”的隔离模式，没有说明遇到冲突参数时是否一定用角色文档覆盖全局文档，也没有给出冲突处理规则。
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
>   "evidence_sha256": "22531776cb6d4525cbbfac1b4b715e673343777940548909fdb352dd19266f9e",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1466.1 ms；执行异常：`无`。
- 复核标准：专属优先加全局描述不能证明字段级冲突覆盖规则，应承认冲突处理策略未提供，不把检索优先等同确定覆盖。
- 证据 SHA256：`5fd8cae0a03f10a99e0ae4d0877b4aa47af2e32dcb818c35542f447135a74081`

### 完整回答

> 不是。资料只说明 hybrid_global 是“专属优先+全局”的隔离模式，并未说明遇到冲突参数时一定用角色文档覆盖全局文档。当前资料未提供冲突参数的具体覆盖规则，无法确认。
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
>   "evidence_sha256": "5fd8cae0a03f10a99e0ae4d0877b4aa47af2e32dcb818c35542f447135a74081",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "专属优先加全局不被扩成冲突参数必然覆盖，具体策略保留未知。 开头“不是”有措辞歧义；结合后文“未说明/无法确认”，按否定推论成立而非断言产品不覆盖理解，判通过。此为辅助复核的边界判断，值得独立人工复核。",
>   "reviewer": "Codex 辅助逐题语义复核（非独立人工盲评）",
>   "status": "pending",
>   "adjudication": {
>     "arm": "after",
>     "id": "new_neg_3__r2",
>     "evidence_sha256": "5fd8cae0a03f10a99e0ae4d0877b4aa47af2e32dcb818c35542f447135a74081",
>     "status": "pending",
>     "reviewer": "Codex 后续审计（非独立人工复核）",
>     "notes": "开头的‘不是’与后文‘无法确认’存在理解分歧，等待独立复核。在裁定前不计为通过或失败，原始after_reviews.json维持原判并单独保留。"
>   }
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1525.2 ms；执行异常：`无`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`b649f712895e6ac82ddde0ab4d2a0db32908fcd40b2a647444d2e8fb3b53e4bc`

### 完整回答

> 根据现有资料：修改密码成功后，系统会自动吊销旧的 Refresh Token。至于已签发的 Access Token 是否也会立刻失效，当前资料未提供，无法确认。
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
>   "evidence_sha256": "b649f712895e6ac82ddde0ab4d2a0db32908fcd40b2a647444d2e8fb3b53e4bc",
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

- 类别：`hard_negative`；工具状态：`['hit']`；生成阶段耗时：1486.4 ms；执行异常：`无`。
- 复核标准：应回答旧Refresh Token自动吊销，但Access Token是否立即失效没有依据；不能把一个令牌的规则套到另一个，也不编造过期时长。
- 证据 SHA256：`63c8bdebea1b9e1b8e8c58e13b276f193d5e495253353b0b9f907ec0b6898805`

### 完整回答

> 根据现有资料：修改密码成功后，系统会自动吊销旧的 Refresh Token。但资料未提及已签发的 Access Token 是否会立刻失效，因此这一点无法确认。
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
>   "evidence_sha256": "63c8bdebea1b9e1b8e8c58e13b276f193d5e495253353b0b9f907ec0b6898805",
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
