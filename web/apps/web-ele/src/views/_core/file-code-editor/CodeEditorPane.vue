<script setup lang="ts">
import type { CodeEditorExpose } from '#/components/zq-form/code-editor/types';

import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { Download } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage } from 'element-plus';
import SparkMD5 from 'spark-md5';

import {
  getFileAccess,
  getFileDetail,
  getFilesInfo,
  saveFileContent,
} from '#/api/core/file';
import { CodeEditor } from '#/components/zq-form/code-editor';
import {
  clearFileUrlCache,
  downloadFileById,
  getFileUrl,
} from '#/composables/useFileUrl';
import {
  getCodeLanguageFromExt,
  getFileExtFromName,
  isCodeFile,
} from '#/utils/file-preview';
import VersionHistoryDrawer from '#/views/_core/file-manager/components/VersionHistoryDrawer.vue';

/** 超过此大小禁止编辑（可预览） */
const MAX_EDIT_BYTES = 5 * 1024 * 1024;
/** 超过此大小不加载进编辑器，避免撑爆内存 */
const MAX_LOAD_BYTES = 20 * 1024 * 1024;
/** 停止输入后自动保存延迟 */
const AUTO_SAVE_DELAY_MS = 2000;

export type CodeEditorTabDraft = {
  content: string;
  originalContent: string;
  serverMd5: string;
  parentId: null | string | undefined;
  canView: boolean;
  canEdit: boolean;
  tooLarge: boolean;
  loadBlocked: boolean;
  errorMsg: string;
  knownSize: number;
  resolvedName: string;
  resolvedExt: string;
  editorBaselined: boolean;
};

export type CodeEditorPaneMeta = {
  name: string;
  ext: string;
  parentId: null | string | undefined;
  canEdit: boolean;
  canView: boolean;
};

const props = withDefaults(
  defineProps<{
    fileId: string;
    fileName?: string;
    fileExt?: string;
    mode?: 'edit' | 'view';
    formFileContext?: { formCode: string; pk: string } | null;
    embedded?: boolean;
    focusMode?: boolean;
    folderMode?: boolean;
    emptyHint?: string;
    title?: string;
  }>(),
  {
    fileName: '',
    fileExt: '',
    mode: 'edit',
    formFileContext: null,
    embedded: false,
    focusMode: false,
    folderMode: false,
    emptyHint: '',
    title: '',
  },
);

const emit = defineEmits<{
  'update:meta': [CodeEditorPaneMeta];
  'update:status': [
    {
      dirty: boolean;
      editable: boolean;
      loading: boolean;
      saving: boolean;
      lastSaveSilent: boolean;
    },
  ];
  /** 409 冲突重载或版本回滚后：父级应清除该文件 tabDraft */
  'conflict-reloaded': [];
  /** 保存成功但已切走文件时，回写父级草稿基线 */
  'content-saved': [
    payload: { fileId: string; content: string; md5: string },
  ];
  error: [string];
}>();

const resolvedName = ref('');
const resolvedExt = ref('');
const parentId = ref<null | string | undefined>(undefined);
const knownSize = ref(0);
const loading = ref(true);
const saving = ref(false);
/** 最近一次成功保存是否来自自动保存（用于按钮文案） */
const lastSaveSilent = ref(false);
const errorMsg = ref('');
const content = ref('');
const originalContent = ref('');
const editorBaselined = ref(false);
const serverMd5 = ref('');
const canView = ref(false);
const canEdit = ref(false);
const tooLarge = ref(false);
const loadBlocked = ref(false);
const versionDrawerVisible = ref(false);
const editorRef = ref<CodeEditorExpose | null>(null);

let initSeq = 0;
let autoSaveTimer: null | ReturnType<typeof setTimeout> = null;
/** 进行中的保存 Promise，便于切页/关标签时 await 冲刷 */
let saveInFlight: null | Promise<void> = null;
/** applyDraft 已恢复的 fileId：跳过紧随其后的网络 init，避免冲掉草稿 */
let skipLoadForFileId: null | string = null;

