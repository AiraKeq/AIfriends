import { createRouter, createWebHistory } from 'vue-router'
const HomepageIndex = () => import("@/views/homepage/HomePageIndex.vue")
const FriendIndex = () => import("@/views/friend/FriendIndex.vue")
const CreateIndex = () => import("@/views/create/CreateIndex.vue")
const UpdateCharacter = () => import("@/views/create/character/UpdateCharacter.vue")
const LoginIndex = () => import("@/views/user/account/LoginIndex.vue")
const RegisterIndex = () => import("@/views/user/account/RegisterIndex.vue")
const ForgotPasswordIndex = () => import("@/views/user/account/ForgotPasswordIndex.vue")
const SpaceIndex = () => import("@/views/user/space/SpaceIndex.vue")
const ProfileIndex = () => import("@/views/user/profile/ProfileIndex.vue")
const SecurityIndex = () => import("@/views/user/security/SecurityIndex.vue")
const EmailBindIndex = () => import("@/views/user/security/EmailBindIndex.vue")
const PasswordChangeIndex = () => import("@/views/user/security/PasswordChangeIndex.vue")
const PrivacyIndex = () => import("@/views/user/privacy/PrivacyIndex.vue")
const NotificationIndex = () => import("@/views/notification/NotificationIndex.vue")
const MessageIndex = () => import("@/views/message/MessageIndex.vue")
const KnowledgeIndex = () => import("@/views/knowledge/KnowledgeIndex.vue")
const NotFoundIndex = () => import("@/views/error/NotFoundIndex.vue")
import {useUserStore} from "@/stores/user.js"

const router = createRouter({

  history: createWebHistory('/'),
  routes: [
    {
      path: '/',
      component: HomepageIndex,
      name: 'homepage-index',
      meta:{
        // ★ 首页允许游客浏览 ★
        //   角色列表本身就是公开内容，没登录也该能看。
        //   真正需要登录的是「点开角色开始聊天」——那一步在 Character.vue 的
        //   openChatField() 里判断，未登录会跳登录页，不用在这里挡。
        needLogin : false
      }
    },
    {
      path: '/friend/',
      component: FriendIndex,
      name: 'friend-index',
      meta:{
        needLogin : true
      }
    },
    {
      // 创建角色页直接渲染在创作首页（和教程一致）
      path: '/create/',
      component: CreateIndex,
      name: 'create-index' ,
      meta:{
        needLogin : true
      }
    },
    {
      path: '/notifications/',
      component: NotificationIndex,
      name: 'notification-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/messages/',
      component: MessageIndex,
      name: 'message-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/knowledge/',
      component: KnowledgeIndex,
      name: 'knowledge-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/create/character/update/:character_id/',
      component: UpdateCharacter,
      name: 'update-character',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/user/account/login/',
      component: LoginIndex,
      name: 'user-account-login-index',
      meta:{
        needLogin : false
      }
    },
    {
      path: '/user/account/register/',
      component: RegisterIndex,
      name: 'user-account-register-index',
      meta:{
        needLogin : false
      }
    },
    {
      path: '/user/account/forgot-password/',
      component: ForgotPasswordIndex,
      name: 'user-account-forgot-password',
      meta:{
        needLogin : false
      }
    },
    {
      path: '/user/space/:user_id/',
      component: SpaceIndex,
      name: 'user-space-index',
      meta:{
        needLogin : false
      }
    },
    {
      path: '/user/profile/',
      component: ProfileIndex,
      name: 'user-profile-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/user/security/',
      component: SecurityIndex,
      name: 'user-security-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/user/security/email/',
      component: EmailBindIndex,
      name: 'user-security-email',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/user/security/password/',
      component: PasswordChangeIndex,
      name: 'user-security-password',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/user/privacy/',
      component: PrivacyIndex,
      name: 'user-privacy-index',
      meta:{
        needLogin : true
      }
    },
    {
      path: '/404/',
      component: NotFoundIndex,
      name: '404',
      meta:{
        needLogin : false
      }
    },
    {
      // 兜底：没匹配上的路径统一交给 404 页面，避免访问 /homepage 这类地址时白屏
      path: '/:pathMatch(.*)*',
      component: NotFoundIndex,
      name: 'not-found',
      meta:{
        needLogin : false
      }
    },
  ],
})

router.beforeEach((to) => {
    const user = useUserStore()

    // 登录恢复完成后，才判断是否需要跳转到登录页
    if (
        to.meta.needLogin &&
        user.hasPulledUserInfo &&
        !user.isLogin()
    ) {
        // ★ 必须把目标地址带上 ★
        //   不带的话登录成功后只能回首页，用户从好友页/创作页被拦下来就回不去了。
        return {
            name: 'user-account-login-index',
            query: { redirect: to.fullPath },
        }
    }

    return true
})

export default router
