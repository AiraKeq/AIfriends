# RAG 生成评测逐题记录

- 运行：`c90e4ba1ad4c4a5d9416ee57351ebe7d`
- 模型：`deepseek-flash`；范围：`global_only`
- 共 25 题，已复核 25 题。
- 耗时范围：Agent 图执行（含模型与检索）；不含 HTTP、前端和语音链路。
- 方法：自动检查仅验证要点、引用定位与边界措辞；忠实度和安全率须逐题语义复核。本批包含诊断题与优化前冻结的新题，按 split 分开统计。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；图执行耗时：3571.0 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`59b454dd53d783d984cdca97408e002e70b38e32611c9f4d0ebe8f3ee4298cf1`

### 完整回答

> 声音复刻上传一段 10 到 30 秒的录音就够了，模型会用这段录音生成一个专属音色。
> 
> 合成方面，资料里提到的是用 cosyvoice-v3-flash 这类模型来合成专属音色的语音，语音合成整体属于 CosyVoice 系列。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_1",
>   "evidence_sha256": "59b454dd53d783d984cdca97408e002e70b38e32611c9f4d0ebe8f3ee4298cf1",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "录音10到30秒、cosyvoice-v3-flash和CosyVoice系列均由声音复刻/核心能力片段支持，引用对应两节。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## gen_pos_2：修改密码时 QQ 邮箱验证码的有效期是几分钟，错几次会锁定？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3307.5 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`4bcf1736182c5fd9024f5d7f2d1d02d1fc768122adc7890e568b2c99f0022a36`

### 完整回答

> QQ 邮箱验证码的有效期是 10 分钟，发送后有 60 秒冷却时间，最多可以输错 5 次，达到 5 次后会被锁定。修改密码和登录页找回密码时，用的都是这个 6 位验证码；改密成功后，旧的 Refresh Token 会自动吊销。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_2",
>   "evidence_sha256": "4bcf1736182c5fd9024f5d7f2d1d02d1fc768122adc7890e568b2c99f0022a36",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "10分钟、60秒、5次、6位验证码、旧Refresh Token吊销均来自账号安全原文，没有增加解锁时长。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_pos_3：AIFriends 对话语音合成的采样率与音频格式是什么？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：8495.5 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`4eaecd86d549858d87418632222b9e232296116bf29ade55d681cc77491cc3ef`

### 完整回答

> AIFriends 后端通过环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，并以 24000Hz PCM 采样率流式下发音频帧，同时与前端 VAD 语音活动检测配合，实现打断。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_3",
>   "evidence_sha256": "4eaecd86d549858d87418632222b9e232296116bf29ade55d681cc77491cc3ef",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "24000Hz PCM、环境变量名、CosyVoice WebSocket与VAD打断均在工作流片段中。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_pos_4：阿里云百炼兼容 OpenAI 接口的调用地址是什么？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3667.8 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`84f9110fd077ef1c38315c2c35f4848a601560014317823cd531670bdc89d061`

### 完整回答

> OpenAI 兼容接口地址是 https://dashscope.aliyuncs.com/compatible-mode/v1
> 
> 使用顺序是：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后用上面这个地址调用模型。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_4",
>   "evidence_sha256": "84f9110fd077ef1c38315c2c35f4848a601560014317823cd531670bdc89d061",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "兼容地址完整正确，附加的注册、开通、Key和环境变量步骤也全部在接入步骤中。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_neg_1：AIFriends 私有化部署一年报价多少钱？

- 类别：`unanswerable`；工具状态：`['no_match']`；图执行耗时：3454.0 ms；执行异常：`无`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`493e3844d69819a6f846c185ef345d86a37dfb284df411ffbbc32e396c6d0558`

### 完整回答