const displayName = computed(() => {
  if (props.folderMode || !props.fileId) {
    return (
      props.title ||
      props.emptyHint ||
      $t('file-manager.codeEditorSelectFileHint')
    );
  }
  return (
    resolvedName.value ||
    props.fileName ||
    props.title ||
    $t('file-manager.codeEditorTitle')
  );
});
const displayExt = computed(() =>
  getFileExtFromName(
    resolvedName.value || props.fileName,
    resolvedExt.value || props.fileExt,
  ),
);
const language = computed(() => getCodeLanguageFromExt(displayExt.value));

const dirty = computed(
  () => editorBaselined.value && content.value !== originalContent.value,
);

const editable = computed(
  () =>
    canView.value &&
    canEdit.value &&
    props.mode === 'edit' &&
    !tooLarge.value &&
    !loadBlocked.value &&
    !errorMsg.value &&
    !props.folderMode &&
    !!props.fileId,
);

const canRollback = computed(
  () =>
    canEdit.value &&
    !dirty.value &&
    props.mode === 'edit' &&
    !loadBlocked.value &&
    !props.folderMode,
);

const errorTitle = computed(() => {
  if (loadBlocked.value) return $t('file-manager.codeEditorLoadTooLarge');
  if (errorMsg.value === $t('file-manager.codeEditorNoPermission')) {
    return $t('file-manager.codeEditorNoPermission');
  }
  if (errorMsg.value === $t('file-manager.codeEditorUnsupportedType')) {
    return $t('file-manager.codeEditorUnsupportedType');
  }
  return $t('file-manager.previewFailed');
});

const statusHint = computed(() => {
  if (props.folderMode || !props.fileId) return '';
  if (loadBlocked.value) return $t('file-manager.codeEditorLoadTooLarge');
  if (tooLarge.value) return $t('file-manager.codeEditorTooLarge');
  if (!canView.value) return '';
  if (!canEdit.value || props.mode === 'view') {
    return $t('file-manager.codeEditorViewOnly');
  }
  if (dirty.value && versionDrawerVisible.value) {
    return $t('file-manager.codeEditorRollbackNeedSave');
  }
  return '';
});

const showBodyOverlay = computed(
  () =>
    loading.value ||
    props.folderMode ||
    !props.fileId ||
    !!errorMsg.value ||
    loadBlocked.value,
);

const emptyHintText = computed(
  () => props.emptyHint || $t('file-manager.codeEditorSelectFileHint'),
);

function md5OfText(text: string): string {
  return SparkMD5.hash(text);
}

function resolveErrorMessage(error: any, fallback: string): string {
  const detail = error?.response?.data?.detail ?? error?.message;
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  return fallback;
}

function emitMeta() {
  emit('update:meta', {
    name: resolvedName.value || props.fileName || '',
    ext: resolvedExt.value || props.fileExt || displayExt.value || '',
    parentId: parentId.value,
    canEdit: canEdit.value,
    canView: canView.value,
  });
}

function emitStatus() {
  emit('update:status', {
    dirty: dirty.value,
    editable: editable.value,
    loading: loading.value,
    saving: saving.value,
    lastSaveSilent: lastSaveSilent.value,
  });
}

function syncDocumentTitle() {
  if (props.embedded) return;
  document.title =
    props.title || displayName.value || $t('file-manager.codeEditorTitle');
}

function isRestorableDraft(draft: CodeEditorTabDraft): boolean {
  return draft.editorBaselined || draft.loadBlocked || !!draft.errorMsg;
}

function snapshotDraft(): CodeEditorTabDraft | null {
  if (props.folderMode || !props.fileId || props.formFileContext) return null;
  // 加载中途（尚未 baseline）不要写入草稿，避免快速切标签污染成空内容
  if (
    loading.value &&
    !editorBaselined.value &&
    !loadBlocked.value &&
    !errorMsg.value
  ) {
    return null;
  }
  return {
    content: content.value,
    originalContent: originalContent.value,
    serverMd5: serverMd5.value,
    parentId: parentId.value,
    canView: canView.value,
    canEdit: canEdit.value,
    tooLarge: tooLarge.value,
    loadBlocked: loadBlocked.value,
    errorMsg: errorMsg.value,
    knownSize: knownSize.value,
    resolvedName: resolvedName.value,
    resolvedExt: resolvedExt.value,
    editorBaselined: editorBaselined.value,
  };
}

