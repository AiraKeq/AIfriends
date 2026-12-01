from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from web.models.character import Character
from web.models.direct_message import DirectMessage
from web.models.follow import UserFollow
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


class FollowAndPrivacyAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.alice = User.objects.create_user(username='alice', password='StrongPassword123')
        self.alice_profile = UserProfile.objects.create(user=self.alice)
        self.bob = User.objects.create_user(username='bob', password='StrongPassword123')
        self.bob_profile = UserProfile.objects.create(user=self.bob)
        self.carol = User.objects.create_user(username='carol', password='StrongPassword123')
        self.carol_profile = UserProfile.objects.create(user=self.carol)

    def test_default_privacy_allows_viewing_follow_lists(self):
        self.assertTrue(self.alice_profile.show_following)
        self.assertTrue(self.alice_profile.show_followers)

        # bob 关注 alice，alice 关注 carol
        self.client.force_authenticate(user=self.bob)
        resp = self.client.post('/api/user/follow/toggle/', {'target_user_id': self.alice.id}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['is_following'])
        self.assertEqual(resp.json()['followers_count'], 1)

        self.client.force_authenticate(user=self.alice)
        resp2 = self.client.post('/api/user/follow/toggle/', {'target_user_id': self.carol.id}, format='json')
        self.assertEqual(resp2.status_code, 200)

        # 不能关注自己
        self_follow = self.client.post('/api/user/follow/toggle/', {'target_user_id': self.alice.id}, format='json')
        self.assertEqual(self_follow.status_code, 400)

        # carol 访问 alice 个人主页，可看到关注数与粉丝数，且默认可查看具体列表
        self.client.force_authenticate(user=self.carol)
        space_resp = self.client.get('/api/create/character/get_list/', {'user_id': self.alice.id, 'items_count': 0})
        self.assertEqual(space_resp.status_code, 200)
        profile_data = space_resp.json()['user_profile']
        self.assertEqual(profile_data['following_count'], 1)
        self.assertEqual(profile_data['followers_count'], 1)
        self.assertTrue(profile_data['can_view_following'])
        self.assertTrue(profile_data['can_view_followers'])

        following_list = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'following'})
        self.assertEqual(following_list.json()['result'], 'success')
        self.assertEqual([u['username'] for u in following_list.json()['users']], ['carol'])

        followers_list = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'followers'})
        self.assertEqual(followers_list.json()['result'], 'success')
        self.assertEqual([u['username'] for u in followers_list.json()['users']], ['bob'])

    def test_privacy_hides_lists_from_others_but_keeps_counts_and_self_access(self):
        UserFollow.objects.create(follower=self.bob_profile, following=self.alice_profile)
        UserFollow.objects.create(follower=self.alice_profile, following=self.carol_profile)

        # alice 关闭关注与粉丝可见性
        self.client.force_authenticate(user=self.alice)
        priv_resp = self.client.post(
            '/api/user/privacy/',
            {'show_following': False, 'show_followers': False},
            format='json',
        )
        self.assertEqual(priv_resp.status_code, 200)
        self.assertFalse(priv_resp.json()['show_following'])
        self.assertFalse(priv_resp.json()['show_followers'])

        # alice 本人仍可查看自己的关注与粉丝列表
        own_following = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'following'})
        self.assertEqual(own_following.json()['result'], 'success')
        self.assertEqual(len(own_following.json()['users']), 1)

        own_followers = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'followers'})
        self.assertEqual(own_followers.json()['result'], 'success')
        self.assertEqual(len(own_followers.json()['users']), 1)

        # 其他人看 alice 主页：仍能看到数量，但查看具体名单被拒绝
        self.client.force_authenticate(user=self.carol)
        space_resp = self.client.get('/api/create/character/get_list/', {'user_id': self.alice.id, 'items_count': 0})
        profile_data = space_resp.json()['user_profile']
        self.assertEqual(profile_data['following_count'], 1)
        self.assertEqual(profile_data['followers_count'], 1)
        self.assertFalse(profile_data['can_view_following'])
        self.assertFalse(profile_data['can_view_followers'])

        other_following = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'following'})
        self.assertEqual(other_following.json()['result'], 'forbidden')
        self.assertFalse(other_following.json()['can_view'])
        self.assertEqual(other_following.json()['users'], [])

        other_followers = self.client.get('/api/user/follow/list/', {'user_id': self.alice.id, 'type': 'followers'})
        self.assertEqual(other_followers.json()['result'], 'forbidden')
        self.assertFalse(other_followers.json()['can_view'])
        self.assertEqual(other_followers.json()['users'], [])

    def test_upload_and_reset_space_background(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile

        with tempfile.TemporaryDirectory() as tmp_media, override_settings(MEDIA_ROOT=tmp_media):
            self.client.force_authenticate(user=self.alice)
            img = SimpleUploadedFile('bg.png', b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', content_type='image/png')
            upload_resp = self.client.post(
                '/api/user/profile/space_background/',
                {'background_image': img, 'pos_y': 30, 'opacity': 45},
            )
            self.assertEqual(upload_resp.status_code, 200)
            self.assertEqual(upload_resp.json()['result'], 'success')
            self.assertIn('/media/user/backgrounds/', upload_resp.json()['space_background'])
            self.assertEqual(upload_resp.json()['space_bg_mode'], 'cover')
            self.assertEqual(upload_resp.json()['space_bg_pos_y'], 30)
            self.assertEqual(upload_resp.json()['space_bg_opacity'], 45)

            # 仅调整显示位置与淡化比例，不重新传文件
            adjust_resp = self.client.post(
                '/api/user/profile/space_background/',
                {'pos_y': 80, 'opacity': 20},
                format='json',
            )
            self.assertEqual(adjust_resp.status_code, 200)
            self.assertEqual(adjust_resp.json()['space_bg_mode'], 'cover')
            self.assertEqual(adjust_resp.json()['space_bg_pos_y'], 80)
            self.assertEqual(adjust_resp.json()['space_bg_opacity'], 20)

            space_resp = self.client.get('/api/create/character/get_list/', {'user_id': self.alice.id, 'items_count': 0})
            self.assertTrue(space_resp.json()['user_profile']['space_background'])
            self.assertEqual(space_resp.json()['user_profile']['space_bg_mode'], 'cover')
            self.assertEqual(space_resp.json()['user_profile']['space_bg_opacity'], 20)

            reset_resp = self.client.post('/api/user/profile/space_background/', {'reset': True}, format='json')
            self.assertEqual(reset_resp.status_code, 200)
            self.assertEqual(reset_resp.json()['space_background'], '')
            self.assertEqual(reset_resp.json()['space_bg_mode'], 'cover')
            self.assertEqual(reset_resp.json()['space_bg_opacity'], 30)

    def test_global_and_per_page_backgrounds(self):
        import tempfile
        from django.core.files.uploadedfile import SimpleUploadedFile

        with tempfile.TemporaryDirectory() as tmp_media, override_settings(MEDIA_ROOT=tmp_media):
            self.client.force_authenticate(user=self.alice)
            img1 = SimpleUploadedFile('global.png', b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', content_type='image/png')
            img2 = SimpleUploadedFile('home.png', b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', content_type='image/png')

            # 上传全局背景
            global_resp = self.client.post(
                '/api/user/backgrounds/',
                {'page_key': 'global', 'background_image': img1, 'pos_y': 40, 'opacity': 35},
            )
            self.assertEqual(global_resp.status_code, 200)
            bgs = global_resp.json()['backgrounds']
            self.assertIn('global', bgs)
            self.assertEqual(bgs['global']['pos_y'], 40)
            self.assertEqual(bgs['global']['opacity'], 35)

            # 上传首页独立背景
            home_resp = self.client.post(
                '/api/user/backgrounds/',
                {'page_key': 'homepage-index', 'background_image': img2, 'pos_y': 20, 'opacity': 50},
            )
            self.assertEqual(home_resp.status_code, 200)
            bgs = home_resp.json()['backgrounds']
            self.assertIn('global', bgs)
            self.assertIn('homepage-index', bgs)
            self.assertEqual(bgs['homepage-index']['opacity'], 50)

            # get_user_info 返回 backgrounds
            info_resp = self.client.get('/api/user/account/get_user_info/')
            self.assertEqual(info_resp.status_code, 200)
            self.assertIn('homepage-index', info_resp.json()['backgrounds'])

            # 清除首页独立背景，全局背景仍保留
            reset_home = self.client.post(
                '/api/user/backgrounds/',
                {'page_key': 'homepage-index', 'reset': True},
                format='json',
            )
            self.assertEqual(reset_home.status_code, 200)
            bgs = reset_home.json()['backgrounds']
            self.assertNotIn('homepage-index', bgs)
            self.assertIn('global', bgs)


class DirectMessageAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.alice = User.objects.create_user(username='alice', password='StrongPassword123')
        self.alice_profile = UserProfile.objects.create(user=self.alice)
        self.bob = User.objects.create_user(username='bob', password='StrongPassword123')
        self.bob_profile = UserProfile.objects.create(user=self.bob)

    def test_non_mutual_limited_to_one_message_and_mutual_unlimited(self):
        # 仅 alice 关注 bob（非互相关注）
        UserFollow.objects.create(follower=self.alice_profile, following=self.bob_profile)

        # alice 发第 1 条成功
        self.client.force_authenticate(user=self.alice)
        first = self.client.post(
            '/api/message/send/',
            {'peer_user_id': self.bob.id, 'content': '你好，交个朋友吧'},
            format='json',
        )
        self.assertEqual(first.status_code, 200)
        self.assertFalse(first.json()['is_mutual'])
        self.assertFalse(first.json()['can_send'])

        # alice 发第 2 条被拒绝
        second = self.client.post(
            '/api/message/send/',
            {'peer_user_id': self.bob.id, 'content': '第二条消息'},
            format='json',
        )
        self.assertEqual(second.status_code, 403)
        self.assertEqual(second.json()['result'], 'forbidden')

        # bob 未读数为 1；读取聊天记录后自动标为已读
        self.client.force_authenticate(user=self.bob)
        unread = self.client.get('/api/message/unread_count/')
        self.assertEqual(unread.json()['unread_count'], 1)

        history = self.client.get('/api/message/history/', {'peer_user_id': self.alice.id})
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.json()['unread_count'], 0)
        self.assertEqual(len(history.json()['messages']), 1)

        # bob 回关 alice -> 成为互相关注，双方均可无限发送消息
        UserFollow.objects.create(follower=self.bob_profile, following=self.alice_profile)

        self.client.force_authenticate(user=self.alice)
        third = self.client.post(
            '/api/message/send/',
            {'peer_user_id': self.bob.id, 'content': '太好了我们互关啦'},
            format='json',
        )
        self.assertEqual(third.status_code, 200)
        self.assertTrue(third.json()['is_mutual'])
        self.assertTrue(third.json()['can_send'])

        fourth = self.client.post(
            '/api/message/send/',
            {'peer_user_id': self.bob.id, 'content': '再发一条也没问题'},
            format='json',
        )
        self.assertEqual(fourth.status_code, 200)
        self.assertEqual(DirectMessage.objects.filter(sender=self.alice_profile, receiver=self.bob_profile).count(), 3)

        # 会话列表可正常返回
        conv_resp = self.client.get('/api/message/conversations/')
        self.assertEqual(conv_resp.status_code, 200)
        self.assertEqual(len(conv_resp.json()['conversations']), 1)
        self.assertTrue(conv_resp.json()['conversations'][0]['is_mutual'])