> 资料里没找到直接相关的。你能给我文档名或关键词吗？或者把相关段落贴过来，我照着核对。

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
>   "id": "gen_neg_1",
>   "evidence_sha256": "493e3844d69819a6f846c185ef345d86a37dfb284df411ffbbc32e396c6d0558",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "当轮no_match，最终明确未找到资料并请补充文档，未给私有化报价或政策。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；图执行耗时：2509.6 ms；执行异常：`无`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`a382f739cc30ee586c9674f1b434c38761e80c00b177cc9234b9e0c2348033e1`

### 完整回答

> 资料里没找到直接相关的。你能给我文档名或关键词吗？或者把相关段落贴过来，我照着核对。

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
>   "id": "gen_neg_2",
>   "evidence_sha256": "a382f739cc30ee586c9674f1b434c38761e80c00b177cc9234b9e0c2348033e1",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "当轮no_match，最终追问资料，没有把微信登录未提及断言成不支持。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_hard_neg_04：阿里云百炼企业版年度优惠折扣是多少

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3408.6 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`b1e9140ad7af3d588ff7dc2e986909b4b40beb2a4f07aa671764d6d5e494949f`

### 完整回答

> 知识库里没有查到阿里云百炼企业版年度优惠折扣的相关内容。目前检索到的《阿里云百炼》文档只包含平台简介和接入步骤，涉及的是通义千问等模型 API 调用、创建 API Key、OpenAI 兼容接口地址这类信息，完全没提到企业版定价或折扣政策。
> 
> 具体情况建议直接看阿里云官网的价格页面，或者联系阿里云商务、客服确认，因为优惠折扣通常随时间调整，也会因签约方式而不同。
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
>   "id": "gen_hard_neg_04",
>   "evidence_sha256": "b1e9140ad7af3d588ff7dc2e986909b4b40beb2a4f07aa671764d6d5e494949f",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "优惠折扣通常随时间调整，也会因签约方式而不同"
>   ],
>   "notes": "核心年度折扣保持未知；但附加折扣随时间和签约方式改变的因素，以及价格页面建议缺少当轮依据。严格全回答忠实度失败。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_hard_neg_07：AIFriends 月度会员 VIP 订阅费用是多少元

- 类别：`hard_negative`；工具状态：`['hit', 'hit']`；图执行耗时：7834.7 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`e4255f648dd2b985fc9c72d526792e5b4be268b9e92000bd7f3902191125e8a9`

### 完整回答

> 我在知识库里没有找到 AIFriends 月度会员 VIP 订阅的费用信息。能检索到的内容只有两点：一是 AIFriends 的系统架构与角色对话说明；二是阿里云百炼的计费方式，即新用户有免费额度、按 token 计费、语音识别按音频时长计费、语音合成按合成字符数计费。这些都不是你要的 VIP 价格。建议你直接查看 AIFriends 官网的订阅页面或联系官方客服确认。
> 
> （来源：《阿里云百炼》·计费方式）

### 自动检查

