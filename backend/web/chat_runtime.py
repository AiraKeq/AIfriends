"""网页、Bot和离线评测共用的回答与用量口径；导入时不初始化Django视图。"""
from urllib.parse import urlparse

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def cancelled_tool_responses(messages):
    pending = {}
    for message in messages:
        if isinstance(message, AIMessage):
            for call in message.tool_calls or []:
                pending[call['id']] = call.get('name')
        elif isinstance(message, ToolMessage):
            pending.pop(message.tool_call_id, None)
    return [ToolMessage(content='本次请求已取消，此工具未执行。', tool_call_id=call_id, name=name)
            for call_id, name in pending.items()]


def provider_request_options(base_url: str, model: str, *, thinking: str | bool | None = None) -> dict:
    """组装 DeepSeek 请求选项；按显式参数或环境默认切换非思考与轻思考模式。"""
    if (urlparse(base_url).hostname or '').lower() != 'api.deepseek.com':
        return {}
    if model.lower() == 'deepseek-reasoner':
        raise ValueError('当前Agent使用非思考模式，请将CHAT_MODEL改为deepseek-chat或支持非思考模式的模型。')
    if thinking is True or str(thinking or '').strip().lower() in ('enabled', 'on', 'true', '1'):
        return {'extra_body': {'thinking': {'type': 'enabled'}}}
    return {'extra_body': {'thinking': {'type': 'disabled'}}}


def visible_answer(message) -> str:
    """只展示完成的、没有工具请求的AI回答，忽略推理块和工具规划文字。"""
    if not isinstance(message, AIMessage) or message.tool_calls or message.invalid_tool_calls:
        return ''
    if isinstance(message.content, str):
        return message.content
    return ''.join(block.get('text', '') for block in message.content
                   if isinstance(block, dict) and block.get('type') == 'text')


def current_turn_messages(messages):
    messages = list(messages)
    for index in range(len(messages) - 1, -1, -1):
        if isinstance(messages[index], HumanMessage):
            return messages[index + 1:]
    return messages


def collect_usage(messages) -> dict:
    """汇总完整模型响应；不累加供应商可能重复/累计发送的流式用量块。"""
    responses, seen = [], set()
    for message in messages:
        if not isinstance(message, AIMessage):
            continue
        # 确定性的知识库故障出口不是一次模型调用。
        if (message.additional_kwargs or {}).get('deterministic'):
            continue
        if message.id and message.id in seen:
            continue
        if message.id:
            seen.add(message.id)
        responses.append(message)
    usages = [message.usage_metadata for message in responses]
    return {
        'model_responses': len(responses),
        'responses_with_usage': sum(usage is not None for usage in usages),
        'complete': bool(usages) and all(usage is not None for usage in usages),
        **{key: sum(usage.get(key, 0) for usage in usages if usage)
           for key in ('input_tokens', 'output_tokens', 'total_tokens')},
    }


def iter_chat_events(app, inputs, config):
    """最终回答custom增量直接交付；updates仅结算完整响应，避免重复字和用量。"""
    responses, seen = [], set()
    streamed = False
    for mode, update in app.stream(inputs, stream_mode=['updates', 'custom'], config=config):
        if mode == 'custom':
            if update.get('content'):
                streamed = True
                yield update
            elif update.get('status'):
                yield update
            continue
        for node, values in update.items():
            if node.startswith('__') or not isinstance(values, dict):
                continue
            for message in values.get('messages') or []:
                if not isinstance(message, AIMessage):
                    continue
                if message.id and message.id in seen:
                    continue
                if message.id:
                    seen.add(message.id)
                responses.append(message)
                yield {'usage': collect_usage(responses)}
                content = visible_answer(message)
                if content and not (streamed and node in ('agent', 'answer', 'fallback')):
                    yield {'content': content}
