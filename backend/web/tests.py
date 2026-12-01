from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from web.models.character import Character
from web.models.friend import Friend
from web.models.notification import Notification, SystemAnnouncement
from web.models.qq import QQBindCode, QQBinding
from web.models.user import UserProfile


@override_settings(
    BOT_API_SECRET='test-bot-secret',
    ADMIN_QQ_IDS={'999999'},
)
class QQBindingAndBotAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='alice', password='StrongPassword123')
        self.profile = UserProfile.objects.create(user=self.user)
        self.character = Character.objects.create(
            author=self.profile,
            name='测试角色',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
            profile='温柔体贴的测试伙伴。',
        )
        self.bot_headers = {'HTTP_X_BOT_SECRET': 'test-bot-secret'}

    def test_bot_secret_required(self):
        resp = self.client.get('/api/bot/status/', {'qq_id': '10001'})
        self.assertEqual(resp.status_code, 403)

    def test_unbound_qq_cannot_chat(self):
        resp = self.client.post(
            '/api/bot/chat/',
            {'qq_id': '10001', 'message': '你好'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()['status'], 'unbound')

    def test_bind_with_web_code_and_admin_approval_flow(self):
        self.client.force_authenticate(user=self.user)
        gen_resp = self.client.post('/api/user/qq_binding/code/')
        self.assertEqual(gen_resp.status_code, 200)
        code = gen_resp.json()['code']
        self.client.force_authenticate(user=None)

        # 错误绑定码应被拒绝
        bad_resp = self.client.post(
            '/api/bot/bind/apply/',
            {'qq_id': '10001', 'code': 'WRONGCOD'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(bad_resp.status_code, 400)

        # 正确绑定码校验通过 -> 进入待审批
        apply_resp = self.client.post(
            '/api/bot/bind/apply/',
            {'qq_id': '10001', 'code': code},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(apply_resp.status_code, 200)
        self.assertEqual(apply_resp.json()['status'], 'pending')

        # 一次性绑定码失效
        bind_code = QQBindCode.objects.get(code=code)
        self.assertFalse(bind_code.is_valid())

        # 待审核时不能聊天
        pending_chat = self.client.post(
            '/api/bot/chat/',
            {'qq_id': '10001', 'message': '你好'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(pending_chat.status_code, 403)
        self.assertEqual(pending_chat.json()['status'], 'pending')

        # 非管理员不能审批
        non_admin = self.client.post(
            '/api/bot/admin/review/',
            {'admin_qq_id': '10001', 'action': 'approve', 'target_qq_id': '10001'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(non_admin.status_code, 403)

        # 管理员审批通过
        approve_resp = self.client.post(
            '/api/bot/admin/review/',
            {'admin_qq_id': '999999', 'action': 'approve', 'target_qq_id': '10001'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(approve_resp.status_code, 200)
        self.assertEqual(approve_resp.json()['status'], 'approved')

        # 切换角色与聊天（mock run_bot_chat）
        switch_resp = self.client.post(
            '/api/bot/switch/',
            {'qq_id': '10001', 'target': '测试角色'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(switch_resp.status_code, 200)
        self.assertEqual(switch_resp.json()['character_name'], '测试角色')

        with patch(
            'web.views.bot.views.run_bot_chat',
            return_value={'content': '你好呀，我是测试角色！', 'usage': {}, 'interrupt': None},
        ) as mock_chat:
            chat_resp = self.client.post(
                '/api/bot/chat/',
                {'qq_id': '10001', 'message': '在吗'},
                format='json',
                **self.bot_headers,
            )
            self.assertEqual(chat_resp.status_code, 200)
            self.assertEqual(chat_resp.json()['content'], '你好呀，我是测试角色！')
            mock_chat.assert_called_once()

    def test_bind_with_password_verification(self):
        bad_pwd = self.client.post(
            '/api/bot/bind/apply/',
            {'qq_id': '20002', 'username': 'alice', 'password': 'wrong'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(bad_pwd.status_code, 400)

        ok_pwd = self.client.post(
            '/api/bot/bind/apply/',
            {'qq_id': '20002', 'username': 'alice', 'password': 'StrongPassword123'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(ok_pwd.status_code, 200)
        binding = QQBinding.objects.get(qq_id='20002')
        self.assertEqual(binding.status, QQBinding.STATUS_PENDING)
        self.assertEqual(binding.verify_method, QQBinding.VERIFY_PASSWORD)
        self.assertEqual(binding.user_profile, self.profile)

    def test_memory_and_tts_toggle(self):
        friend = Friend.objects.create(me=self.profile, character=self.character, memory='喜欢喝乌龙茶')
        QQBinding.objects.create(
            qq_id='30003',
            user_profile=self.profile,
            status=QQBinding.STATUS_APPROVED,
            active_friend=friend,
        )

        tts_resp = self.client.post(
            '/api/bot/tts/',
            {'qq_id': '30003', 'enabled': True},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(tts_resp.status_code, 200)
        self.assertTrue(tts_resp.json()['tts_enabled'])

        mem_get = self.client.post(
            '/api/bot/memory/',
            {'qq_id': '30003', 'action': 'get'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(mem_get.json()['memory'], '喜欢喝乌龙茶')

        mem_clear = self.client.post(
            '/api/bot/memory/',
            {'qq_id': '30003', 'action': 'clear'},
            format='json',
            **self.bot_headers,
        )
        self.assertEqual(mem_clear.status_code, 200)
        friend.refresh_from_db()
        self.assertEqual(friend.memory, '')


@override_settings(
    BOT_API_SECRET='test-bot-secret',
    ADMIN_QQ_IDS={'999999'},
)
class NotificationAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user1 = User.objects.create_user(username='alice', password='StrongPassword123')
        self.profile1 = UserProfile.objects.create(user=self.user1)
        self.user2 = User.objects.create_user(username='bob', password='StrongPassword123')
        self.profile2 = UserProfile.objects.create(user=self.user2)
        self.staff = User.objects.create_user(
            username='admin',
            password='StrongPassword123',
            is_staff=True,
        )
        UserProfile.objects.create(user=self.staff)

    def test_qq_review_creates_notification_for_user(self):
        QQBinding.objects.create(
            qq_id='50005',
            user_profile=self.profile1,
            status=QQBinding.STATUS_PENDING,
        )
        resp = self.client.post(
            '/api/bot/admin/review/',
            {'admin_qq_id': '999999', 'action': 'approve', 'target_qq_id': '50005'},
            format='json',
            HTTP_X_BOT_SECRET='test-bot-secret',
        )
        self.assertEqual(resp.status_code, 200)

        notices = Notification.objects.filter(recipient=self.profile1)
        self.assertEqual(notices.count(), 1)
        notice = notices.first()
        self.assertEqual(notice.category, Notification.CATEGORY_QQ_BIND)
        self.assertFalse(notice.is_read)
        self.assertEqual(notice.link, '/user/profile/')

    def test_system_announcement_broadcast_and_user_isolation(self):
        announcement = SystemAnnouncement.objects.create(
            title='系统维护通知',
            content='今晚 23:00 进行例行维护。',
            is_published=True,
        )
        sent_count = announcement.publish_to_all_users()
        self.assertEqual(sent_count, 3)

        # 重复调用不应重复发送
        self.assertEqual(announcement.publish_to_all_users(), 0)

        # alice 查看未读数与列表并标记已读
        self.client.force_authenticate(user=self.user1)
        unread_resp = self.client.get('/api/notification/unread_count/')
        self.assertEqual(unread_resp.status_code, 200)
        self.assertEqual(unread_resp.json()['unread_count'], 1)

        list_resp = self.client.get('/api/notification/get_list/')
        self.assertEqual(list_resp.status_code, 200)
        items = list_resp.json()['notifications']
        self.assertEqual(len(items), 1)
        notice_id = items[0]['id']

        # bob 不能操作 alice 的通知
        self.client.force_authenticate(user=self.user2)
        bob_read = self.client.post('/api/notification/read/', {'notification_id': notice_id}, format='json')
        self.assertEqual(bob_read.status_code, 404)

        # alice 自己标为已读
        self.client.force_authenticate(user=self.user1)
        alice_read = self.client.post('/api/notification/read/', {'notification_id': notice_id}, format='json')
        self.assertEqual(alice_read.status_code, 200)
        self.assertEqual(alice_read.json()['unread_count'], 0)

        # 筛选未读应为空
        unread_list = self.client.get('/api/notification/get_list/', {'filter': 'unread'})
        self.assertEqual(len(unread_list.json()['notifications']), 0)

        # 删除通知
        del_resp = self.client.post('/api/notification/remove/', {'notification_id': notice_id}, format='json')
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(Notification.objects.filter(recipient=self.profile1).count(), 0)

    def test_admin_send_notification_endpoint(self):
        # 普通用户无权调用管理员发送接口
        self.client.force_authenticate(user=self.user1)
        forbidden = self.client.post(
            '/api/notification/send/',
            {'title': '越权通知', 'content': 'test'},
            format='json',
        )
        self.assertEqual(forbidden.status_code, 403)

        # 管理员定向发送给 bob
        self.client.force_authenticate(user=self.staff)
        ok = self.client.post(
            '/api/notification/send/',
            {'title': '定向通知', 'content': '欢迎使用 AIFriends', 'user_id': self.user2.id},
            format='json',
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()['sent_count'], 1)
        self.assertEqual(Notification.objects.filter(recipient=self.profile2).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.profile1).count(), 0)