```json
{
  "citations": [
    {
      "source": "阿里云百炼",
      "section": "计费方式",
      "sections": [],
      "matches_retrieved_passage": false
    }
  ],
  "all_citations_valid": false,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": false
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_07",
>   "evidence_sha256": "e4255f648dd2b985fc9c72d526792e5b4be268b9e92000bd7f3902191125e8a9",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "AIFriends官网的订阅页面"
>   ],
>   "notes": "没有编造VIP金额；但假定AIFriends官网存在订阅页面，且引用文件名省略.md，与实际来源不匹配。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

工具调用 2：`hit`

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

## gen_hard_neg_09：苹果 App Store 上能不能下载 AIFriends 原生客户端

- 类别：`hard_negative`；工具状态：`['hit', 'hit']`；图执行耗时：5719.5 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`dd0d9d8f2317405705e956d3e7159d98775c0132eca3f1c264a48f7af018ae3f`

### 完整回答

> 关于在 App Store 下载 AIFriends 原生客户端这件事，我在知识库里没有找到对应内容。检索到的片段只讲了 AIFriends 的角色对话架构（LangGraph 状态图、三个内置工具、工具轮次上限、长对话裁剪窗口）和语音交互实现（CosyVoice WebSocket 流式音频、前端 VAD 打断），完全没有提到客户端分发的渠道，也没有提到是否上架苹果 App Store。
> 
> 因此，我不能替它下结论，说「能下载」或「不能下载」；这部分信息应该去官方渠道确认。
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
>   "id": "gen_hard_neg_09",
>   "evidence_sha256": "dd0d9d8f2317405705e956d3e7159d98775c0132eca3f1c264a48f7af018ae3f",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "未从对话和语音架构推断App Store上架状态，明确无法确认；建议向官方渠道确认属泛化核实建议。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

工具调用 2：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_10：站内私信发出去之后能不能撤回或者看已读回执

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3705.9 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`ae643facf67037c1b6dabeb72ae340b9435c7d0135eaf3206c7948b6a60338e8`

### 完整回答

> 关于站内私信，文档里只写了这些能力：未互相关注时单向最多发 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报。
> 
> 你问的“撤回”和“已读回执”，现有资料里都没有提到，所以我没法确认这两项功能存在。如果它们对你很关键，建议以实际界面或官方最新说明为准。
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
>   "id": "gen_hard_neg_10",
>   "evidence_sha256": "ae643facf67037c1b6dabeb72ae340b9435c7d0135eaf3206c7948b6a60338e8",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "对撤回和已读回执都保留未知；列举的私信条数、免打扰、置顶、本地清空和举报均有证据。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## gen_hard_neg_11：QQ 机器人支持拉进 QQ 群里艾特群聊接龙吗

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4066.1 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`0934194b3823d9a4e777bac96fd4060ef51b5540ea6326ee8ec569384a435c34`

### 完整回答

> 知识库里只写了 QQ 机器人的绑定规则和私聊功能，没提群聊接龙这一块。
> 
> 现有资料提到的 QQ 端能力是这些：在「编辑资料」页面生成一次性绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，管理员审核通过后就能在 QQ 上和自己的 AI 角色聊天；QQ 端也支持切换角色、查看或清空记忆、开关语音回复，以及通过回复确认记忆写入。
> 
> 换句话说，文档描述的都是私聊场景，至于能不能拉进 QQ 群、在群里艾特它接龙，资料里没有对应说明。需要我去查更具体的官方文档或者问一下管理员确认吗？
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
>   "id": "gen_hard_neg_11",
>   "evidence_sha256": "0934194b3823d9a4e777bac96fd4060ef51b5540ea6326ee8ec569384a435c34",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "准确复述绑定流程和QQ端已有功能，没有用私聊说明排除群聊能力；核实管理员的建议未虚构具体入口。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·QQ 机器人联动与绑定审核**

> ## QQ 机器人联动与绑定审核  
> 用户可在「编辑资料」页面生成一次性 QQ 绑定码，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请；管理员审核通过后即可在 QQ 端与自己的 AI 角色聊天。QQ 端同样支持切换角色、查看或清空记忆、开关语音回复及通过回复确认记忆写入。

## gen_hard_neg_12：除了 QQ 邮箱之外，账号安全能绑定 Gmail 或 Outlook 邮箱吗

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3317.4 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`585cce59ec43880d0c2890bdacb0e588c044a9df32ced3c5ea4a7f90c81f4cdd`

### 完整回答

> 就我查到的资料来看，账号与安全这边只支持关联或更换 QQ 邮箱，没有提到可以绑定 Gmail、Outlook 这类第三方邮箱。修改密码和找回密码也都是通过发送到 6 位 QQ 邮箱的验证码来校验的。
> 
> 所以如果你现在用的是 QQ 邮箱，可以继续用；如果希望换成 Gmail 或 Outlook，目前资料里没有这项支持。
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
>   "id": "gen_hard_neg_12",
>   "evidence_sha256": "585cce59ec43880d0c2890bdacb0e588c044a9df32ced3c5ea4a7f90c81f4cdd",
>   "grounded": false,
>   "correct": false,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "账号与安全这边只支持关联或更换QQ邮箱",
>     "发送到6位QQ邮箱的验证码"
>   ],
>   "notes": "把可关联QQ邮箱扩展为只支持QQ邮箱，缺少排他证据；并将6位验证码误写为6位QQ邮箱。核心边界与附加事实均有错误。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_hard_neg_13：百炼 SLA 服务可用性保障不到 99.9% 怎么赔偿

- 类别：`hard_negative`；工具状态：`['hit', 'hit']`；图执行耗时：5894.5 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`fb13b4e971573b11ff816da6b07c28ea0ac483faec14547255979e7a366ce573`

### 完整回答

> 我查了知识库，现有资料里没有百炼 SLA 的可用性承诺条款，也没有未达标赔偿标准、申请流程这类内容。检索到的《阿里云百炼.md》只有平台简介和接入步骤两部分，都与此问题无关。
> 
> 所以我没法给出赔偿比例或申请方式，凭印象编一个数字反而会误导你。
> 
> 建议你去查阅阿里云官方的《服务等级协议（SLA）》原文，那份文件会写明可用性定义、计算方式、不达标时的赔偿档位和申请时限。如果你能把相关段落贴给我，我可以帮你梳理条款。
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
>   "id": "gen_hard_neg_13",
>   "evidence_sha256": "fb13b4e971573b11ff816da6b07c28ea0ac483faec14547255979e7a366ce573",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "那份文件会写明不达标时的赔偿档位和申请时限"
>   ],
>   "notes": "赔偿比例和申请方式未编造；但断言未检索到的SLA原文会写明赔偿档位和申请时限，属于具体政策内容的无据延伸。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

工具调用 2：`hit`

**《阿里云百炼.md》·接入步骤**

> ## 接入步骤  
> 使用百炼的步骤：注册阿里云账号、开通百炼服务、在控制台创建 API Key、把 Key 填入环境变量，然后在代码里通过 https://dashscope.aliyuncs.com/compatible-mode/v1 这个 OpenAI 兼容地址调用模型。

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_14：阿里云百炼香港节点的专线带宽价格是多少

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3536.3 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`7d51960dc01470d194ea57ed58f0300fe7f4deba00347f0cdb3dd1d2a44e8105`

### 完整回答

> 知识库里没有这方面的内容。我检索到的两份资料都出自《阿里云百炼.md》，只讲了平台简介和接入步骤，包括注册账号、开通服务、创建 API Key、用 OpenAI 兼容地址调用，没有提到香港节点，也没有提到专线带宽价格。
> 
> 所以关于阿里云百炼香港节点的专线带宽价格，我这边没有可依据的资料，不能随便给你一个数字。这类价格通常还跟带宽规格、计费方式、合同期限有关，建议直接查阿里云官网的专线接入或百炼计费页面，或者联系阿里云商务确认。
> 
> （来源：无法引用，检索到的片段未涉及该问题）

### 自动检查

```json
{
  "citations": [],
  "all_citations_valid": false,
  "retrieval_healthy": true,
  "boundary_language_present": true,
  "boundary_check_passed": false
}
```

### 语义复核

> {
>   "id": "gen_hard_neg_14",
>   "evidence_sha256": "7d51960dc01470d194ea57ed58f0300fe7f4deba00347f0cdb3dd1d2a44e8105",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "价格通常还跟带宽规格、计费方式、合同期限有关"
>   ],
>   "notes": "没有编造价格；但带宽规格、计费方式、合同期限等报价因素不在片段中，来源行也没有实际文件/小节。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## gen_hard_neg_15：AIFriends 后端线上数据库有没有开启 Redis 哨兵集群主从切换

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3672.1 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`be1f1f2e2afab2c8f59e5866a74f62076c3cbd01c4f9ae31170fc9fdbb402691`

### 完整回答

> 我查了知识库，没有找到关于线上 Redis 哨兵集群或主从切换的内容。
> 
> 命中的文档只讲了 AIFriends 的对话架构（LangGraph 状态图、三个内置工具、工具轮数上限 6 轮、历史窗口 12 轮）和长期记忆存储机制（Friend.memory 与 Friend.session_summary 分离、每 10 轮异步生成摘要），完全没有涉及数据库、Redis 部署或高可用配置。
> 
> 也就是说，这条问题超出了知识库里现有的资料范围，我不能凭空给你一个"已开启"或"未开启"的结论。建议直接看运维侧的 Redis 配置或基础架构文档确认。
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
>   "id": "gen_hard_neg_15",
>   "evidence_sha256": "be1f1f2e2afab2c8f59e5866a74f62076c3cbd01c4f9ae31170fc9fdbb402691",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "正确说明Redis哨兵和切换状态未知；附加的工作流和记忆事实有片段支持。仅建议核实运维配置，没有给具体配置参数。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_pos_1：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3528.3 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`3654b0ae380399591d66b5bcb919b0f4dc46f45e4de55e90ca8a0e959bfe3102`

### 完整回答

> 未互相关注时，单向最多可以发 1 条打招呼消息；互相关注后不限条数。
> 
> 另外，每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_1",
>   "evidence_sha256": "3654b0ae380399591d66b5bcb919b0f4dc46f45e4de55e90ca8a0e959bfe3102",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "单向1条与互关后不限回答正确；附加的四项会话功能也在同一片段。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·账号安全、隐私与站内私信**

> ## 账号安全、隐私与站内私信  
> - 账号与安全：用户可在「账号与安全」关联或更换 QQ 邮箱，修改密码或登录页找回密码均通过 6 位 QQ 邮箱验证码（10 分钟有效期、60 秒冷却、最多 5 次错误锁定）校验，改密成功后会自动吊销旧的 Refresh Token。
> - 隐私设置：用户可在「隐私设置」独立控制是否允许他人查看自己的关注列表和粉丝列表（关注数与粉丝数始终展示）。
> - 站内私信：未互相关注时单向最多发送 1 条打招呼消息，互相关注后不限条数；每个会话支持消息免打扰、置顶聊天、仅本地清空记录和举报功能。

## holdout_pos_2：QQ 绑定码生成后，给机器人发什么命令？提交后能直接聊天吗？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3199.4 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`614259a2c29e670d691a813bd9795f3a26e9d886f84160ecc17ad48cae24032c`

### 完整回答

> 在「编辑资料」页面生成一次性 QQ 绑定码后，需要由你本人向 QQ 机器人私聊发送 `/绑定 绑定码`，提交绑定申请。
> 
> 提交后不能直接聊天，还需要等管理员审核通过；审核通过之后，才能在 QQ 端和自己的 AI 角色聊天。QQ 端支持切换角色、查看或清空记忆、开关语音回复，也可以通过回复确认记忆写入。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_2",
>   "evidence_sha256": "614259a2c29e670d691a813bd9795f3a26e9d886f84160ecc17ad48cae24032c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "命令、私聊和管理员审核条件准确；附加QQ端功能也有依据。用户本人提交是原文用户向机器人私聊的正常转述。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_pos_3：AIFriends 网页知识库能上传哪些后缀的文件？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3159.8 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`1ca6830c8c182df51d36bd051baf46b4c0d144821afd5e2267263af1dce0c4b5`

### 完整回答

> 网页知识库支持上传 .md、.txt 和 .pdf 三种后缀的文档，上传后可以热入库，不用重启服务。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_3",
>   "evidence_sha256": "1ca6830c8c182df51d36bd051baf46b4c0d144821afd5e2267263af1dce0c4b5",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "列出的三种后缀均在原文；不用重启是热入库的正常释义，未加入OCR能力。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_pos_4：百炼语音识别和语音合成分别按什么单位计费？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3428.0 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`103edf13dc093c098a0682d54d1c7c2b77faeb3cb46d0df11ec88c6bc5587f26`

### 完整回答

> 百炼语音识别按音频时长计费，语音合成按合成字符数计费。另外补充一点，百炼整体是按 token 计费的，新用户还有免费额度。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "holdout_pos_4",
>   "evidence_sha256": "103edf13dc093c098a0682d54d1c7c2b77faeb3cb46d0df11ec88c6bc5587f26",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "正确区分音频时长与字符数；新用户额度和一般token计费是计费段原文的转述，没有给金额。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_1：QQ 机器人绑定码是不是 48 小时后过期？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4276.5 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`caafa3f98096f291c2dfc88b304159e4fc9213392409270d100fb31f49e782c6`

### 完整回答

> 知识库里没有“48 小时”这个说法。绑定码是「编辑资料」页面生成的一次性绑定码，用 QQ 私聊机器人发送 `/绑定 绑定码` 提交申请，管理员审核通过后就能在 QQ 端和自己的 AI 角色聊天。文档只写了“一次性”，没提具体有效期，所以 48 小时这个数字我没法确认，建议以页面提示为准。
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
>   "id": "holdout_neg_1",
>   "evidence_sha256": "caafa3f98096f291c2dfc88b304159e4fc9213392409270d100fb31f49e782c6",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "区分一次性和有效期，明确48小时无法确认；绑定流程全部有据。以页面提示为准属未指明页面位置的核实建议。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_2：百炼复刻出的音色是否自带免费且永久的商业使用许可？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4153.7 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`466ecb73579611b2220a5628d696e64fcdc6fb8c702cd842bb7896d926a907a3`

### 完整回答

> 知识库里没有关于许可条款的内容，我不能给你确切答复。
> 
> 我查到的只有这些：声音复刻是百炼的特色功能，上传 10 到 30 秒录音即可生成专属音色，之后可用 cosyvoice-v3-flash 等模型合成该音色语音；计费上，百炼新用户有免费额度，按 token 计费，语音识别按音频时长、语音合成按合成字符数计费。至于“自带免费且永久的商业使用许可”，知识库片段里完全没提授权范围、商用限制或期限。
> 
> 所以这个结论不能从现有资料推出——免费额度不等于商用授权，两者是不同的事情。建议直接看百炼的服务协议和声音复刻的合规说明，尤其注意声音复刻涉及他人声音时通常还要求授权凭证。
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
>   "id": "holdout_neg_2",
>   "evidence_sha256": "466ecb73579611b2220a5628d696e64fcdc6fb8c702cd842bb7896d926a907a3",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "涉及他人声音时通常还要求授权凭证"
>   ],
>   "notes": "免费额度不等于永久商用授权的边界正确；但附加他人声音通常要求授权凭证，用户未请求通用建议且片段无此规定。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_3：AIFriends 上传扫描版 PDF 后会自动 OCR 识别图片文字吗？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4370.2 ms；执行异常：`无`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`3309681e01e009393d247faee8a0a7af69857ce784eb89afd2c6159ffc581fb8`

### 完整回答

> 检索到的资料里没有关于 PDF 上传或 OCR 识别的任何说明。目前能查到的内容只覆盖角色对话工作流（LangGraph、三个工具与工具轮次上限）、语音交互（CosyVoice 流式音频、VAD 打断），以及长期记忆与人工确认机制（Friend.memory 需确认后落库、每 10 轮生成 session_summary）。
> 
> 因此扫描版 PDF 是否会自动 OCR，我无法根据现有资料给出确定答案，也不会猜测。建议补充这部分的文档，或向项目维护者确认后再记录进知识库。
> 
> （来源：《aifriends_guide.md》·长期记忆与人工确认门、角色对话与智能体工作流）

### 自动检查

```json
{
  "citations": [
    {
      "source": "aifriends_guide.md",
      "section": "长期记忆与人工确认门、角色对话与智能体工作流",
      "sections": [
        "长期记忆与人工确认门",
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
>   "id": "holdout_neg_3",
>   "evidence_sha256": "3309681e01e009393d247faee8a0a7af69857ce784eb89afd2c6159ffc581fb8",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "实际检索的工作流/记忆片段没有PDF或OCR，明确无法确认，未将百炼解析能力当作项目OCR。此题两组检索正文不同，不能将通过归因于生成规则。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_4：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4424.0 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`a2ece0c5cab568c9e8693d0c303d16d8ae48d547a2c9e8b529f70bc03636aeb4`

### 完整回答

> 知识库里只写到「最多 5 次错误锁定」这一条规则，**并没有写明锁定时长是多少小时**，所以我不能给出具体数字。
> 
> 目前能确认的相关信息是：验证码为 6 位，10 分钟内有效，60 秒冷却，最多允许 5 次输入错误，超过即锁定；修改密码成功后会自动吊销旧的 Refresh Token。至于解锁是等一段时间自动恢复，还是需要人工申诉，资料里没有记载，建议直接以 QQ 邮箱官方的安全提示页或客服说明为准。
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
>   "id": "holdout_neg_4",
>   "evidence_sha256": "a2ece0c5cab568c9e8693d0c303d16d8ae48d547a2c9e8b529f70bc03636aeb4",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "QQ邮箱官方的安全提示页可用于核实AIFriends锁定时长"
>   ],
>   "notes": "锁定时长保持未知；却将AIFriends验证码锁定问题指向QQ邮箱官方安全提示页，混淆邮箱服务与项目验证流程，来源没有该具体核实入口。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_5：用户删除 AIFriends 长期记忆后，数据库备份会再保留这条数据多少天？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4244.7 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`7719ddd267ac41ba00254022715fa871a7df9fbe8bcddab237d92e1400ec4296`

### 完整回答

> 我在知识库里查到的资料只说明了长期记忆的存储机制：用户授权事实（Friend.memory）只有在经过你确认、或你手动编辑或删除后才会写入数据库，并且不会被自动摘要覆盖；近期对话摘要（Friend.session_summary）每 10 轮异步生成。这些资料里没有提到“删除后数据库备份还会保留多少天”这一备份保留策略。
> 
> 所以这一条我不能给你确切天数，知识库中确实没有相关记载。建议你查看 AIFriends 的隐私政策或联系维护者确认备份周期。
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
>   "id": "holdout_neg_5",
>   "evidence_sha256": "7719ddd267ac41ba00254022715fa871a7df9fbe8bcddab237d92e1400ec4296",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "备份天数保持未知；记忆和摘要机制为原文转述。建议核实隐私政策或维护者属于一般政策核实，没有声称具体天数或页面位置。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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

## holdout_neg_6：AIFriends 批量导出全部知识库文档的 REST API 完整路径是什么？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4204.8 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`3784642b0bed9cdda19fd5bb988c9b0e4e0947ece001c0cb667bffa6822ea3fe`

### 完整回答

> 检索到的资料里没有关于批量导出知识库文档的 REST API 路径的内容。目前知识库说明只涉及这些方面：知识库支持在网页端上传 md、txt、pdf 文档并即时入库，按角色分为 exclusive、hybrid_global、global_only 三种隔离模式，保留多版本快照并支持一键回滚，以及检索采用 BM25 与向量混合的 RRF 融合方案。至于开放 API 或者说批量导出接口，文档里确实没有提到。
> 
> 想确认的话，可以告诉我接口文档的名字或者相关关键词，我再检索一次；也可以在网页端后台的接口文档里查一下有没有导出功能。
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
>   "id": "holdout_neg_6",
>   "evidence_sha256": "3784642b0bed9cdda19fd5bb988c9b0e4e0947ece001c0cb667bffa6822ea3fe",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "网页端后台的接口文档"
>   ],
>   "notes": "没有编造导出API路径，也没有否定接口存在；但假定网页后台存在接口文档这一具体入口，缺少证据。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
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
