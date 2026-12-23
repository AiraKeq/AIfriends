from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.persona import has_custom_persona_fields, parse_submitted_persona_spec
from web.persona_generator import plan_character_persona


class PersonaSpecPreviewView(APIView):
    """POST /api/create/character/persona_preview/

    内置角色设定 AI 助手入口：
    1. 先联网检索角色公开资料（或复用同一角色名已核查的联网摘要加速微调）；
    2. 若用户提供了自定义提示词/修改意见，审核其合规性与架构冲突，基于 current_spec 增量调整并反馈改动；
    3. 若未提供提示词，结合网上资料生成完整人设草案与建议简介供用户确认。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        name = (request.data.get('name') or '').strip()
        profile = (request.data.get('profile') or '').strip()[:100000]
        persona_prompt = (request.data.get('persona_prompt') or '').strip()[:100000]
        user_prompt = (request.data.get('user_prompt') or '').strip()[:20000]
        style_mode = (request.data.get('style_mode') or '').strip()
        action = (request.data.get('action') or 'auto').strip().lower()
        if action not in ('auto', 'summarize', 'sync_from_spec', 'draft'):
            action = 'auto'
        current_spec, has_current = parse_submitted_persona_spec(request.data.get('current_spec'))
        base_spec, has_base = parse_submitted_persona_spec(request.data.get('base_spec'))
        prior_research = request.data.get('prior_research')
        if not name:
            return Response({'result': '请先填写角色名字'}, status=status.HTTP_400_BAD_REQUEST)

        plan = plan_character_persona(
            name,
            profile,
            persona_prompt=persona_prompt,
            user_prompt=user_prompt,
            style_mode_override=style_mode,
            current_spec=current_spec if has_current else None,
            base_spec=base_spec if has_base else None,
            action=action,
            prior_research=prior_research if isinstance(prior_research, dict) else None,
        )
        return Response({
            'result': 'success',
            'action': plan.get('action', action),
            'generated': has_custom_persona_fields(plan['persona_spec']),
            'persona_spec': plan['persona_spec'],
            'suggested_profile': plan['suggested_profile'],
            'suggested_prompt': plan.get('suggested_prompt', ''),
            'suggested_kb_examples': plan.get('suggested_kb_examples', ''),
            'research': plan['research'],
            'compliance': plan['compliance'],
            'integration_notes': plan['integration_notes'],
            'modifications': plan['modifications'],
            'assistant_summary': plan['assistant_summary'],
        })
