"""对推理输入做保守预算；只移除完整旧轮次，不改持久化消息或截断证据。"""
import json

from langchain_core.messages import HumanMessage, SystemMessage


class ContextBudgetExceeded(ValueError):
    pass


def message_token_upper_bound(messages):
    """文本按UTF-8字节数保守计数，另留消息模板开销；不依赖在线下载分词器。

    包含工具调用参数；工具Schema和输出空间由调用方另外预留。
    这是文本请求的保守预算，不是供应商返回的计费Token数。
    """
    total = 16
    for message in messages:
        payload = {'role': message.type, 'content': message.content}
        if getattr(message, 'tool_calls', None):
            payload['tool_calls'] = message.tool_calls
        if getattr(message, 'tool_call_id', None):
            payload['tool_call_id'] = message.tool_call_id
        if getattr(message, 'name', None):
            payload['name'] = message.name
        total += 32 + len(json.dumps(payload, ensure_ascii=False, default=str).encode('utf-8'))
    return total


def trim_messages_for_inference(messages, max_turns=12, *, token_budget=None):
    msg_list = list(messages)
    if not msg_list:
        return msg_list
    head = msg_list[:1] if isinstance(msg_list[0], SystemMessage) else []
    turns = []
    current = []
    for message in msg_list[len(head):]:
        if isinstance(message, HumanMessage) and current:
            turns.append(current)
            current = []
        current.append(message)
    if current:
        turns.append(current)
    if max_turns > 0:
        turns = turns[-max_turns:]
    result = [*head, *(message for turn in turns for message in turn)]
    while token_budget is not None and message_token_upper_bound(result) > token_budget:
        if len(turns) <= 1:
            raise ContextBudgetExceeded('系统提示或当前完整轮次超过推理预算')
        turns.pop(0)
        result = [*head, *(message for turn in turns for message in turn)]
    return result
