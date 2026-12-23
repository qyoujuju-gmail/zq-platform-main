<script setup lang="ts">
/**
 * 全文件工作区：左侧全文件树 + 右侧按类型预览/编辑
 * 有编辑权限时 MD/代码可写回，Office 走 OnlyOffice edit；
 * 专用编辑页（MD/代码/Office）仍可单独打开
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { Download, History } from '@vben/icons';
import { $t } from '@vben/locales';

import { type MarkDocTab } from '@zq/mark-editor';
import '@zq/mark-editor/style';

import { getFileDetail, recordRecentOpened } from '#/api/core/file';
import { getFileTypeIcon } from '#/assets/file-icons';
import { downloadFileById } from '#/composables/useFileUrl';
import {
  getFileExtFromName,
  isCodeFile,
  isMarkdownFile,
  isOfficeFile,
  WORKSPACE_PREVIEW_FOLDER_SENTINEL,
} from '#/utils/file-preview';

import EditorWorkspaceShell from '../file-markdown-editor/EditorWorkspaceShell.vue';
import {
  type MdTreeDeletedPayload,
  type MdTreeSelectPayload,
} from '../file-markdown-editor/MdFileTree.vue';
import {
  isEditorFocusQuery,
  openEditorFocusPage,
} from '../file-markdown-editor/openEditorFocusPage';
import UniversalFilePreview from './UniversalFilePreview.vue';

defineOptions({ name: 'FileWorkspacePreview' });

type OpenTab = {
  id: string;
  name: string;
  ext: string;
};

const route = useRoute();
const router = useRouter();

function queryString(value: unknown): string {
  if (Array.isArray(value)) return String(value[0] || '');
  return typeof value === 'string' ? value : value == null ? '' : String(value);
}

const fileId = computed(() => route.params.id as string);
const isFolderMode = computed(
  () => fileId.value === WORKSPACE_PREVIEW_FOLDER_SENTINEL,
);

const queryName = computed(() => queryString(route.query.name));
const queryExt = computed(() => queryString(route.query.ext));

const resolvedName = ref('');
const resolvedExt = ref('');
const parentId = ref<null | string | undefined>(undefined);
const resolvedRootName = ref('');
const openTabs = ref<OpenTab[]>([]);
const detailLoading = ref(false);
const previewRef = ref<{
  flushAutoSave?: () => Promise<void>;
  handleSave?: (opts?: { silent?: boolean }) => Promise<void>;
  openVersionHistory?: () => void;
} | null>(null);
/** 当前内嵌编辑器是否有未保存修改（由 UniversalFilePreview 上报） */
const previewDirty = ref(false);
/** OnlyOffice 已 fallback 到 vue-office：版本历史不可用 */
const officeFallbackActive = ref(false);
let metaSeq = 0;

const isFocusMode = computed(() => isEditorFocusQuery(route.query.focus));

const treeRootId = computed(() => {
  const fromQuery = queryString(route.query.rootId);
  if (fromQuery) return fromQuery;
  if (!isFolderMode.value && parentId.value) return String(parentId.value);
  return '';
});
const treeRootName = computed(() => queryString(route.query.rootName));
const effectiveTreeRootName = computed(
  () => treeRootName.value || resolvedRootName.value || '',
);

const treeMountReady = computed(() => {
  if (queryString(route.query.rootId)) return true;
  if (isFolderMode.value) return true;
  return parentId.value !== undefined;
});

/**
 * 真实文件名：优先路由 query（与 :id 同步更新），
 * 避免切换文件时 resolvedName 仍短暂保留上一文件。
 */
const previewFileName = computed(
  () => queryName.value || resolvedName.value || '',
);

const displayName = computed(() => {
  if (isFolderMode.value) {
    return (
      effectiveTreeRootName.value ||
      $t('file-manager.workspacePreviewSelectFileHint')
    );
  }
  return (
    previewFileName.value || $t('file-manager.workspacePreviewTitle')
  );
});

const displayExt = computed(() =>
  getFileExtFromName(
    previewFileName.value,
    queryExt.value || resolvedExt.value,
  ),
);

const isCurrentMarkdown = computed(() =>
  isMarkdownFile(previewFileName.value, displayExt.value),
);

const canOpenVersionHistory = computed(() => {
  // Markdown 用 Mark 自带完整菜单，不走外壳精简菜单
  if (isFolderMode.value || officeFallbackActive.value || isCurrentMarkdown.value) {
    return false;
  }
  const name = previewFileName.value;
  const ext = displayExt.value;
  return isCodeFile(name, ext) || isOfficeFile(name, ext) || ext === 'pdf';
});

