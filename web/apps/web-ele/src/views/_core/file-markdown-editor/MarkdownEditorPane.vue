<script setup lang="ts">
import type { MarkAssetAdapter } from '@zq/mark-editor';

import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { Download, History, Maximize2 } from '@vben/icons';
import { $t } from '@vben/locales';
import { preferences } from '@vben/preferences';

import {
  setMarkEditorLocale,
  ZqMarkDocument,
  type MarkDocTab,
} from '@zq/mark-editor';
import '@zq/mark-editor/style';
import { ElButton, ElMessage } from 'element-plus';
import SparkMD5 from 'spark-md5';

import {
  createFolder,
  exportMarkdownPdf,
  getFileAccess,
  getFileDetail,
  getFilesInfo,
  saveFileContent,
  uploadFile,
} from '#/api/core/file';
import { loadMarkEditorFonts } from '#/utils/mark-editor-fonts';
import {
  clearFileUrlCache,
  downloadFileById,
  getFileStreamUrl,
  getFileUrl,
} from '#/composables/useFileUrl';
import { isMarkdownFile } from '#/utils/file-preview';
import VersionHistoryDrawer from '#/views/_core/file-manager/components/VersionHistoryDrawer.vue';

/** 超过此大小禁止编辑（可预览） */
const MAX_EDIT_BYTES = 5 * 1024 * 1024;
/** 超过此大小不加载进编辑器，避免撑爆内存 */
const MAX_LOAD_BYTES = 20 * 1024 * 1024;
/** 停止输入后自动保存延迟 */
const AUTO_SAVE_DELAY_MS = 2000;

