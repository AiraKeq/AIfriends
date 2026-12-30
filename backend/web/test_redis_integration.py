"""Redis 第一/二梯队改造与零依赖降级开关集成回归测试。"""
from __future__ import annotations

import importlib.util
import json
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils.timezone import now
from rest_framework.test import APIClient

from web import chat_cancellation, redis_client, redis_queue
from web.documents.utils import scenarios
from web.models.knowledge import KnowledgeDocument
from web.models.user import EmailVerificationCode, UserProfile
from web.throttling import EndpointThrottle
from web.views.user.account.captcha import validate_captcha


class FakeRedis:
    """仅用于离线单测的内存级 Redis 行为仿真器（含 TTL、ZSET 滑动窗口 Lua、List 队列与 Pub/Sub）。"""

    def __init__(self):
        self._lock = threading.Lock()
        self._kv: dict[str, tuple[str, float | None]] = {}
        self._zsets: dict[str, tuple[dict[str, float], float | None]] = {}
        self._lists: dict[str, list[str]] = {}
        self.published: list[tuple[str, str]] = []
        self.now_override: float | None = None

    def _now(self) -> float:
        return self.now_override if self.now_override is not None else time.time()

    def _purge_if_expired(self, key: str) -> None:
        ts = self._now()
        if key in self._kv:
            _, exp = self._kv[key]
            if exp is not None and exp <= ts:
                self._kv.pop(key, None)
        if key in self._zsets:
            _, exp = self._zsets[key]
            if exp is not None and exp <= ts:
                self._zsets.pop(key, None)

    def ping(self) -> bool:
        return True

    def set(self, key: str, value: str, ex: int | None = None):
        with self._lock:
            exp = (self._now() + int(ex)) if ex is not None else None
            self._kv[key] = (str(value), exp)
            return True

    def setex(self, key: str, time_s: int, value: str):
        return self.set(key, value, ex=int(time_s))

    def get(self, key: str):
        with self._lock:
            self._purge_if_expired(key)
            item = self._kv.get(key)
            return item[0] if item is not None else None

    def getdel(self, key: str):
        with self._lock:
            self._purge_if_expired(key)
            item = self._kv.pop(key, None)
            return item[0] if item is not None else None

    def delete(self, *keys: str) -> int:
        with self._lock:
            removed = 0
            for k in keys:
                if k in self._kv:
                    self._kv.pop(k, None)
                    removed += 1
                if k in self._zsets:
                    self._zsets.pop(k, None)
                    removed += 1
                if k in self._lists:
                    self._lists.pop(k, None)
                    removed += 1
            return removed

    def exists(self, key: str) -> int:
        return 1 if self.get(key) is not None else 0

    def ttl(self, key: str) -> int:
        with self._lock:
            self._purge_if_expired(key)
            if key not in self._kv:
                return -2
            _, exp = self._kv[key]
            if exp is None:
                return -1
            return max(0, int(exp - self._now()))

    def expire(self, key: str, seconds: int) -> bool:
        with self._lock:
            self._purge_if_expired(key)
            if key in self._kv:
                val, _ = self._kv[key]
                self._kv[key] = (val, self._now() + int(seconds))
                return True
            return False

    def incr(self, key: str) -> int:
        with self._lock:
            self._purge_if_expired(key)
            if key in self._kv:
                val, exp = self._kv[key]
                nxt = int(val) + 1
                self._kv[key] = (str(nxt), exp)
                return nxt
            self._kv[key] = ('1', None)
            return 1

    def publish(self, channel: str, message: str) -> int:
        self.published.append((channel, str(message)))
        return 1

    def pubsub(self, ignore_subscribe_messages: bool = True):
        class _DummyPubSub:
            def subscribe(self, *args, **kwargs):
                return None

            def get_message(self, timeout: float = 0.0):
                return None

            def close(self):
                return None

        return _DummyPubSub()

    def lpush(self, key: str, *values: str) -> int:
        with self._lock:
            lst = self._lists.setdefault(key, [])
            for val in values:
                lst.insert(0, str(val))
            return len(lst)

    def rpush(self, key: str, *values: str) -> int:
        with self._lock:
            lst = self._lists.setdefault(key, [])
            for val in values:
                lst.append(str(val))
            return len(lst)

    def rpop(self, key: str):
        with self._lock:
            lst = self._lists.get(key)
            if not lst:
                return None
            return lst.pop()

    def lrange(self, key: str, start: int, end: int) -> list[str]:
        with self._lock:
            lst = list(self._lists.get(key, []))
            if end == -1:
                return lst[start:]
            return lst[start : end + 1]

    def lmove(self, src: str, dst: str, where_from: str = 'LEFT', where_to: str = 'RIGHT'):
        with self._lock:
            src_lst = self._lists.get(src)
            if not src_lst:
                return None
            item = src_lst.pop() if where_from.upper() == 'RIGHT' else src_lst.pop(0)
            dst_lst = self._lists.setdefault(dst, [])
            if where_to.upper() == 'LEFT':
                dst_lst.insert(0, item)
            else:
                dst_lst.append(item)
            return item

    def blmove(self, src: str, dst: str, timeout: int, where_from: str = 'LEFT', where_to: str = 'RIGHT'):
        return self.lmove(src, dst, where_from=where_from, where_to=where_to)

    def lrem(self, key: str, count: int, value: str) -> int:
        with self._lock:
            lst = self._lists.get(key)
            if not lst:
                return 0
            removed = 0
            kept = []
            for item in lst:
                if item == value and (count == 0 or removed < count):
                    removed += 1
                    continue
                kept.append(item)
            self._lists[key] = kept
            return removed

    def zcard(self, key: str) -> int:
        with self._lock:
            self._purge_if_expired(key)
            zmap, _ = self._zsets.get(key, ({}, None))
            return len(zmap)

    def eval(self, script: str, numkeys: int, *keys_and_args):
        keys = list(keys_and_args[:numkeys])
        args = list(keys_and_args[numkeys:])
        now_ms = int(args[0])
        member = str(args[1])
        with self._lock:
            max_wait_ms = 0
            parsed = []
            for idx, key in enumerate(keys):
                self._purge_if_expired(key)
                limit = int(args[2 * idx + 2])
                window_ms = int(args[2 * idx + 3])
                cutoff = now_ms - window_ms
                zmap, exp = self._zsets.get(key, ({}, None))
                zmap = {m: score for m, score in zmap.items() if score > cutoff}
                self._zsets[key] = (zmap, exp)
                parsed.append((key, window_ms))
                if len(zmap) >= limit:
                    if zmap:
                        oldest_score = min(zmap.values())
                        wait_ms = max(1, int((oldest_score + window_ms) - now_ms))
                    else:
                        wait_ms = window_ms
                    max_wait_ms = max(max_wait_ms, wait_ms)

            if max_wait_ms > 0:
                return [0, max_wait_ms]

            for key, window_ms in parsed:
                zmap, _ = self._zsets.get(key, ({}, None))
                zmap[member] = now_ms
                self._zsets[key] = (zmap, self._now() + max(0.001, window_ms / 1000.0))
            return [1, 0]