const canSaveInWorkspace = computed(() => {
  if (isFolderMode.value || isCurrentMarkdown.value) return false;
  const name = previewFileName.value;
  const ext = displayExt.value;
  return isCodeFile(name, ext);
});

/** Markdown 与专用编辑页一致：由 Mark chrome 做 header（页签+完整菜单在右侧） */
const useMarkAsHeader = computed(
  () => isCurrentMarkdown.value && !isFocusMode.value && !isFolderMode.value,
);

const showShellHeader = computed(
  () => !isFocusMode.value && !useMarkAsHeader.value,
);

const showShellFocusButton = computed(
  () => !isFolderMode.value && !useMarkAsHeader.value,
);

/** 代码/Office 用外壳菜单；Markdown 用 Mark header 右侧完整菜单 */
const showShellChromeMenu = computed(
  () => showShellHeader.value && !isFolderMode.value,
);

const treeActiveFileId = computed(() =>
  isFolderMode.value ? undefined : fileId.value,
);

const treeActiveParentId = computed<null | string | undefined>(() => {
  if (isFolderMode.value) {
    return treeRootId.value ? null : undefined;
  }
  return parentId.value;
});

const showSidebar = computed(() => !isFocusMode.value);
const showTabs = computed(
  () => !isFocusMode.value && openTabs.value.length > 0,
);

const tabItems = computed<MarkDocTab[]>(() =>
  openTabs.value.map((tab) => ({
    id: tab.id,
    title: tab.name,
    icon: getFileTypeIcon(tab.ext || 'txt'),
    closable: true,
  })),
);

function focusQuery(): Record<string, string> {
  return isFocusMode.value ? { focus: '1' } : {};
}

function rootQuery(): Record<string, string> {
  // 专注页不挂侧栏，也不回写树根，避免冲掉 focus=1
  if (isFocusMode.value) return {};
  const rid = queryString(route.query.rootId) || treeRootId.value;
  if (!rid) return {};
  const q: Record<string, string> = { rootId: rid };
  const rname =
    queryString(route.query.rootName) || effectiveTreeRootName.value;
  if (rname) q.rootName = rname;
  return q;
}

function ensureOpenTab(tab: OpenTab) {
  const idx = openTabs.value.findIndex((t) => t.id === tab.id);
  if (idx >= 0) {
    openTabs.value[idx] = { ...openTabs.value[idx], ...tab };
    return;
  }
  openTabs.value = [...openTabs.value, tab];
}

async function syncRootName(rootId: string) {
  if (!rootId || resolvedRootName.value) return;
  try {
    // 树根通常是文件夹；file_info 历史上只接受 type=file
    const res: any = await getFileDetail(rootId, { skipErrorMessage: true });
    const data = res?.data ?? res ?? {};
    if (data.name) resolvedRootName.value = String(data.name);
  } catch {
    /* ignore */
  }
}

async function loadFileMeta() {
  if (isFolderMode.value) {
    resolvedName.value = '';
    resolvedExt.value = '';
    parentId.value = treeRootId.value ? null : undefined;
    const rid = queryString(route.query.rootId);
    if (rid) void syncRootName(rid);
    document.title =
      effectiveTreeRootName.value ||
      $t('file-manager.workspacePreviewTitle');
    return;
  }

  const seq = ++metaSeq;
  const forId = fileId.value;
  // 保留上一文件的 parentId，避免 treeMountReady 变 false 卸载整棵侧栏树
  resolvedName.value = queryName.value;
  resolvedExt.value = queryExt.value;

  detailLoading.value = true;
  try {
    const raw: any = await getFileDetail(forId);
    if (seq !== metaSeq || fileId.value !== forId) return;
    const data = raw?.data ?? raw ?? {};
    resolvedName.value = String(data.name || queryName.value || '');
    resolvedExt.value = getFileExtFromName(
      resolvedName.value,
      data.file_ext || data.fileExt || queryExt.value,
    );
    const pid = data.parent_id ?? data.parentId;
    parentId.value = pid == null || pid === '' ? null : String(pid);

    ensureOpenTab({
      id: forId,
      name: resolvedName.value || forId,
      ext: resolvedExt.value,
    });

    const rid = queryString(route.query.rootId);
    if (rid) void syncRootName(rid);

    document.title =
      resolvedName.value || $t('file-manager.workspacePreviewTitle');
  } catch (error) {
    if (seq !== metaSeq || fileId.value !== forId) return;
    console.error(error);
    resolvedName.value = queryName.value;
    resolvedExt.value = queryExt.value;
    if (parentId.value === undefined) {
      parentId.value = null;
    }
    ensureOpenTab({
      id: forId,
      name: resolvedName.value || forId,
      ext: displayExt.value,
    });
  } finally {
    if (seq === metaSeq && fileId.value === forId) {
      detailLoading.value = false;
    }
    // 首屏仍拿不到 parent 时落成 null，避免 treeMountReady 一直 false
    if (parentId.value === undefined) {
      parentId.value = null;
    }
  }
}