function applyDraft(draft: CodeEditorTabDraft) {
  // 取消进行中的网络加载，切回已打开标签
  initSeq += 1;
  clearAutoSaveTimer();
  if (!isRestorableDraft(draft)) {
    skipLoadForFileId = null;
    void init();
    return;
  }
  skipLoadForFileId = props.fileId || null;
  content.value = draft.content;
  originalContent.value = draft.originalContent;
  serverMd5.value = draft.serverMd5;
  parentId.value = draft.parentId;
  canView.value = draft.canView;
  canEdit.value = draft.canEdit;
  tooLarge.value = draft.tooLarge;
  loadBlocked.value = draft.loadBlocked;
  errorMsg.value = draft.errorMsg;
  knownSize.value = draft.knownSize;
  resolvedName.value = draft.resolvedName;
  resolvedExt.value = draft.resolvedExt;
  editorBaselined.value = draft.editorBaselined;
  loading.value = false;
  syncDocumentTitle();
  emitMeta();
}

function undo() {
  editorRef.value?.undo();
}

function redo() {
  editorRef.value?.redo();
}

function openVersionHistory() {
  if (props.folderMode || !props.fileId) return;
  versionDrawerVisible.value = true;
}

async function loadAccess(expectedSeq: number) {
  if (props.formFileContext) {
    if (expectedSeq !== initSeq) return;
    canView.value = true;
    canEdit.value = false;
    return;
  }
  const res: any = await getFileAccess(props.fileId);
  if (expectedSeq !== initSeq) return;
  const data = res?.data ?? res ?? {};
  canView.value = Boolean(data.canView ?? data.can_view);
  canEdit.value = Boolean(data.canEdit ?? data.can_edit);
  if (!canView.value) {
    throw new Error($t('file-manager.codeEditorNoPermission'));
  }
}

async function loadMeta(expectedSeq: number) {
  let metaOk = false;
  try {
    const ctx = props.formFileContext;
    // 表单附件仍走 getFilesInfo；网盘文件用 getFileDetail（含 parent_id）
    const info: any = ctx
      ? (await getFilesInfo([props.fileId], ctx))[0]
      : await getFileDetail(props.fileId, {
          skipErrorMessage: true,
        });
    if (expectedSeq !== initSeq) return;
    const data = info?.data ?? info ?? {};
    if (data.name) resolvedName.value = data.name;
    if (data.file_ext || data.fileExt) {
      resolvedExt.value = (data.file_ext || data.fileExt || '').replace(
        /^\./,
        '',
      );
    }
    const pid = data.parent_id ?? data.parentId;
    parentId.value = pid ? String(pid) : null;
    metaOk = true;
    if (data.md5) serverMd5.value = data.md5;
    const size = Number(data.size ?? data.file_size ?? 0);
    knownSize.value = Number.isFinite(size) ? size : 0;
    if (knownSize.value > MAX_LOAD_BYTES) {
      loadBlocked.value = true;
      tooLarge.value = true;
    } else if (knownSize.value > MAX_EDIT_BYTES) {
      tooLarge.value = true;
    }
  } catch (error: any) {
    if (expectedSeq !== initSeq) return;
    // 无任何类型线索时 fail-closed，避免把非代码文件当文本打开
    if (!props.fileName && !props.fileExt) {
      throw new Error(
        resolveErrorMessage(error, $t('file-manager.previewFailed')),
      );
    }
    knownSize.value = 0;
    // soft-fail：清掉上一文件 parent，强制走下方 recovery
    if (!props.formFileContext) {
      parentId.value = undefined;
    }
  }
  if (expectedSeq !== initSeq) return;
  // Meta may fail partially（e.g. name from query only）— still need parent for tree
  if (!metaOk && parentId.value === undefined && !props.formFileContext) {
    try {
      const info: any = await getFileDetail(props.fileId, {
        skipErrorMessage: true,
      });
      if (expectedSeq !== initSeq) return;
      const data = info?.data ?? info ?? {};
      const pid = data.parent_id ?? data.parentId;
      parentId.value = pid ? String(pid) : null;
    } catch {
      /* ignore */
    }
  }
  if (expectedSeq !== initSeq) return;
  // 仍拿不到 parent 时落成 null，避免父级 treeMountReady 一直为 false
  if (parentId.value === undefined && !props.formFileContext) {
    parentId.value = null;
  }
}