class RedisIntegrationTests(TestCase):
    def setUp(self):
        cache.clear()
        redis_client.clear_redis_client_cache()
        scenarios.clear_scenario_caches()

    def tearDown(self):
        chat_cancellation.stop_cancel_subscriber()
        redis_queue.stop_all_redis_queues()
        redis_client.clear_redis_client_cache()
        cache.clear()

    def test_zero_dependency_fallback_when_redis_url_empty(self):
        with override_settings(REDIS_URL='', REDIS_KEY_PREFIX='aifriends'):
            self.assertIsNone(redis_client.get_redis_client())
            self.assertEqual(redis_client.redis_key('test:k'), 'aifriends:test:k')
            self.assertFalse(redis_queue.enqueue_kb_index_task(1, 1, 'global'))
            self.assertFalse(redis_queue.enqueue_summary_task(1, 0, 10))

    def test_throttle_lua_multi_scope_atomic_and_same_ms_collision_safe(self):
        fake = FakeRedis()
        fake.now_override = 1700000000.123
        throttle = EndpointThrottle()
        request = SimpleNamespace(
            path='/api/user/account/login/',
            method='POST',
            user=None,
            data={'username': 'alice'},
            META={'REMOTE_ADDR': '10.0.0.8'},
        )
        rates = {'anon': '10/min', 'login_ip': '2/min', 'login_account': '5/min'}
        with override_settings(API_THROTTLE_ENABLED=True, API_THROTTLE_RATES=rates), \
                patch('web.throttling.get_redis_client', return_value=fake), \
                patch('web.throttling.time.time', return_value=1700000000.123):
            self.assertTrue(throttle.allow_request(request, None))
            self.assertTrue(throttle.allow_request(request, None))
            self.assertFalse(throttle.allow_request(request, None))
            self.assertGreater(throttle.wait(), 59.0)

            # login_ip 被拦截后，anon / login_account 维度不得被误记超过 2 次
            anon_key = next(k for k in fake._zsets if ':anon:' in k)
            login_ip_key = next(k for k in fake._zsets if ':login_ip:' in k)
            login_acct_key = next(k for k in fake._zsets if ':login_account:' in k)
            self.assertEqual(fake.zcard(anon_key), 2)
            self.assertEqual(fake.zcard(login_ip_key), 2)
            self.assertEqual(fake.zcard(login_acct_key), 2)

        # Redis 异常时透明降级回 Django cache
        broken = SimpleNamespace(eval=lambda *a, **kw: (_ for _ in ()).throw(OSError('redis down')))
        with override_settings(API_THROTTLE_ENABLED=True, API_THROTTLE_RATES=rates), \
                patch('web.throttling.get_redis_client', return_value=broken):
            self.assertTrue(throttle.allow_request(request, None))

    def test_captcha_redis_single_use_getdel_and_anti_replay(self):
        fake = FakeRedis()
        client = APIClient()
        with patch('web.views.user.account.captcha.get_redis_client', return_value=fake):
            with patch('web.views.user.account.captcha.secrets.choice', side_effect=list('A7K9M')):
                res = client.get('/api/user/account/captcha/')
            self.assertEqual(res.status_code, 200)
            cid = res.data['challenge_id']
            key = redis_client.redis_key('registration-captcha:' + cid)
            self.assertGreater(fake.ttl(key), 250)

            # 首次猜错即原子消费 GETDEL，后续即使输入正确也不得重放
            self.assertFalse(validate_captcha(cid, 'WRONG'))
            self.assertEqual(fake.exists(key), 0)
            self.assertFalse(validate_captcha(cid, 'a7k9m'))

            with patch('web.views.user.account.captcha.secrets.choice', side_effect=list('B8Q2Z')):
                res2 = client.get('/api/user/account/captcha/')
            cid2 = res2.data['challenge_id']
            self.assertTrue(validate_captcha(cid2, ' b8q2z '))
            self.assertFalse(validate_captcha(cid2, 'b8q2z'))

    def test_security_email_cooldown_and_fail_attempt_limit_with_redis(self):
        fake = FakeRedis()
        user = User.objects.create_user(username='redis_sec_user', password='StrongPass!123')
        profile = UserProfile.objects.create(user=user, qq_email='987654321@qq.com')
        api = APIClient()
        api.force_authenticate(user=user)

        with patch('web.views.user.security.views.get_redis_client', return_value=fake), \
                override_settings(DEBUG=True, EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD=''):
            first = api.post('/api/user/security/send_code/', {'purpose': 'change_password'})
            self.assertEqual(first.status_code, 200)
            cd_key = redis_client.redis_key(f'email_cd:change_password:{profile.pk}')
            self.assertGreater(fake.ttl(cd_key), 0)

            second = api.post('/api/user/security/send_code/', {'purpose': 'change_password'})
            self.assertEqual(second.status_code, 429)

            code_obj = EmailVerificationCode.objects.create(
                user_profile=profile,
                email='987654321@qq.com',
                purpose=EmailVerificationCode.PURPOSE_CHANGE_PASSWORD,
                code='654321',
                expires_at=now() + timedelta(minutes=10),
            )
            # 连续输错 5 次触发 Redis INCR 锁死该验证码
            for _ in range(5):
                bad = api.post('/api/user/security/change_password/', {
                    'new_password': 'NewStrongPass!456',
                    'confirm_password': 'NewStrongPass!456',
                    'code': '000000',
                })
                self.assertEqual(bad.status_code, 400)

            code_obj.refresh_from_db()
            self.assertTrue(code_obj.is_used)
            self.assertEqual(code_obj.attempts, 5)

    def test_scenarios_l2_redis_cache_shared_after_l1_clear(self):
        fake = FakeRedis()
        key = ('今晚一起散步吧', '')
        with patch('web.documents.utils.scenarios.get_redis_client', return_value=fake):
            scenarios._cache_put(key, 'invite_activity')
            scenarios._SCENARIO_CACHE.clear()
            hit = scenarios._cache_get(key)
        self.assertEqual(hit, 'invite_activity')
        self.assertEqual(scenarios._SCENARIO_CACHE.get(key)[0], 'invite_activity')

    def test_chat_cancellation_redis_marker_and_pubsub_dispatch(self):
        fake = FakeRedis()
        with patch('web.chat_cancellation.get_redis_client', return_value=fake):
            chat_cancellation.cancel_run(42, 'req-early')
            marker = redis_client.redis_key('chat:cancel:42:req-early')
            self.assertEqual(fake.exists(marker), 1)
            self.assertGreater(fake.ttl(marker), 60)
            self.assertEqual(fake.published[-1], (redis_client.redis_key('chat:cancel'), '42:req-early'))

            early_run = chat_cancellation.register_run(42, 'req-early')
            self.assertTrue(early_run.stopped())
            chat_cancellation.finish_run(42, 'req-early', early_run)

        # 收到订阅广播只触发本地取消，不重复 publish
        fake.published.clear()
        with patch('web.chat_cancellation.get_redis_client', return_value=fake):
            live_run = chat_cancellation.register_run(88, 'req-pub')
            self.assertFalse(live_run.stopped())
            handled = chat_cancellation._handle_cancel_message(b'88:req-pub')
            self.assertTrue(handled)
            self.assertTrue(live_run.stopped())
            self.assertEqual(fake.published, [])
            chat_cancellation.finish_run(88, 'req-pub', live_run)

    def test_qqbot_pending_confirm_redis_dual_write_and_ttl_expiry(self):
        fake = FakeRedis()
        bot_path = Path(__file__).resolve().parents[2] / 'qqbot' / 'bot.py'
        spec = importlib.util.spec_from_file_location('qqbot_redis_test_mod', bot_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir, \
                patch.object(mod, 'QQBOT_STATE_FILE', Path(tmpdir) / '.qqbot_state.json'), \
                patch.object(mod, '_get_bot_redis', return_value=fake):
            mod.pending_memory_confirm.clear()
            payload = {'type': 'memory_confirm', 'fact': '不吃香菜'}
            mod.set_pending_confirm('10001', payload)

            self.assertEqual(mod.pending_memory_confirm['10001'], payload)
            rkey = mod._confirm_redis_key('10001')
            self.assertGreater(fake.ttl(rkey), 1700)

            # 模拟内存被清空或跨实例读取
            mod.pending_memory_confirm.clear()
            loaded = mod.get_pending_confirm('10001')
            self.assertEqual(loaded, payload)

            popped = mod.pop_pending_confirm('10001')
            self.assertEqual(popped, payload)
            self.assertIsNone(mod.get_pending_confirm('10001'))

            # 模拟 30 分钟过期
            fake.now_override = 2000000000.0
            mod.set_pending_confirm('10002', {'fact': '短期状态'})
            fake.now_override = 2000001900.0
            self.assertIsNone(mod.get_pending_confirm('10002'))

    def test_redis_list_queue_fifo_ack_and_crash_recovery(self):
        fake = FakeRedis()
        processed = []
        queue = redis_queue.RedisListQueue('unit_test', lambda item: processed.append(item['id']))
        with patch('web.redis_queue.get_redis_client', return_value=fake):
            self.assertTrue(queue.enqueue({'id': 1}))
            self.assertTrue(queue.enqueue({'id': 2}))

            # 模拟任务 1 拉入 processing 后进程突发中断，未 ack
            in_flight = fake.lmove(queue.pending_key, queue.processing_key, 'RIGHT', 'LEFT')
            self.assertIsNotNone(in_flight)

            recovered = queue.recover_interrupted()
            self.assertEqual(recovered, 1)

            self.assertTrue(queue.process_one(timeout=0))
            self.assertTrue(queue.process_one(timeout=0))
            self.assertFalse(queue.process_one(timeout=0))

        self.assertEqual(processed, [1, 2])
        self.assertEqual(fake.lrange(queue.pending_key, 0, -1), [])
        self.assertEqual(fake.lrange(queue.processing_key, 0, -1), [])

    def test_kb_async_upload_enqueues_redis_and_boot_recovery_reconciles_pending(self):
        fake = FakeRedis()
        user = User.objects.create_user(username='kb_queue_user', password='StrongPass!123', is_superuser=True)
        profile = UserProfile.objects.create(user=user)
        api = APIClient()
        api.force_authenticate(user=user)

        with tempfile.TemporaryDirectory() as media_dir, override_settings(MEDIA_ROOT=media_dir):
            upload_file = SimpleUploadedFile('notes.md', b'# Title\nRedis persistent queue test', content_type='text/markdown')
            with patch('web.redis_queue.get_redis_client', return_value=fake):
                resp = api.post('/api/knowledge/documents/upload/', {
                    'title': 'Queue Doc',
                    'character_id': 'global',
                    'async': '1',
                    'file': upload_file,
                }, format='multipart')
            self.assertEqual(resp.status_code, 202)
            doc_id = resp.data['document']['id']
            pending_items = fake.lrange(redis_queue._KB_QUEUE.pending_key, 0, -1)
            self.assertEqual(len(pending_items), 1)
            self.assertEqual(json.loads(pending_items[0])['doc_id'], doc_id)

            # 模拟一条丢失原文件的异常 pending 记录 + 一条 Redis 列表丢失但原文件还在的 pending 记录
            missing_doc = KnowledgeDocument.objects.create(
                owner=profile,
                title='Missing',
                source_name='missing.md',
                file='knowledge/not_exists.md',
                file_type='md',
                file_size=10,
                version_group='vg-miss',
                version=1,
                status='pending',
            )
            fake.delete(redis_queue._KB_QUEUE.pending_key)
            with patch('web.redis_queue.get_redis_client', return_value=fake), \
                    patch.object(redis_queue._KB_QUEUE, 'start_consumer', return_value=True) as mock_start:
                summary = redis_queue.recover_and_start_kb_queue()
            self.assertEqual(summary['failed'], 1)
            self.assertEqual(summary['requeued'], 1)
            mock_start.assert_called_once()
            missing_doc.refresh_from_db()
            self.assertEqual(missing_doc.status, 'failed')
            self.assertEqual(len(fake.lrange(redis_queue._KB_QUEUE.pending_key, 0, -1)), 1)

    def test_apps_ready_recovers_queues_when_redis_alive_and_falls_back_when_down(self):
        from web import apps as web_apps

        with patch('web.redis_client.get_redis_client', return_value=FakeRedis()), \
                patch('web.redis_queue.recover_and_start_kb_queue') as mock_kb, \
                patch('web.redis_queue.recover_and_start_summary_queue') as mock_sum, \
                patch('web.documents.utils.publication.reconcile_stale_pending_documents') as mock_reconcile:
            self.assertTrue(web_apps.recover_runtime_state())
        mock_kb.assert_called_once()
        mock_sum.assert_called_once()
        mock_reconcile.assert_not_called()

        failing_client = SimpleNamespace(ping=lambda: (_ for _ in ()).throw(OSError('conn refused')))
        with patch('web.redis_client.get_redis_client', return_value=failing_client), \
                patch('web.documents.utils.publication.reconcile_stale_pending_documents') as mock_reconcile:
            self.assertFalse(web_apps.recover_runtime_state())
        mock_reconcile.assert_called_once()
