<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { Download, History, Redo2, Undo2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { type MarkDocTab } from '@zq/mark-editor';
import '@zq/mark-editor/style';
import { ElMessage } from 'element-plus';

import { getFileDetail } from '#/api/core/file';
import { getFileTypeIcon } from '#/assets/file-icons';
import { downloadFileById } from '#/composables/useFileUrl';
import {
  CODE_EDITOR_FOLDER_SENTINEL,
  formFileContextFromQuery,
  getFileExtFromName,
  isMarkdownFile,
} from '#/utils/file-preview';

import EditorWorkspaceShell from '../file-markdown-editor/EditorWorkspaceShell.vue';
import {
  type MdTreeDeletedPayload,
  type MdTreeSelectPayload,
} from '../file-markdown-editor/MdFileTree.vue';
import { isEditorFocusQuery } from '../file-markdown-editor/openEditorFocusPage';
import CodeEditorPane, {
  type CodeEditorPaneMeta,
  type CodeEditorTabDraft,
} from './CodeEditorPane.vue';

type OpenTab = {
  id: string;
  name: string;
  ext: string;
  canEdit: boolean;
  mode: 'edit' | 'view';
};

const route = useRoute();
const router = useRouter();

const fileId = computed(() => route.params.id as string);
const isFolderMode = computed(
  () => fileId.value === CODE_EDITOR_FOLDER_SENTINEL,
);

function queryString(value: unknown): string {
  if (Array.isArray(value)) return String(value[0] || '');
  return typeof value === 'string' ? value : value == null ? '' : String(value);
}

const queryName = computed(() => queryString(route.query.name));
const queryExt = computed(() => queryString(route.query.ext));
const requestedMode = computed(() =>
  queryString(route.query.mode) === 'view' ? 'view' : 'edit',
);
const formFileContext = computed(() =>
  formFileContextFromQuery(route.query as Record<string, unknown>),
);

const paneRef = ref<InstanceType<typeof CodeEditorPane> | null>(null);
const workspaceShellRef = ref<InstanceType<typeof EditorWorkspaceShell> | null>(
  null,
);

/** 已打开的编辑标签（VS Code 风格） */
const openTabs = ref<OpenTab[]>([]);
const tabDrafts = new Map<string, CodeEditorTabDraft>();

/** 从 pane meta 回填，供树根 / 标签使用 */
const parentId = ref<null | string | undefined>(undefined);
const resolvedName = ref('');
const resolvedExt = ref('');
const canEdit = ref(false);
const canView = ref(false);

const treeRootId = computed(() => {
  const fromQuery = queryString(route.query.rootId);
  if (fromQuery) return fromQuery;
  // 打开文件且未带 rootId：用文件所在目录作为树根（盘根则为空）
  if (!isFolderMode.value && parentId.value) return String(parentId.value);
  return '';
});
const treeRootName = computed(() => queryString(route.query.rootName));
/** 解析到的树根名称（含无 query 时 detail 回填），跨文件切换仍保留 */
const resolvedRootName = ref('');
const effectiveTreeRootName = computed(
  () => treeRootName.value || resolvedRootName.value || '',
);
/** Markdown 旧链接跳转期间保持遮罩，避免闪一下空代码编辑器 */
const redirectingAway = ref(false);
/** 切标签时待恢复的草稿（navigate 后 apply） */
let pendingRestoreDraft: CodeEditorTabDraft | null = null;
/** 避免 parent 未解析时先加载整盘树再切换 */
const treeMountReady = computed(() => {
  if (queryString(route.query.rootId)) return true;
  // 文件夹占位（含无 rootId 的盘根「选文件」）可立即挂载树
  if (isFolderMode.value) return true;
  return parentId.value !== undefined;
});

let navSeq = 0;

const isFocusMode = computed(() => isEditorFocusQuery(route.query.focus));
const showSidebar = computed(
  () => !formFileContext.value && !isFocusMode.value,
);
const showTabs = computed(
  () =>
    !formFileContext.value &&
    !isFocusMode.value &&
    openTabs.value.length > 0,
);

const displayName = computed(() => {
  if (isFolderMode.value) {
    return (
      effectiveTreeRootName.value ||
      $t('file-manager.codeEditorSelectFileHint')
    );
  }
  return (
    resolvedName.value ||
    queryName.value ||
    $t('file-manager.codeEditorTitle')
  );
});
const displayExt = computed(() =>
  getFileExtFromName(
    resolvedName.value || queryName.value,
    resolvedExt.value || queryExt.value,
  ),
);
const treeActiveFileId = computed(() =>
  isFolderMode.value ? undefined : fileId.value,
);
const treeActiveParentId = computed<null | string | undefined>(() => {
  if (isFolderMode.value) {
    // 文件夹模式：树根即打开的文件夹，无需再展开祖先
    return treeRootId.value ? null : undefined;
  }
  return parentId.value;
});

const paneFileId = computed(() => (isFolderMode.value ? '' : fileId.value));

const paneDirty = ref(false);
const paneEditable = ref(false);
const paneLoading = ref(false);
const paneSaving = ref(false);
const paneLastSaveSilent = ref(false);

function handlePaneStatus(status: {
  dirty: boolean;
  editable: boolean;
  loading: boolean;
  saving: boolean;
  lastSaveSilent: boolean;
}) {
  paneDirty.value = status.dirty;
  paneEditable.value = status.editable;
  paneLoading.value = status.loading;
  paneSaving.value = status.saving;
  paneLastSaveSilent.value = status.lastSaveSilent;
}

function focusQuery(): Record<string, string> {
  return isFocusMode.value ? { focus: '1' } : {};
}

function rootQuery(): Record<string, string> {
  // 专注页不挂侧栏，也不回写树根，避免冲掉 focus=1
  if (isFocusMode.value || !treeRootId.value) return {};
  const q: Record<string, string> = { rootId: treeRootId.value };
  const name = effectiveTreeRootName.value;
  if (name) q.rootName = name;
  return q;
}

function isTabDirty(id: string): boolean {
  if (!isFolderMode.value && id === fileId.value) return paneDirty.value;
  const draft = tabDrafts.get(id);
  if (!draft) return false;
  return draft.editorBaselined && draft.content !== draft.originalContent;
}

const tabItems = computed<MarkDocTab[]>(() =>
  openTabs.value.map((tab) => ({
    id: tab.id,
    title: tab.name,
    icon: getFileTypeIcon(tab.ext || 'txt'),
    dirty: isTabDirty(tab.id),
  })),
);

function ensureOpenTab(tab: OpenTab) {
  if (isFocusMode.value || formFileContext.value) return;
  const idx = openTabs.value.findIndex((t) => t.id === tab.id);
  if (idx < 0) {
    openTabs.value = [...openTabs.value, tab];
    return;
  }
  const prev = openTabs.value[idx]!;
  const nextName = tab.name || prev.name;
  const nextExt = tab.ext || prev.ext;
  if (
    prev.name === nextName &&
    prev.ext === nextExt &&
    prev.canEdit === tab.canEdit &&
    prev.mode === tab.mode
  ) {
    return;
  }
  openTabs.value = openTabs.value.map((t, i) =>
    i === idx
      ? {
          ...prev,
          name: nextName,
          ext: nextExt,
          canEdit: tab.canEdit,
          mode: tab.mode,
        }
      : t,
  );
}

function isRestorableDraft(draft: CodeEditorTabDraft): boolean {
  return draft.editorBaselined || draft.loadBlocked || !!draft.errorMsg;
}

function snapshotActiveTab() {
  if (isFolderMode.value || formFileContext.value) return;
  const id = fileId.value;
  if (!id) return;
  const draft = paneRef.value?.snapshotDraft?.() ?? null;
  if (!draft) return;
  tabDrafts.set(id, draft);
}

function navigateToFile(opts: {
  id: string;
  name?: string;
  ext?: string;
  mode?: 'edit' | 'view';
}) {
  return router.replace({
    name: 'FileCodeEditor',
    params: { id: opts.id },
    query: {
      name: opts.name || '',
      ext: opts.ext || '',
      mode: opts.mode || 'edit',
      ...rootQuery(),
      ...focusQuery(),
    },
  });
}

function navigateToFolderPlaceholder() {
  // 仅保留 URL 上明确的 rootId（不要用 parentId 推断，避免关末标签时误收窄树根）
  const q: Record<string, string> = { ...focusQuery() };
  if (!isFocusMode.value) {
    const rootId = queryString(route.query.rootId);
    if (rootId) {
      q.rootId = rootId;
      const name = effectiveTreeRootName.value;
      if (name) q.rootName = name;
    }
  }
  return router.replace({
    name: 'FileCodeEditor',
    params: { id: CODE_EDITOR_FOLDER_SENTINEL },
    query: q,
  });
}

function closeChromeMenu() {
  workspaceShellRef.value?.closeChromeMenu?.();
}

function handleUndo() {
  paneRef.value?.undo?.();
  closeChromeMenu();
}

function handleRedo() {
  paneRef.value?.redo?.();
  closeChromeMenu();
}

async function redirectMarkdownIfNeeded(
  name: string,
  ext: string,
): Promise<boolean> {
  if (!isMarkdownFile(name, ext)) return false;
  const query: Record<string, string> = {
    name: name || '',
    ext: getFileExtFromName(name, ext) || 'md',
    mode: requestedMode.value,
    ...rootQuery(),
    ...focusQuery(),
  };
  const ctx = formFileContext.value;
  if (ctx?.formCode && ctx?.pk) {
    query.formCode = ctx.formCode;
    query.pk = ctx.pk;
  }
  redirectingAway.value = true;
  try {
    await router.replace({
      name: 'FileMarkdownEditor',
      params: { id: fileId.value },
      query,
    });
  } catch (error) {
    redirectingAway.value = false;
    throw error;
  }
  return true;
}

async function syncTreeRootToFileParent() {
  if (formFileContext.value || isFolderMode.value || isFocusMode.value) return;

  const existingRoot = queryString(route.query.rootId);
  if (existingRoot) {
    if (treeRootName.value && !resolvedRootName.value) {
      resolvedRootName.value = treeRootName.value;
    }
    return;
  }

  // 文件位于「我的文件」盘根：不写 rootId，树根保持整盘
  if (!parentId.value) return;

  // 绑定本次同步对应的文件，避免导航后把旧 rootId 写进新路由
  const forFileId = fileId.value;
  const rootId = String(parentId.value);
  let rootName = resolvedRootName.value || treeRootName.value;
  if (!rootName) {
    try {
      const info: any = await getFileDetail(rootId, {
        skipErrorMessage: true,
      });
      if (fileId.value !== forFileId) return;
      const data = info?.data ?? info ?? {};
      if (data.name) rootName = String(data.name);
    } catch {
      /* ignore */
    }
  }
  if (fileId.value !== forFileId) return;
  // 等待期间其它路径已写入 rootId：不再覆盖
  if (queryString(route.query.rootId)) {
    if (treeRootName.value && !resolvedRootName.value) {
      resolvedRootName.value = treeRootName.value;
    }
    return;
  }
  if (rootName) resolvedRootName.value = rootName;

  await router.replace({
    query: {
      ...route.query,
      rootId,
      ...(rootName ? { rootName } : {}),
    },
  });
}

async function restoreDraftForActiveFile() {
  if (isFolderMode.value || formFileContext.value) return false;
  const draft = pendingRestoreDraft ?? tabDrafts.get(fileId.value);
  pendingRestoreDraft = null;
  if (!draft || !isRestorableDraft(draft)) {
    if (draft) tabDrafts.delete(fileId.value);
    return false;
  }
  await nextTick();
  paneRef.value?.applyDraft?.(draft);
  resolvedName.value = draft.resolvedName || queryName.value;
  resolvedExt.value = draft.resolvedExt || queryExt.value;
  parentId.value = draft.parentId;
  canEdit.value = draft.canEdit;
  canView.value = draft.canView;
  ensureOpenTab({
    id: fileId.value,
    name: draft.resolvedName || queryName.value || fileId.value,
    ext: draft.resolvedExt || queryExt.value || 'txt',
    canEdit: draft.canEdit,
    mode: draft.canEdit ? 'edit' : 'view',
  });
  return true;
}

async function prepareShellForRoute() {
  if (isFolderMode.value) {
    parentId.value = null;
    canView.value = true;
    canEdit.value = false;
    if (!treeRootId.value) {
      resolvedName.value = $t('file-manager.codeEditorSelectFileHint');
      document.title = $t('file-manager.codeEditorTitle');
      return;
    }
    let folderName = treeRootName.value || resolvedRootName.value;
    if (!folderName) {
      try {
        const info: any = await getFileDetail(treeRootId.value, {
          skipErrorMessage: true,
        });
        const data = info?.data ?? info ?? {};
        if (data.name) folderName = String(data.name);
      } catch {
        /* ignore */
      }
    }
    if (folderName) {
      resolvedRootName.value = folderName;
    }
    resolvedName.value =
      folderName || $t('file-manager.codeEditorSelectFileHint');
    document.title = folderName || $t('file-manager.codeEditorTitle');
    return;
  }

  // 历史书签 / 旧链接：query 已标明 Markdown 时直接跳转
  if (
    await redirectMarkdownIfNeeded(
      queryName.value,
      queryExt.value || getFileExtFromName(queryName.value, queryExt.value),
    )
  ) {
    return;
  }

  if (!formFileContext.value) {
    ensureOpenTab({
      id: fileId.value,
      name: queryName.value || fileId.value,
      ext: queryExt.value || displayExt.value || 'txt',
      canEdit: requestedMode.value === 'edit',
      mode: requestedMode.value,
    });
  }

  if (treeRootId.value && treeRootName.value && !resolvedRootName.value) {
    resolvedRootName.value = treeRootName.value;
  }

  resolvedName.value = queryName.value;
  resolvedExt.value = queryExt.value;
  document.title = displayName.value;

  if (await restoreDraftForActiveFile()) {
    await syncTreeRootToFileParent();
  }
}

async function handlePaneMeta(meta: CodeEditorPaneMeta) {
  if (redirectingAway.value) return;
  resolvedName.value = meta.name || resolvedName.value;
  resolvedExt.value = meta.ext || resolvedExt.value;
  parentId.value = meta.parentId;
  canEdit.value = meta.canEdit;
  canView.value = meta.canView;

  if (
    await redirectMarkdownIfNeeded(
      meta.name || queryName.value,
      meta.ext || queryExt.value,
    )
  ) {
    return;
  }

  document.title = displayName.value;
  if (!formFileContext.value && !isFolderMode.value) {
    ensureOpenTab({
      id: fileId.value,
      name: meta.name || queryName.value || fileId.value,
      ext: meta.ext || queryExt.value || 'txt',
      canEdit: meta.canEdit,
      mode: meta.canEdit ? 'edit' : 'view',
    });
  }
  await syncTreeRootToFileParent();
}

function handlePaneError(_msg: string) {
  // pane 已展示错误态；此处仅用于可观测性
}

function onConflictReloaded() {
  tabDrafts.delete(fileId.value);
}

function onContentSaved(payload: {
  fileId: string;
  content: string;
  md5: string;
}) {
  const draft = tabDrafts.get(payload.fileId);
  if (!draft) return;
  draft.originalContent = payload.content;
  draft.serverMd5 = payload.md5;
  draft.editorBaselined = true;
  if (draft.content === payload.content) {
    draft.content = payload.content;
  }
}

async function handleSave(opts?: { silent?: boolean }) {
  await paneRef.value?.handleSave?.(opts);
}

async function handleDownload() {
  closeChromeMenu();
  if (isFolderMode.value) return;
  try {
    await downloadFileById(
      fileId.value,
      resolvedName.value || queryName.value || 'download',
      3600,
      formFileContext.value,
    );
  } catch {
    ElMessage.error($t('file-manager.downloadFailed'));
  }
}

function openVersionHistory() {
  closeChromeMenu();
  paneRef.value?.openVersionHistory?.();
}

function handleTabSelect(id: string) {
  if (id === fileId.value) return;
  const tab = openTabs.value.find((t) => t.id === id);
  if (!tab) return;
  void switchToOpenFile({
    id: tab.id,
    name: tab.name,
    ext: tab.ext,
    mode: tab.mode,
  });
}

function handleTreeSelect(payload: MdTreeSelectPayload) {
  ensureOpenTab({
    id: payload.id,
    name: payload.name || payload.id,
    ext: payload.ext || 'txt',
    canEdit: payload.canEdit,
    mode: payload.canEdit ? 'edit' : 'view',
  });
  if (payload.id === fileId.value) return;
  void switchToOpenFile({
    id: payload.id,
    name: payload.name,
    ext: payload.ext,
    mode: payload.canEdit ? 'edit' : 'view',
  });
}

/** 串行化切标签 / 树选中，避免快速连点污染草稿 */
async function switchToOpenFile(target: {
  id: string;
  name?: string;
  ext?: string;
  mode?: 'edit' | 'view';
}) {
  const token = ++navSeq;
  const fromId = fileId.value;
  await paneRef.value?.flushAutoSave?.();
  if (token !== navSeq) return;
  // 仅当仍停留在发起切换时的文件上才快照
  if (fileId.value === fromId) {
    snapshotActiveTab();
  }
  if (token !== navSeq) return;

  const nextDraft = tabDrafts.get(target.id);
  pendingRestoreDraft =
    nextDraft && isRestorableDraft(nextDraft) ? nextDraft : null;

  await navigateToFile(target);
  if (token !== navSeq) return;
  await restoreDraftForActiveFile();
}

function handleTabClose(id: string) {
  const tab = openTabs.value.find((t) => t.id === id);
  if (!tab) return;
  void (async () => {
    const token = ++navSeq;
    if (id === fileId.value) {
      await paneRef.value?.flushAutoSave?.();
      if (token !== navSeq) return;
    }
    if (isTabDirty(id)) {
      if (id === fileId.value) snapshotActiveTab();
      const ok = window.confirm(
        $t('file-manager.codeEditorCloseTabUnsaved', { name: tab.name }),
      );
      if (!ok) return;
    }
    if (token !== navSeq) return;
    await closeTabAndMaybeNavigate(id);
  })();
}

/** 文件已删：强制关标签，不提示未保存 */
async function handleTreeDeleted(payload: MdTreeDeletedPayload) {
  const ids = new Set<string>([payload.id]);
  if (payload.kind === 'folder') {
    for (const [id, draft] of tabDrafts) {
      if (draft.parentId === payload.id) ids.add(id);
    }
  }
  const active = fileId.value;
  for (const id of ids) {
    if (id !== active) {
      tabDrafts.delete(id);
      openTabs.value = openTabs.value.filter((t) => t.id !== id);
    }
  }
  if (ids.has(active) && !isFolderMode.value) {
    await closeTabAndMaybeNavigate(active);
  }
}

async function closeTabAndMaybeNavigate(id: string) {
  const idx = openTabs.value.findIndex((t) => t.id === id);
  tabDrafts.delete(id);
  openTabs.value = openTabs.value.filter((t) => t.id !== id);

  if (id !== fileId.value) return;

  const next = openTabs.value[idx] || openTabs.value[idx - 1];
  if (next) {
    const nextDraft = tabDrafts.get(next.id);
    pendingRestoreDraft =
      nextDraft && isRestorableDraft(nextDraft) ? nextDraft : null;
    if (nextDraft && !isRestorableDraft(nextDraft)) {
      tabDrafts.delete(next.id);
    }
    await navigateToFile(next);
    await restoreDraftForActiveFile();
    return;
  }
  pendingRestoreDraft = null;
  await navigateToFolderPlaceholder();
}

function anyTabDirty(): boolean {
  if (paneDirty.value && paneEditable.value) return true;
  for (const tab of openTabs.value) {
    if (tab.id === fileId.value) continue;
    if (isTabDirty(tab.id)) return true;
  }
  return false;
}

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (anyTabDirty()) {
    e.preventDefault();
    e.returnValue = '';
  }
}

