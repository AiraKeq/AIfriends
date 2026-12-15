<script setup>
/**
 * 顶部导航 + 左侧抽屉。
 *
 * 结构上相对课上那版只动了一处，但这一处是「看着不对」的根源：
 *
 *   课上版把 <nav> 放进了 .drawer-content 里面 —— 于是顶栏只从侧边栏右边开始，
 *   logo、搜索框、注册登录全被挤进右侧那一格，左边永远缺一块。
 *   现在把 <nav> 提到 .drawer 外面、作为它的兄弟节点：顶栏贯穿整宽，
 *   抽屉只占下面剩下的高度，侧边栏自然就从顶栏下方开始。
 *
 * 顺带修的三个小毛病：
 *   - 搜索框原来套了两层 80% 宽度再包 join，实际渲染出来比中间那格还宽，
 *     和右侧「注册/登录」挤在一起；改成 flex-1 + max-w-2xl 自己撑开。
 *   - 侧栏折叠时（只留图标）才该有 tooltip，原来展开时也挂着，鼠标一停就冒字；
 *     现在用 lg:is-drawer-close:tooltip 把桌面端展开态的提示关掉。
 *
 * ⚠️ 踩过的坑（别改回去）：daisyUI 的 .navbar-start / .navbar-end 自带
 *   `width: 50%`，而 .navbar-center 是 `flex-shrink: 0`。三个加起来必然超宽，
 *   被压扁的只有中间那块 —— 搜索框实测被挤成 0 宽。所以左右两边要 w-auto!，
 *   让它们只占内容宽度，把剩下的空间留给中间的 flex-1，搜索框才有地方长。
 */
import MenuIcon from "@/components/navbar/icons/MenuIcon.vue";
import HomepageIcon from "@/components/navbar/icons/HomepageIcon.vue";
import FriendIcon from "@/components/navbar/icons/FriendIcon.vue";
import CreateIcon from "@/components/navbar/icons/CreateIcon.vue";
import NotificationIcon from "@/components/navbar/icons/NotificationIcon.vue";
import MessageIcon from "@/components/navbar/icons/MessageIcon.vue";
import KnowledgeIcon from "@/components/navbar/icons/KnowledgeIcon.vue";
import SearchIcon from "@/components/navbar/icons/SearchIcon.vue";
import BackgroundIcon from "@/components/navbar/icons/BackgroundIcon.vue";
import {useRouter,useRoute} from "vue-router";
import {useUserStore} from "@/stores/user.js";
import {useNotificationStore} from "@/stores/notification.js";
import {useMessageStore} from "@/stores/message.js";
import {useSpaceBgStore} from "@/stores/spaceBg.js";
import UserMenu from "@/components/navbar/UserMenu.vue";
import ThemeToggle from "@/components/navbar/ThemeToggle.vue";
import BackgroundSettingsModal from "@/components/navbar/BackgroundSettingsModal.vue";
import {computed, onBeforeUnmount, onMounted, ref, useTemplateRef, watch} from "vue";

const user = useUserStore()
const notificationStore = useNotificationStore()
const messageStore = useMessageStore()
const spaceBgStore = useSpaceBgStore()
const bgModalRef = useTemplateRef('bg-modal-ref')
const searchInputRef = useTemplateRef('search-input-ref')
const searchQuery = ref('')
const searchError = ref('')
const router = useRouter()
const route = useRoute()

const activeBg = computed(() => spaceBgStore.resolveForRoute(route.name))
const totalUnreadCount = computed(
  () => notificationStore.unreadCount + messageStore.unreadCount
)
// 侧栏五个入口：路径、图标、文案
const DRAWER_ITEMS = [
  { name: "homepage-index", label: "首页", icon: HomepageIcon },
  { name: "friend-index", label: "好友", icon: FriendIcon },
  { name: "create-index", label: "创作", icon: CreateIcon },
  { name: "knowledge-index", label: "知识", icon: KnowledgeIcon },
  { name: "notification-index", label: "通知", icon: NotificationIcon, badgeType: 'notification' },
  { name: "message-index", label: "消息", icon: MessageIcon, badgeType: 'message' },
];

function itemUnreadCount(item) {
  if (item.badgeType === 'notification') return notificationStore.unreadCount
  if (item.badgeType === 'message') return messageStore.unreadCount
  return 0
}

let unreadPollTimer = null
let searchErrorTimer = null

function clearSearchError() {
  searchError.value = ''
  if (searchErrorTimer !== null) {
    clearTimeout(searchErrorTimer)
    searchErrorTimer = null
  }
}

function syncUnreadCount() {
  if (user.isLogin()) {
    notificationStore.fetchUnreadCount()
    messageStore.fetchUnreadCount()
  } else {
    notificationStore.reset()
    messageStore.reset()
  }
}

watch(
  () => user.accessToken,
  () => {
    syncUnreadCount()
  },
  { immediate: true }
)

