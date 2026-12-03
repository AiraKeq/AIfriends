---
name: frontend-component-styling
description: >-
  Guide for building and refactoring Vue 3 + Tailwind CSS + DaisyUI frontend
  modules with a parent-orchestrator and child-component styling architecture.
  Use when creating new pages, splitting large views (e.g., message, space,
  character creation), unifying theme/background styles, or refactoring UI
  components for easier maintenance.
---

# 前端样式组件化开发规范

本项目的核心前端组织方式是 **「大模块编排 + 小模块自治」**：每个业务域由一个顶层父组件统一管理布局骨架、数据流与跨模块联动，下方按职责拆分独立样式与局部交互的子组件。

## 1. 目录与分层约定

新增或重构前端功能时，按业务域建立层次目录：

```text
src/views/<domain>/              # 或 src/components/<domain>/
├── <Domain>Index.vue            # 大模块（父编排组件）
├── components/                  # 业务子组件（卡片、面板、表单项、抽屉）
│   ├── <SubPanel>.vue
│   └── <FieldItem>.vue
└── icons/                       # 本模块专用 SVG 图标组件
    └── <Name>Icon.vue
```

参考现有结构：
- 角色创建/编辑：`src/views/create/character/CreateCharacter.vue` + `components/{Photo,Name,Voice,Profile,BackgroundImage}.vue`
- 个人空间：`src/views/user/space/SpaceIndex.vue` + `components/{UserInfoField,FollowListPanel}.vue`
- 角色聊天弹窗：`src/components/character/chat_field/ChatField.vue` + `{chat_history,input_field,character_photo_field}/`
- 导航与背景系统：`src/components/navbar/Navbar.vue` + `{UserMenu,ThemeToggle,BackgroundSettingsModal}.vue` + `icons/`

## 2. 大模块（父组件）与小模块（子组件）职责边界

### 大模块（父组件）负责
1. **布局骨架与响应式编排**：定义外层容器宽度、栅格/Flex 分栏、移动端与桌面端显隐（如 `hidden md:flex`）以及弹窗/抽屉挂载位置。
2. **数据获取与状态协调**：对接 Pinia Store（`user`、`spaceBg`、`theme`、`message`、`notification`）和 API 请求，处理路由参数监听与生命周期清理。
3. **单一向下通信入口**：通过 `props` 向子组件传入展示数据与模式标记，通过监听 `emit` 或 `useTemplateRef` 调用子组件 `defineExpose` 的能力（如 `focus`、`showModal`、`scrollToBottom`）。

### 小模块（子组件）负责
1. **单职责 UI 与局部状态**：只管自身结构、内部过渡、表单绑定或加载态，不直接篡改兄弟组件或外层页面布局。
2. **外部间距解耦**：子组件根节点**不写死外层页面边距**（如 `mt-16`、`mx-auto`、`fixed` 定位应尽量交给父模块或显式容器），保证同一子组件可在不同页面复用（例如 `Name.vue` 同时用于创建和编辑角色）。
3. **跨页面联动**：子组件内部若需触发全局刷新（如修改关注状态、更新背景），优先 `emit` 通知父模块或调用对应 Store Action，避免多处复制接口逻辑。

## 3. 样式与主题组件化规范（Tailwind v4 + DaisyUI 5）

1. **优先参考并复用 DaisyUI 官方组件源代码**：
   - 在实现前端样式和挑选 UI 组件（如抽屉 `drawer`、聊天气泡 `chat`、开关 `toggle`、模态框 `modal`、头像 `avatar`、徽章 `badge`、列表 `list`、折叠面板等）时，先查看 **DaisyUI** 官方文档/源码示例，优先选用可复用的组件结构与语义类名（`https://daisyui.com/`），再在此基础上微调适配，避免重复手写脆弱的原生 CSS。
2. **严守语义化颜色 Token**：
   - 必须使用 DaisyUI 语义类：`bg-base-100` / `bg-base-200` / `bg-base-300`、`text-base-content`、`border-base-300`、`btn-neutral` / `btn-outline` / `btn-ghost`、`badge-*`、`toggle-*`。
   - 禁止在组件里写死浅色/深色 hex 色值（如 `#ffffff`、`#1f2937`），确保 `ThemeToggle` 切换明暗主题时全部子模块自动适配。
3. **禁止污染全局样式文件**：
   - `src/assets/main.css` 仅保留字体、变量及 `:where(...)` 最低优先级兜底。
   - 所有模块样式优先写在模板 Tailwind 工具类中；确需自定义 CSS 时必须放在对应组件 `<style scoped>` 内。
4. **自定义背景叠加适配**：
   - 当页面受全局/单页背景图影响时，通过 `useSpaceBgStore().resolveForRoute(route.name)`（或由父组件下发 `hasActiveBg`）调整容器透明度与边框（如 `bg-base-100/75`、`bg-base-200/90`、`backdrop-blur-xs`、`border-base-content/15`），保证图文对比度。
5. **表单项组件标准写法**：
   - 使用 `<fieldset class="fieldset">` + `<label class="label text-base">` + 清晰的 `placeholder`，避免出现空白标签或引号拼写错误（例如 `class="label text-base"`）。
   - 对父组件暴露值优先使用 `defineModel()` 或清晰的 `defineExpose({ ... })`。
6. **图标组件规范**：
   - 复用或路径较长的 SVG 抽成独立 `*Icon.vue`，使用 `fill="currentColor"` 或 `stroke="currentColor"`，尺寸和透明度由父级通过 `class="size-..."` 传入，不在图标内部写死颜色。

## 4. 实施与拆分子模块的工作流

接到新增页面、改版或样式调整需求时按以下顺序推进：

1. **评估拆分粒度**：
   - 单文件超过 ~220 行、包含独立交互区域（如侧栏列表、聊天框、设置抽屉、表单字段、复杂弹窗）或存在 2 处以上复用时，拆分为子组件放入同域 `components/`。
2. **检查已有 Store、公共组件与 DaisyUI 源码**：
   - 先检索 `src/stores/`、`src/components/navbar/icons/`、`src/components/icons/`，复用现有按钮规范、主题/背景解析逻辑和图标。
   - 如需挑选新的样式组件，先查阅 DaisyUI 上是否有现成可复用的 HTML/Tailwind 组件源代码，再结合本项目的 Vue 组件结构进行封装。
3. **自顶向下搭建**：
   - 先确定父模块的响应式容器和子组件接口（`props` / `emit` / `defineExpose`），再实现各子组件样式，确保暗色/亮色主题下均清晰可读。
4. **状态重置收尾**：
   - 切换会话、关闭弹窗/抽屉或路由离开时，及时清理子模块局部状态（报错文案、确认态、临时输入等）。
5. **构建与检查验证**：
   - 修改完成后必须进入 `frontend` 目录执行 `npm run build`，确认 Vite 构建与 CSS 编译无报错。
   - 核对：明暗双主题表现、移动端窄屏与桌面宽屏切换、长文本 `truncate` / `break-all` 防溢出、未写死与主题冲突的颜色。
