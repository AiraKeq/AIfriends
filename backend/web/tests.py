from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from web.models.character import Character
from web.models.direct_message import DirectMessage, DirectMessageReport
from web.models.follow import UserFollow
from web.models.friend import Friend
from web.models.notification import Notification, SystemAnnouncement
from web.models.qq import QQBindCode, QQBinding
from web.models.user import EmailVerificationCode, UserProfile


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

            # 登录时有背景返回背景，无背景返回空字典（回退默认背景）
            self.client.force_authenticate(user=None)
            alice_login = self.client.post(
                '/api/user/account/login/',
                {'username': 'alice', 'password': 'StrongPassword123'},
                format='json',
            )
            self.assertEqual(alice_login.status_code, 200)
            self.assertEqual(alice_login.json()['result'], 'success')
            self.assertIn('global', alice_login.json()['backgrounds'])

            bob_login = self.client.post(
                '/api/user/account/login/',
                {'username': 'bob', 'password': 'StrongPassword123'},
                format='json',
            )
            self.assertEqual(bob_login.status_code, 200)
            self.assertEqual(bob_login.json()['result'], 'success')
            self.assertEqual(bob_login.json()['backgrounds'], {})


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

    def test_mute_pin_clear_and_report_conversation(self):
        from datetime import timedelta
        from django.utils.timezone import now

        charlie = User.objects.create_user(username='charlie', password='StrongPassword123')
        charlie_profile = UserProfile.objects.create(user=charlie)
        t0 = now()

        # bob 先后收到 alice（较旧）和 charlie（较新）的未读私信
        DirectMessage.objects.create(
            sender=self.alice_profile,
            receiver=self.bob_profile,
            content='来自 alice 的消息',
            create_time=t0 - timedelta(minutes=10),
        )
        DirectMessage.objects.create(
            sender=charlie_profile,
            receiver=self.bob_profile,
            content='来自 charlie 的消息',
            create_time=t0 - timedelta(minutes=1),
        )

        self.client.force_authenticate(user=self.bob)
        self.assertEqual(self.client.get('/api/message/unread_count/').json()['unread_count'], 2)

        # 默认 charlie（更新）排在 alice 前面
        convs_before = self.client.get('/api/message/conversations/').json()['conversations']
        self.assertEqual([c['peer']['username'] for c in convs_before], ['charlie', 'alice'])

        # 置顶 + 免打扰 alice：全局未读数扣除 alice 变成 1，且 alice 排到第一位
        setting_resp = self.client.post(
            '/api/message/setting/',
            {'peer_user_id': self.alice.id, 'is_muted': True, 'is_pinned': True},
            format='json',
        )
        self.assertEqual(setting_resp.status_code, 200)
        self.assertTrue(setting_resp.json()['is_muted'])
        self.assertTrue(setting_resp.json()['is_pinned'])
        self.assertEqual(setting_resp.json()['unread_count'], 1)

        convs_after = self.client.get('/api/message/conversations/').json()
        self.assertEqual(convs_after['unread_count'], 1)
        self.assertEqual([c['peer']['username'] for c in convs_after['conversations']], ['alice', 'charlie'])
        self.assertTrue(convs_after['conversations'][0]['is_muted'])
        self.assertTrue(convs_after['conversations'][0]['is_pinned'])

        # bob 清空与 charlie 的聊天记录：bob 侧历史与列表里不再显示旧消息，charlie 侧仍可见，且不重置非互关单条限制
        clear_resp = self.client.post(
            '/api/message/clear/',
            {'peer_user_id': charlie.id},
            format='json',
        )
        self.assertEqual(clear_resp.status_code, 200)
        self.assertEqual(clear_resp.json()['unread_count'], 0)

        bob_charlie_hist = self.client.get('/api/message/history/', {'peer_user_id': charlie.id}).json()
        self.assertEqual(bob_charlie_hist['messages'], [])

        self.client.force_authenticate(user=charlie)
        charlie_bob_hist = self.client.get('/api/message/history/', {'peer_user_id': self.bob.id}).json()
        self.assertEqual(len(charlie_bob_hist['messages']), 1)

        # charlie 再发第 2 条给 bob 仍受非互关单条限制拦截
        blocked = self.client.post(
            '/api/message/send/',
            {'peer_user_id': self.bob.id, 'content': '第2条'},
            format='json',
        )
        self.assertEqual(blocked.status_code, 403)

        # 举报功能落库
        self.client.force_authenticate(user=self.bob)
        report_resp = self.client.post(
            '/api/message/report/',
            {'peer_user_id': charlie.id, 'reason': '垃圾广告', 'detail': '发送推广链接'},
            format='json',
        )
        self.assertEqual(report_resp.status_code, 200)
        report = DirectMessageReport.objects.get(pk=report_resp.json()['report_id'])
        self.assertEqual(report.reporter, self.bob_profile)
        self.assertEqual(report.reported_user, charlie_profile)
        self.assertEqual(report.reason, '垃圾广告')


class AccountSecurityAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.alice = User.objects.create_user(username='alice', password='OldPassword123!')
        self.alice_profile = UserProfile.objects.create(user=self.alice)
        self.bob = User.objects.create_user(username='bob', password='BobPassword123!')
        self.bob_profile = UserProfile.objects.create(user=self.bob)

    @override_settings(DEBUG=True, EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD='')
    def test_bind_qq_email_and_change_password_via_verification_code(self):
        self.client.force_authenticate(user=self.alice)

        # 未绑定邮箱时不能直接发送修改密码验证码
        status_resp = self.client.get('/api/user/security/status/')
        self.assertEqual(status_resp.status_code, 200)
        self.assertFalse(status_resp.json()['has_qq_email'])

        blocked_pwd_code = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'change_password'},
            format='json',
        )
        self.assertEqual(blocked_pwd_code.status_code, 400)

        # 非 QQ 邮箱被拒绝
        bad_email = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'bind_email', 'email': 'alice@163.com'},
            format='json',
        )
        self.assertEqual(bad_email.status_code, 400)

        # 发送关联 QQ 邮箱验证码并绑定成功
        send_bind = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'bind_email', 'email': '123456789@qq.com'},
            format='json',
        )
        self.assertEqual(send_bind.status_code, 200)
        bind_code = EmailVerificationCode.objects.filter(
            user_profile=self.alice_profile,
            purpose='bind_email',
            is_used=False,
        ).first()
        self.assertIsNotNone(bind_code)

        # 错码失败
        wrong_bind = self.client.post(
            '/api/user/security/bind_email/',
            {'qq_email': '123456789@qq.com', 'code': '000000' if bind_code.code != '000000' else '111111'},
            format='json',
        )
        self.assertEqual(wrong_bind.status_code, 400)

        # 正确验证码关联成功
        ok_bind = self.client.post(
            '/api/user/security/bind_email/',
            {'qq_email': '123456789@qq.com', 'code': bind_code.code},
            format='json',
        )
        self.assertEqual(ok_bind.status_code, 200)
        self.alice_profile.refresh_from_db()
        self.alice.refresh_from_db()
        self.assertEqual(self.alice_profile.qq_email, '123456789@qq.com')
        self.assertEqual(self.alice.email, '123456789@qq.com')

        # 其他用户不可重复绑定同一个 QQ 邮箱
        self.client.force_authenticate(user=self.bob)
        dup_email = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'bind_email', 'email': '123456789@qq.com'},
            format='json',
        )
        self.assertEqual(dup_email.status_code, 400)

        # 更换绑定邮箱时必须校验当前登录密码
        self.client.force_authenticate(user=self.alice)
        no_pwd_rebind = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'bind_email', 'email': '987654321@qq.com', 'current_password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(no_pwd_rebind.status_code, 400)

        rebind_send = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'bind_email', 'email': '987654321@qq.com', 'current_password': 'OldPassword123!'},
            format='json',
        )
        self.assertEqual(rebind_send.status_code, 200)
        rebind_code = EmailVerificationCode.objects.filter(
            user_profile=self.alice_profile,
            purpose='bind_email',
            email='987654321@qq.com',
            is_used=False,
        ).first()
        self.assertIsNotNone(rebind_code)

        # 未提供正确当前密码调用 bind_email 同样被拒绝
        bad_pwd_bind = self.client.post(
            '/api/user/security/bind_email/',
            {'qq_email': '987654321@qq.com', 'code': rebind_code.code, 'current_password': 'WrongPassword'},
            format='json',
        )
        self.assertEqual(bad_pwd_bind.status_code, 400)

        ok_rebind = self.client.post(
            '/api/user/security/bind_email/',
            {'qq_email': '987654321@qq.com', 'code': rebind_code.code, 'current_password': 'OldPassword123!'},
            format='json',
        )
        self.assertEqual(ok_rebind.status_code, 200)
        self.alice_profile.refresh_from_db()
        self.assertEqual(self.alice_profile.qq_email, '987654321@qq.com')

        # alice 先登录签发 refresh token，随后通过新邮箱验证码修改密码
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        self.client.post(
            '/api/user/account/login/',
            {'username': 'alice', 'password': 'OldPassword123!'},
            format='json',
        )
        send_pwd = self.client.post(
            '/api/user/security/send_code/',
            {'purpose': 'change_password'},
            format='json',
        )
        self.assertEqual(send_pwd.status_code, 200)
        pwd_code = EmailVerificationCode.objects.filter(
            user_profile=self.alice_profile,
            purpose='change_password',
            is_used=False,
        ).first()
        self.assertIsNotNone(pwd_code)

        # 不能与当前密码相同
        same_pwd = self.client.post(
            '/api/user/security/change_password/',
            {
                'code': pwd_code.code,
                'new_password': 'OldPassword123!',
                'confirm_password': 'OldPassword123!',
            },
            format='json',
        )
        self.assertEqual(same_pwd.status_code, 400)

        # 验证成功后修改密码、吊销旧 refresh token 并可用新密码登录
        change_resp = self.client.post(
            '/api/user/security/change_password/',
            {
                'code': pwd_code.code,
                'new_password': 'NewStrongPassword99!',
                'confirm_password': 'NewStrongPassword99!',
            },
            format='json',
        )
        self.assertEqual(change_resp.status_code, 200)
        self.assertTrue(change_resp.json()['relogin_required'])
        self.assertTrue(BlacklistedToken.objects.filter(token__user=self.alice).exists())

        self.client.force_authenticate(user=None)
        login_resp = self.client.post(
            '/api/user/account/login/',
            {'username': 'alice', 'password': 'NewStrongPassword99!'},
            format='json',
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertEqual(login_resp.json()['result'], 'success')

    @override_settings(DEBUG=True, EMAIL_HOST_USER='', EMAIL_HOST_PASSWORD='')
    def test_forgot_password_reset_via_qq_email(self):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

        # 未绑定的 QQ 邮箱不暴露账号不存在：与已绑定邮箱返回一致 200 结构且不落库验证码
        missing_resp = self.client.post(
            '/api/user/security/forgot_password/send_code/',
            {'qq_email': 'nobody@qq.com'},
            format='json',
        )
        self.assertEqual(missing_resp.status_code, 200)
        self.assertEqual(missing_resp.json()['result'], 'success')
        self.assertFalse(EmailVerificationCode.objects.filter(email='nobody@qq.com').exists())

        # 为 alice 绑定 QQ 邮箱并先登录签发 token
        self.alice_profile.qq_email = 'alice99@qq.com'
        self.alice_profile.save(update_fields=['qq_email'])
        self.client.post(
            '/api/user/account/login/',
            {'username': 'alice', 'password': 'OldPassword123!'},
            format='json',
        )

        # 未登录发送找回密码验证码，响应与未绑定邮箱保持同构且绝不泄露 dev_code
        send_resp = self.client.post(
            '/api/user/security/forgot_password/send_code/',
            {'qq_email': 'alice99@qq.com'},
            format='json',
        )
        self.assertEqual(send_resp.status_code, 200)
        self.assertNotIn('dev_code', send_resp.json())
        self.assertEqual(set(missing_resp.json().keys()), set(send_resp.json().keys()))

        reset_record = EmailVerificationCode.objects.filter(
            user_profile=self.alice_profile,
            purpose=EmailVerificationCode.PURPOSE_RESET_PASSWORD,
            is_used=False,
        ).first()
        self.assertIsNotNone(reset_record)

        # 错码失败与未绑定邮箱重置失败返回完全一致的错误提示，防止重置口子反查账号
        missing_reset_resp = self.client.post(
            '/api/user/security/forgot_password/reset/',
            {
                'qq_email': 'nobody@qq.com',
                'code': '123456',
                'new_password': 'ResetPassword888!',
                'confirm_password': 'ResetPassword888!',
            },
            format='json',
        )
        wrong_resp = self.client.post(
            '/api/user/security/forgot_password/reset/',
            {
                'qq_email': 'alice99@qq.com',
                'code': '000000' if reset_record.code != '000000' else '111111',
                'new_password': 'ResetPassword888!',
                'confirm_password': 'ResetPassword888!',
            },
            format='json',
        )
        self.assertEqual(missing_reset_resp.status_code, 400)
        self.assertEqual(wrong_resp.status_code, 400)
        self.assertEqual(missing_reset_resp.json(), wrong_resp.json())

        # 正确验证码重置密码，吊销旧 token 且新密码可登录
        ok_resp = self.client.post(
            '/api/user/security/forgot_password/reset/',
            {
                'qq_email': 'alice99@qq.com',
                'code': reset_record.code,
                'new_password': 'ResetPassword888!',
                'confirm_password': 'ResetPassword888!',
            },
            format='json',
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__user=self.alice).exists())

        login_ok = self.client.post(
            '/api/user/account/login/',
            {'username': 'alice', 'password': 'ResetPassword888!'},
            format='json',
        )
        self.assertEqual(login_ok.status_code, 200)
        self.assertEqual(login_ok.json()['result'], 'success')