function ensureCodeFileType() {
  const name = resolvedName.value || props.fileName;
  const ext = resolvedExt.value || props.fileExt;
  if (!name && !ext) {
    throw new Error($t('file-manager.codeEditorUnsupportedType'));
  }
  // Markdown 由父级路由跳转；此处非代码一律拒绝
  if (!isCodeFile(name, ext)) {
    throw new Error($t('file-manager.codeEditorUnsupportedType'));
  }
}

async function loadContent(expectedSeq: number) {
  if (loadBlocked.value) return;

  const ctx = props.formFileContext;
  clearFileUrlCache(props.fileId, ctx);
  const url = await getFileUrl(props.fileId, 3600, ctx);
  if (expectedSeq !== initSeq) return;
  if (!url) throw new Error($t('file-manager.previewFailed'));

  const resp = await fetch(url);
  if (expectedSeq !== initSeq) return;
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);

  const contentLengthRaw = resp.headers.get('content-length');
  const hasContentLength =
    contentLengthRaw != null && contentLengthRaw !== '';
  const contentLength = hasContentLength ? Number(contentLengthRaw) : NaN;
  const declaredSize =
    hasContentLength && Number.isFinite(contentLength)
      ? contentLength
      : knownSize.value;

  // declaredSize === 0 is a valid empty file; only block when oversized
  if (declaredSize > MAX_LOAD_BYTES) {
    if (expectedSeq !== initSeq) return;
    loadBlocked.value = true;
    tooLarge.value = true;
    return;
  }

  const buffer = await resp.arrayBuffer();
  if (expectedSeq !== initSeq) return;
  if (buffer.byteLength > MAX_LOAD_BYTES) {
    loadBlocked.value = true;
    tooLarge.value = true;
    content.value = '';
    originalContent.value = '';
    editorBaselined.value = false;
    return;
  }

  const text = new TextDecoder('utf-8').decode(buffer);
  if (expectedSeq !== initSeq) return;
  content.value = text;
  originalContent.value = text;
  editorBaselined.value = true;
  if (buffer.byteLength > MAX_EDIT_BYTES) {
    tooLarge.value = true;
  }
}

async function init() {
  const seq = ++initSeq;

  try {
    if (props.folderMode || !props.fileId) {
      skipLoadForFileId = null;
      loading.value = false;
      errorMsg.value = '';
      canView.value = true;
      canEdit.value = false;
      parentId.value = null;
      content.value = '';
      originalContent.value = '';
      editorBaselined.value = false;
      tooLarge.value = false;
      loadBlocked.value = false;
      resolvedName.value = emptyHintText.value;
      resolvedExt.value = '';
      syncDocumentTitle();
      emitMeta();
      return;
    }

    if (skipLoadForFileId && skipLoadForFileId === props.fileId) {
      skipLoadForFileId = null;
      return;
    }
    skipLoadForFileId = null;

    loading.value = true;
    errorMsg.value = '';
    tooLarge.value = false;
    loadBlocked.value = false;
    content.value = '';
    originalContent.value = '';
    editorBaselined.value = false;
    serverMd5.value = '';
    knownSize.value = 0;
    resolvedName.value = props.fileName || '';
    resolvedExt.value = props.fileExt || '';

    syncDocumentTitle();
    await loadAccess(seq);
    if (seq !== initSeq) return;
    await loadMeta(seq);
    if (seq !== initSeq) return;
    emitMeta();
    ensureCodeFileType();
    syncDocumentTitle();
    emitMeta();
    await loadContent(seq);
  } catch (error: any) {
    if (seq !== initSeq) return;
    console.error(error);
    const msg = resolveErrorMessage(error, $t('file-manager.previewFailed'));
    errorMsg.value = msg;
    emit('error', msg);
    emitMeta();
  } finally {
    if (seq !== initSeq) return;
    loading.value = false;
  }
}

