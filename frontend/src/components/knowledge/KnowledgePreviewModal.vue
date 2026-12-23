<script setup>
import { ref } from "vue";
import api from "@/js/http/api.js";

const dialogRef = ref(null);
const loading = ref(false);
const downloading = ref(false);
const errorMsg = ref("");
const activeDoc = ref(null);
const contentText = ref("");
const truncated = ref(false);
const previewMode = ref("text");

async function open(doc) {
  if (!doc?.id) return;
  activeDoc.value = doc;
  contentText.value = "";
  errorMsg.value = "";
  truncated.value = false;
  previewMode.value = "text";
  dialogRef.value?.showModal();
  loading.value = true;
  try {
    const res = await api.get(`/api/knowledge/documents/${doc.id}/content/`);
    if (res.data?.result === "success") {
      contentText.value = res.data.content || "";
      truncated.value = Boolean(res.data.truncated);
      previewMode.value = res.data.preview_mode || "text";
      if (res.data.document) activeDoc.value = res.data.document;
    } else {
      errorMsg.value = res.data?.result || "读取文档内容失败";
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || "文档加载失败或无权查看";
  } finally {
    loading.value = false;
  }
}

async function handleDownload() {
  if (!activeDoc.value?.id || downloading.value) return;
  downloading.value = true;
  try {
    const res = await api.get(`/api/knowledge/documents/${activeDoc.value.id}/download/`, {
      responseType: "blob",
    });
    const blobUrl = URL.createObjectURL(res.data);
    const link = document.createElement("a");
    link.href = blobUrl;
    link.download = activeDoc.value.source_name || "document";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(blobUrl);
  } catch (err) {
    errorMsg.value = "下载原文件失败，请稍后重试";
    console.error(err);
  } finally {
    downloading.value = false;
  }
}

function close() {
  dialogRef.value?.close();
}

defineExpose({
  open,
  close,
});
</script>

<template>
  <dialog ref="dialogRef" class="modal">
    <div class="modal-box max-w-3xl bg-base-100 border border-base-content/20 shadow-lg space-y-3">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <div class="min-w-0 flex-1">
          <h3 class="font-bold text-base truncate" :title="activeDoc?.source_name">
            {{ activeDoc?.source_name || "文档预览" }}
          </h3>
          <div class="flex flex-wrap items-center gap-1.5 mt-1 text-xs">
            <span class="badge badge-xs badge-outline">只读预览 · 不支持网页直接修改</span>
            <span v-if="activeDoc" class="badge badge-xs badge-ghost">
              v{{ activeDoc.version || 1 }} · {{ activeDoc.chunk_count || 0 }} 切片
            </span>
            <span v-if="previewMode === 'pdf_text'" class="badge badge-xs badge-info badge-outline">
              PDF 提取文本
            </span>
          </div>
        </div>
        <button type="button" class="btn btn-sm btn-circle btn-ghost" @click="close">✕</button>
      </div>

      <p class="text-xs text-base-content/65">
        仅上传者本人可查看；如需修改内容，请在本地改好后重新上传覆盖。
      </p>

      <div v-if="loading" class="py-10 flex items-center justify-center gap-2 text-sm text-base-content/70">
        <span class="loading loading-spinner loading-sm"></span>
        <span>正在读取文档内容...</span>
      </div>

      <div v-else-if="errorMsg" class="rounded-lg border border-error/30 bg-error/10 p-3 text-sm text-error">
        {{ errorMsg }}
      </div>

      <div v-else class="space-y-2">
        <pre class="rounded-box border border-base-content/15 bg-base-200/70 p-3.5 text-xs leading-relaxed text-base-content max-h-[55vh] overflow-y-auto whitespace-pre-wrap break-words font-sans select-text">{{ contentText }}</pre>
        <p v-if="truncated" class="text-xs text-warning">
          文档较长，以上仅展示前段只读预览，如需完整内容请下载原文件查看。
        </p>
      </div>

      <div class="modal-action mt-2">
        <button
          v-if="activeDoc"
          type="button"
          class="btn btn-sm btn-outline"
          :disabled="downloading"
          @click="handleDownload"
        >
          <span v-if="downloading" class="loading loading-spinner loading-xs"></span>
          {{ downloading ? "下载中..." : "下载原文件" }}
        </button>
        <button type="button" class="btn btn-sm btn-neutral" @click="close">关闭</button>
      </div>
    </div>
    <form method="dialog" class="modal-backdrop">
      <button>close</button>
    </form>
  </dialog>
</template>
