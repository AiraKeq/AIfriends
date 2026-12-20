"""只读 MCP Server 的协议、边界与检索作用域测试。"""
import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from mcp import Client

from web import mcp_service
from web.mcp_server import build_mcp_server
from web.models.character import Character
from web.models.user import UserProfile


class McpProtocolTests(IsolatedAsyncioTestCase):
    """通过 SDK 的内存 Client 走真实 tools/list 与 tools/call 协议栈。"""

    async def test_tools_list_exposes_only_read_only_public_boundary(self):
        server = build_mcp_server(
            time_fn=lambda: '2026-12-20 15:00:00',
            list_fn=lambda: [],
            search_fn=lambda query, character_id, top_k: {'status': 'no_match', 'passages': []},
        )
        async with Client(server, raise_exceptions=True) as client:
            listing = await client.list_tools()

        tools = {tool.name: tool for tool in listing.tools}
        self.assertEqual(
            set(tools),
            {'get_time', 'list_demo_characters', 'search_knowledge_base'},
        )
        self.assertNotIn('save_memory', tools)
        for tool in tools.values():
            self.assertIsNotNone(tool.annotations)
            self.assertTrue(tool.annotations.read_only_hint)
            self.assertFalse(tool.annotations.destructive_hint)

        search_schema = tools['search_knowledge_base'].input_schema
        properties = search_schema['properties']
        self.assertIn('query', properties)
        self.assertIn('character_id', properties)
        self.assertIn('top_k', properties)
        self.assertIn('character_id', search_schema['required'])
        self.assertIn('query', search_schema['required'])
        self.assertEqual(properties['query']['maxLength'], 400)
        self.assertEqual(properties['character_id']['exclusiveMinimum'], 0)
        self.assertEqual(properties['top_k']['minimum'], 1)
        self.assertEqual(properties['top_k']['maximum'], 5)

    async def test_get_time_and_demo_character_list_calls(self):
        server = build_mcp_server(
            time_fn=lambda: '2026-12-20 15:00:00',
            list_fn=lambda: [{'id': 7, 'name': '演示角色', 'summary': '公开简介'}],
            search_fn=lambda query, character_id, top_k: {'status': 'no_match', 'passages': []},
        )
        async with Client(server, raise_exceptions=True) as client:
            time_result = await client.call_tool('get_time', {})
            list_result = await client.call_tool('list_demo_characters', {})

        self.assertFalse(time_result.is_error)
        self.assertEqual(time_result.content[0].text, '2026-12-20 15:00:00')
        payload = json.loads(list_result.content[0].text)
        self.assertEqual(payload['status'], 'ok')
        self.assertEqual(payload['characters'], [{'id': 7, 'name': '演示角色', 'summary': '公开简介'}])

    async def test_search_knowledge_base_forwards_normalized_query_and_limits(self):
        calls = []

        def fake_search(query, character_id, top_k):
            calls.append((query, character_id, top_k))
            return {
                'status': 'hit',
                'character': {'id': character_id, 'name': '演示角色'},
                'passages': [{'index': 1, 'source': 'demo.md', 'content': '公开内容'}],
            }

        server = build_mcp_server(
            time_fn=lambda: '',
            list_fn=lambda: [],
            search_fn=fake_search,
        )
        async with Client(server, raise_exceptions=True) as client:
            result = await client.call_tool(
                'search_knowledge_base',
                {'query': '  演示问题  ', 'character_id': 7, 'top_k': 2},
            )

        self.assertFalse(result.is_error)
        payload = json.loads(result.content[0].text)
        self.assertEqual(payload['status'], 'hit')
        self.assertEqual(calls, [('演示问题', 7, 2)])

    async def test_whitespace_query_is_rejected_without_calling_retrieval(self):
        calls = []

        def fake_search(query, character_id, top_k):
            calls.append((query, character_id, top_k))
            return {'status': 'no_match', 'passages': []}

        server = build_mcp_server(
            time_fn=lambda: '',
            list_fn=lambda: [],
            search_fn=fake_search,
        )
        async with Client(server, raise_exceptions=True) as client:
            result = await client.call_tool(
                'search_knowledge_base',
                {'query': '   ', 'character_id': 7},
            )

        self.assertFalse(result.is_error)
        self.assertEqual(json.loads(result.content[0].text)['status'], 'error')
        self.assertEqual(calls, [])

    async def test_retrieval_exception_becomes_sanitized_tool_error(self):
        def failing_search(query, character_id, top_k):
            raise RuntimeError('internal storage password and stack detail')

        server = build_mcp_server(
            time_fn=lambda: '',
            list_fn=lambda: [],
            search_fn=failing_search,
        )
        async with Client(server, raise_exceptions=True) as client:
            with self.assertLogs('web.mcp_server', level='ERROR'):
                result = await client.call_tool(
                    'search_knowledge_base',
                    {'query': '演示问题', 'character_id': 7},
                )

        payload = json.loads(result.content[0].text)
        self.assertEqual(payload['status'], 'error')
        self.assertNotIn('internal storage password', payload['message'])
        self.assertEqual(payload['passages'], [])