async function flushPreviewBeforeNavigate() {
  try {
    await previewRef.value?.flushAutoSave?.();
  } catch {
    /* ignore */
  }
}

async function navigateToFile(id: string, name?: string, ext?: string) {
  await flushPreviewBeforeNavigate();
  await router.replace({
    name: 'FileWorkspacePreview',
    params: { id },
    query: {
      name: name || '',
      ext: getFileExtFromName(name, ext) || '',
      ...rootQuery(),
      ...focusQuery(),
    },
  });
}

function trackRecentOpened(fileId?: string) {
  if (!fileId) return;
  void recordRecentOpened(fileId).catch(() => {
    // ignore
  });
}

function handleTreeSelect(payload: MdTreeSelectPayload) {
  if (!payload?.id || payload.id === fileId.value) return;
  trackRecentOpened(payload.id);
  if (payload.parentId !== undefined) {
    parentId.value = payload.parentId;
  }
  ensureOpenTab({
    id: payload.id,
    name: payload.name || payload.id,
    ext: payload.ext || '',
  });
  void navigateToFile(payload.id, payload.name, payload.ext);
}

function handleTreeDeleted(payload: MdTreeDeletedPayload) {
  openTabs.value = openTabs.value.filter((t) => t.id !== payload.id);
  if (fileId.value === payload.id) {
    const next = openTabs.value[openTabs.value.length - 1];
    if (next) {
      void navigateToFile(next.id, next.name, next.ext);
    } else {
      void (async () => {
        await flushPreviewBeforeNavigate();
        await router.replace({
          name: 'FileWorkspacePreview',
          params: { id: WORKSPACE_PREVIEW_FOLDER_SENTINEL },
          query: {
            ...rootQuery(),
          },
        });
      })();
    }
  }
}

function handleTabSelect(id: string) {
  if (id === fileId.value) return;
  const tab = openTabs.value.find((t) => t.id === id);
  if (!tab) return;
  trackRecentOpened(tab.id);
  void navigateToFile(tab.id, tab.name, tab.ext);
}

function handleTabClose(id: string) {
  openTabs.value = openTabs.value.filter((t) => t.id !== id);
  if (fileId.value !== id) return;
  const next = openTabs.value[openTabs.value.length - 1];
  if (next) {
    void navigateToFile(next.id, next.name, next.ext);
  } else {
    void (async () => {
      await flushPreviewBeforeNavigate();
      await router.replace({
        name: 'FileWorkspacePreview',
        params: { id: WORKSPACE_PREVIEW_FOLDER_SENTINEL },
        query: { ...rootQuery() },
      });
    })();
  }
}

/** 音视频播放列表切曲：与树选中一致，更新路由与页签 */
function handleMediaSelect(item: {
  id?: string;
  name?: string;
  file_ext?: string;
  parent_id?: null | string;
}) {
  if (!item?.id || item.id === fileId.value) return;
  trackRecentOpened(item.id);
  const pid = item.parent_id;
  if (pid !== undefined) {
    parentId.value = pid == null || pid === '' ? null : String(pid);
  }
  const ext = getFileExtFromName(item.name, item.file_ext);
  ensureOpenTab({
    id: item.id,
    name: item.name || item.id,
    ext,
  });
  void navigateToFile(item.id, item.name, ext);
}

async function handleDownload() {
  if (isFolderMode.value || !fileId.value) return;
  await downloadFileById(fileId.value, displayName.value);
}

function handleOpenVersionHistory() {
  previewRef.value?.openVersionHistory?.();
}

function handleSave() {
  void previewRef.value?.handleSave?.({ silent: false });
}

function handlePreviewMeta(meta: {
  name: string;
  ext: string;
  parentId: null | string | undefined;
  canEdit: boolean;
  canView: boolean;
}) {
  if (meta.name) resolvedName.value = meta.name;
  if (meta.ext) resolvedExt.value = meta.ext;
  if (meta.parentId !== undefined) {
    parentId.value = meta.parentId;
  }
  if (!isFolderMode.value && fileId.value) {
    ensureOpenTab({
      id: fileId.value,
      name: meta.name || resolvedName.value || fileId.value,
      ext: meta.ext || resolvedExt.value || displayExt.value,
    });
  }
}

