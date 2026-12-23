<script lang="ts" setup>
/**
 * 分享外链文档预览：对齐网盘打开体验
 * - Markdown → ZqMarkDocument（只读）
 * - 代码 → CodeEditor（只读）
 * - Office → OnlyOffice view（失败则 vue-office）
 * - PDF → vue-office
 */
import {
  computed,
  nextTick,
  onBeforeUnmount,
  ref,
  watch,
} from 'vue';

import { $t } from '@vben/locales';
import { preferences, usePreferences } from '@vben/preferences';

import {
  setMarkEditorLocale,
  ZqMarkDocument,
  type MarkAssetAdapter,
} from '@zq/mark-editor';
import '@zq/mark-editor/style';

import VueOfficeDocx from '@vue-office/docx';
import VueOfficeExcel from '@vue-office/excel';
import VueOfficePdf from '@vue-office/pdf';
import VueOfficePptx from '@vue-office/pptx';

import {
  getShareOnlyOfficeConfig,
  getShareOnlyOfficeStatus,
} from '#/api/core/file';
import { loadMarkEditorFonts } from '#/utils/mark-editor-fonts';
import { CodeEditor } from '#/components/zq-form/code-editor';
import {
  getCodeLanguageFromExt,
  getFileExtFromName,
  isCodeFile,
  isMarkdownFile,
  isOfficeFile,
} from '#/utils/file-preview';

import '@vue-office/docx/lib/index.css';
import '@vue-office/excel/lib/index.css';

declare global {
  interface Window {
    DocsAPI?: {
      DocEditor: new (id: string, config: Record<string, any>) => any;
    };
  }
}

const props = defineProps<{
  streamUrl: string;
  fileId: string;
  fileName?: string;
  fileExt?: string;
  shareToken: string;
  accessToken: string;
}>();

const emit = defineEmits<{
  error: [];
  unsupported: [];
}>();

const MAX_TEXT_BYTES = 5 * 1024 * 1024;

const { isDark } = usePreferences();

const loading = ref(true);
const errorMsg = ref('');
const textContent = ref('');
const fileBuffer = ref<ArrayBuffer | null>(null);
const useOnlyOffice = ref(false);
const officeFallback = ref(false);

const editorHolderId = `share-onlyoffice-${Math.random().toString(36).slice(2, 9)}`;
let docEditor: any = null;
let initSeq = 0;

const markLocale = computed(() => {
  const loc = preferences.app.locale || 'zh-CN';
  if (loc === 'en-US' || loc.startsWith('en')) return 'en';
  if (loc === 'zh-TW' || loc.includes('TW') || loc.includes('Hant')) {
    return 'zh-TW';
  }
  return 'zh-CN';
});

const markAssetAdapter: MarkAssetAdapter = {
  async listFonts() {
    return loadMarkEditorFonts();
  },
};

const normalizedExt = computed(() =>
  getFileExtFromName(props.fileName, props.fileExt),
);

const previewKind = computed<
  'code' | 'markdown' | 'office' | 'pdf' | 'unsupported'
>(() => {
  const name = props.fileName;
  const ext = normalizedExt.value;
  if (isMarkdownFile(name, ext)) return 'markdown';
  if (isCodeFile(name, ext)) return 'code';
  if (ext === 'pdf') return 'pdf';
  if (isOfficeFile(name, ext)) return 'office';
  if (['doc', 'docx'].includes(ext)) return 'office';
  if (['xls', 'xlsx'].includes(ext)) return 'office';
  if (['ppt', 'pptx'].includes(ext)) return 'office';
  return 'unsupported';
});

const officeVueType = computed<'excel' | 'ppt' | 'word' | null>(() => {
  const ext = normalizedExt.value;
  if (['doc', 'docx'].includes(ext)) return 'word';
  if (['xls', 'xlsx'].includes(ext)) return 'excel';
  if (['ppt', 'pptx'].includes(ext)) return 'ppt';
  return null;
});

const codeLanguage = computed(() =>
  getCodeLanguageFromExt(normalizedExt.value),
);

const displayTitle = computed(() => props.fileName || '');

