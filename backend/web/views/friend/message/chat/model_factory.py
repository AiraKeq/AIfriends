"""模型客户端工厂：按配置构建主推理客户端与闲聊温度分流客户端。"""
from dataclasses import dataclass
import os

from langchain_openai import ChatOpenAI

from web.chat_runtime import provider_request_options


def env_first(*names: str, default: str = '') -> str:
    """按顺序读取环境变量，返回第一个非空字符串。"""
    for name in names:
        value = (os.getenv(name) or '').strip()
        if value:
            return value
    return default


def single_pass_tools_enabled(base_url: str) -> bool:
    """判断当前后端是否启用单轮工具绑定的流式直出模式。"""
    raw = (os.getenv('CHAT_SINGLE_PASS_TOOLS') or '').strip().lower()
    if raw in ('0', 'false', 'no', 'off'):
        return False
    if raw in ('1', 'true', 'yes', 'on'):
        return True
    return '11434' not in (base_url or '')


def casual_sampling_options() -> tuple[float, float]:
    """读取陪伴闲聊档位使用的温度与重复惩罚参数（对齐 DSH 角色扮演高鲜活度默认配置）。"""
    try:
        temp = float(os.getenv('CHAT_CASUAL_TEMPERATURE') or '1.0')
    except (TypeError, ValueError):
        temp = 1.0
    try:
        penalty = float(os.getenv('CHAT_CASUAL_FREQUENCY_PENALTY') or '0.0')
    except (TypeError, ValueError):
        penalty = 0.0
    return temp, penalty


def casual_thinking_mode() -> str:
    """读取陪伴闲聊档位的轻思考模式开关（默认 enabled，对齐 DeepSeek 角色沉浸习惯）。"""
    raw = (os.getenv('CHAT_CASUAL_THINKING') or 'enabled').strip().lower()
    if raw in ('0', 'false', 'no', 'off', 'disabled'):
        return 'disabled'
    return 'enabled'


@dataclass(frozen=True)
class ChatClients:
    """封装对话图所需的模型客户端与绑定配置。"""
    llm: object
    llm_with_tools: object
    casual_llm: object
    casual_llm_with_tools: object
    single_pass_tools: bool


def build_llm_client(
    *,
    model: str,
    base_url: str,
    api_key: str,
    output_token_limit: int,
    chat_openai_cls=ChatOpenAI,
    temperature: float | None = None,
    frequency_penalty: float | None = None,
    thinking: str | bool | None = None,
):
    """按 base_url 选模型客户端（本地 Ollama 必须走原生 ChatOllama 接口）。"""
    if '11434' in base_url:
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=model,
            base_url=base_url.rstrip('/').removesuffix('/v1'),
            temperature=0.2,  # 本地 7B 在高温度下容易被强人设带偏而口头假装搜索
            streaming=True,
            num_predict=output_token_limit,
        )
    extra = {}
    if temperature is not None:
        extra['temperature'] = temperature
    if frequency_penalty is not None:
        extra['frequency_penalty'] = frequency_penalty
    return chat_openai_cls(
        model=model,
        openai_api_key=api_key,
        openai_api_base=base_url,
        streaming=True,
        max_tokens=output_token_limit,
        timeout=30,
        max_retries=1,
        **extra,
        **provider_request_options(base_url, model, thinking=thinking),
        model_kwargs={
            'stream_options': {
                'include_usage': True,   # 输出 token 消耗数量
            },
        },
    )


def build_chat_clients(
    *,
    all_tools: list,
    single_pass_only_tools: list,
    output_token_limit: int,
    chat_openai_cls=ChatOpenAI,
) -> ChatClients:
    """构建标准推理与闲聊分流使用的模型客户端集合。"""
    model = env_first('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat')
    base_url = env_first('API_BASE', 'DEEPSEEK_BASE_URL', default='https://api.deepseek.com/v1')
    api_key = env_first('API_KEY', 'DEEPSEEK_API_KEY')
    single_pass = single_pass_tools_enabled(base_url)

    llm = build_llm_client(
        model=model,
        base_url=base_url,
        api_key=api_key,
        output_token_limit=output_token_limit,
        chat_openai_cls=chat_openai_cls,
    )
    planner_tools = single_pass_only_tools if single_pass else all_tools
    tool_choice = 'auto' if single_pass else 'required'
    llm_with_tools = llm.bind_tools(planner_tools, tool_choice=tool_choice)

    if '11434' in (base_url or ''):
        casual_llm = llm
        casual_llm_with_tools = llm_with_tools
    else:
        casual_temp, casual_penalty = casual_sampling_options()
        casual_llm = build_llm_client(
            model=model,
            base_url=base_url,
            api_key=api_key,
            output_token_limit=output_token_limit,
            chat_openai_cls=chat_openai_cls,
            temperature=casual_temp,
            frequency_penalty=casual_penalty,
            thinking=casual_thinking_mode(),
        )
        casual_llm_with_tools = casual_llm.bind_tools(planner_tools, tool_choice=tool_choice)

    return ChatClients(
        llm=llm,
        llm_with_tools=llm_with_tools,
        casual_llm=casual_llm,
        casual_llm_with_tools=casual_llm_with_tools,
        single_pass_tools=single_pass,
    )