onMounted(() => {
  unreadPollTimer = window.setInterval(() => {
    if (document.visibilityState === 'visible' && user.isLogin()) {
      notificationStore.fetchUnreadCount()
      messageStore.fetchUnreadCount()
    }
  }, 30000)
})

onBeforeUnmount(() => {
  if (unreadPollTimer !== null) {
    clearInterval(unreadPollTimer)
  }
  if (searchErrorTimer !== null) {
    clearTimeout(searchErrorTimer)
  }
})

watch(
  () => route.query.q,
  newQ => {
    searchQuery.value = newQ || ''
  },
  { immediate: true }
)

watch(() => route.fullPath, () => {
  clearSearchError()
})

function handleSearch(){
  const keyword = (searchQuery.value || '').trim()
  if (!keyword) {
    searchError.value = '请输入你想寻找的角色名！'
    searchInputRef.value?.focus()
    if (searchErrorTimer !== null) {
      clearTimeout(searchErrorTimer)
    }
    searchErrorTimer = window.setTimeout(() => {
      searchError.value = ''
      searchErrorTimer = null
    }, 3500)
    return
  }

  clearSearchError()
  router.push({
    name:'homepage-index',
    query:{
      q: keyword,
    }
  })
}

</script>

<template>
  <div>
    <div class="relative flex h-dvh flex-col overflow-hidden bg-base-200">
      <!-- 整页淡化背景：覆盖顶栏、侧边栏与内容区全屏视口（按单页面 > 全局优先级解析） -->
      <img
        v-if="activeBg"
        :src="activeBg.url"
        alt=""
        aria-hidden="true"
        class="pointer-events-none absolute inset-0 z-0 h-full w-full object-cover"
        :style="{
          objectPosition: `center ${activeBg.posY}%`,
          opacity: activeBg.opacity / 100,
        }"
      >

      <!-- 顶栏：贯穿全宽，不属于抽屉 -->
      <nav
        class="navbar relative z-20 w-full shrink-0 gap-2 transition-colors"
        :class="activeBg ? 'bg-base-100/70 backdrop-blur-xs border-b border-base-content/22 shadow-xs' : 'bg-base-100 border-b border-base-content/20 shadow-xs'"
      >
        <div class="navbar-start w-auto!">
          <label for="my-drawer-4" aria-label="展开或收起侧边栏" class="btn btn-square btn-ghost btn-sm relative overflow-visible">
            <MenuIcon />
            <span
              v-if="totalUnreadCount > 0"
              class="lg:hidden absolute top-0.5 right-0.5 size-2 rounded-full bg-red-500"
            ></span>
          </label>
          <RouterLink :to="{ name: 'homepage-index' }" class="px-3 text-xl font-bold whitespace-nowrap">
            <!-- 小屏把品牌字收起来：420px 宽时它和搜索框会互相挤，搜索框只剩 84px -->
            <span class="hidden sm:inline">AIFriends</span>
          </RouterLink>
        </div>
        <!-- 中间这块用 flex-1 吃掉左右剩下的空间，再让里面的搜索框居中。
             居中必须用 justify-center，别改用子元素的 mx-auto —— 实测在 .drawer
             这个 grid 容器里，grid 的 justify-items:start 会把这一格钉在左边，
             auto 外边距拿不到剩余空间，搜索框会停在最左（量到 x=160，应该是 389）。 -->
        <div class="navbar-center min-w-0 flex-1 justify-center gap-2 sm:gap-3 px-2 sm:px-6">
          <div class="relative min-w-0 flex-1 max-w-2xl">
            <form @submit.prevent="handleSearch" class="join w-full">
              <input
                ref="search-input-ref"
                v-model="searchQuery"
                @input="clearSearchError"
                type="search"
                class="input join-item w-full bg-base-200/70 focus:bg-base-100"
                :class="searchError ? 'input-error border-error' : 'border-base-content/25'"
                placeholder="搜索你感兴趣的内容"
              >
              <!-- overflow-visible 不能删：<button> 自己也算 overflow:hidden 的一份子，
                   图标只要贴到边，缩放/取整时就会缺一块。图标组件里也放开了 svg 的。
                   图标与文字的间距写死成 gap-1.5（6px），别再让 btn 的默认 gap 参与。 -->
              <button class="btn join-item gap-1.5 overflow-visible border-base-content/25">
                <SearchIcon />
                搜索
              </button>
            </form>
            <p
              v-if="searchError"
              role="alert"
              class="absolute left-1 top-full mt-1.5 z-30 rounded-md bg-base-100/95 px-2.5 py-1 text-xs font-medium text-error border border-error/45 shadow-md whitespace-nowrap"
            >
              {{ searchError }}
            </p>
          </div>
          <ThemeToggle />
          <button
            v-if="user.hasPulledUserInfo && user.isLogin()"
            type="button"
            @click="bgModalRef?.open()"
            aria-label="个性化"
            title="个性化"
            class="btn btn-ghost btn-circle shrink-0 overflow-visible bg-base-200/70 border border-base-content/20 hover:border-[var(--aifriends-default-link)]/50 hover:text-[var(--aifriends-default-link)]"
          >
            <BackgroundIcon />
          </button>
        </div>
        <div class="navbar-end w-auto!">
          <!-- ★ 三个按钮都要等「登录恢复完成」再出现 ★
               刷新页面时 access token 是空的，App.vue 要用 cookie 里的 refresh
               换回来，这段时间 isLogin() 还是 false —— 直接按它渲染会先闪出
               「登录」两个字，恢复成头像后又是一跳。用 hasPulledUserInfo 挡住，
               恢复期间右侧留空，稳定后只显示正确的那一套。 -->
          <RouterLink v-if="user.hasPulledUserInfo && user.isLogin()" :to="{name: 'create-index'}" active-class="btn-active" class="btn btn-ghost text-[var(--aifriends-default-link)] text-base mr-6">
            <CreateIcon />
            创作
          </RouterLink>
          <!-- ★ 必须带上 user.id 这个条件 ★
               刷新 token 成功时只 setAccessToken，用户信息是随后才拉到的，
               中间有一瞬 isLogin() 为 true 而 id 还是 undefined。
               UserMenu 里的 RouterLink 要 params.user_id，拿到 undefined 会让
               vue-router 抛 "Missing required param"，整个 Navbar 渲染中断。 -->
          <RouterLink v-if="user.hasPulledUserInfo && !user.isLogin()"  :to="{name: 'user-account-login-index'}" active-class="btn-active" class="btn btn-ghost btn-sm text-[var(--aifriends-default-link)] text-base">
            登录
          </RouterLink>
          <UserMenu v-if="user.isLogin() && user.id" />
        </div>
      </nav>

      <!-- 抽屉：只占顶栏下面剩下的高度 -->
      <div class="drawer relative z-10 min-h-0 flex-1 lg:drawer-open">
        <input id="my-drawer-4" type="checkbox" class="drawer-toggle">
        <div class="drawer-content flex min-h-0 flex-col">
          <main class="min-h-0 flex-1 overflow-y-auto">
            <slot></slot>
          </main>
          <footer
            class="shrink-0 px-4 py-1.5 text-center text-xs text-base-content/60 transition-colors"
            :class="activeBg ? 'bg-base-100/70 backdrop-blur-xs border-t border-base-content/15' : 'bg-base-100 border-t border-base-content/15'"
          >
            <a
              href="https://beian.miit.gov.cn/"
              target="_blank"
              rel="noopener noreferrer"
              class="hover:text-base-content hover:underline"
            >
              蜀ICP备2026079163号
            </a>
          </footer>
        </div>
        <div class="drawer-side z-30 max-lg:top-16 max-lg:h-[calc(100dvh-4rem)] lg:h-full is-drawer-close:overflow-visible">
          <label for="my-drawer-4" aria-label="收起侧边栏" class="drawer-overlay"></label>
          <div
            class="flex min-h-full flex-col transition-colors is-drawer-close:w-18 is-drawer-open:w-54"
            :class="activeBg ? 'max-lg:bg-base-100/95 lg:bg-base-100/65 lg:backdrop-blur-xs lg:border-r lg:border-base-content/22' : 'bg-base-100 border-r border-base-content/20'"
          >
            <ul class="menu w-full grow">
              <li v-for="item in DRAWER_ITEMS" :key="item.name">
                <RouterLink
                  :to="{ name: item.name }"
                  active-class="menu-active"
                  v-slot="{ isActive }"
                  class="is-drawer-close:tooltip is-drawer-close:tooltip-right lg:is-drawer-close:tooltip lg:is-drawer-close:tooltip-open lg:is-drawer-close:tooltip-right min-h-12"
                  :data-tip="itemUnreadCount(item) > 0 ? `${item.label} (${itemUnreadCount(item)})` : item.label"
                >
                  <span class="relative inline-flex shrink-0">
                    <component :is="item.icon" :active="isActive" />
                    <span
                      v-if="itemUnreadCount(item) > 0"
                      class="absolute -top-1 -right-1 size-2.5 rounded-full bg-red-500 ring-2 ring-base-100"
                    ></span>
                  </span>
                  <span class="is-drawer-close:hidden ml-1 whitespace-nowrap">{{ item.label }}</span>
                  <span
                    v-if="itemUnreadCount(item) > 0"
                    class="is-drawer-close:hidden badge badge-xs border-0 bg-red-500 text-white ml-auto"
                  >
                    {{ itemUnreadCount(item) > 99 ? '99+' : itemUnreadCount(item) }}
                  </span>
                </RouterLink>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
    <BackgroundSettingsModal ref="bg-modal-ref" />
  </div>
</template>