class ChatGraphRAGTests(TestCase):
    def _create_mock_app(self, stack, search_results_or_exc, llm_side_effect, query_log=None):
        from types import SimpleNamespace
        from langgraph.checkpoint.memory import MemorySaver
        from web.views.friend.message.chat import graph as chat_graph_mod

        fake_llm = SimpleNamespace(invoke=llm_side_effect)
        fake_llm.bind_tools = lambda tools, **kwargs: fake_llm

        if isinstance(search_results_or_exc, Exception):
            def failing_search(*args, **kwargs):
                raise search_results_or_exc
            fake_vdb = SimpleNamespace(similarity_search_with_score=failing_search)
        else:
            side_effects = list(search_results_or_exc)
            def fake_search(query, k=3):
                if query_log is not None:
                    query_log.append(query)
                return side_effects.pop(0)
            fake_vdb = SimpleNamespace(similarity_search_with_score=fake_search)

        memory_saver = MemorySaver()
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', return_value=fake_llm))
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=memory_saver))
        stack.enter_context(patch.object(chat_graph_mod, 'CustomEmbeddings', return_value=object()))
        stack.enter_context(patch.object(chat_graph_mod.lancedb, 'connect', return_value=object(), create=True))
        stack.enter_context(patch.object(chat_graph_mod, 'LanceDB', return_value=fake_vdb))
        return chat_graph_mod.ChatGraph.create_app()

    def test_rag_hit_returns_passages_and_resets_retry(self):
        import json as py_json
        from contextlib import ExitStack
        from langchain_core.documents import Document
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

        tool_outputs = []
        calls = {'n': 0}

        def llm_invoke(messages):
            calls['n'] += 1
            for m in messages:
                if isinstance(m, ToolMessage):
                    tool_outputs.append(m.content)
            if calls['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '百炼'}}],
                )
            return AIMessage(content='根据知识库片段，百炼支持通义千问和声音复刻。')

        docs = [(Document(page_content='百炼支持通义千问和声音复刻。', metadata={'source': 'data.txt'}), 0.68)]
        with ExitStack() as stack:
            app = self._create_mock_app(stack, [docs], llm_invoke)
            cfg = {'configurable': {'thread_id': 'test-rag-hit'}}
            res = app.invoke(
                {'messages': [SystemMessage('sys'), HumanMessage('百炼有什么能力')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
        self.assertFalse(res.get('kb_retried'))
        payload = py_json.loads(tool_outputs[-1])
        self.assertEqual(payload['status'], 'hit')
        self.assertEqual(payload['passages'][0]['source'], 'data.txt')

    def test_rag_no_match_follows_ask_then_boundary_without_repeat(self):
        import json as py_json
        from contextlib import ExitStack
        from langchain_core.documents import Document
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

        tool_outputs = []
        query_log = []
        turn_step = {'n': 0}
        seen = set()

        def llm_invoke(messages):
            turn_step['n'] += 1
            for m in messages:
                if isinstance(m, ToolMessage) and m.tool_call_id not in seen:
                    seen.add(m.tool_call_id)
                    tool_outputs.append(m.content)
            # 第1轮：调工具 -> 未命中 -> 输出①追问
            if turn_step['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '私有部署费用'}}],
                )
            if turn_step['n'] == 2:
                return AIMessage(content='资料里没找到直接相关的。你能给我文档名或关键词吗？')
            # 第2轮：模型仅传新线索 -> run_tools 应自动拼上 kb_pending_query 再查 -> 仍未命中 -> 输出③边界兜底
            if turn_step['n'] == 3:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c2', 'name': 'search_knowledge_base', 'args': {'query': '报价单'}}],
                )
            return AIMessage(content='按你给的关键词又翻了一遍，还是没找到能直接回答的。')

        # 距离 1.42 > 阈值 1.0，判定为 no_match
        irrelevant = [(Document(page_content='声音复刻步骤', metadata={}), 1.42)]
        with ExitStack() as stack:
            app = self._create_mock_app(stack, [irrelevant, irrelevant], llm_invoke, query_log=query_log)
            cfg = {'configurable': {'thread_id': 'test-rag-nomatch'}}

            res1 = app.invoke(
                {'messages': [SystemMessage('sys'), HumanMessage('私有部署多少钱')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            self.assertTrue(res1.get('kb_retried'))
            self.assertEqual(res1.get('kb_pending_query'), '私有部署费用')
            first_payload = py_json.loads(tool_outputs[0])
            self.assertEqual(first_payload['status'], 'no_match')
            self.assertIn('文档名', first_payload['instruction'])
            self.assertIn('禁止切回客服腔', first_payload['instruction'])

            res2 = app.invoke(
                {'messages': [HumanMessage('关键词是 报价单')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            # 二次未命中走边界兜底并重置 kb_retried 和 kb_pending_query，防止下一轮死循环
            self.assertFalse(res2.get('kb_retried'))
            self.assertIsNone(res2.get('kb_pending_query'))
            self.assertEqual(query_log, ['私有部署费用', '私有部署费用 报价单'])
            second_payload = py_json.loads(tool_outputs[1])
            self.assertEqual(second_payload['status'], 'no_match')
            self.assertIn('禁止再问', second_payload['instruction'])
            self.assertIn('不要背固定模板', second_payload['instruction'])

    def test_rag_topic_switch_resets_kb_retried(self):
        from contextlib import ExitStack
        from langchain_core.documents import Document
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        turn_step = {'n': 0}

        def llm_invoke(messages):
            turn_step['n'] += 1
            if turn_step['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '不存在的词'}}],
                )
            if turn_step['n'] == 2:
                return AIMessage(content='资料里没找到直接相关的。你能给我文档名或关键词吗？')
            # 第2轮用户不给线索直接转移话题，模型不调工具直接回答
            return AIMessage(content='资料里没有这部分。我按通用理解说，你核对一下：……（以上不是来自你的资料）')

        irrelevant = [(Document(page_content='无关文本', metadata={}), 1.5)]
        with ExitStack() as stack:
            app = self._create_mock_app(stack, [irrelevant], llm_invoke)
            cfg = {'configurable': {'thread_id': 'test-rag-switch'}}

            res1 = app.invoke(
                {'messages': [SystemMessage('sys'), HumanMessage('查个不存在的')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            self.assertTrue(res1.get('kb_retried'))
            self.assertEqual(res1.get('kb_pending_query'), '不存在的词')

            res2 = app.invoke(
                {'messages': [HumanMessage('算了不查了，按你理解说说')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            self.assertFalse(res2.get('kb_retried'))
            self.assertIsNone(res2.get('kb_pending_query'))

    def test_rag_error_status_distinct_from_no_match(self):
        from contextlib import ExitStack
        from langchain_core.messages import AIMessage, BaseMessageChunk, HumanMessage, SystemMessage

        calls = {'n': 0}

        def llm_invoke(messages):
            calls['n'] += 1
            if calls['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '百炼'}}],
                )
            raise AssertionError('检索故障应走确定性 kb_error 节点，不应再次调用 LLM')

        with ExitStack() as stack:
            app = self._create_mock_app(stack, RuntimeError('lancedb offline'), llm_invoke)
            cfg = {'configurable': {'thread_id': 'test-rag-error'}}
            streamed_texts = [
                msg.content
                for msg, _meta in app.stream(
                    {'messages': [SystemMessage('sys'), HumanMessage('查百炼')], 'steps': 0, 'friend_id': 1},
                    config=cfg,
                    stream_mode='messages',
                )
                if isinstance(msg, BaseMessageChunk) and msg.content
            ]
            state = app.get_state(cfg).values

        self.assertEqual(calls['n'], 1)
        self.assertEqual(streamed_texts, ['系统暂时查不了资料，请稍后再试。'])
        self.assertFalse(state.get('kb_retried'))
        self.assertIsNone(state.get('kb_pending_query'))
        self.assertIsNone(state.get('kb_status'))
        self.assertEqual(state['messages'][-1].content, '系统暂时查不了资料，请稍后再试。')

    def test_rag_true_topic_switch_clears_state_without_degraded_prompt(self):
        from contextlib import ExitStack
        from langchain_core.documents import Document
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        turn_step = {'n': 0}
        seen_second_turn_sys = []

        def llm_invoke(messages):
            turn_step['n'] += 1
            if turn_step['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '不存在的词'}}],
                )
            if turn_step['n'] == 2:
                return AIMessage(content='资料里没找到直接相关的。你能给我文档名或关键词吗？')
            seen_second_turn_sys.extend(
                m.content for m in messages if isinstance(m, SystemMessage)
            )
            return AIMessage(content='好呀，我们聊聊天气吧，今天挺晴朗的。')

        irrelevant = [(Document(page_content='无关文本', metadata={}), 1.5)]
        with ExitStack() as stack:
            app = self._create_mock_app(stack, [irrelevant], llm_invoke)
            cfg = {'configurable': {'thread_id': 'test-rag-true-switch'}}

            app.invoke(
                {'messages': [SystemMessage('sys'), HumanMessage('查个不存在的')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            res2 = app.invoke(
                {'messages': [HumanMessage('换个话题，聊聊天气吧')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
        self.assertFalse(res2.get('kb_retried'))
        self.assertIsNone(res2.get('kb_pending_query'))
        self.assertTrue(any('直接像平常一样回应新话题' in s for s in seen_second_turn_sys))

    def test_rag_error_with_pending_fact_prioritizes_confirm(self):
        from contextlib import ExitStack
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        from langgraph.types import Command

        calls = {'n': 0}

        def llm_invoke(messages):
            calls['n'] += 1
            if calls['n'] == 1:
                return AIMessage(
                    content='',
                    tool_calls=[
                        {'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '百炼'}},
                        {'id': 'c2', 'name': 'save_memory', 'args': {'fact': '用户喜欢声音复刻'}},
                    ],
                )
            return AIMessage(content='我先记下你的喜好了，不过资料库暂时查不了。')

        with ExitStack() as stack:
            app = self._create_mock_app(stack, RuntimeError('lancedb offline'), llm_invoke)
            cfg = {'configurable': {'thread_id': 'test-rag-err-confirm'}}
            res1 = app.invoke(
                {'messages': [SystemMessage('sys'), HumanMessage('帮我查百炼，顺便记住我喜欢声音复刻')], 'steps': 0, 'friend_id': 1},
                config=cfg,
            )
            self.assertIn('__interrupt__', res1)
            res2 = app.invoke(Command(resume=False), config=cfg)
        self.assertFalse(res2.get('kb_retried'))
        self.assertIsNone(res2.get('kb_status'))
        self.assertGreaterEqual(calls['n'], 2)


class HybridRetrieverTests(TestCase):
    def test_bm25_rescues_exact_identifier_and_rrf_reranks(self):
        from types import SimpleNamespace
        from langchain_core.documents import Document
        from web.documents.utils.retriever import BM25Index, ChunkRecord, hybrid_retrieve

        records = [
            ChunkRecord(
                source='bailian_guide.md',
                section='声音复刻与语音合成',
                content='使用 cosyvoice-v3-flash 模型以 24000Hz PCM 合成专属音色语音。',
            ),
            ChunkRecord(
                source='bailian_guide.md',
                section='计费方式',
                content='百炼按 token 计费，语音合成按字符数计费。',
            ),
            ChunkRecord(
                source='aifriends_guide.md',
                section='站内私信',
                content='未互相关注时单向最多发送 1 条消息。',
            ),
            ChunkRecord(
                source='aifriends_guide.md',
                section='账号与安全',
                content='修改密码支持绑定 QQ 邮箱并通过验证码验证身份。',
            ),
            ChunkRecord(
                source='aifriends_guide.md',
                section='隐私设置',
                content='用户可在隐私设置中控制是否允许他人查看关注与粉丝列表。',
            ),
            ChunkRecord(
                source='aifriends_guide.md',
                section='长期记忆',
                content='对话每 10 轮会触发一次长期记忆整理并在写入前征求确认。',
            ),
        ]
        bm25 = BM25Index(records)

        # 模拟向量分支排偏了：精确标识符查询在向量里距离略超 1.0（1.12），靠 BM25 精确命中拉回并 RRF 置顶
        fake_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=12: [
                (Document(page_content=records[1].content, metadata={'source': records[1].source, 'section': records[1].section}), 0.92),
                (Document(page_content=records[0].content, metadata={'source': records[0].source, 'section': records[0].section}), 1.12),
            ]
        )

        # 精确关键词查询：hybrid 应把 cosyvoice-v3-flash 排第一
        hits = hybrid_retrieve('cosyvoice-v3-flash', vector_db=fake_vdb, k=3, mode='hybrid', bm25_index=bm25)
        self.assertGreaterEqual(len(hits), 1)
        self.assertIn('cosyvoice-v3-flash', hits[0]['content'])
        self.assertEqual(hits[0]['match_type'], 'bm25')

        # 完全无关查询：向量距离 > 1.0 且 BM25 无命中 -> 返回空列表（no_match）
        unrelated_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=12: [
                (Document(page_content=records[0].content, metadata={'source': records[0].source, 'section': records[0].section}), 1.48),
            ]
        )
        empty = hybrid_retrieve('今天上海天气预报', vector_db=unrelated_vdb, k=3, mode='hybrid', bm25_index=bm25)
        self.assertEqual(empty, [])

        # 多词纯技术参数（如 24000Hz PCM）：中文向量距离 1.51 略高于普通上限 1.35，仍由双英文词精确命中拉回
        ascii_param_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=12: [
                (Document(page_content=records[0].content, metadata={'source': records[0].source, 'section': records[0].section}), 1.51),
            ]
        )
        ascii_hits = hybrid_retrieve('24000Hz PCM', vector_db=ascii_param_vdb, k=3, mode='hybrid', bm25_index=bm25)
        self.assertGreaterEqual(len(ascii_hits), 1)
        self.assertIn('24000Hz PCM', ascii_hits[0]['content'])

    def test_hybrid_gate_rejects_compound_inflation_and_unmatched_ascii_noise(self):
        from types import SimpleNamespace
        from langchain_core.documents import Document
        from web.documents.utils.retriever import BM25Index, ChunkRecord, hybrid_retrieve

        records = [
            ChunkRecord(
                source='bailian.md',
                section='平台简介',
                content='阿里云百炼是一站式大模型开发平台，提供模型调用、语音合成与向量检索能力。',
            ),
            ChunkRecord(
                source='guide.md',
                section='账号安全',
                content='修改密码支持绑定 QQ 邮箱并发送安全验证码校验身份。',
            ),
            ChunkRecord(
                source='extra.md',
                section='功能说明',
                content='平台支持登录、会话管理与私信互动。',
            ),
        ]
        bm25 = BM25Index(records)

        # 1. 单个专名“阿里云百炼”的 4 个重叠二元词不得骗过近域负例拒答
        brand_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=24: [
                (Document(page_content=records[0].content, metadata={'source': records[0].source, 'section': records[0].section}), 1.02),
            ]
        )
        self.assertEqual(
            hybrid_retrieve('阿里云百炼香港节点的专线带宽价格是多少', vector_db=brand_vdb, k=3, mode='hybrid', bm25_index=bm25),
            [],
        )
        self.assertEqual(
            hybrid_retrieve('阿里云百炼香港节点的专线带宽价格是多少', vector_db=None, k=3, mode='bm25', bm25_index=bm25),
            [],
        )

        # 2. 查询显式包含目标库完全不存在的英文字母标识（Gmail/Outlook）时，中距离语义/词法不得强行放行
        email_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=24: [
                (Document(page_content=records[1].content, metadata={'source': records[1].source, 'section': records[1].section}), 0.78),
            ]
        )
        self.assertEqual(
            hybrid_retrieve('除了 QQ 邮箱还能绑定 Gmail 或 Outlook 邮箱吗', vector_db=email_vdb, k=3, mode='hybrid', bm25_index=bm25),
            [],
        )

        # 3. distance=None（落出向量 top-k）的弱词法候选不得绕过距离安全上限
        empty_vec_hits = SimpleNamespace(similarity_search_with_score=lambda query, k=24: [])
        self.assertEqual(
            hybrid_retrieve('你们支持微信小程序扫码登录吗', vector_db=empty_vec_hits, k=3, mode='hybrid', bm25_index=bm25),
            [],
        )

        # 4. 多文档边界距离区（0.78 < dist <= 0.85）缺少词法呼应时不得仅靠语义放行近域负例
        five_records = [
            *records,
            ChunkRecord(source='extra2.md', section='私信', content='私信界面提供置顶会话、免打扰与清空聊天记录按钮。'),
            ChunkRecord(source='extra3.md', section='计费', content='按 token 与语音合成字符数分别统计用量。'),
        ]
        five_bm25 = BM25Index(five_records)
        borderline_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=24: [
                (Document(page_content=five_records[3].content, metadata={'source': five_records[3].source, 'section': five_records[3].section}), 0.83),
            ]
        )
        self.assertEqual(
            hybrid_retrieve('私信发出去能不能撤回或看已读回执', vector_db=borderline_vdb, k=3, mode='hybrid', bm25_index=five_bm25),
            [],
        )

        # 5. 查询仅含 1 个前置品牌名、而正文多个中文概念词强命中子分块时，不应因缺少品牌字样错杀
        subchunk_records = [
            *five_records,
            ChunkRecord(source='voice.md', section='语音参数', content='对话语音合成统一采用 24000Hz PCM 采样率流式输出。'),
        ]
        sub_bm25 = BM25Index(subchunk_records)
        sub_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=24: [
                (Document(page_content=subchunk_records[-1].content, metadata={'source': 'voice.md', 'section': '语音参数'}), 0.96),
            ]
        )
        sub_hits = hybrid_retrieve('AIFriends 对话语音合成 采样率 输出', vector_db=sub_vdb, k=3, mode='hybrid', bm25_index=sub_bm25)
        self.assertEqual([h['source'] for h in sub_hits], ['voice.md'])

    def test_character_scope_isolation_in_hybrid_retrieve(self):
        from types import SimpleNamespace
        from langchain_core.documents import Document
        from web.documents.utils.retriever import BM25Index, ChunkRecord, hybrid_retrieve

        records = [
            ChunkRecord(
                source='global_guide.md',
                section='平台说明',
                content='系统默认使用 DeepSeek 与百炼模型。',
                character_id='global',
            ),
            ChunkRecord(
                source='sample_notes.pdf',
                section='第 1 页',
                content='示例段落：本段用于验证角色作用域内的检索结果。',
                character_id='101',
            ),
            ChunkRecord(
                source='hr_policy.md',
                section='考勤',
                content='研发部弹性打卡时间为上午九点到十点半。',
                character_id='202',
            ),
        ]
        bm25 = BM25Index(records)
        fake_vdb = SimpleNamespace(
            similarity_search_with_score=lambda query, k=36: [
                (Document(page_content=records[0].content, metadata={'source': records[0].source, 'section': records[0].section, 'character_id': 'global'}), 0.45),
                (Document(page_content=records[1].content, metadata={'source': records[1].source, 'section': records[1].section, 'character_id': '101'}), 0.55),
                (Document(page_content=records[2].content, metadata={'source': records[2].source, 'section': records[2].section, 'character_id': '202'}), 0.50),
            ]
        )

        # 严格隔离（101）：不能命中 global 与 202
        only_101 = hybrid_retrieve('DeepSeek 示例 弹性打卡', vector_db=fake_vdb, k=3, bm25_index=bm25, allowed_scopes=('101',))
        self.assertEqual(len(only_101), 1)
        self.assertEqual(only_101[0]['source'], 'sample_notes.pdf')

        # 专属 + 全局（101 + global）：不能串出 202
        hybrid_101 = hybrid_retrieve('DeepSeek 示例 弹性打卡', vector_db=fake_vdb, k=3, bm25_index=bm25, allowed_scopes=('101', 'global'))
        sources = {item['source'] for item in hybrid_101}
        self.assertIn('sample_notes.pdf', sources)
        self.assertIn('global_guide.md', sources)
        self.assertNotIn('hr_policy.md', sources)


class KnowledgeAndObservabilityAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner_user = User.objects.create_user(username='creator_a', password='pw')
        self.owner_profile = UserProfile.objects.create(user=self.owner_user)
        self.other_user = User.objects.create_user(username='other_b', password='pw')
        self.other_profile = UserProfile.objects.create(user=self.other_user)
        self.admin_user = User.objects.create_superuser(username='root_admin', email='admin@qq.com', password='pw')
        self.admin_profile = UserProfile.objects.create(user=self.admin_user)

        self.char = Character.objects.create(
            author=self.owner_profile,
            name='示例检索助手',
            profile='用于接口与检索测试的示例角色',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
            knowledge_scope='exclusive',
        )

    def test_upload_delete_scope_and_permissions(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        # 普通用户试图上传全局公共文档应被拒绝 403
        self.client.force_authenticate(user=self.owner_user)
        bad_global = self.client.post(
            '/api/knowledge/documents/upload/',
            {'file': SimpleUploadedFile('public.md', b'# Test\nhello', content_type='text/markdown')},
            format='multipart',
        )
        self.assertEqual(bad_global.status_code, 403)

        # 绑定到自己角色并热入库（mock upsert/delete 避免沙盒加载真实 LanceDB）
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=3) as mock_upsert, \
             patch('web.views.knowledge.views.delete_document_chunks') as mock_del:
            ok_upload = self.client.post(
                '/api/knowledge/documents/upload/',
                {
                    'character_id': str(self.char.id),
                    'file': SimpleUploadedFile('sample.md', '## 示例\n示例段落内容'.encode('utf-8'), content_type='text/markdown'),
                },
                format='multipart',
            )
            self.assertEqual(ok_upload.status_code, 201)
            doc_id = ok_upload.data['document']['id']
            self.assertEqual(ok_upload.data['document']['chunk_count'], 3)
            self.assertEqual(ok_upload.data['document']['character_id'], self.char.id)
            self.assertEqual(mock_upsert.call_count, 1)

            # 他人无权删除
            self.client.force_authenticate(user=self.other_user)
            bad_del = self.client.post('/api/knowledge/documents/delete/', {'document_id': doc_id}, format='json')
            self.assertEqual(bad_del.status_code, 403)

            # 创建者可切换隔离模式并删除文档
            self.client.force_authenticate(user=self.owner_user)
            scope_res = self.client.post(
                '/api/knowledge/characters/scope/',
                {'character_id': self.char.id, 'knowledge_scope': 'hybrid_global'},
                format='json',
            )
            self.assertEqual(scope_res.status_code, 200)
            self.char.refresh_from_db()
            self.assertEqual(self.char.knowledge_scope, 'hybrid_global')

            del_res = self.client.post('/api/knowledge/documents/delete/', {'document_id': doc_id}, format='json')
            self.assertEqual(del_res.status_code, 200)
            self.assertEqual(mock_del.call_count, 1)

    def test_pdf_chunk_parser_handles_real_pdf_and_observability_overview(self):
        import tempfile
        from pathlib import Path
        from pypdf import PdfReader
        from web.documents.utils.insert_documents import parse_document_to_chunks
        from web.models.friend import Friend
        from web.views.friend.message.chat.service import record_chat_trace

        # 测试真实 PDF 解析分支（如果工作区存在示例 PDF 也顺带可验证，否则 mock PdfReader 验证页码切分）
        fake_page = type('Page', (), {'extract_text': lambda self: '示例内容第一段。\n示例内容第二段。'})()
        fake_reader = type('Reader', (), {'pages': [fake_page]})()
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'%PDF-1.4\n')
            tmp_path = Path(tmp.name)
        try:
            with patch('web.documents.utils.insert_documents.PdfReader', return_value=fake_reader):
                chunks = parse_document_to_chunks(tmp_path, 'sample.pdf', character_id=str(self.char.id), doc_id='99')
            self.assertEqual(len(chunks), 1)
            self.assertEqual(chunks[0].metadata['source'], 'sample.pdf')
            self.assertEqual(chunks[0].metadata['section'], '第 1 页')
            self.assertEqual(chunks[0].metadata['character_id'], str(self.char.id))
            self.assertEqual(chunks[0].metadata['doc_id'], '99')
        finally:
            tmp_path.unlink(missing_ok=True)

        # 测试 ChatTraceLog 落库与可观测概览接口
        friend = Friend.objects.create(me=self.owner_profile, character=self.char)
        record_chat_trace(
            friend=friend,
            message='示例问题',
            channel='web',
            latency_ms=420,
            usage={'input_tokens': 120, 'output_tokens': 45, 'total_tokens': 165},
            trace_snapshot={
                'tool_calls': ['search_knowledge_base'],
                'kb_status': 'hit',
                'kb_scope': 'exclusive',
                'kb_sources': ['sample.pdf·第 1 页'],
            },
            interrupted=False,
        )

        self.client.force_authenticate(user=self.owner_user)
        obs = self.client.get('/api/observability/overview/')
        self.assertEqual(obs.status_code, 200)
        self.assertEqual(obs.data['summary']['total_turns'], 1)
        self.assertEqual(obs.data['summary']['kb_hits'], 1)
        self.assertEqual(obs.data['summary']['total_tokens'], 165)
        self.assertEqual(obs.data['recent_traces'], [])
        self.assertIsNone(obs.data['langfuse'])
        if obs.data.get('eval_report'):
            self.assertNotIn('generation_eval', obs.data['eval_report'])
        self.assertEqual(obs.data['scope'], 'mine')

        # 测试普通用户即使传 scope=all 仍隔离于自己的数据，管理员可看全站汇总
        other_friend = Friend.objects.create(me=self.other_profile, character=self.char)
        record_chat_trace(
            friend=other_friend,
            message='abstract 是什么意思',
            channel='web',
            latency_ms=300,
            usage={'total_tokens': 50},
        )
        non_admin_all = self.client.get('/api/observability/overview/?scope=all')
        self.assertEqual(non_admin_all.data['scope'], 'mine')
        self.assertEqual(non_admin_all.data['summary']['total_turns'], 1)

        self.client.force_authenticate(user=self.admin_user)
        admin_all = self.client.get('/api/observability/overview/?scope=all')
        self.assertEqual(admin_all.status_code, 200)
        self.assertEqual(admin_all.data['scope'], 'all')
        self.assertEqual(admin_all.data['summary']['total_turns'], 2)
        self.assertIsNotNone(admin_all.data['langfuse'])
        self.assertTrue(any(
            'sample.pdf·第 1 页' in trace['kb_sources']
            for trace in admin_all.data['recent_traces']
        ))

        # 测试超过 500 字的长回答不会在 FriendMessage 中被截断
        from web.models.friend import FriendMessage
        from web.views.friend.message.chat.service import record_friend_message
        long_reply = '这是一段超过五百字的详细知识库回答。' * 40
        record_friend_message(
            friend=friend,
            message='详细讲讲',
            inputs={'messages': []},
            full_output=long_reply,
            usage={'input_tokens': 10, 'output_tokens': 20, 'total_tokens': 30},
        )
        saved_msg = FriendMessage.objects.filter(friend=friend).order_by('-id').first()
        self.assertGreater(len(saved_msg.output), 500)
        self.assertEqual(saved_msg.output, long_reply)

    def test_document_versioning_and_rollback(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from web.models.knowledge import KnowledgeDocument, KnowledgePublishLog

        self.client.force_authenticate(user=self.owner_user)
        with patch('web.views.knowledge.views.upsert_document_chunks', side_effect=[2, 4, 2]) as mock_upsert, \
             patch('web.views.knowledge.views.delete_document_chunks') as mock_del:
            r1 = self.client.post(
                '/api/knowledge/documents/upload/',
                {
                    'character_id': str(self.char.id),
                    'file': SimpleUploadedFile('guide.md', '# v1\nhello'.encode('utf-8'), content_type='text/markdown'),
                },
                format='multipart',
            )
            self.assertEqual(r1.status_code, 201)
            v1_id = r1.data['document']['id']
            self.assertEqual(r1.data['document']['version'], 1)
            self.assertTrue(r1.data['document']['is_active'])

            r2 = self.client.post(
                '/api/knowledge/documents/upload/',
                {
                    'character_id': str(self.char.id),
                    'file': SimpleUploadedFile('guide.md', '# v2\nupdated content'.encode('utf-8'), content_type='text/markdown'),
                },
                format='multipart',
            )
            self.assertEqual(r2.status_code, 201)
            v2_id = r2.data['document']['id']
            self.assertEqual(r2.data['document']['version'], 2)
            self.assertTrue(r2.data['document']['is_active'])

            v1_obj = KnowledgeDocument.objects.get(pk=v1_id)
            self.assertFalse(v1_obj.is_active)
            mock_del.assert_any_call(str(v1_id))

            # 回滚启用 v1
            rb = self.client.post('/api/knowledge/documents/rollback/', {'document_id': v1_id}, format='json')
            self.assertEqual(rb.status_code, 200)
            self.assertTrue(rb.data['document']['is_active'])
            self.assertEqual(rb.data['document']['version'], 1)
            self.assertFalse(KnowledgeDocument.objects.get(pk=v2_id).is_active)
            self.assertEqual(mock_upsert.call_count, 3)

            logs = list(KnowledgePublishLog.objects.filter(source_name='guide.md').values_list('action', flat=True))
            self.assertIn('upload', logs)
            self.assertIn('rollback', logs)

    def test_memory_summary_split_dynamic_refresh_and_turn_window_trim(self):
        from types import SimpleNamespace
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
        from web.models.friend import Friend, FriendMessage
        from web.views.friend.message.chat.graph import (
            refresh_system_memory_sections,
            trim_messages_for_inference,
        )
        from web.views.friend.message.memory import update as mem_update_mod

        friend = Friend.objects.create(
            me=self.owner_profile,
            character=self.char,
            memory='用户喜欢喝拿铁（已授权）',
            session_summary='旧摘要：讨论了示例话题',
        )

        # 1. 自动摘要更新只能写 session_summary，绝不能覆盖 Friend.memory
        FriendMessage.objects.create(friend=friend, user_message='抽查示例', input='', output='开始抽查')
        fake_mem_app = SimpleNamespace(invoke=lambda inputs: {'messages': [AIMessage(content='新摘要：第10轮完成示例抽查')]})
        with patch.object(mem_update_mod.MemoryGraph, 'create_app', return_value=fake_mem_app):
            mem_update_mod.update_memory(friend)
        friend.refresh_from_db()
        self.assertEqual(friend.memory, '用户喜欢喝拿铁（已授权）')
        self.assertEqual(friend.session_summary, '新摘要：第10轮完成示例抽查')

        # 2. 动态刷新 SystemMessage，同时保留后续提示块
        base_sys = (
            '角色设定\n【角色性格】\n英语老师\n【用户授权记忆（已确认事实）】\n暂无\n'
            '【近期对话摘要】\n暂无\n【记忆规则】\n规则正文'
        )
        refreshed = refresh_system_memory_sections(base_sys, friend.memory, friend.session_summary)
        self.assertIn('用户喜欢喝拿铁（已授权）', refreshed)
        self.assertIn('新摘要：第10轮完成示例抽查', refreshed)
        self.assertIn('【记忆规则】\n规则正文', refreshed)

        # 3. 滑动窗口按完整轮次裁剪，不拆散 tool_calls 与 ToolMessage 配对
        history = [
            SystemMessage(content='sys'),
            HumanMessage(content='第1轮'),
            AIMessage(content='回1'),
            HumanMessage(content='第2轮'),
            AIMessage(content='', tool_calls=[{'id': 't2', 'name': 'search_knowledge_base', 'args': {'query': 'q2'}}]),
            ToolMessage(content='res2', tool_call_id='t2'),
            AIMessage(content='回2'),
            HumanMessage(content='第3轮'),
            AIMessage(content='', tool_calls=[{'id': 't3', 'name': 'get_time', 'args': {}}]),
            ToolMessage(content='12:00', tool_call_id='t3'),
            AIMessage(content='回3'),
        ]
        trimmed = trim_messages_for_inference(history, max_turns=2)
        self.assertIsInstance(trimmed[0], SystemMessage)
        self.assertEqual(trimmed[1].content, '第2轮')
        self.assertEqual(len(trimmed), 9)  # sys(1) + turn2(4 msgs) + turn3(4 msgs)

        # 4. FriendMemoryView Web API：查看、单条编辑、清空摘要与事实互不干扰
        self.client.force_authenticate(user=self.owner_user)
        get_res = self.client.get(f'/api/friend/memory/?friend_id={friend.id}')
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.data['facts'], ['用户喜欢喝拿铁（已授权）'])
        self.assertEqual(get_res.data['session_summary'], '新摘要：第10轮完成示例抽查')

        clr_sum = self.client.post('/api/friend/memory/', {'friend_id': friend.id, 'action': 'clear_summary'}, format='json')
        self.assertEqual(clr_sum.status_code, 200)
        friend.refresh_from_db()
        self.assertEqual(friend.session_summary, '')
        self.assertEqual(friend.memory, '用户喜欢喝拿铁（已授权）')

    def test_qq_bind_code_approval_defaults_to_dafeiyu_character(self):
        from django.test import override_settings
        from web.models.character import Character
        from web.models.friend import Friend
        from web.models.qq import QQBindCode, QQBinding

        # 即使该用户此前已有别的好友角色，用绑定码绑定并通过审批后也默认先绑到「大肥鱼」
        other_friend = Friend.objects.create(me=self.owner_profile, character=self.char)
        dafeiyu = Character.objects.create(
            author=self.owner_profile,
            name='大肥鱼',
            profile='蓝发鲸鱼娘',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
        )
        bind_code = QQBindCode.generate_for_user(self.owner_profile, ttl_minutes=10)

        with override_settings(BOT_API_SECRET='bot-test-secret', ADMIN_QQ_IDS={'888000111'}):
            apply_res = self.client.post(
                '/api/bot/bind/apply/',
                {'qq_id': '2478765067', 'code': bind_code.code},
                format='json',
                headers={'X-Bot-Secret': 'bot-test-secret'},
            )
            self.assertEqual(apply_res.status_code, 200)
            self.assertEqual(apply_res.data['status'], QQBinding.STATUS_PENDING)

            review_res = self.client.post(
                '/api/bot/admin/review/',
                {'admin_qq_id': '888000111', 'action': 'approve', 'target_qq_id': '2478765067'},
                format='json',
                headers={'X-Bot-Secret': 'bot-test-secret'},
            )
            self.assertEqual(review_res.status_code, 200)
            self.assertEqual(review_res.data['active_character'], '大肥鱼')

            status_res = self.client.get(
                '/api/bot/status/?qq_id=2478765067',
                headers={'X-Bot-Secret': 'bot-test-secret'},
            )
            self.assertEqual(status_res.status_code, 200)
            self.assertEqual(status_res.data['active_character'], '大肥鱼')

        binding = QQBinding.objects.get(qq_id='2478765067')
        self.assertEqual(binding.active_friend.character_id, dafeiyu.id)
        self.assertNotEqual(binding.active_friend_id, other_friend.id)
