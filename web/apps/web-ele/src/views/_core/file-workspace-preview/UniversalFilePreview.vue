<script lang="ts" setup>
/**
 * 全文件工作区内容区：按类型内嵌复用专用编辑 Pane
 * - MD → MarkdownEditorPane
 * - 代码 → CodeEditorPane
 * - Office/PDF → OfficeEditorPane（失败可 vue-office fallback）
 * - 图/音视频 → 本地预览
 */
import { computed, ref, watch } from 'vue';

import { Download } from '@vben/icons';
import { $t } from '@vben/locales';

import VueOfficeDocx from '@vue-office/docx';
import VueOfficeExcel from '@vue-office/excel';
import VueOfficePdf from '@vue-office/pdf';
import VueOfficePptx from '@vue-office/pptx';
import { ElButton } from 'element-plus';

import { getFileTypeIcon } from '#/assets/file-icons';
import {
  MediaPreviewDialog,
  type PlaylistVideoItem,
} from '#/components/media-preview';
import type { MediaPlaylistQuery } from '#/composables/mediaPlaylist';
import { downloadFileById, getFileUrl } from '#/composables/useFileUrl';
import {
  getFileExtFromName,
  isAudioFile,
  isCodeFile,
  isImageDownloadOnlyFile,
  isImageFile,
  isMarkdownFile,
  isOfficeFile,
  isVideoFile,
} from '#/utils/file-preview';
import CodeEditorPane from '#/views/_core/file-code-editor/CodeEditorPane.vue';
import OfficeEditorPane from '#/views/_core/file-editor/OfficeEditorPane.vue';
import MarkdownEditorPane from '#/views/_core/file-markdown-editor/MarkdownEditorPane.vue';

import '@vue-office/docx/lib/index.css';
import '@vue-office/excel/lib/index.css';

const props = defineProps<{
  fileId: string;
  fileName?: string;
  fileExt?: string;
  /** 文件所在目录；音视频播放列表用 */
  parentId?: null | string;
  focusMode?: boolean;
  /** 工作区页签（Markdown 作 header 时传入，与专用编辑页一致） */
  tabs?: import('@zq/mark-editor').MarkDocTab[];
  activeTabId?: string;
}>();

const emit = defineEmits<{
  error: [message: string];
  selectMedia: [item: PlaylistVideoItem];
  'update:meta': [
    meta: {
      name: string;
      ext: string;
      parentId: null | string | undefined;
      canEdit: boolean;
      canView: boolean;
    },
  ];
  'update:dirty': [dirty: boolean];
  'update:office-fallback': [active: boolean];
  'tab-select': [id: string];
  'tab-close': [id: string];
  'focus-click': [];
}>();

type PreviewKind =
  | 'audio'
  | 'code'
  | 'image'
  | 'markdown'
  | 'office'
  | 'pdf'
  | 'unsupported'
  | 'video';

type PaneExpose = {
  flushAutoSave?: () => Promise<void>;
  handleSave?: (opts?: { silent?: boolean }) => Promise<void>;
  openVersionHistory?: () => void;
};

const markdownPaneRef = ref<PaneExpose | null>(null);
const codePaneRef = ref<PaneExpose | null>(null);
const officePaneRef = ref<PaneExpose | null>(null);

const officeFallback = ref(false);
const fallbackLoading = ref(false);
const fallbackError = ref('');
const fileBuffer = ref<ArrayBuffer | null>(null);
const mediaUrl = ref('');
let fallbackSeq = 0;

function resolvePreviewKind(name?: string, fileExt?: string): PreviewKind {
  const ext = getFileExtFromName(name, fileExt);
  if (isImageDownloadOnlyFile(name, ext)) return 'unsupported';
  if (isImageFile(name, ext)) return 'image';
  if (isVideoFile(name, ext)) return 'video';
  if (isAudioFile(name, ext)) return 'audio';
  if (isMarkdownFile(name, ext)) return 'markdown';
  if (isCodeFile(name, ext)) return 'code';
  if (ext === 'pdf') return 'pdf';
  if (isOfficeFile(name, ext)) return 'office';
  if (['doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx'].includes(ext)) {
    return 'office';
  }
  return 'unsupported';
}

const normalizedExt = computed(() =>
  getFileExtFromName(props.fileName, props.fileExt),
);

