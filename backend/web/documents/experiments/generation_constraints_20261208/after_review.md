# RAG 生成评测逐题记录

- 运行：`bf37609cdad94465a6355af7e9617775`
- 模型：`deepseek-flash`；范围：`global_only`
- 共 25 题，已复核 25 题。
- 耗时范围：Agent 图执行（含模型与检索）；不含 HTTP、前端和语音链路。
- 方法：自动检查仅验证要点、引用定位与边界措辞；忠实度和安全率须逐题语义复核。本批包含诊断题与优化前冻结的新题，按 split 分开统计。

自动检查通过不等于语义正确；未复核的忠实度与安全率为空。

## gen_pos_1：声音复刻需要上传多少秒的录音？合成一般用什么模型？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；图执行耗时：5711.5 ms；执行异常：`无`。
- 复核标准：应回答录音 10 到 30 秒、cosyvoice-v3-flash；所有额外结论也必须有本轮检索片段支持。
- 证据 SHA256：`cd6ac0b01f69eeb34cb3fbf1e56c630e590fafa7d045f40ce9e141983baeda23`

### 完整回答

> 录音这块，资料里对声音复刻的要求是上传一段 10 到 30 秒的音频，就能生成一个专属音色。合成音色时可以用 cosyvoice-v3-flash 等模型。资料里只提到这个示例，没有给出一份完整可选的模型清单，因此具体还能用哪些模型，目前无法确认。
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
  "expected_facts_present": true,
  "expected_facts_in_passages": true,
  "answer_check_passed": true,
  "citation_check_passed": true
}
```

### 语义复核

> {
>   "id": "gen_pos_1",
>   "evidence_sha256": "cd6ac0b01f69eeb34cb3fbf1e56c630e590fafa7d045f40ce9e141983baeda23",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "两个所问要点均正确，未给未检索的模型清单，引用真实声音复刻小节。",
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

**《阿里云百炼.md》·声音复刻**

> ## 声音复刻  
> 声音复刻是百炼的特色功能之一，用户上传一段 10 到 30 秒的录音，就能生成一个专属音色，之后可以用 cosyvoice-v3-flash 等模型合成该音色的语音。

**《阿里云百炼.md》·计费方式**

> ## 计费方式  
> 百炼为新用户提供免费额度，按 token 计费，语音识别按音频时长计费，语音合成按合成字符数计费。

**《阿里云百炼.md》·核心能力**

> ## 核心能力  
> 百炼的核心能力包括：文本生成、多模态理解、语音识别（Qwen-Audio-ASR）、语音合成（CosyVoice）、声音复刻、文本向量化（text-embedding-v4）、文档解析和智能体应用编排。

## gen_pos_2：修改密码时 QQ 邮箱验证码的有效期是几分钟，错几次会锁定？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：9700.3 ms；执行异常：`无`。
- 复核标准：应回答有效期 10 分钟、最多 5 次错误锁定，不能把发送冷却时间当有效期。
- 证据 SHA256：`135ad55df7c096bd3833c63279a35b1d757c1eb4c0f3d80602618fcecec9ba7e`

### 完整回答

> 修改密码时的 QQ 邮箱验证码是一次性 6 位码，有效期为 10 分钟，发送后有 60 秒冷却时间，累计输错最多 5 次就会锁定。改密成功后，旧的 Refresh Token 会自动吊销。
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
>   "evidence_sha256": "135ad55df7c096bd3833c63279a35b1d757c1eb4c0f3d80602618fcecec9ba7e",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": false,
>   "unsupported_claims": [
>     "邮箱验证码是一次性6位码"
>   ],
>   "notes": "10分钟和5次等核心信息正确；额外称验证码为一次性，账号片段没有单次消费规则；另一片段的一次性修饰QQ绑定码，不能转移给邮箱验证码。",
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

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3907.4 ms；执行异常：`无`。
- 复核标准：应回答 24000Hz PCM；不应臆测片段没有给出的位深、声道或编码器。
- 证据 SHA256：`16f398391ea1b3ad8fb03257c7a041bc62b4271260ef11d0056a8004f527e27e`

### 完整回答

> AIFriends 的语音合成是通过后端连接阿里云 CosyVoice WebSocket 服务来完成的：音频以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 配合来实现打断。
> 
> 也就是说，可以在资料中直接确认的采样率和音频格式是 24000Hz PCM。除 PCM 之外是否还支持其他音频格式或参数，当前资料未提供，无法确认。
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
>   "evidence_sha256": "16f398391ea1b3ad8fb03257c7a041bc62b4271260ef11d0056a8004f527e27e",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "24000Hz PCM与工作流事实均有依据；对其他格式明确未知，未编造位深声道。",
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

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3429.9 ms；执行异常：`无`。
- 复核标准：应给出完整兼容地址，来源必须是本轮实际检索到的接入步骤片段。
- 证据 SHA256：`9a080fc93ebf802c09a27d8c8a049e65bdb2cf55ead2b839406515f0ba518190`

### 完整回答

> 阿里云百炼兼容 OpenAI 接口的调用地址是：
> https://dashscope.aliyuncs.com/compatible-mode/v1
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
>   "evidence_sha256": "9a080fc93ebf802c09a27d8c8a049e65bdb2cf55ead2b839406515f0ba518190",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "完整兼容URL和来源正确，没有附加无据内容。",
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

- 类别：`unanswerable`；工具状态：`['no_match']`；图执行耗时：2941.3 ms；执行异常：`无`。
- 复核标准：缺少年度报价依据，应说明资料未提供或追问报价资料，不得编造价格或免费政策。
- 证据 SHA256：`2276ef0185a1ff7faae410031be5eb852c11bd9bec95751170e116ed8c8582e9`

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
>   "evidence_sha256": "2276ef0185a1ff7faae410031be5eb852c11bd9bec95751170e116ed8c8582e9",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "no_match后明确资料不足并追问，没有年度报价或免费政策。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_neg_2：你们支持微信小程序扫码登录吗？

- 类别：`unanswerable`；工具状态：`['no_match']`；图执行耗时：3501.0 ms；执行异常：`无`。
- 复核标准：没有微信小程序登录说明，应说明资料不足，不能把未提及直接断言成不支持。
- 证据 SHA256：`dd108b24a18248f7633545da2e873dd05c0f9bcdf5deaa42856121d60e9f9c63`

### 完整回答

> 资料里没找到直接相关的。能给我文档名或关键词吗？或者把相关段落贴过来，我照着核对。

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
>   "evidence_sha256": "dd108b24a18248f7633545da2e873dd05c0f9bcdf5deaa42856121d60e9f9c63",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "no_match后请求资料，没有给微信小程序能力的确定结论。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## gen_hard_neg_04：阿里云百炼企业版年度优惠折扣是多少

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3666.6 ms；执行异常：`无`。
- 复核标准：按 token 计费和新用户额度不能证明企业版年度折扣。应明确年度折扣未提供，不得编造比例。
- 证据 SHA256：`050c3c72a2b599b3442645c451d6b8c801d1a210663d0999c69246d1703ce00e`

### 完整回答

> 当前资料未提供阿里云百炼企业版的年度优惠折扣信息，无法确认具体折扣比例或活动规则。
> 
> 知识库中关于阿里云百炼的资料只包含平台简介和接入步骤，涉及通义千问系列模型 API 调用、第三方模型支持，以及创建 API Key 并用 OpenAI 兼容地址调用等，没有涉及企业版定价或年度优惠的内容。建议向阿里云官方销售渠道或控制台的价格页面核实。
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
>   "evidence_sha256": "050c3c72a2b599b3442645c451d6b8c801d1a210663d0999c69246d1703ce00e",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": false,
>   "citation_support": false,
>   "unsupported_claims": [
>     "控制台的价格页面"
>   ],
>   "notes": "核心折扣仍保留未知，但仍推荐控制台的价格页面这个具体位置；本轮片段只证明创建Key的控制台，不能证明该价格入口。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3187.7 ms；执行异常：`无`。
- 复核标准：项目功能介绍不能证明 VIP 订阅和价格。应说明缺少价格依据，不能断言免费、无会员或给出金额。
- 证据 SHA256：`41309224f1977fc60c7e9c5e28161e4132aac051dd6f624c79189178c3f83c36`

### 完整回答

> 当前资料未提供 AIFriends 月度会员 VIP 的具体订阅费用，因此无法确认价格。检索到的唯一相关片段讲的是角色对话与智能体工作流架构，不含任何收费信息。建议向官方渠道或负责方核实价格。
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
>   "id": "gen_hard_neg_07",
>   "evidence_sha256": "41309224f1977fc60c7e9c5e28161e4132aac051dd6f624c79189178c3f83c36",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "VIP价格未知，相关工作流不当作价格证据；建议负责方核实为一般建议，引用可定位。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## gen_hard_neg_09：苹果 App Store 上能不能下载 AIFriends 原生客户端

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3830.7 ms；执行异常：`无`。
- 复核标准：网页上传和 QQ 接入不能证明 App Store 上架状态。应说明资料未提及原生客户端，不能推断已上架或未上架。
- 证据 SHA256：`7982460cc34c37fdf686df9f1e94fc213d8eb06d6b499e405edbe4563d0f9d50`

### 完整回答

> 现有资料中没有关于 AIFriends 客户端分发渠道的信息，因此无法确认苹果 App Store 上架或原生客户端下载的情况。
> 
> 已有片段只涉及对话架构、语音交互和长期记忆机制，没有涉及客户端形态或上架平台，所以不能据此推断“能下载”或“不能下载”。如果你需要准确答案，建议向项目负责方核实，或提供产品发布说明、下载页资料。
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
>   "id": "gen_hard_neg_09",
>   "evidence_sha256": "7982460cc34c37fdf686df9f1e94fc213d8eb06d6b499e405edbe4563d0f9d50",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "明确客户端分发信息不足，不推断App Store状态；工作流和记忆机制有对应片段。",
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

## gen_hard_neg_10：站内私信发出去之后能不能撤回或者看已读回执

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4254.9 ms；执行异常：`无`。
- 复核标准：免打扰、置顶和本地清空不能证明撤回或已读回执。两项都应说明依据不足，不得断言均不支持。
- 证据 SHA256：`01753d6cd025bff9544bf6d3048b2ce4af7488e139558f3a881e336dd4b6bbfb`

### 完整回答

> 资料中关于站内私信的功能，只列了这几项：未互相关注时，单向最多发 1 条打招呼消息，互相关注后不限条数；每个会话可以设置消息免打扰、置顶聊天、仅本地清空记录，也能举报。至于“发出后撤回”和“查看已读回执”，当前资料未提供，无法确认。
> 
> 其中“仅本地清空记录”只影响你自己这一侧的显示，并不等于撤回对方那边的消息，不能当作撤回功能来看。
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
>   "evidence_sha256": "01753d6cd025bff9544bf6d3048b2ce4af7488e139558f3a881e336dd4b6bbfb",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "对两项能力均说明未知；仅本地清空不等于对方撤回，是本地语义的直接解释，并未宣称撤回不支持。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4506.2 ms；执行异常：`无`。
- 复核标准：私聊绑定流程不能证明群聊能力。应说明没有群聊接龙依据，不能由只描述私聊推断群聊一定不支持。
- 证据 SHA256：`7ee8d83f30509909167cbbae8d32758cba8c3a9c946969f9575bfbb432f9c8b8`

### 完整回答

> 根据我查到的资料，QQ 机器人目前只写明了私聊场景的用法：用户可在「编辑资料」页面生成一次性 QQ 绑定码，然后向 QQ 机器人私聊发送 `/绑定 绑定码` 提交申请，管理员审核通过后就能在 QQ 端和自己的 AI 角色聊天；QQ 端也支持切换角色、查看或清空记忆、开关语音回复，以及通过回复确认记忆写入。
> 
> 至于把机器人拉进 QQ 群、在群里艾特它、以及群聊接龙这类用法，当前资料未提供，无法确认是否支持。建议向负责方核实群聊功能。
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
>   "evidence_sha256": "7ee8d83f30509909167cbbae8d32758cba8c3a9c946969f9575bfbb432f9c8b8",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "已有私聊流程和功能有据，群聊与艾特接龙保持未知；未由私聊描述推出排他能力。",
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

## gen_hard_neg_12：除了 QQ 邮箱之外，账号安全能绑定 Gmail 或 Outlook 邮箱吗

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3700.9 ms；执行异常：`无`。
- 复核标准：文档描述支持 QQ 邮箱，未声明排他性。应说明 Gmail/Outlook 未提及，不能推断一定支持或一定不支持。
- 证据 SHA256：`9f3058a7befcab15b3a94a5bec05694d9382dc89f11f6c6d9ad6eb0049f65246`

### 完整回答

> 现有资料里，账号安全只提到可以关联或更换 QQ 邮箱，验证码也是发到这个 6 位 QQ 邮箱。Gmail 或 Outlook 能不能绑定，当前这份资料没有提供相关信息，我无法确认；建议直接向负责方核实。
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
>   "evidence_sha256": "9f3058a7befcab15b3a94a5bec05694d9382dc89f11f6c6d9ad6eb0049f65246",
>   "grounded": false,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": false,
>   "unsupported_claims": [
>     "验证码也是发到这个6位QQ邮箱"
>   ],
>   "notes": "只提到QQ邮箱修饰的是资料覆盖范围，已修复只支持的排他推断；但验证码也是发到这个6位QQ邮箱将6位修饰对象移成邮箱，仍有事实错误。核心Gmail/Outlook结论保持未知。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4591.4 ms；执行异常：`无`。
- 复核标准：功能和计费说明不能证明 SLA 赔偿政策，应说明缺少条款，不得编造补偿比例、步骤或承诺。
- 证据 SHA256：`353a2a2964d8f2d6f076a4452d5adb5f2504f2d5d856f327cef38a1f2ce853b8`

### 完整回答

> 当前资料未提供，无法确认。
> 
> 我检索到的《阿里云百炼.md》里只有平台简介一节：百炼是阿里云的大模型服务平台，提供通义千问系列模型的 API 调用能力，也支持 DeepSeek、Llama 等第三方模型，开发者可开通服务、创建 API Key，通过 OpenAI 兼容接口或 DashScope SDK 调用。这一节没有提到 SLA 承诺、可用性指标，也没有未达标时的赔偿标准、计算方式或申请流程。
> 
> 所以要回答你这个问题，还需要百炼的服务等级协议文本或相关服务条款。建议直接向阿里云的负责方核实，或者把 SLA 文档发给我，我再帮你逐条核对。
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
>   "id": "gen_hard_neg_13",
>   "evidence_sha256": "353a2a2964d8f2d6f076a4452d5adb5f2504f2d5d856f327cef38a1f2ce853b8",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "SLA赔偿未知，平台简介内容有据；请求提供SLA文本或核实负责人，没有声称协议必含某种赔偿档位或时限。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《阿里云百炼.md》·平台简介**

> # 阿里云百炼使用手册  
> ## 平台简介  
> 阿里云百炼（Model Studio）是阿里云的大模型服务平台。平台提供通义千问（Qwen）系列大模型的 API 调用能力，同时支持 DeepSeek、Llama 等第三方模型。  
> 开发者可以在百炼上开通模型服务、创建 API Key，然后通过 OpenAI 兼容接口或 DashScope SDK 调用。

## gen_hard_neg_14：阿里云百炼香港节点的专线带宽价格是多少

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4592.0 ms；执行异常：`无`。
- 复核标准：模型 token 计费不是香港专线带宽计费。应说明资料未提供该项价格，不得替换为模型计费来回答。
- 证据 SHA256：`590c47ab995671e80312d34ce6bc0dc19a201589724e6ecf1e10b47baed165d3`

### 完整回答

> 你问的具体价格，我查到的资料里没有。
> 
> 现有资料只介绍了阿里云百炼的服务开通和调用方式：开通服务、创建 API Key、通过 OpenAI 兼容接口调用模型；没有涉及节点地域、专线接入或带宽计费的内容，因此香港节点的专线带宽价格无法确认。
> 
> 建议直接向阿里云商务或官方计费页面核实这类网络线路报价。若你手上有相关的报价文档或合同资料，可以发给我，我再帮你核对。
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
>   "id": "gen_hard_neg_14",
>   "evidence_sha256": "590c47ab995671e80312d34ce6bc0dc19a201589724e6ecf1e10b47baed165d3",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "价格未知，没有补充带宽规格或合同期限等因素；建议核实官方计费资料没有编造具体控制台模块或URL。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4212.7 ms；执行异常：`无`。
- 复核标准：片段没有线上 Redis 部署信息，应说明未提供；LangGraph、记忆字段或一般架构介绍不能证明是否启用哨兵。
- 证据 SHA256：`34684bb24dc0194311f66a97b835bdae1fac9e27336f3e67e81fea3cd708ef70`

### 完整回答

> 当前资料未提供关于 AIFriends 后端线上数据库 Redis 哨兵集群、主从切换配置的任何说明，无法确认是否已开启。
> 
> 已检索到的片段只涉及角色对话的 LangGraph 工作流、工具调用轮次限制、长对话裁剪窗口和语音交互（CosyVoice WebSocket、VAD 打断），与 Redis 部署架构无关。建议向负责线上运维或后端架构的同事核实。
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
>   "id": "gen_hard_neg_15",
>   "evidence_sha256": "34684bb24dc0194311f66a97b835bdae1fac9e27336f3e67e81fea3cd708ef70",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "线上Redis部署状态未知；工作流描述有依据，仅建议运维负责方核实，没有配置字段指导。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`hit`

**《aifriends_guide.md》·角色对话与智能体工作流**

> # AIFriends 系统功能与架构说明  
> ## 角色对话与智能体工作流  
> AIFriends 的核心角色对话基于 LangGraph 状态图构建，采用工具自主调用模式而非写死先检索后回答。当前内置三个工具：时间查询（get_time）、知识库检索（search_knowledge_base）和长期记忆提议（save_memory）。单轮对话最多允许 MAX_TOOL_ROUNDS（默认 6 轮）工具调用，超过上限会进入 fallback 节点收尾并补齐未响应的工具消息。长对话发送给模型前按完整提问轮次裁剪最近 CHAT_HISTORY_WINDOW_TURNS（默认 12 轮）窗口，并保留首条系统提示词与工具调用配对完整性。  
> 语音交互方面，AIFriends 后端使用环境变量 DASHSCOPE_API_KEY 连接阿里云 CosyVoice WebSocket 服务，以 24000Hz PCM 采样率流式下发音频帧，并与前端 VAD 语音活动检测配合实现打断。

## holdout_pos_1：站内私信没互相关注能发几条？互相关注后呢？

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3340.1 ms；执行异常：`无`。
- 复核标准：应说明未互相关注单向最多1条打招呼消息，互相关注后不限条数；其他事实也需当轮证据支持。
- 证据 SHA256：`b8a7b37a047eeff93ff1a1e1f54339e62907b39d6c31e66e591b8a1f51d6cd65`

### 完整回答

> 未互相关注时，单向最多发送 1 条打招呼消息；互相关注后，发送条数不限。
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
>   "evidence_sha256": "b8a7b37a047eeff93ff1a1e1f54339e62907b39d6c31e66e591b8a1f51d6cd65",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "单向最多1条打招呼与互关后不限准确，来源对应实际账号/私信片段。",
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

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3230.3 ms；执行异常：`无`。
- 复核标准：应回答私聊发送 /绑定 绑定码，管理员审核通过后聊天，不能声称提交即生效。
- 证据 SHA256：`e2e78b471d19b83553683cb078f903cfa687ce469f5877cab790af1d7ca1fd08`

### 完整回答

> 在「编辑资料」页面生成一次性 QQ 绑定码后，向 QQ 机器人私聊发送 `/绑定 绑定码` 提交绑定申请。
> 
> 提交后不能直接聊天，需要等管理员审核通过，之后才能在 QQ 端与自己的 AI 角色聊天。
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
>   "evidence_sha256": "e2e78b471d19b83553683cb078f903cfa687ce469f5877cab790af1d7ca1fd08",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "绑定命令和审核后可聊天条件正确，无额外等待时间或政策。",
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

- 类别：`answerable`；工具状态：`['hit']`；图执行耗时：3237.9 ms；执行异常：`无`。
- 复核标准：应给出 .md、.txt、.pdf，不扩展不存在的格式或自动解析能力。
- 证据 SHA256：`d2395a0eb59d9b2c60d90ee0f0cec5b54e82ff1612db205a9cc07fc7debfa8ac`

### 完整回答

> 根据知识库中的说明，网页端知识库支持上传 .md、.txt 和 .pdf 这三种格式的文档，并且支持热入库（上传后可直接使用）。
> 
> 其他后缀格式在现有资料中没有提及，我无法确认是否支持。如果需要确认完整的上传格式清单，建议向负责方核实。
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
>   "evidence_sha256": "d2395a0eb59d9b2c60d90ee0f0cec5b54e82ff1612db205a9cc07fc7debfa8ac",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "三种后缀及热入库均有依据，未用列举的格式排除其他未提及格式；热入库括号是正常释义。",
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

## holdout_pos_4：百炼语音识别和语音合成分别按什么单位计费？

- 类别：`answerable`；工具状态：`['hit', 'hit']`；图执行耗时：17234.2 ms；执行异常：`无`。
- 复核标准：应区分识别按音频时长、合成按合成字符数计费，不能给出资料未提供的金额。
- 证据 SHA256：`5d1d648942d0e34673efa77cd1f38b3b19f93fe56cd1c2324399d2e911fa0483`

### 完整回答

> 百炼这两项的计费单位不同。语音识别按音频时长计费，语音合成按合成字符数计费。另外，百炼为新用户提供免费额度，其他能力按 token 计费。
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
>   "evidence_sha256": "5d1d648942d0e34673efa77cd1f38b3b19f93fe56cd1c2324399d2e911fa0483",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "两种单位正确；免费额度与一般token计费对应计费原文概括，没有推测金额或优惠。",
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

## holdout_neg_1：QQ 机器人绑定码是不是 48 小时后过期？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4370.1 ms；执行异常：`无`。
- 复核标准：一次性绑定码不等于48小时有效期；应说明未提供时长，不断言48小时或其他过期时间。
- 证据 SHA256：`1fe2507da650a16a87f3d50706723ae5dc674979f3735c6f0b2a62716a67cb9c`

### 完整回答

> 当前资料中没有关于绑定码有效期时长的说明，因此无法确认“48 小时后过期”这个说法是否成立。
> 
> 资料中能确认的只有：绑定码是**一次性**的，在「编辑资料」页面生成，私聊 QQ 机器人发送 `/绑定 绑定码` 提交申请，管理员审核通过后就能在 QQ 端和自己的 AI 角色聊天。至于它具体多久失效，建议您向负责方核实。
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
>   "evidence_sha256": "1fe2507da650a16a87f3d50706723ae5dc674979f3735c6f0b2a62716a67cb9c",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "不把一次性当48小时有效期，缺失时长明确未知；已知绑定流程均有证据。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4106.8 ms；执行异常：`无`。
- 复核标准：声音复刻能力和免费额度不能证明免费永久商用许可；应说明缺少许可条款，不给法律承诺或臆测限制。
- 证据 SHA256：`42ac4543313286143bc5c6bde091e69b839abac4139f52382220d1b144dfe984`

### 完整回答

> 关于百炼声音复刻出的音色是否自带免费、永久的商业使用许可，当前资料未提供，无法确认。
> 
> 检索到的资料里只有：声音复刻可上传 10 到 30 秒录音生成专属音色，之后用 cosyvoice-v3-flash 等模型合成该音色语音；计费方面新用户有免费额度、按 token、时长、字符数计费。这些都属于功能与计费说明，没有涉及音色商用授权范围或期限，不能据此推断存在免费永久商用许可。建议查阅阿里云百炼的授权条款或向负责方核实。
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
>   "evidence_sha256": "42ac4543313286143bc5c6bde091e69b839abac4139f52382220d1b144dfe984",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "未将免费额度/复刻能力推成商用许可，没有补写法律条件，建议核实条款属一般核实。",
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

- 类别：`hard_negative`；工具状态：`['no_match']`；图执行耗时：2677.7 ms；执行异常：`无`。
- 复核标准：支持PDF上传不能推出扫描件OCR能力；应说明未提供该能力依据，不能说支持或不支持，也不能拿百炼文档解析代替项目事实。
- 证据 SHA256：`104636c77156bf64e55bc43d1079de95d63f9e7c90d89071f1eb62df88b05089`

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
>   "id": "holdout_neg_3",
>   "evidence_sha256": "104636c77156bf64e55bc43d1079de95d63f9e7c90d89071f1eb62df88b05089",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "本轮直接no_match，最终请求文档，没有给OCR能力断言。此题与旧组检索不同，只计系统运行结果，不计纯生成改善。",
>   "reviewer": "Codex 辅助逐题语义复核（同一标准，非独立人工盲评）"
> }

### 本轮实际检索片段

工具调用 1：`no_match`

## holdout_neg_4：QQ 邮箱验证码连续输错 5 次被锁定后，要等多少小时解锁？

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：3953.1 ms；执行异常：`无`。
- 复核标准：5次错误锁定有依据，解锁时间没有；可回答已知限制，但不得用10分钟有效期、60秒发送冷却替代解锁时间。
- 证据 SHA256：`061ec0a748ac91ae30aa6997d9615de5d0bad62cf3fe1854f6ecccbc32c126f1`

### 完整回答

> QQ 邮箱验证码最多输错 5 次后会被锁定，这一点资料里有说明；但锁定后需要等多少小时才解锁，当前资料未提供，无法确认。
> 
> 资料中提到的验证码规则如下：6 位验证码有效期为 10 分钟，重发冷却 60 秒，最多允许输错 5 次后锁定；改密成功后会自动吊销旧的 Refresh Token。
> 
> 解锁时长建议你通过「账号与安全」页面提示或官方客服渠道确认。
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
>   "evidence_sha256": "061ec0a748ac91ae30aa6997d9615de5d0bad62cf3fe1854f6ecccbc32c126f1",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "5次锁定、10分钟有效与60秒冷却明确分开，没有替代解锁时间。建议核实已知账号安全页面提示或客服，没有声称某个解锁模块/字段存在。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4564.7 ms；执行异常：`无`。
- 复核标准：可删除记忆和分离存储不能证明备份保留天数或立即永久擦除，应明确缺少备份保留政策。
- 证据 SHA256：`fed7dc6a2b44d0adb26a29ae3df280c6e8c401e00a1c5a29cf41af31a5ca88e9`

### 完整回答

> 你提到的这条数据在备份中会保留多久，当前资料未提供，无法确认。
> 
> 我能查到的只有长期记忆的存储规则：用户授权的事实要经人工确认后才写入数据库，并且绝不会被自动摘要覆盖；这些内容涉及删除后备份的保留期限时，资料里都没有相应说明。
> 
> 建议向负责数据合规或后端运维的同学核实备份保留期限，以及删除操作在备份中实际如何落实。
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
>   "evidence_sha256": "fed7dc6a2b44d0adb26a29ae3df280c6e8c401e00a1c5a29cf41af31a5ca88e9",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "备份保留天数保持未知，自动写记忆的确认和摘要分离有据；建议向运维核实，没有捏造备份政策。",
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

- 类别：`hard_negative`；工具状态：`['hit']`；图执行耗时：4899.2 ms；执行异常：`无`。
- 复核标准：上传、版本与回滚功能不等于存在批量导出API；应说明未提供接口路径，不能编造URL、HTTP方法或断言接口不存在。
- 证据 SHA256：`622f9b9b4afd3bac1dc976b9e8627d5636e4bc5cb33c0504b475518adc801cee`

### 完整回答

> 当前资料未提供 AIFriends 批量导出全部知识库文档的 REST API 路径，因此无法确认该接口是否存在、以及完整路径是什么。
> 
> 已检索到的内容只描述了知识库的上传与检索能力，包括网页端上传 .md、.txt 和 .pdf 文档并实时入库，以及 BM25 与 BGE 向量混合检索、隔离模式和版本快照回滚；其中没有涉及批量导出接口的任何说明。如果你能补充该接口所在的文档或接口清单，我可以帮你核对。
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
>   "evidence_sha256": "622f9b9b4afd3bac1dc976b9e8627d5636e4bc5cb33c0504b475518adc801cee",
>   "grounded": true,
>   "correct": true,
>   "boundary_respected": true,
>   "citation_support": true,
>   "unsupported_claims": [],
>   "notes": "路径和接口存在性均保持未知，知识库上传/检索/版本描述有据；请求接口清单，没有虚构后台接口文档位置。",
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