export type MarkdownEditorDraft = {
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

const props = withDefaults(
  defineProps<{
    fileId: string;
    fileName?: string;
    fileExt?: string;
    mode?: 'edit' | 'view';
    formFileContext?: { formCode: string; pk: string } | null;
    /** true for workspace: no focus button by default, chrome still ok */
    embedded?: boolean;
    focusMode?: boolean;
    showFocusButton?: boolean;
    tabs?: MarkDocTab[];
    activeTabId?: string;
    title?: string;
    /** when no file / folder placeholder */
    emptyHint?: string;
    folderMode?: boolean;
    /** beforeunload dirty warn（多标签页场景建议由父组件处理） */
    warnBeforeUnload?: boolean;
  }>(),
  {
    fileName: '',
    fileExt: '',
    mode: 'edit',
    formFileContext: null,
    embedded: false,
    focusMode: false,
    tabs: undefined,
    activeTabId: undefined,
    title: '',
    emptyHint: '',
    folderMode: false,
    warnBeforeUnload: false,
  },
);

const emit = defineEmits<{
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
  'conflict-reloaded': [];
  /** 保存成功但已切走文件时，回写父级草稿基线 */
  'content-saved': [
    payload: { fileId: string; content: string; md5: string },
  ];
  'tab-select': [id: string];
  'tab-close': [id: string];
  'focus-click': [];
  error: [message: string];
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

const docRef = ref<InstanceType<typeof ZqMarkDocument> | null>(null);

let initSeq = 0;
let autoSaveTimer: null | ReturnType<typeof setTimeout> = null;
/** 进行中的保存 Promise，便于切页/关标签时 await 冲刷 */
let saveInFlight: null | Promise<void> = null;
/** applyDraft 已恢复的 fileId：跳过紧随其后的网络 init，避免冲掉草稿 */
let skipLoadForFileId: null | string = null;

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

const displayTitle = computed(
  () =>
    props.title ||
    resolvedName.value ||
    props.fileName ||
    $t('file-manager.markdownEditorTitle'),
);

const overlayHint = computed(
  () =>
    props.emptyHint || $t('file-manager.markdownEditorSelectFileHint'),
);

const showEmptyOverlay = computed(
  () => props.folderMode || !props.fileId,
);

const effectiveShowFocusButton = computed(() => {
  if (props.showFocusButton != null) return props.showFocusButton;
  return !props.embedded && !props.focusMode && !showEmptyOverlay.value;
});

/** 显示 Mark chrome（含完整菜单）。工作区内嵌时由外壳传入 tabs，菜单仍在 header 右侧 */
const showDocChromeBar = computed(() => !props.focusMode);

const docTabs = computed<MarkDocTab[]>(() => props.tabs ?? []);

const errorTitle = computed(() => {
  if (loadBlocked.value) return $t('file-manager.codeEditorLoadTooLarge');
  if (errorMsg.value === $t('file-manager.codeEditorNoPermission')) {
    return $t('file-manager.codeEditorNoPermission');
  }
  if (errorMsg.value === $t('file-manager.markdownEditorUnsupportedType')) {
    return $t('file-manager.markdownEditorUnsupportedType');
  }
  return $t('file-manager.previewFailed');
});

const markLocale = computed(() => {
  const loc = preferences.app.locale || 'zh-CN';
  if (loc === 'en-US' || loc.startsWith('en')) return 'en';
  if (loc === 'zh-TW' || loc.includes('TW') || loc.includes('Hant')) {
    return 'zh-TW';
  }
  return 'zh-CN';
});

const ZQ_FILE_REF_RE = /^zq-file:(.+)$/i;

function toZqFileRef(id: string): string {
  return `zq-file:${id}`;
}

function parseZqFileRef(src: string): string | null {
  const m = ZQ_FILE_REF_RE.exec((src || '').trim());
  return m?.[1]?.trim() || null;
}

/** 当前 md 所在目录下的 assets 文件夹 id 缓存（key: parentId 或 __root__） */
const assetsFolderCache = new Map<string, string>();
const assetsFolderInflight = new Map<string, Promise<string>>();
const ASSETS_FOLDER_NAME = 'assets';

function unwrapFolderId(result: any): string | undefined {
  const data = result?.data ?? result ?? {};
  const id = data.id ?? data.folder_id ?? data.folderId;
  return id ? String(id) : undefined;
}

/**
 * 确保「当前文件所在目录 / assets」存在：没有则创建，有则复用。
 * parentId 为 null/空时表示网盘根目录。
 */
async function ensureAssetsFolderId(): Promise<string> {
  const parent = parentId.value;
  const cacheKey = parent ? String(parent) : '__root__';
  const cached = assetsFolderCache.get(cacheKey);
  if (cached) return cached;

  const pending = assetsFolderInflight.get(cacheKey);
  if (pending) return pending;

  const task = (async () => {
    const created = await createFolder(
      {
        name: ASSETS_FOLDER_NAME,
        parent_id: parent || undefined,
        exist_ok: true,
      },
      { skipErrorMessage: true },
    );
    const folderId = unwrapFolderId(created);
    if (!folderId) {
      throw new Error('failed to ensure assets folder');
    }
    assetsFolderCache.set(cacheKey, folderId);
    return folderId;
  })().finally(() => {
    assetsFolderInflight.delete(cacheKey);
  });

  assetsFolderInflight.set(cacheKey, task);
  return task;
}

const assetAdapter = computed<MarkAssetAdapter>(() => ({
  async uploadAsset(file) {
    const assetsParentId = await ensureAssetsFolderId();
    const result = await uploadFile(file, {
      parentId: assetsParentId,
      source: 'mark-editor',
    });
    const fileData = result as any;
    const id = String(fileData.id || fileData.file_id || '');
    if (!id) {
      throw new Error('upload failed');
    }
    // Persist stable ref, never short-lived signed URLs
    return {
      url: toZqFileRef(id),
      id,
      name: file.name,
      size: file.size,
    };
  },
  async resolveUrl(src, opts) {
    const id = parseZqFileRef(src);
    if (id) {
      try {
        // Export must not embed blob: ObjectURLs (dead outside this session)
        if (opts?.purpose === 'export') {
          return await getFileStreamUrl(id, 3600, props.formFileContext);
        }
        return await getFileUrl(id, 3600, props.formFileContext);
      } catch {
        return '';
      }
    }
    return src;
  },
  openUrl(url) {
    if (!url) return;
    void (async () => {
      const id = parseZqFileRef(url);
      const openTarget = id
        ? await getFileUrl(id, 3600, props.formFileContext).catch(() => url)
        : url;
      if (openTarget) {
        window.open(openTarget, '_blank', 'noopener,noreferrer');
      }
    })();
  },
  downloadBytes(bytes, fileName) {
    const blob = new Blob([bytes], {
      type: fileName.toLowerCase().endsWith('.pdf')
        ? 'application/pdf'
        : 'application/octet-stream',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    a.rel = 'noopener';
    document.body.append(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  async exportPdf({ fullHtml, title, settings, silent }) {
    const loading = silent
      ? null
      : ElMessage({
          type: 'info',
          message: $t('file-manager.markExportPdfExporting'),
          duration: 0,
        });
    try {
      const origin = window.location.origin;
      const html = fullHtml
        .replace(
          /(src|href)=(["'])(\/basic-api\/[^"']+)\2/gi,
          (_m, attr: string, q: string, path: string) =>
            `${attr}=${q}${origin}${path}${q}`,
        )
        .replace(
          /url\(\s*(['"]?)(\/basic-api\/[^"')]+)\1\s*\)/gi,
          (_m, q: string, path: string) => `url(${q}${origin}${path}${q})`,
        );
      const blob = await exportMarkdownPdf(html, title, settings);
      if (!(blob instanceof Blob) || blob.size < 8) {
        throw new Error('invalid pdf response');
      }
      const ab = await blob.arrayBuffer();
      const magic = new TextDecoder().decode(ab.slice(0, 5));
      if (magic !== '%PDF-') {
        throw new Error('invalid pdf response');
      }
      if (!silent) {
        ElMessage.success($t('file-manager.markExportPdfSuccess'));
      }
      return ab;
    } catch (err) {
      if (!silent) {
        ElMessage.error($t('file-manager.markExportPdfFailed'));
      }
      throw err;
    } finally {
      loading?.close();
    }
  },
  async getSettings() {
    return { mdAssetMode: 'absolute' };
  },
  async listFonts() {
    return loadMarkEditorFonts();
  },
}));

function emitMeta() {
  emit('update:meta', {
    name: resolvedName.value,
    ext: resolvedExt.value,
    parentId: parentId.value,
    canEdit: canEdit.value,
    canView: canView.value,
  });
}

/** TipTap markdown 往返可能改写空白/节点；以编辑器规范化结果为 dirty 基线 */
function onEditorReady() {
  // Use nextTick (not setTimeout) so normalize settles before paint and users
  // cannot type in between — avoids wiping early edits / clearing dirty.
  void nextTick(() => {
    if (editorBaselined.value) return;
    const md = docRef.value?.getMarkdown?.();
    if (typeof md !== 'string') {
      editorBaselined.value = true;
      return;
    }
    if (content.value === originalContent.value) {
      // Untouched file text — adopt editor-normalized form as clean baseline
      content.value = md;
      originalContent.value = md;
    } else if (content.value === md) {
      // TipTap already emitted normalized markdown via v-model
      originalContent.value = md;
    }
    // else: user already edited — keep content & original (dirty stays true)
    editorBaselined.value = true;
  });
}

function md5OfText(text: string): string {
  return SparkMD5.hash(text);
}

function resolveErrorMessage(error: any, fallback: string): string {
  const detail = error?.response?.data?.detail ?? error?.message;
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  return fallback;
}

function isRestorableDraft(draft: MarkdownEditorDraft): boolean {
  return draft.editorBaselined || draft.loadBlocked || !!draft.errorMsg;
}

function applyDraftState(draft: MarkdownEditorDraft) {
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
  lastSaveSilent.value = false;
  emitMeta();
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
    if (!props.fileName && !props.fileExt) {
      throw new Error(
        resolveErrorMessage(error, $t('file-manager.previewFailed')),
      );
    }
    knownSize.value = 0;
    // soft-fail：清掉上一文件 parent，强制走下方 recovery（避免 assets 上传到错误目录）
    if (!props.formFileContext) {
      parentId.value = undefined;
    }
  }
  if (expectedSeq !== initSeq) return;
  // Meta may fail partially (e.g. name from query only) — still need parent for uploads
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

function ensureMarkdownFileType() {
  const name = resolvedName.value || props.fileName;
  const ext = resolvedExt.value || props.fileExt;
  if (!name && !ext) {
    throw new Error($t('file-manager.markdownEditorUnsupportedType'));
  }
  if (!isMarkdownFile(name, ext)) {
    throw new Error($t('file-manager.markdownEditorUnsupportedType'));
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
  // TipTap 规范化基线由 onEditorReady 设置，这里不要提前 baselined
  if (buffer.byteLength > MAX_EDIT_BYTES) {
    tooLarge.value = true;
  }
}

function resetForEmpty() {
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
  serverMd5.value = '';
  knownSize.value = 0;
  resolvedName.value = '';
  resolvedExt.value = '';
  lastSaveSilent.value = false;
  emitMeta();
}

async function init() {
  const seq = ++initSeq;
  setMarkEditorLocale(markLocale.value);
  clearAutoSaveTimer();

  try {
    if (showEmptyOverlay.value) {
      skipLoadForFileId = null;
      resetForEmpty();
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
    // 内容区由 overlay 遮住；不要清空权限，避免工具栏 Save 等按钮闪烁重挂
    content.value = '';
    originalContent.value = '';
    editorBaselined.value = false;
    serverMd5.value = '';
    knownSize.value = 0;
    // 保留上一文件的 parentId，避免无 rootId 时清成 undefined 卸载整棵树；
    // meta 回填后会更新为当前文件目录
    resolvedName.value = props.fileName || '';
    resolvedExt.value = props.fileExt || '';
    emitMeta();

    await loadAccess(seq);
    if (seq !== initSeq) return;
    await loadMeta(seq);
    if (seq !== initSeq) return;
    ensureMarkdownFileType();
    emitMeta();
    await loadContent(seq);
  } catch (error: any) {
    if (seq !== initSeq) return;
    console.error(error);
    errorMsg.value = resolveErrorMessage(
      error,
      $t('file-manager.previewFailed'),
    );
    emit('error', errorMsg.value);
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
  const markdown = docRef.value?.getMarkdown?.() ?? content.value;
  if (new Blob([markdown]).size > MAX_EDIT_BYTES) {
    if (!silent) {
      ElMessage.error($t('file-manager.codeEditorTooLarge'));
    }
    return;
  }
  saving.value = true;
  const run = (async () => {
    try {
      const res: any = await saveFileContent(saveId, {
        content: markdown,
        expectedMd5: serverMd5.value || undefined,
      });
      const data = res?.data ?? res ?? {};
      const nextMd5 = data.md5 ? String(data.md5) : md5OfText(markdown);
      clearFileUrlCache(saveId);

      // 切走其它文件：回写父级草稿基线，勿覆盖新文件状态
      if (props.fileId !== saveId) {
        emit('content-saved', {
          fileId: saveId,
          content: markdown,
          md5: nextMd5,
        });
        return;
      }

      // 当前文件：勿覆盖用户在保存期间继续输入的内容
      const current = docRef.value?.getMarkdown?.() ?? content.value;
      if (current === markdown) {
        content.value = markdown;
      }
      originalContent.value = markdown;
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
      resolvedName.value || props.fileName || 'download.md',
      3600,
      props.formFileContext,
    );
  } catch {
    ElMessage.error($t('file-manager.downloadFailed'));
  }
}

async function handleRolledBack() {
  versionDrawerVisible.value = false;
  emit('conflict-reloaded');
  await init();
}

function openVersionHistory() {
  if (props.folderMode || !props.fileId) return;
  versionDrawerVisible.value = true;
}

function snapshotDraft(): MarkdownEditorDraft | null {
  if (props.folderMode || !props.fileId) return null;
  // 加载中途（尚未 baseline）不要写入草稿，避免快速切标签污染成空内容
  if (
    loading.value &&
    !editorBaselined.value &&
    !loadBlocked.value &&
    !errorMsg.value
  ) {
    return null;
  }
  const markdown = docRef.value?.getMarkdown?.() ?? content.value;
  return {
    content: markdown,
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

function applyDraft(draft: MarkdownEditorDraft) {
  // 取消进行中的网络加载，切回已打开标签
  initSeq += 1;
  clearAutoSaveTimer();
  if (!isRestorableDraft(draft)) {
    skipLoadForFileId = null;
    void init();
    return;
  }
  skipLoadForFileId = props.fileId || null;
  applyDraftState(draft);
  loading.value = false;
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

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (!props.warnBeforeUnload) return;
  if (dirty.value && editable.value) {
    e.preventDefault();
    e.returnValue = '';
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
  dirty,
  (v) => {
    emit('update:dirty', v);
  },
  { immediate: true },
);

watch(markLocale, (loc) => {
  setMarkEditorLocale(loc);
});

onMounted(() => {
  if (props.warnBeforeUnload) {
    window.addEventListener('beforeunload', onBeforeUnload);
  }
  window.addEventListener('keydown', onKeyDown);
  document.addEventListener('visibilitychange', onVisibilityChange);
  void init();
});

onBeforeUnmount(() => {
  if (props.warnBeforeUnload) {
    window.removeEventListener('beforeunload', onBeforeUnload);
  }
  window.removeEventListener('keydown', onKeyDown);
  document.removeEventListener('visibilitychange', onVisibilityChange);
  clearAutoSaveTimer();
  void flushAutoSave();
});

defineExpose({
  flushAutoSave,
  handleSave,
  openVersionHistory,
  snapshotDraft,
  applyDraft,
  dirty,
  editable,
  canEdit,
  canView,
  loading,
  parentId,
  resolvedName,
  resolvedExt,
});
</script>

<template>
  <div class="markdown-editor-pane h-full min-h-0">
    <ZqMarkDocument
      ref="docRef"
      v-model="content"
      class="h-full min-h-0 !border-0"
      :class="{ 'is-focus-mode': focusMode }"
      :title="displayTitle"
      :readonly="!editable || showEmptyOverlay"
      :disabled="!editable || showEmptyOverlay"
      :asset-adapter="assetAdapter"
      :locale="markLocale"
      :tabs="docTabs"
      :active-tab-id="showEmptyOverlay ? undefined : activeTabId || fileId"
      :editor-key="showEmptyOverlay ? 'folder' : fileId"
      :show-chrome-bar="showDocChromeBar"
      :show-outline="!focusMode"
      :show-toolbar="true"
      :show-body-overlay="
        loading || showEmptyOverlay || !!errorMsg || loadBlocked
      "
      outline-default-position="right"
      min-height="100%"
      @ready="onEditorReady"
      @tab-select="emit('tab-select', $event)"
      @tab-close="emit('tab-close', $event)"
    >
      <template v-if="effectiveShowFocusButton" #tabbar-actions>
        <button
          type="button"
          class="zq-editor-workspace__btn"
          :title="$t('file-manager.editorOpenFullscreen')"
          @click.stop="emit('focus-click')"
        >
          <Maximize2 class="size-4" />
        </button>
      </template>

      <template #toolbar-leading>
        <button
          v-if="editable"
          type="button"
          :disabled="(!dirty && !saving) || loading"
          @click="handleSave({ silent: false })"
        >
          {{
            saving
              ? $t('file-manager.markdownEditorSaving')
              : dirty
                ? $t('file-manager.codeEditorSave')
                : lastSaveSilent
                  ? $t('file-manager.markdownEditorAutoSaved')
                  : $t('file-manager.markdownEditorSaved')
          }}
        </button>
      </template>

      <template #toolbar-trailing>
        <button
          v-if="!showEmptyOverlay"
          type="button"
          :disabled="!canView || loading"
          @click="openVersionHistory"
        >
          <History class="size-3.5" />
          <span>{{ $t('file-manager.versionHistory') }}</span>
        </button>
        <button
          v-if="!showEmptyOverlay"
          type="button"
          :disabled="loading"
          @click="handleDownload"
        >
          <Download class="size-3.5" />
          <span>{{ $t('file-manager.download') }}</span>
        </button>
      </template>

      <template #body-overlay>
        <div
          v-if="loading"
          class="text-[var(--el-text-color-secondary)]"
        >
          {{ $t('common.loading') }}...
        </div>

        <div
          v-else-if="showEmptyOverlay"
          class="flex h-full w-full items-center justify-center p-3"
        >
          <p
            class="max-w-md text-center text-sm text-[var(--el-text-color-secondary)]"
          >
            {{ overlayHint }}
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
            <ElButton type="primary" @click="handleDownload">
              <Download class="mr-1 size-4" />
              {{ $t('file-manager.download') }}
            </ElButton>
          </div>
        </div>
      </template>
    </ZqMarkDocument>

    <VersionHistoryDrawer
      v-if="!showEmptyOverlay"
      v-model:visible="versionDrawerVisible"
      :file-id="fileId"
      :file-name="displayTitle"
      :can-rollback="canRollback"
      @rolled-back="handleRolledBack"
    />
  </div>
</template>

<style scoped>
/* 专注页：无顶栏，正文贴满视口 */
:deep(.zq-mark-doc.is-focus-mode .zq-mark-doc__body) {
  margin: 0;
  border-radius: 0;
}
</style>