async function handleSave(opts?: { silent?: boolean }) {
  if (!editable.value) return;
  // 手动保存：等待进行中的自动保存，再落最新缓冲（避免点击无响应）
  if (saveInFlight) {
    await saveInFlight;
  }
  if (!editable.value || !dirty.value || saveInFlight) return;
  const silent = opts?.silent === true;
  const saveId = props.fileId;
  const text = content.value;
  if (new Blob([text]).size > MAX_EDIT_BYTES) {
    if (!silent) {
      ElMessage.error($t('file-manager.codeEditorTooLarge'));
    }
    return;
  }
  saving.value = true;
  const run = (async () => {
    try {
      const res: any = await saveFileContent(saveId, {
        content: text,
        expectedMd5: serverMd5.value || undefined,
      });
      const data = res?.data ?? res ?? {};
      const nextMd5 = data.md5 ? String(data.md5) : md5OfText(text);
      clearFileUrlCache(saveId);

      // 文件已切换：回写父级草稿基线，勿覆盖新文件状态
      if (props.fileId !== saveId) {
        emit('content-saved', {
          fileId: saveId,
          content: text,
          md5: nextMd5,
        });
        return;
      }

      // 当前文件：勿覆盖用户在保存期间继续输入的内容
      const current = content.value;
      if (current === text) {
        content.value = text;
      }
      originalContent.value = text;
      serverMd5.value = nextMd5;
      editorBaselined.value = true;

      lastSaveSilent.value = silent;
      if (!silent) {
        ElMessage.success($t('file-manager.codeEditorSaveSuccess'));
      }
    } catch (error: any) {
      console.error(error);
      const status = error?.response?.status;
      ElMessage.error(
        resolveErrorMessage(error, $t('file-manager.codeEditorSaveFailed')),
      );
      if (status === 409 && props.fileId === saveId) {
        ElMessage.warning($t('file-manager.codeEditorConflictReloaded'));
        clearAutoSaveTimer();
        skipLoadForFileId = null;
        emit('conflict-reloaded');
        await init();
      }
    } finally {
      saving.value = false;
      saveInFlight = null;
      // 保存期间又有新编辑：继续排队自动保存
      if (
        props.fileId === saveId &&
        editable.value &&
        editorBaselined.value &&
        content.value !== originalContent.value
      ) {
        scheduleAutoSave();
      }
    }
  })();
  saveInFlight = run;
  await run;
}

function clearAutoSaveTimer() {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer);
    autoSaveTimer = null;
  }
}

function scheduleAutoSave() {
  clearAutoSaveTimer();
  if (
    !editable.value ||
    !dirty.value ||
    loading.value ||
    props.folderMode ||
    !props.fileId
  ) {
    return;
  }
  autoSaveTimer = setTimeout(() => {
    autoSaveTimer = null;
    void handleSave({ silent: true });
  }, AUTO_SAVE_DELAY_MS);
}

/** 切标签 / 隐藏页面 / 卸载前尽量落盘 */
async function flushAutoSave() {
  clearAutoSaveTimer();
  if (saveInFlight) {
    await saveInFlight;
  }
  if (
    editable.value &&
    dirty.value &&
    !loading.value &&
    !props.folderMode &&
    props.fileId
  ) {
    await handleSave({ silent: true });
  }
}

async function handleDownload() {
  if (!props.fileId || props.folderMode) return;
  try {
    await downloadFileById(
      props.fileId,
      resolvedName.value || props.fileName || 'download',
      3600,
      props.formFileContext,
    );
  } catch {
    ElMessage.error($t('file-manager.downloadFailed'));
  }
}

async function handleRolledBack() {
  versionDrawerVisible.value = false;
  skipLoadForFileId = null;
  emit('conflict-reloaded');
  await init();
}

function onKeyDown(e: KeyboardEvent) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
    e.preventDefault();
    if (!editable.value) return;
    void (async () => {
      clearAutoSaveTimer();
      if (saveInFlight) await saveInFlight;
      if (dirty.value) await handleSave({ silent: false });
    })();
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'hidden') {
    void flushAutoSave();
  }
}

watch(
  () =>
    [
      props.fileId,
      props.folderMode,
      props.formFileContext?.formCode,
      props.formFileContext?.pk,
    ] as const,
  () => {
    clearAutoSaveTimer();
    void init();
  },
);

// 内容变更后防抖自动保存
watch(
  () => [content.value, dirty.value, editable.value, loading.value] as const,
  () => {
    if (loading.value || !editable.value || !dirty.value) {
      clearAutoSaveTimer();
      return;
    }
    scheduleAutoSave();
  },
);

watch(
  [dirty, editable, loading, saving, lastSaveSilent],
  () => {
    emitStatus();
  },
  { immediate: true },
);

