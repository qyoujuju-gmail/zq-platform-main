<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { $t } from '@vben/locales';

import { type MarkDocTab } from '@zq/mark-editor';

import { getFileDetail } from '#/api/core/file';
import { getFileTypeIcon } from '#/assets/file-icons';
import {
  formFileContextFromQuery,
  MARKDOWN_EDITOR_FOLDER_SENTINEL,
} from '#/utils/file-preview';

import EditorWorkspaceShell from './EditorWorkspaceShell.vue';
import MarkdownEditorPane, {
  type MarkdownEditorDraft,
} from './MarkdownEditorPane.vue';
import {
  type MdTreeDeletedPayload,
  type MdTreeSelectPayload,
} from './MdFileTree.vue';
import {
  isEditorFocusQuery,
  openEditorFocusPage,
} from './openEditorFocusPage';

type OpenTab = {
  id: string;
  name: string;
  ext: string;
  canEdit: boolean;
  mode: 'edit' | 'view';
};

type TabDraft = MarkdownEditorDraft;

const route = useRoute();
const router = useRouter();

const fileId = computed(() => route.params.id as string);
const isFolderMode = computed(
  () => fileId.value === MARKDOWN_EDITOR_FOLDER_SENTINEL,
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

const paneRef = ref<InstanceType<typeof MarkdownEditorPane> | null>(null);

/** Pane 回填的 meta（树根 / 标签 / 标题） */
const paneName = ref('');
const paneExt = ref('');
const parentId = ref<null | string | undefined>(undefined);
const paneCanEdit = ref(false);
const activeDirty = ref(false);

/** 已打开的编辑标签（VS Code 风格） */
const openTabs = ref<OpenTab[]>([]);
const tabDrafts = new Map<string, TabDraft>();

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
/** 避免 parent 未解析时先加载整盘树再切换 */
const treeMountReady = computed(() => {
  if (queryString(route.query.rootId)) return true;
  // 文件夹占位（含无 rootId 的盘根「选文件」）可立即挂载树
  if (isFolderMode.value) return true;
  return parentId.value !== undefined;
});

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
const showFocusButton = computed(
  () => !isFocusMode.value && !isFolderMode.value && !formFileContext.value,
);

let navSeq = 0;
/** 切标签后待恢复的草稿（避免与 pane 自动 init 竞态） */
let pendingRestoreDraft: null | TabDraft = null;

const displayName = computed(() => {
  if (isFolderMode.value) {
    return (
      effectiveTreeRootName.value ||
      $t('file-manager.markdownEditorSelectFileHint')
    );
  }
  return (
    paneName.value ||
    queryName.value ||
    $t('file-manager.markdownEditorTitle')
  );
});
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
  if (!isFolderMode.value && id === fileId.value) return activeDirty.value;
  const draft = tabDrafts.get(id);
  if (!draft) return false;
  return draft.editorBaselined && draft.content !== draft.originalContent;
}

