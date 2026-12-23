<script setup>
const styleMode = defineModel("styleMode", { type: String, default: "" });
const address = defineModel("address", { type: String, default: "" });
const relationship = defineModel("relationship", { type: String, default: "" });
const toneText = defineModel("toneText", { type: String, default: "" });
const catchphrasesText = defineModel("catchphrasesText", { type: String, default: "" });
const emotionStyle = defineModel("emotionStyle", { type: String, default: "" });
const forbiddenText = defineModel("forbiddenText", { type: String, default: "" });
const legacyExamples = defineModel("legacyExamples", { type: Array, default: () => [] });

function clearLegacyExamples() {
  legacyExamples.value = [];
}
</script>

<template>
  <div class="pt-2 space-y-2.5 border-t border-base-content/10">
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
      <div>
        <label class="label text-xs text-base-content/75 py-1">说话模式定位</label>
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
      <label class="label text-xs text-base-content/75 py-1">双方关系定位</label>
      <input
        v-model="relationship"
        type="text"
        maxlength="80"
        placeholder="Agent 理解到的角色立场（如：混在人类圈子里的熟人朋友）"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
      <div>
        <label class="label text-xs text-base-content/75 py-1">说话语气（顿号分隔）</label>
        <input
          v-model="toneText"
          type="text"
          placeholder="如：真诚清晰、温柔松弛、护短灵气"
          class="input input-sm input-bordered w-full bg-base-100"
        />
      </div>

      <div>
        <label class="label text-xs text-base-content/75 py-1">口头禅（最多 2 个，可留空）</label>
        <input
          v-model="catchphrasesText"
          type="text"
          placeholder="如：这是流畅流线型（可留空）"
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
        placeholder="Agent 理解到的情绪节奏（如：低落时先共情留白，不急着追问说教）"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div>
      <label class="label text-xs text-base-content/75 py-1">角色忌讳（顿号分隔）</label>
      <input
        v-model="forbiddenText"
        type="text"
        placeholder="Agent 总结出的角色雷区（如：不喊主人、不拿米饭当开场白）"
        class="input input-sm input-bordered w-full bg-base-100"
      />
    </div>

    <div
      v-if="legacyExamples.length"
      class="rounded-md border border-base-content/15 bg-base-100/75 px-2.5 py-2 flex items-center justify-between gap-2 text-xs"
    >
      <span class="text-base-content/75">
        当前保留 {{ legacyExamples.length }} 组旧版内置示范对话（新架构推荐将说话示例放在下方「角色知识库」）
      </span>
      <button type="button" class="btn btn-xs btn-ghost text-error shrink-0" @click="clearLegacyExamples">
        清理旧示例
      </button>
    </div>
  </div>
</template>
