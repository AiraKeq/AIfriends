"""仓库工程防线静态检查脚本（本地与 CI 共用同一入口）。

将反复出现过的同类问题固化为确定性检查，报错信息直接指出应当改用的文件或做法：
1. 禁止新增裸 `except:`（避免静默吞掉真实 bug 或系统异常）。
2. 检查 Django 测试文件与 .github/workflows/checks.yml 同步（防止新增测试被 CI 漏跑）。
3. 检查 web/management 目录包完整性（防止自定义命令因缺 __init__.py 无法发现）。
4. 检查人设提示词与对话图热同步不变量（防止退回概率规则、冷漠电报模板或锁死旧存档）。
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
WEB_DIR = BACKEND_DIR / 'web'
CI_WORKFLOW_PATH = REPO_ROOT / '.github' / 'workflows' / 'checks.yml'

_SKIP_PARTS = {'migrations', 'experiments', '__pycache__', '.venv'}
_EXCLUDED_TEST_FILES = set()

_FORBIDDEN_PROMPT_SNIPPETS = (
    ('30%概率', '禁止退回已淘汰的概率提示词，请使用结构化 persona_spec 与明确行为描述'),
    ('60%概率', '禁止退回已淘汰的概率提示词，请使用结构化 persona_spec 与明确行为描述'),
    ('经常只有几个字', '禁止硬逼角色回生硬冷漠短词（参见 web/persona.py COMPANION_STYLE）'),
    ('不要在句尾顺手抛反问', '禁止一刀切禁用关心式问句（参见 web/persona.py COMPANION_STYLE）'),
)
_BANNED_PROFANITY_PATTERNS = (
    (re.compile(r'(?<![\u4e00-\u9fffA-Za-z])草(?=[，。！？、\s]|$)'), '独立脏字“草”'),
    (re.compile(r'卧槽|我操|妈的|他妈的|傻逼'), '明显粗口脏字'),
)


def find_bare_excepts(web_dir: Path = WEB_DIR) -> list[str]:
    """扫描 web_dir 下非迁移/实验脚本中的裸 `except:`。"""
    errors: list[str] = []
    for py_file in sorted(web_dir.rglob('*.py')):
        if any(part in _SKIP_PARTS for part in py_file.parts):
            continue
        source = py_file.read_text(encoding='utf-8')
        tree = ast.parse(source, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                rel = py_file.relative_to(REPO_ROOT) if py_file.is_relative_to(REPO_ROOT) else py_file
                errors.append(
                    f'[禁止裸 except:] {rel}:{node.lineno} — '
                    '请捕获具体异常类型（如 ObjectDoesNotExist, ValueError, DatabaseError），不要吞掉真实故障。'
                )
    return errors


def check_ci_test_coverage(
    web_dir: Path = WEB_DIR,
    ci_text: str | None = None,
) -> list[str]:
    """核对 web 下全部 test_*.py 与 tests.py 是否全部被 CI workflow 覆盖。"""
    text = ci_text if ci_text is not None else CI_WORKFLOW_PATH.read_text(encoding='utf-8')
    errors: list[str] = []
    for py_file in sorted(web_dir.rglob('*.py')):
        if any(part in _SKIP_PARTS for part in py_file.parts):
            continue
        if py_file.name != 'tests.py' and not py_file.name.startswith('test_'):
            continue
        if py_file.name in _EXCLUDED_TEST_FILES:
            continue
        rel_parts = py_file.relative_to(BACKEND_DIR).with_suffix('').parts
        dotted = '.'.join(rel_parts)
        if dotted not in text:
            errors.append(
                f'[CI 漏测] 测试模块 `{dotted}` 未出现在 .github/workflows/checks.yml；'
                f'请将 `{dotted}` 加入 checks.yml 的测试命令中。'
            )
    return errors


def check_management_packages(web_dir: Path = WEB_DIR) -> list[str]:
    """确保 management 及其 commands 目录存在 __init__.py，避免 Django 命令不可见。"""
    errors: list[str] = []
    mgmt_dir = web_dir / 'management'
    if not mgmt_dir.exists():
        return errors
    for target in (mgmt_dir, mgmt_dir / 'commands'):
        if target.exists() and not (target / '__init__.py').exists():
            errors.append(
                f'[缺少包初始化文件] {target / "__init__.py"} 不存在，会导致 python manage.py 无法识别自定义命令。'
            )
    return errors


def _extract_prompt_constants(persona_source: str) -> str:
    """只提取发给大模型的提示词常量内容，避免误伤过滤正则定义本身。"""
    targets = {'CORE_CONTRACT', 'COMPANION_STYLE', 'ADVISOR_STYLE'}
    extracted = []
    tree = ast.parse(persona_source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id in targets and isinstance(node.value, ast.Constant):
                    if isinstance(node.value.value, str):
                        extracted.append(node.value.value)
    return '\n'.join(extracted) or persona_source


def check_persona_and_graph_invariants(
    persona_text: str | None = None,
    graph_text: str | None = None,
) -> list[str]:
    """检查人设规则退化与检查点热同步不变量。"""
    errors: list[str] = []
    p_text = persona_text if persona_text is not None else (WEB_DIR / 'persona.py').read_text(encoding='utf-8')
    prompt_body = _extract_prompt_constants(p_text)
    g_text = graph_text if graph_text is not None else (
        WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'graph.py'
    ).read_text(encoding='utf-8')

    for snippet, hint in _FORBIDDEN_PROMPT_SNIPPETS:
        if snippet in prompt_body:
            errors.append(f'[人设规则退化] web/persona.py 出现 `{snippet}`：{hint}')

    for pattern, label in _BANNED_PROFANITY_PATTERNS:
        if pattern.search(prompt_body):
            errors.append(f'[粗口词泄漏风险] web/persona.py 规则或示例包含{label}，请改为温和口语。')

    if 'build_layered_prompt(' not in g_text:
        errors.append(
            '[旧存档锁死风险] web/views/friend/message/chat/graph.py 的 inference_view 必须调用 '
            'build_layered_prompt(friend_obj) 热同步五层提示词，避免老好友继续沿用旧版检查点系统消息。'
        )
    return errors


def check_safety_guardrail_wiring() -> list[str]:
    """确保聊天入口、记忆工具、流式SSE和Bot出口均挂载确定性安全、谐音与向量防线。"""
    errors: list[str] = []
    required_wiring = (
        (
            WEB_DIR / 'safety_lexicon.json',
            ('unsafe_phrases', 'homophone_strong_rules', 'attack_vector_samples', 'historical_figures'),
        ),
        (WEB_DIR / 'safety_store.py', ('query_safety_store', 'SAFETY_TABLE_NAME')),
        (WEB_DIR / 'chat_pinyin_table.py', ('get_char_syllables', 'CHAR_TO_SYLLABLES')),
        (
            WEB_DIR / 'chat_safety.py',
            (
                'contains_homophone_insult',
                'check_historical_figure_topic',
                'check_unsafe_user_input',
                'sanitize_model_output',
                'UnsafeOutputStreamGuard',
            ),
        ),
        (
            WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'graph.py',
            ('check_unsafe_user_input(', 'pick_refusal_text(', 'is_backreference_instruction(', 'extract_previous_human_text('),
        ),
        (WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'tools.py', ('check_unsafe_user_input(', 'for_memory=True')),
        (WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'inference_context.py', ('filter_safe_history_messages(', 'sanitize_model_output(', 'sanitize_memory_lines(')),
        (WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'chat.py', ('UnsafeOutputStreamGuard(',)),
        (WEB_DIR / 'views' / 'friend' / 'message' / 'chat' / 'service.py', ('sanitize_model_output(',)),
        (WEB_DIR / 'views' / 'friend' / 'message' / 'memory' / 'update.py', ('sanitize_memory_lines(', 'contains_unsafe_language(')),
        (WEB_DIR / 'web_search.py', ('validate_searxng_base_url', 'sanitize_external_snippet', 'check_unsafe_user_input(', 'is_safe_wiki_url', 'fetch_safe_wiki_excerpt')),
    )
    for file_path, tokens in required_wiring:
        if not file_path.exists():
            errors.append(f'[安全防线缺失] 缺少关键安全模块：{file_path.relative_to(ROOT)}')
            continue
        text = file_path.read_text(encoding='utf-8')
        for token in tokens:
            if token not in text:
                errors.append(f'[安全防线断链] {file_path.relative_to(ROOT)} 未接入 `{token}`。')
    return errors


def run_all_checks() -> list[str]:
    return [
        *find_bare_excepts(),
        *check_ci_test_coverage(),
        *check_management_packages(),
        *check_persona_and_graph_invariants(),
        *check_safety_guardrail_wiring(),
    ]


def main() -> int:
    errors = run_all_checks()
    if errors:
        print('仓库静态守门检查未通过：')
        for item in errors:
            print(' -', item)
        return 1
    print('仓库静态守门检查全部通过（无裸异常 / CI测试全覆盖 / 包完整 / 人设与热同步防线完好）。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