function destroyOnlyOffice() {
  try {
    docEditor?.destroyEditor?.();
  } catch {
    /* ignore */
  }
  docEditor = null;
  const el = document.getElementById(editorHolderId);
  if (el) el.innerHTML = '';
}

function loadDocsApi(dsPublicUrl: string): Promise<void> {
  return new Promise((resolve, reject) => {
    if (window.DocsAPI?.DocEditor) {
      resolve();
      return;
    }
    let base = (dsPublicUrl || '').replace(/\/$/, '');
    if (base.startsWith('/')) {
      base = `${window.location.origin}${base}`;
    }
    const src = `${base}/web-apps/apps/api/documents/api.js`;
    const existing = document.querySelector(
      `script[data-onlyoffice-api="1"]`,
    ) as HTMLScriptElement | null;

    const onReady = () => {
      if (window.DocsAPI?.DocEditor) resolve();
      else reject(new Error('DocsAPI missing'));
    };

    if (existing) {
      if (existing.dataset.ready === '1') {
        onReady();
        return;
      }
      existing.addEventListener('load', () => {
        existing.dataset.ready = '1';
        onReady();
      });
      existing.addEventListener('error', () =>
        reject(new Error('DocsAPI load failed')),
      );
      return;
    }

    const scriptEl = document.createElement('script');
    scriptEl.src = src;
    scriptEl.async = true;
    scriptEl.dataset.onlyofficeApi = '1';
    scriptEl.addEventListener('load', () => {
      scriptEl.dataset.ready = '1';
      onReady();
    });
    scriptEl.addEventListener('error', () =>
      reject(new Error('DocsAPI load failed')),
    );
    document.head.append(scriptEl);
  });
}

async function waitForOfficeMount(seq: number, tries = 20): Promise<boolean> {
  for (let i = 0; i < tries; i += 1) {
    if (seq !== initSeq) return false;
    if (document.getElementById(editorHolderId)) return true;
    await nextTick();
    await new Promise((r) => setTimeout(r, 16));
  }
  return Boolean(document.getElementById(editorHolderId));
}

async function tryInitOnlyOffice(seq: number): Promise<boolean> {
  try {
    const statusRaw: any = await getShareOnlyOfficeStatus();
    const status = statusRaw?.data ?? statusRaw ?? {};
    if (!status?.enabled) return false;

    const lang = preferences.app.locale || 'zh-CN';
    const raw: any = await getShareOnlyOfficeConfig(
      props.shareToken,
      props.accessToken,
      {
        fileId: props.fileId,
        lang,
        theme: isDark.value ? 'dark' : 'light',
      },
    );
    if (seq !== initSeq) return false;
    const data = raw?.data ?? raw ?? {};
    const config = data.config;
    const dsPublicUrl = data.dsPublicUrl || data.ds_public_url || '';
    if (!config || !dsPublicUrl) return false;

    await loadDocsApi(dsPublicUrl);
    if (seq !== initSeq) return false;
    if (!window.DocsAPI?.DocEditor) return false;

    // 挂载点在 office 类型下始终占位；等布局完成后再创建 DocEditor
    useOnlyOffice.value = true;
    await nextTick();
    const mounted = await waitForOfficeMount(seq);
    if (!mounted || seq !== initSeq) return false;

    destroyOnlyOffice();
    await nextTick();
    if (seq !== initSeq) return false;
    if (!document.getElementById(editorHolderId)) return false;

    docEditor = new window.DocsAPI.DocEditor(editorHolderId, {
      ...config,
      events: {
        onError: () => {
          if (seq !== initSeq) return;
          destroyOnlyOffice();
          useOnlyOffice.value = false;
          officeFallback.value = true;
          void loadOfficeBuffer(seq);
        },
      },
    });
    return true;
  } catch {
    useOnlyOffice.value = false;
    return false;
  }
}

async function loadOfficeBuffer(seq: number) {
  if (!props.streamUrl) throw new Error('no stream');
  const resp = await fetch(props.streamUrl);
  if (seq !== initSeq) return;
  if (!resp.ok) {
    if (resp.status === 401 || resp.status === 403) {
      emit('error');
      throw new Error(`HTTP ${resp.status}`);
    }
    throw new Error(`HTTP ${resp.status}`);
  }
  fileBuffer.value = await resp.arrayBuffer();
}