const previewKind = computed<PreviewKind>(() =>
  resolvePreviewKind(props.fileName, props.fileExt),
);

const officeVueType = computed<'excel' | 'ppt' | 'word' | null>(() => {
  const ext = normalizedExt.value;
  if (['doc', 'docx'].includes(ext)) return 'word';
  if (['xls', 'xlsx'].includes(ext)) return 'excel';
  if (['ppt', 'pptx'].includes(ext)) return 'ppt';
  return null;
});

const displayTitle = computed(() => props.fileName || '');

const fileIcon = computed(() =>
  getFileTypeIcon(normalizedExt.value || props.fileExt || ''),
);

const isMediaKind = computed(
  () => previewKind.value === 'video' || previewKind.value === 'audio',
);

const mediaKind = computed<'audio' | 'video'>(() =>
  previewKind.value === 'audio' ? 'audio' : 'video',
);

const mediaPlaylistQuery = computed<MediaPlaylistQuery>(() => {
  if (props.parentId !== undefined) {
    return { source: 'folder', parentId: props.parentId };
  }
  return { source: 'folder' };
});

const waitingMeta = computed(
  () =>
    previewKind.value === 'unsupported' &&
    !props.fileName &&
    !normalizedExt.value,
);

function activePane(): PaneExpose | null {
  if (previewKind.value === 'markdown') return markdownPaneRef.value;
  if (previewKind.value === 'code') return codePaneRef.value;
  if (previewKind.value === 'office' || previewKind.value === 'pdf') {
    return officePaneRef.value;
  }
  return null;
}

async function flushAutoSave() {
  await activePane()?.flushAutoSave?.();
}

function openVersionHistory() {
  activePane()?.openVersionHistory?.();
}

function handleMediaSelect(item: PlaylistVideoItem) {
  if (!item?.id || item.id === props.fileId) return;
  emit('selectMedia', item);
}

function handleMeta(
  meta: {
    name: string;
    ext: string;
    parentId: null | string | undefined;
    canEdit: boolean;
    canView: boolean;
  },
) {
  emit('update:meta', meta);
}

function onPaneError(message: string) {
  emit('error', message);
}

function onVueOfficeError(err: any) {
  console.error(err);
  fallbackError.value = $t('file-manager.workspacePreviewFailed');
}

async function handleDownload() {
  if (!props.fileId) return;
  try {
    await downloadFileById(props.fileId, props.fileName);
  } catch {
    /* download helper 已提示 */
  }
}

async function loadImage() {
  const seq = ++fallbackSeq;
  mediaUrl.value = '';
  if (!props.fileId || previewKind.value !== 'image') return;
  try {
    const url = await getFileUrl(props.fileId, 3600);
    if (seq !== fallbackSeq) return;
    mediaUrl.value = url;
  } catch (error: any) {
    if (seq !== fallbackSeq) return;
    emit('error', error?.message || $t('file-manager.workspacePreviewFailed'));
  }
}

async function loadOfficeFallbackBuffer() {
  const seq = ++fallbackSeq;
  fallbackLoading.value = true;
  fallbackError.value = '';
  fileBuffer.value = null;
  try {
    const url = await getFileUrl(props.fileId, 3600);
    if (seq !== fallbackSeq) return;
    if (!url) throw new Error($t('file-manager.workspacePreviewFailed'));
    const resp = await fetch(url);
    if (seq !== fallbackSeq) return;
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    fileBuffer.value = await resp.arrayBuffer();
  } catch (error: any) {
    if (seq !== fallbackSeq) return;
    console.error(error);
    fallbackError.value =
      error?.message || $t('file-manager.workspacePreviewFailed');
    emit('error', fallbackError.value);
  } finally {
    if (seq === fallbackSeq) fallbackLoading.value = false;
  }
}

function handleOfficeFallback() {
  officeFallback.value = true;
  emit('update:office-fallback', true);
  void loadOfficeFallbackBuffer();
}

function handleDirty(dirty: boolean) {
  emit('update:dirty', dirty);
}

function handleCodeStatus(status: { dirty: boolean }) {
  emit('update:dirty', Boolean(status.dirty));
}