watch(
  () => fileId.value,
  () => {
    closeChromeMenu();
    void prepareShellForRoute();
  },
);

// 仅同文件 query 改名时更新标签标题，避免切 tab 时与 fileId watch 双次 init
watch(
  () => [queryName.value, queryExt.value] as const,
  ([name, ext]) => {
    if (isFolderMode.value || formFileContext.value) return;
    if (!fileId.value) return;
    ensureOpenTab({
      id: fileId.value,
      name: name || resolvedName.value || fileId.value,
      ext: ext || resolvedExt.value || 'txt',
      canEdit: canEdit.value,
      mode: canEdit.value ? 'edit' : 'view',
    });
  },
);

onMounted(() => {
  window.addEventListener('beforeunload', onBeforeUnload);
  void prepareShellForRoute();
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', onBeforeUnload);
  void paneRef.value?.flushAutoSave?.();
});
</script>

<template>
  <EditorWorkspaceShell
    ref="workspaceShellRef"
    variant="code"
    :focus-mode="isFocusMode"
    :show-sidebar="showSidebar"
    :show-header="!isFocusMode"
    :show-focus-button="!isFolderMode && !formFileContext"
    :tree-mount-ready="treeMountReady"
    :tree-root-id="treeRootId || undefined"
    :tree-root-name="effectiveTreeRootName || undefined"
    :active-file-id="treeActiveFileId"
    :active-parent-id="treeActiveParentId"
    :tabs="showTabs ? tabItems : []"
    :active-tab-id="isFolderMode ? undefined : fileId"
    :menu-title="displayName"
    @select="handleTreeSelect"
    @deleted="handleTreeDeleted"
    @tab-select="handleTabSelect"
    @tab-close="handleTabClose"
  >
    <template #menu="{ close }">
      <button
        v-if="paneEditable"
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="(!paneDirty && !paneSaving) || paneLoading"
        @click="
          close();
          handleSave({ silent: false });
        "
      >
        <span>
          {{
            paneSaving
              ? $t('file-manager.codeEditorSaving')
              : paneDirty
                ? $t('file-manager.codeEditorSave')
                : paneLastSaveSilent
                  ? $t('file-manager.codeEditorAutoSaved')
                  : $t('file-manager.codeEditorSaved')
          }}
        </span>
      </button>

      <button
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="!paneEditable || isFolderMode"
        @click="handleUndo"
      >
        <Undo2 class="size-3.5" />
        <span>{{ $t('common.undo') }}</span>
      </button>
      <button
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="!paneEditable || isFolderMode"
        @click="handleRedo"
      >
        <Redo2 class="size-3.5" />
        <span>{{ $t('common.redo') }}</span>
      </button>

      <button
        v-if="!isFolderMode"
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="!canView || paneLoading"
        @click="
          close();
          openVersionHistory();
        "
      >
        <History class="size-3.5" />
        <span>{{ $t('file-manager.versionHistory') }}</span>
      </button>

      <button
        v-if="!isFolderMode"
        type="button"
        class="zq-editor-workspace__chrome-item"
        :disabled="paneLoading"
        @click="
          close();
          handleDownload();
        "
      >
        <Download class="size-3.5" />
        <span>{{ $t('file-manager.download') }}</span>
      </button>
    </template>

    <div v-if="redirectingAway" class="zq-code-doc__redirect-mask">
      <div class="text-[var(--el-text-color-secondary)]">
        {{ $t('common.loading') }}...
      </div>
    </div>

    <CodeEditorPane
      v-else
      ref="paneRef"
      :file-id="paneFileId"
      :file-name="queryName"
      :file-ext="queryExt"
      :mode="requestedMode"
      :form-file-context="formFileContext"
      :folder-mode="isFolderMode"
      :focus-mode="isFocusMode"
      :empty-hint="$t('file-manager.codeEditorSelectFileHint')"
      :title="displayName"
      @update:meta="handlePaneMeta"
      @update:status="handlePaneStatus"
      @conflict-reloaded="onConflictReloaded"
      @content-saved="onContentSaved"
      @error="handlePaneError"
    />
  </EditorWorkspaceShell>
</template>

<style scoped>
.zq-code-doc__redirect-mask {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 0.75rem 0.75rem 0;
  border-radius: 12px;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}
</style>