async function loadText(seq: number) {
  if (!props.streamUrl) throw new Error('no stream');
  const resp = await fetch(props.streamUrl);
  if (seq !== initSeq) return;
  if (!resp.ok) {
    if (resp.status === 401 || resp.status === 403) {
      emit('error');
      throw new Error(`HTTP ${resp.status}`);
    }
    throw new Error(`HTTP ${resp.status}`);
  }
  const len = Number(resp.headers.get('content-length') || 0);
  if (len > MAX_TEXT_BYTES) {
    throw new Error($t('file-manager.sharePagePreviewTooLarge'));
  }
  const buf = await resp.arrayBuffer();
  if (seq !== initSeq) return;
  if (buf.byteLength > MAX_TEXT_BYTES) {
    throw new Error($t('file-manager.sharePagePreviewTooLarge'));
  }
  textContent.value = new TextDecoder('utf-8').decode(buf);
}

async function loadPreview() {
  const seq = ++initSeq;
  loading.value = true;
  errorMsg.value = '';
  textContent.value = '';
  fileBuffer.value = null;
  useOnlyOffice.value = false;
  officeFallback.value = false;
  destroyOnlyOffice();

  const kind = previewKind.value;
  if (kind === 'unsupported') {
    loading.value = false;
    emit('unsupported');
    return;
  }

  try {
    if (kind === 'markdown' || kind === 'code') {
      setMarkEditorLocale(markLocale.value);
      await loadText(seq);
    } else if (kind === 'pdf') {
      await loadOfficeBuffer(seq);
    } else if (kind === 'office') {
      const ooOk = await tryInitOnlyOffice(seq);
      if (seq !== initSeq) return;
      if (!ooOk) {
        officeFallback.value = true;
        await loadOfficeBuffer(seq);
      }
    }
  } catch (error: any) {
    if (seq !== initSeq) return;
    console.error(error);
    errorMsg.value =
      error?.message || $t('file-manager.sharePagePreviewFailed');
  } finally {
    if (seq === initSeq) loading.value = false;
  }
}

function onVueOfficeError(err: any) {
  console.error(err);
  errorMsg.value = $t('file-manager.sharePagePreviewFailed');
}

watch(
  () =>
    [
      props.streamUrl,
      props.fileId,
      props.fileName,
      props.fileExt,
      props.accessToken,
    ] as const,
  () => {
    void loadPreview();
  },
  { immediate: true },
);

watch(markLocale, (loc) => {
  setMarkEditorLocale(loc);
});

onBeforeUnmount(() => {
  initSeq += 1;
  destroyOnlyOffice();
});
</script>