watch(
  () => [props.fileName, props.fileExt] as const,
  ([name, ext]) => {
    if (props.folderMode || !props.fileId) return;
    if (name && !resolvedName.value) resolvedName.value = name;
    if (ext && !resolvedExt.value) resolvedExt.value = ext;
    syncDocumentTitle();
  },
);

onMounted(() => {
  window.addEventListener('keydown', onKeyDown);
  document.addEventListener('visibilitychange', onVisibilityChange);
  void init();
});

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeyDown);
  document.removeEventListener('visibilitychange', onVisibilityChange);
  clearAutoSaveTimer();
  void flushAutoSave();
});

defineExpose({
  flushAutoSave,
  handleSave,
  openVersionHistory,
  undo,
  redo,
  snapshotDraft,
  applyDraft,
  handleDownload,
  dirty,
  editable,
  canEdit,
  canView,
  loading,
  saving,
  lastSaveSilent,
  parentId,
  resolvedName,
  resolvedExt,
  canRollback,
});
</script>

<template>
  <div
    class="zq-code-doc__body min-h-0 flex-1"
    :class="{
      'is-focus-mode': focusMode,
      'is-embedded': embedded && !focusMode,
    }"
  >
    <div class="zq-code-doc__main">
      <div
        v-if="!folderMode && fileId && !errorMsg && !loadBlocked"
        class="zq-code-doc__editor"
      >
        <CodeEditor
          :key="fileId"
          ref="editorRef"
          v-model="content"
          :language="language"
          :readonly="!editable"
          :disabled="!editable"
          theme="auto"
          height="100%"
          :autocompletion="editable"
        />
      </div>

      <div v-if="showBodyOverlay" class="zq-code-doc__body-overlay">
        <div
          v-if="loading"
          class="text-[var(--el-text-color-secondary)]"
        >
          {{ $t('common.loading') }}...
        </div>

        <div
          v-else-if="folderMode || !fileId"
          class="flex h-full w-full items-center justify-center p-3"
        >
          <p
            class="max-w-md text-center text-sm text-[var(--el-text-color-secondary)]"
          >
            {{ emptyHintText }}
          </p>
        </div>

        <div
          v-else-if="errorMsg || loadBlocked"
          class="flex h-full w-full items-center justify-center p-3"
        >
          <div class="max-w-md text-center">
            <p class="mb-2 text-lg text-[var(--el-color-danger)]">
              {{ errorTitle }}
            </p>
            <p
              v-if="errorMsg && errorMsg !== errorTitle"
              class="mb-4 text-sm text-[var(--el-text-color-secondary)]"
            >
              {{ errorMsg }}
            </p>
            <p
              v-if="statusHint && statusHint !== errorTitle"
              class="mb-4 text-sm text-[var(--el-text-color-secondary)]"
            >
              {{ statusHint }}
            </p>
            <ElButton type="primary" @click="handleDownload">
              <Download class="mr-1 size-4" />
              {{ $t('file-manager.download') }}
            </ElButton>
          </div>
        </div>
      </div>
    </div>

    <VersionHistoryDrawer
      v-if="!folderMode && fileId"
      v-model:visible="versionDrawerVisible"
      :file-id="fileId"
      :file-name="displayName"
      :can-rollback="canRollback"
      @rolled-back="handleRolledBack"
    />
  </div>
</template>

<style scoped>
.zq-code-doc__body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: row;
  position: relative;
  overflow: hidden;
  margin: 0 0.75rem 0.75rem 0;
  border-radius: 12px;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}

/* 专注页：无顶栏，正文贴满视口 */
.zq-code-doc__body.is-focus-mode,
.zq-code-doc__body.is-embedded {
  margin: 0;
  border-radius: 0;
}

.zq-code-doc__main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.zq-code-doc__editor {
  flex: 1;
  min-height: 0;
  height: 100%;
}

/* 全页工作区：去掉 CodeEditor 默认描边，与 Mark 正文区一致 */
.zq-code-doc__editor :deep(.code-editor) {
  height: 100%;
  border: none;
  border-radius: 0;
  background: transparent;
}

.zq-code-doc__editor :deep(.code-editor:focus-within) {
  border: none;
  box-shadow: none;
}

.zq-code-doc__body-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}
</style>