class McpServiceBoundaryTests(TestCase):
    """验证服务层只查官方演示角色专属知识库，不把私有或全局资料放出去。"""

    def setUp(self):
        user = User.objects.create_user(username='mcp_owner', password='Unit-test-strong-92!')
        self.profile = UserProfile.objects.create(user=user)
        self.demo = Character.objects.create(
            author=self.profile,
            name='演示角色',
            profile='公开演示角色',
            photo='demo.png',
            background_image='demo.png',
            is_demo=True,
            knowledge_scope='hybrid_global',
            demo_summary='公开简介',
        )
        self.private = Character.objects.create(
            author=self.profile,
            name='私有角色',
            profile='私有角色',
            photo='private.png',
            background_image='private.png',
            is_demo=False,
        )

    def test_list_demo_characters_only_returns_demo_fields(self):
        self.assertEqual(
            mcp_service.list_demo_characters(),
            [{'id': self.demo.id, 'name': '演示角色', 'summary': '公开简介'}],
        )

    def test_demo_search_scope_excludes_global_and_private_data(self):
        raw_passage = {
            'index': 1,
            'source': 'demo.md',
            'section': '1. 概述',
            'character_id': str(self.demo.id),
            'doc_id': '42',
            'chunk_id': 'chunk-1',
            'version': 3,
            'distance': 0.12,
            'bm25_score': 5.5,
            'rrf_score': 0.03,
            'match_type': 'both',
            'content': '演示角色专属知识',
        }
        with patch.object(mcp_service, 'get_cached_knowledge_stores', return_value=(object(), object())), \
                patch.object(mcp_service, 'published_document_versions', return_value={'42': 3}), \
                patch.object(mcp_service, 'hybrid_retrieve', return_value=[raw_passage]) as retrieve:
            result = mcp_service.search_demo_knowledge(' 如何配置 ', self.demo.id, top_k=2)

        retrieve.assert_called_once()
        _, kwargs = retrieve.call_args
        self.assertEqual(kwargs['allowed_scopes'], (str(self.demo.id),))
        self.assertNotIn('global', kwargs['allowed_scopes'])
        self.assertEqual(kwargs['k'], 2)
        self.assertEqual(kwargs['published_versions'], {'42': 3})
        self.assertEqual(result['status'], 'hit')
        self.assertEqual(result['scope'], 'official_demo')
        self.assertEqual(result['query'], '如何配置')
        self.assertEqual(
            result['passages'],
            [{
                'index': 1,
                'source': 'demo.md',
                'section': '1. 概述',
                'version': 3,
                'content': '演示角色专属知识',
            }],
        )

    def test_non_demo_or_missing_character_returns_not_found_without_retrieval(self):
        with patch.object(mcp_service, 'hybrid_retrieve') as retrieve:
            private_result = mcp_service.search_demo_knowledge('任意问题', self.private.id)
            missing_result = mcp_service.search_demo_knowledge('任意问题', 999999)

        self.assertEqual(private_result['status'], 'not_found')
        self.assertEqual(missing_result['status'], 'not_found')
        self.assertEqual(private_result['passages'], [])
        retrieve.assert_not_called()

    def test_retrieval_failure_returns_generic_error_without_internal_detail(self):
        with patch.object(mcp_service, '_retrieve_demo_passages', side_effect=RuntimeError('secret stack detail')):
            with self.assertLogs('web.mcp_service', level='ERROR'):
                result = mcp_service.search_demo_knowledge('演示问题', self.demo.id)

        self.assertEqual(result['status'], 'error')
        self.assertEqual(result['passages'], [])
        self.assertNotIn('secret stack detail', result['message'])