<template>
  <div class="share-file-preview">
    <div
      v-if="loading || errorMsg"
      class="share-file-preview__overlay text-muted-foreground"
      :class="{ 'share-file-preview__overlay--cover': loading && !errorMsg }"
    >
      <p v-if="errorMsg" class="text-[var(--el-color-warning)]">{{ errorMsg }}</p>
      <template v-else>{{ $t('file-manager.sharePageLoading') }}</template>
    </div>

    <!-- Markdown -->
    <div
      v-show="!errorMsg && previewKind === 'markdown' && !loading"
      class="share-file-preview__fill share-mark-shell"
    >
      <ZqMarkDocument
        :key="`share-md-${fileId}`"
        :model-value="textContent"
        class="h-full min-h-0 !border-0"
        :title="displayTitle"
        :readonly="true"
        :disabled="true"
        :locale="markLocale"
        :editor-key="fileId"
        :show-chrome-bar="true"
        :show-outline="true"
        :show-toolbar="true"
        :show-export="true"
        :asset-adapter="markAssetAdapter"
        outline-default-position="right"
        min-height="100%"
      />
    </div>

    <!-- 代码 -->
    <div
      v-show="!errorMsg && previewKind === 'code' && !loading"
      class="share-file-preview__fill zq-code-doc__body"
    >
      <div class="zq-code-doc__main">
        <div class="zq-code-doc__editor">
          <CodeEditor
            :key="`share-code-${fileId}`"
            :model-value="textContent"
            :language="codeLanguage"
            :readonly="true"
            :disabled="true"
            theme="auto"
            height="100%"
            :autocompletion="false"
          />
        </div>
      </div>
    </div>

    <!-- OnlyOffice：挂载点在 office 类型时始终占位，避免 DocEditor 找不到节点 -->
    <div
      v-show="!errorMsg && previewKind === 'office' && !officeFallback"
      class="share-file-preview__fill zq-office-doc__body"
    >
      <div class="zq-office-doc__main">
        <div :id="editorHolderId" class="zq-office-doc__mount"></div>
      </div>
    </div>

    <div
      v-show="!loading && !errorMsg && previewKind === 'pdf' && !!fileBuffer"
      class="share-file-preview__fill overflow-auto"
    >
      <VueOfficePdf
        v-if="fileBuffer && previewKind === 'pdf'"
        :src="fileBuffer"
        @error="onVueOfficeError"
      />
    </div>

    <div
      v-show="
        !loading &&
        !errorMsg &&
        previewKind === 'office' &&
        officeFallback &&
        officeVueType === 'word' &&
        !!fileBuffer
      "
      class="share-file-preview__fill overflow-auto bg-white p-4 dark:bg-[var(--el-bg-color)]"
    >
      <VueOfficeDocx
        v-if="fileBuffer && officeFallback && officeVueType === 'word'"
        :src="fileBuffer"
        @error="onVueOfficeError"
      />
    </div>

    <div
      v-show="
        !loading &&
        !errorMsg &&
        previewKind === 'office' &&
        officeFallback &&
        officeVueType === 'excel' &&
        !!fileBuffer
      "
      class="share-file-preview__fill overflow-auto"
    >
      <VueOfficeExcel
        v-if="fileBuffer && officeFallback && officeVueType === 'excel'"
        :src="fileBuffer"
        @error="onVueOfficeError"
      />
    </div>

    <div
      v-show="
        !loading &&
        !errorMsg &&
        previewKind === 'office' &&
        officeFallback &&
        officeVueType === 'ppt' &&
        !!fileBuffer
      "
      class="share-file-preview__fill overflow-auto"
    >
      <VueOfficePptx
        v-if="fileBuffer && officeFallback && officeVueType === 'ppt'"
        :src="fileBuffer"
        style="height: 100%"
        @error="onVueOfficeError"
      />
    </div>

    <div
      v-if="!loading && !errorMsg && previewKind === 'unsupported'"
      class="share-file-preview__overlay text-muted-foreground"
    >
      {{ $t('file-manager.sharePagePreviewUnsupported') }}
    </div>
  </div>
</template>

<style scoped>
.share-file-preview {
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

.share-file-preview__fill {
  flex: 1 1 auto;
  width: 100%;
  height: 100%;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}

.share-file-preview__overlay {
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

.share-file-preview__overlay--cover {
  position: absolute;
  inset: 0;
  z-index: 5;
  flex: none;
  background: var(--el-bg-color, #fff);
}

.share-mark-shell {
  display: flex;
  flex-direction: column;
}

.share-mark-shell :deep(.zq-mark-doc) {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  min-height: 0;
  border: none;
  border-radius: 12px;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}

.share-mark-shell :deep(.zq-mark-doc__body) {
  flex: 1;
  min-height: 0;
}

.zq-code-doc__body,
.zq-office-doc__body {
  display: flex;
  flex-direction: row;
  position: relative;
  overflow: hidden;
  border-radius: 12px;
  background: var(--bg-editor, var(--el-bg-color, #fff));
}

.zq-code-doc__main,
.zq-office-doc__main {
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
  overflow: hidden;
}

.zq-office-doc__mount {
  width: 100%;
  height: 100%;
  min-height: 240px;
}

.share-file-preview :deep(.code-editor) {
  height: 100%;
  border: none;
  border-radius: 0;
  background: transparent;
}
</style>
