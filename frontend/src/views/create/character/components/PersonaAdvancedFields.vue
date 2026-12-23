<script setup>
const styleMode = defineModel("styleMode", { type: String, default: "" });
const address = defineModel("address", { type: String, default: "" });
const relationship = defineModel("relationship", { type: String, default: "" });
const toneText = defineModel("toneText", { type: String, default: "" });
const catchphrasesText = defineModel("catchphrasesText", { type: String, default: "" });
const emotionStyle = defineModel("emotionStyle", { type: String, default: "" });
const forbiddenText = defineModel("forbiddenText", { type: String, default: "" });
const examples = defineModel("examples", { type: Array, default: () => [] });

function addExample() {
  if (examples.value.length >= 3) return;
  examples.value.push({ user: "", assistant: "" });
}

function removeExample(idx) {
  examples.value.splice(idx, 1);
}
</script>

<template>
  <div class="pt-2 space-y-3 border-t border-base-content/10">
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
      <div>
        <label class="label text-xs text-base-content/75 py-1">说话风格定位</label>
        <select v-model="styleMode" class="select select-sm select-bordered w-full bg-base-100">
          <option value="">自动判断（按角色定位）</option>
          <option value="companion">日常陪伴（真诚自然、温柔口语）</option>
          <option value="advisor">知识顾问（清晰完整答疑）</option>
        </select>
      </div>

      <div>
        <label class="label text-xs text-base-content/75 py-1">对你的称呼</label>
        <input
          v-model="address"
          type="text"
          maxlength="24"
          placeholder="如：伙伴、直呼网名（留空则不固定）"
          class="input input-sm input-bordered w-full bg-base-100"
        />
      </div>
    </div>

    <div>
      <label class="label text-xs text-base-content/75 py-1">双方关系</label>
      <input
        v-model="relationship"
        type="text"
        maxlength="80"
        placeholder="如：熟悉默契的老朋友、说话毫无负担的熟人"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
      <div>
        <label class="label text-xs text-base-content/75 py-1">说话语气（顿号/逗号分隔）</label>
        <input
          v-model="toneText"
          type="text"
          placeholder="如：真诚清晰、温柔松弛、留白自然"
          class="input input-sm input-bordered w-full bg-base-100"
        />
      </div>

      <div>
        <label class="label text-xs text-base-content/75 py-1">口头禅（最多 2 个，可留空）</label>
        <input
          v-model="catchphrasesText"
          type="text"
          placeholder="如：这可不好说呀、对吧（可留空）"
          class="input input-sm input-bordered w-full bg-base-100"
        />
      </div>
    </div>

    <div>
      <label class="label text-xs text-base-content/75 py-1">情绪表达方式</label>
      <input
        v-model="emotionStyle"
        type="text"
        maxlength="160"
        placeholder="如：像熟人在耳边真诚聊天，温柔且有留白；面对难过先轻声陪伴，不追问说教"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div>
      <label class="label text-xs text-base-content/75 py-1">人设忌讳（顿号/逗号分隔）</label>
      <input
        v-model="forbiddenText"
        type="text"
        placeholder="如：不空降预设对方很忙很累、不用二选一问卷式反问"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div class="space-y-2">
      <div class="flex items-center justify-between">
        <label class="label text-xs text-base-content/75 py-1">
          示范对话（最多 3 组，作为真实对话历史示范）
        </label>
        <button
          v-if="examples.length < 3"
          type="button"
          class="btn btn-xs btn-ghost"
          @click="addExample"
        >
          + 添加一组
        </button>
      </div>

      <div
        v-for="(ex, idx) in examples"
        :key="idx"
        class="rounded-lg border border-base-content/10 bg-base-100/80 p-2.5 space-y-1.5"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs text-base-content/60">示范 {{ idx + 1 }}</span>
          <button
            type="button"
            class="btn btn-xs btn-ghost text-error"
            @click="removeExample(idx)"
          >
            删除
          </button>
        </div>
        <input
          v-model="ex.user"
          type="text"
          placeholder="用户说（例如：想你了）"
          class="input input-xs input-bordered w-full bg-base-100"
        />
        <input
          v-model="ex.assistant"
          type="text"
          placeholder="角色回（例如：我也想你呀……之前聊过的事我还记着呢，你一开口我就开心起来了）"
          class="input input-xs input-bordered w-full bg-base-100"
        />
      </div>

      <p v-if="!examples.length" class="text-xs text-base-content/55">
        暂未填写示范对话；点击上方「联网生成/审核设定」即可由 AI 助手生成草案供你确认。
      </p>
    </div>
  </div>
</template>