const tabItems = computed<MarkDocTab[]>(() =>
  openTabs.value.map((tab) => ({
    id: tab.id,
    title: tab.name,
    icon: getFileTypeIcon(tab.ext || 'md'),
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

function isRestorableDraft(draft: TabDraft): boolean {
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
    name: 'FileMarkdownEditor',
    params: { id: opts.id },
    query: {
      name: opts.name || '',
      ext: opts.ext || 'md',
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
    name: 'FileMarkdownEditor',
    params: { id: MARKDOWN_EDITOR_FOLDER_SENTINEL },
    query: q,
  });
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

async function resolveFolderTitle() {
  if (!isFolderMode.value) return;

  if (!treeRootId.value) {
    document.title = $t('file-manager.markdownEditorTitle');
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
  document.title = folderName || $t('file-manager.markdownEditorTitle');
}

function handlePaneMeta(meta: {
  name: string;
  ext: string;
  parentId: null | string | undefined;
  canEdit: boolean;
  canView: boolean;
}) {
  paneName.value = meta.name;
  paneExt.value = meta.ext;
  parentId.value = meta.parentId;
  paneCanEdit.value = meta.canEdit;

  if (isFolderMode.value || formFileContext.value) return;

  if (meta.name || meta.ext) {
    ensureOpenTab({
      id: fileId.value,
      name: meta.name || queryName.value || fileId.value,
      ext: meta.ext || queryExt.value || 'md',
      canEdit: meta.canEdit,
      mode: meta.canEdit ? 'edit' : 'view',
    });
  }

  document.title = displayName.value;
  void syncTreeRootToFileParent();
}

function onPaneDirty(dirty: boolean) {
  activeDirty.value = dirty;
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
  // 若草稿内容正好等于已保存内容，同步 content，避免 false dirty
  if (draft.content === payload.content) {
    draft.content = payload.content;
  }
}

/** 在 pane 自动 init 之后尽快恢复草稿（若有） */
async function tryRestorePendingDraft() {
  const draft = pendingRestoreDraft;
  pendingRestoreDraft = null;
  if (!draft || !isRestorableDraft(draft)) return;
  await nextTick();
  paneRef.value?.applyDraft?.(draft);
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
    ext: payload.ext || 'md',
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
  if (fileId.value === fromId) {
    snapshotActiveTab();
  }
  if (token !== navSeq) return;

  const nextDraft = tabDrafts.get(target.id);
  pendingRestoreDraft =
    nextDraft && isRestorableDraft(nextDraft) ? nextDraft : null;

  await navigateToFile(target);
  if (token !== navSeq) return;
  await tryRestorePendingDraft();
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
        $t('file-manager.markdownEditorCloseTabUnsaved', { name: tab.name }),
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
  // 先关非当前，再关当前（保证导航一次）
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
    await tryRestorePendingDraft();
    return;
  }
  pendingRestoreDraft = null;
  await navigateToFolderPlaceholder();
}

function anyTabDirty(): boolean {
  if (activeDirty.value && paneRef.value?.editable) return true;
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
  (id) => {
    if (isFolderMode.value) {
      parentId.value = null;
      paneName.value = '';
      paneExt.value = '';
      activeDirty.value = false;
      void resolveFolderTitle();
      return;
    }
    if (!formFileContext.value) {
      ensureOpenTab({
        id,
        name: queryName.value || id,
        ext: queryExt.value || 'md',
        canEdit: requestedMode.value === 'edit',
        mode: requestedMode.value,
      });
    }
    // 普通文件模式：若带了 rootId，保留/补全树根名称
    if (treeRootId.value && treeRootName.value && !resolvedRootName.value) {
      resolvedRootName.value = treeRootName.value;
    }
    document.title = displayName.value;

    // 非 switchToOpenFile 路径（如浏览器后退）也可恢复草稿
    const draft = tabDrafts.get(id);
    if (draft && isRestorableDraft(draft) && !pendingRestoreDraft) {
      pendingRestoreDraft = draft;
      void tryRestorePendingDraft();
    }
  },
);

// 仅同文件 query 改名时更新标签标题，避免切 tab 时与 fileId watch 双次处理
watch(
  () => [queryName.value, queryExt.value] as const,
  ([name, ext]) => {
    if (isFolderMode.value || formFileContext.value) return;
    if (!fileId.value) return;
    ensureOpenTab({
      id: fileId.value,
      name: name || paneName.value || fileId.value,
      ext: ext || paneExt.value || 'md',
      canEdit: paneCanEdit.value,
      mode: paneCanEdit.value ? 'edit' : 'view',
    });
  },
);

watch(displayName, (name) => {
  if (!isFolderMode.value) {
    document.title = name;
  }
});

onMounted(() => {
  window.addEventListener('beforeunload', onBeforeUnload);
  if (isFolderMode.value) {
    void resolveFolderTitle();
  } else if (!formFileContext.value) {
    ensureOpenTab({
      id: fileId.value,
      name: queryName.value || fileId.value,
      ext: queryExt.value || 'md',
      canEdit: requestedMode.value === 'edit',
      mode: requestedMode.value,
    });
  }
  if (treeRootId.value && treeRootName.value && !resolvedRootName.value) {
    resolvedRootName.value = treeRootName.value;
  }
  document.title = displayName.value;
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', onBeforeUnload);
  void paneRef.value?.flushAutoSave?.();
});
</script>

<template>
  <EditorWorkspaceShell
    variant="markdown"
    :focus-mode="isFocusMode"
    :show-sidebar="showSidebar"
    :show-header="false"
    :tree-mount-ready="treeMountReady"
    :tree-root-id="treeRootId || undefined"
    :tree-root-name="effectiveTreeRootName || undefined"
    :active-file-id="treeActiveFileId"
    :active-parent-id="treeActiveParentId"
    @select="handleTreeSelect"
    @deleted="handleTreeDeleted"
  >
    <MarkdownEditorPane
      ref="paneRef"
      class="h-full min-h-0"
      :file-id="isFolderMode ? '' : fileId"
      :file-name="queryName"
      :file-ext="queryExt"
      :mode="requestedMode"
      :form-file-context="formFileContext"
      :focus-mode="isFocusMode"
      :show-focus-button="showFocusButton"
      :folder-mode="isFolderMode"
      :title="displayName"
      :empty-hint="$t('file-manager.markdownEditorSelectFileHint')"
      :tabs="showTabs ? tabItems : []"
      :active-tab-id="isFolderMode ? undefined : fileId"
      :warn-before-unload="false"
      @update:meta="handlePaneMeta"
      @update:dirty="onPaneDirty"
      @conflict-reloaded="onConflictReloaded"
      @content-saved="onContentSaved"
      @tab-select="handleTabSelect"
      @tab-close="handleTabClose"
      @focus-click="openEditorFocusPage"
    />
  </EditorWorkspaceShell>
</template>