function handlePreviewDirty(dirty: boolean) {
  previewDirty.value = dirty;
}

function handleOfficeFallbackChange(active: boolean) {
  officeFallbackActive.value = active;
}

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (!previewDirty.value) return;
  e.preventDefault();
  e.returnValue = '';
}

watch(
  () => fileId.value,
  () => {
    previewDirty.value = false;
    officeFallbackActive.value = false;
    void loadFileMeta();
  },
  { immediate: true },
);

onMounted(() => {
  window.addEventListener('beforeunload', onBeforeUnload);
  document.title =
    displayName.value || $t('file-manager.workspacePreviewTitle');
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', onBeforeUnload);
  void previewRef.value?.flushAutoSave?.();
});
</script>

<template>
  <EditorWorkspaceShell
    variant="all"
    :focus-mode="isFocusMode"
    :show-sidebar="showSidebar"
    :show-header="showShellHeader"
    :show-focus-button="showShellFocusButton"
    :tree-mount-ready="treeMountReady"
    :tree-root-id="treeRootId || undefined"
    :tree-root-name="effectiveTreeRootName || undefined"
    :active-file-id="treeActiveFileId"
    :active-parent-id="treeActiveParentId"
    :tabs="showShellHeader && showTabs ? tabItems : []"
    :active-tab-id="isFolderMode ? undefined : fileId"
    :menu-title="displayName"
    @select="handleTreeSelect"
    @deleted="handleTreeDeleted"
    @tab-select="handleTabSelect"
    @tab-close="handleTabClose"
  >
    <template v-if="showShellChromeMenu" #menu="{ close }">
      <button
        v-if="canSaveInWorkspace"
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="detailLoading"
        @click="
          close();
          handleSave();
        "
      >
        <span>{{ $t('file-manager.codeEditorSave') }}</span>
      </button>
      <button
        v-if="canOpenVersionHistory"
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="detailLoading"
        @click="
          close();
          handleOpenVersionHistory();
        "
      >
        <History class="size-3.5" />
        <span>{{ $t('file-manager.versionHistory') }}</span>
      </button>
      <button
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="detailLoading"
        @click="
          close();
          handleDownload();
        "
      >
        <Download class="size-3.5" />
        <span>{{ $t('file-manager.download') }}</span>
      </button>
    </template>

    <div
      class="zq-workspace-preview__body min-h-0 flex-1"
      :class="{
        'is-focus-mode': isFocusMode,
        'is-mark-header': useMarkAsHeader,
      }"
    >
      <div class="zq-workspace-preview__main">
        <UniversalFilePreview
          v-if="!isFolderMode && fileId"
          ref="previewRef"
          :file-id="fileId"
          :file-name="previewFileName"
          :file-ext="displayExt || undefined"
          :parent-id="parentId"
          :focus-mode="isFocusMode"
          :tabs="useMarkAsHeader && showTabs ? tabItems : undefined"
          :active-tab-id="useMarkAsHeader ? fileId : undefined"
          @select-media="handleMediaSelect"
          @update:meta="handlePreviewMeta"
          @update:dirty="handlePreviewDirty"
          @update:office-fallback="handleOfficeFallbackChange"
          @tab-select="handleTabSelect"
          @tab-close="handleTabClose"
          @focus-click="openEditorFocusPage"
        />
        <div
          v-else
          class="text-muted-foreground flex h-full w-full items-center justify-center p-6 text-sm"
        >
          {{ $t('file-manager.workspacePreviewSelectFileHint') }}
        </div>
      </div>
    </div>
  </EditorWorkspaceShell>
</template>

<style scoped>
.zq-workspace-preview__body {
  display: flex;
  flex: 1;
  flex-direction: row;
  min-height: 0;
  position: relative;
  overflow: hidden;
  margin: 0 0.75rem 0.75rem 0;
  border-radius: 12px;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}

.zq-workspace-preview__body.is-focus-mode {
  margin: 0;
  border-radius: 0;
}

/* Markdown：与专用编辑页一致，Mark chrome 作为顶栏，正文自带圆角边距 */
.zq-workspace-preview__body.is-mark-header {
  margin: 0;
  border-radius: 0;
  background: transparent;
  overflow: hidden;
}

.zq-workspace-preview__main {
  position: relative;
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
}
</style>