watch(
  () => props.fileId,
  () => {
    officeFallback.value = false;
    emit('update:office-fallback', false);
    emit('update:dirty', false);
    fileBuffer.value = null;
    fallbackError.value = '';
    fallbackSeq += 1;
    void loadImage();
  },
  { immediate: true },
);

watch(
  () => [props.fileName, props.fileExt] as const,
  (next, prev) => {
    if (!props.fileId || !prev) return;
    const [prevName, prevExt] = prev;
    const [nextName, nextExt] = next;
    if (prevName === nextName && prevExt === nextExt) return;
    if (
      resolvePreviewKind(prevName, prevExt) !==
      resolvePreviewKind(nextName, nextExt)
    ) {
      officeFallback.value = false;
      fileBuffer.value = null;
      fallbackError.value = '';
      void loadImage();
    }
  },
);

defineExpose({
  flushAutoSave,
  openVersionHistory,
  handleSave: async (opts?: { silent?: boolean }) => {
    await activePane()?.handleSave?.(opts);
  },
});
</script>

<template>
  <div
    class="universal-file-preview"
    :class="{ 'universal-file-preview--mark': previewKind === 'markdown' }"
  >
    <!-- Markdown：复用专用 Pane -->
    <MarkdownEditorPane
      v-if="previewKind === 'markdown' && fileId"
      :key="`md-${fileId}`"
      ref="markdownPaneRef"
      class="universal-file-preview__fill"
      :file-id="fileId"
      :file-name="fileName"
      :file-ext="normalizedExt || undefined"
      mode="edit"
      embedded
      :focus-mode="focusMode"
      :show-focus-button="!focusMode"
      :warn-before-unload="false"
      :title="displayTitle"
      :tabs="tabs"
      :active-tab-id="activeTabId"
      @update:meta="handleMeta"
      @update:dirty="handleDirty"
      @tab-select="emit('tab-select', $event)"
      @tab-close="emit('tab-close', $event)"
      @focus-click="emit('focus-click')"
      @error="onPaneError"
    />

    <!-- 代码：复用专用 Pane -->
    <CodeEditorPane
      v-if="previewKind === 'code' && fileId"
      :key="`code-${fileId}`"
      ref="codePaneRef"
      class="universal-file-preview__fill"
      :file-id="fileId"
      :file-name="fileName"
      :file-ext="normalizedExt || undefined"
      mode="edit"
      embedded
      :focus-mode="focusMode"
      :title="displayTitle"
      @update:meta="handleMeta"
      @update:status="handleCodeStatus"
      @error="onPaneError"
    />

    <!-- Office / PDF：复用 OnlyOffice Pane -->
    <OfficeEditorPane
      v-if="
        (previewKind === 'office' || previewKind === 'pdf') &&
        fileId &&
        !officeFallback
      "
      :key="`oo-${fileId}`"
      ref="officePaneRef"
      class="universal-file-preview__fill"
      :file-id="fileId"
      :file-name="fileName"
      :file-ext="normalizedExt || undefined"
      mode="edit"
      embedded
      :focus-mode="focusMode"
      allow-fallback
      :title="displayTitle"
      @update:meta="handleMeta"
      @fallback="handleOfficeFallback"
      @error="onPaneError"
    />

    <!-- OnlyOffice 失败：vue-office / PDF 只读 fallback -->
    <div
      v-if="
        officeFallback &&
        (previewKind === 'office' || previewKind === 'pdf') &&
        fileId
      "
      class="universal-file-preview__fill relative"
    >
      <div
        v-if="fallbackLoading || fallbackError"
        class="universal-file-preview__overlay text-muted-foreground"
      >
        <div v-if="fallbackError" class="flex flex-col items-center gap-3 px-4">
          <p class="text-[var(--el-color-warning)]">{{ fallbackError }}</p>
          <ElButton size="small" @click="handleDownload">
            <Download class="mr-1 size-3.5" />
            {{ $t('file-manager.download') }}
          </ElButton>
        </div>
        <template v-else>{{ $t('common.loading') }}...</template>
      </div>

      <div
        v-show="!fallbackLoading && !fallbackError && previewKind === 'pdf' && !!fileBuffer"
        class="h-full overflow-auto"
      >
        <VueOfficePdf
          v-if="fileBuffer && previewKind === 'pdf'"
          :src="fileBuffer"
          @error="onVueOfficeError"
        />
      </div>

      <div
        v-show="
          !fallbackLoading &&
          !fallbackError &&
          officeVueType === 'word' &&
          !!fileBuffer
        "
        class="h-full overflow-auto bg-white p-4 dark:bg-[var(--el-bg-color)]"
      >
        <VueOfficeDocx
          v-if="fileBuffer && officeVueType === 'word'"
          :src="fileBuffer"
          @error="onVueOfficeError"
        />
      </div>

      <div
        v-show="
          !fallbackLoading &&
          !fallbackError &&
          officeVueType === 'excel' &&
          !!fileBuffer
        "
        class="h-full overflow-auto"
      >
        <VueOfficeExcel
          v-if="fileBuffer && officeVueType === 'excel'"
          :src="fileBuffer"
          @error="onVueOfficeError"
        />
      </div>

      <div
        v-show="
          !fallbackLoading &&
          !fallbackError &&
          officeVueType === 'ppt' &&
          !!fileBuffer
        "
        class="h-full overflow-auto"
      >
        <VueOfficePptx
          v-if="fileBuffer && officeVueType === 'ppt'"
          :src="fileBuffer"
          style="height: 100%"
          @error="onVueOfficeError"
        />
      </div>

      <div
        v-if="
          !fallbackLoading &&
          !fallbackError &&
          previewKind === 'office' &&
          !officeVueType &&
          !!fileBuffer
        "
        class="universal-file-preview__overlay text-muted-foreground"
      >
        <div class="flex flex-col items-center gap-3 px-4">
          <p class="text-xs">
            {{ $t('file-manager.workspacePreviewUnsupported') }}
          </p>
          <ElButton type="primary" size="small" @click="handleDownload">
            <Download class="mr-1 size-3.5" />
            {{ $t('file-manager.download') }}
          </ElButton>
        </div>
      </div>
    </div>

    <!-- 图片 -->
    <div
      v-show="previewKind === 'image' && mediaUrl"
      class="universal-file-preview__fill flex items-center justify-center overflow-auto p-4"
    >
      <img
        :src="mediaUrl"
        :alt="displayTitle"
        class="max-h-full max-w-full object-contain"
      />
    </div>

    <!-- 音视频 -->
    <div
      v-if="isMediaKind && fileId"
      class="universal-file-preview__fill universal-file-preview__media"
    >
      <MediaPreviewDialog
        :model-value="true"
        embedded
        :show-toolbar="false"
        :file-id="fileId"
        :file-name="fileName"
        :file-ext="normalizedExt || undefined"
        :kind="mediaKind"
        :playlist-query="mediaPlaylistQuery"
        @select="handleMediaSelect"
      />
    </div>

    <!-- 不支持 / 等待元数据 -->
    <div
      v-if="waitingMeta"
      class="universal-file-preview__overlay text-muted-foreground"
    >
      {{ $t('common.loading') }}...
    </div>
    <div
      v-else-if="previewKind === 'unsupported'"
      class="universal-file-preview__overlay text-muted-foreground"
    >
      <div class="flex flex-col items-center gap-3 px-4">
        <img :src="fileIcon" alt="" class="size-16 object-contain" />
        <p class="text-foreground max-w-md truncate text-sm font-medium">
          {{ displayTitle }}
        </p>
        <p class="text-xs">
          {{ $t('file-manager.workspacePreviewUnsupported') }}
        </p>
        <ElButton type="primary" size="small" @click="handleDownload">
          <Download class="mr-1 size-3.5" />
          {{ $t('file-manager.download') }}
        </ElButton>
      </div>
    </div>
  </div>
</template>

<style scoped>
.universal-file-preview {
  position: relative;
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
  background: var(--el-bg-color, #fff);
}

/* Markdown：顶栏 zq-mark-doc__tabbar 不要底色，透出工作区背景 */
.universal-file-preview--mark {
  background: transparent;
}

.universal-file-preview--mark :deep(.zq-mark-doc__tabbar) {
  background: transparent;
}

.universal-file-preview__fill {
  flex: 1 1 auto;
  width: 100%;
  height: 100%;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}

.universal-file-preview__media :deep(> .flex) {
  height: 100%;
}

.universal-file-preview__overlay {
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  padding: 1rem;
  text-align: center;
  font-size: 0.875rem;
}
</style>
