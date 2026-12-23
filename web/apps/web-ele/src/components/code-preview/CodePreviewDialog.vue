<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import { Download, ExternalLink } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage, ElTag } from 'element-plus';

import { getFileAccess, getFileDetail, getFileInfo, getFilesInfo } from '#/api/core/file';
import { getFileTypeIcon } from '#/assets/file-icons';

import { CodeEditor } from '#/components/zq-form/code-editor';
import {
  clearFileUrlCache,
  downloadFileById,
  getFileUrl,
  type FormFileContext,
} from '#/composables/useFileUrl';
import {
  getCodeLanguageFromExt,
  getFileExtFromName,
  isCodeFile,
  openFileCodeEditorPage,
} from '#/utils/file-preview';

/** 超过此大小不加载进编辑器，避免撑爆内存 */
const MAX_LOAD_BYTES = 20 * 1024 * 1024;

const props = withDefaults(
  defineProps<{
    modelValue: boolean;
    fileId: string;
    fileName?: string;
    fileExt?: string;
    mode?: 'edit' | 'view';
    /** 每次打开递增，用于同文件重开 / 失败重试 */
    openSeq?: number;
    formContext?: FormFileContext | null;
  }>(),
  {
    fileName: '',
    fileExt: '',
    mode: 'edit',
    openSeq: 0,
    formContext: null,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val: boolean) => emit('update:modelValue', val),
});

const loading = ref(true);
const errorMsg = ref('');
const content = ref('');
const resolvedName = ref('');
const resolvedExt = ref('');
const knownSize = ref(0);
const parentId = ref<null | string | undefined>(undefined);
const canView = ref(false);
const canEdit = ref(false);
const loadBlocked = ref(false);
let loadSeq = 0;

const displayName = computed(
  () =>
    resolvedName.value ||
    props.fileName ||
    $t('file-manager.codeEditorTitle'),
);
const displayExt = computed(() =>
  getFileExtFromName(
    resolvedName.value || props.fileName,
    resolvedExt.value || props.fileExt,
  ),
);
const language = computed(() => getCodeLanguageFromExt(displayExt.value));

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
  if (loadBlocked.value) return $t('file-manager.codeEditorLoadTooLarge');
  if (!canView.value) return '';
  if (!canEdit.value) {
    return $t('file-manager.codeEditorViewOnly');
  }
  return '';
});

const sizeText = computed(() => {
  if (!knownSize.value) return '';
  const bytes = knownSize.value;
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`;
});

function resolveErrorMessage(error: any, fallback: string): string {
  const detail = error?.response?.data?.detail ?? error?.message;
  if (typeof detail === 'string' && detail) return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  return fallback;
}

async function loadAccess() {
  // 表单业务上下文：跟随 form:view，仅允许查看
  if (props.formContext?.formCode && props.formContext?.pk) {
    canView.value = true;
    canEdit.value = false;
    return;
  }
  const res: any = await getFileAccess(props.fileId);
  const data = res?.data ?? res ?? {};
  canView.value = Boolean(data.canView ?? data.can_view);
  canEdit.value = Boolean(data.canEdit ?? data.can_edit);
  if (!canView.value) {
    throw new Error($t('file-manager.codeEditorNoPermission'));
  }
}

async function loadMeta() {
  try {
    const ctx = props.formContext || undefined;
    const info: any = ctx
      ? (await getFilesInfo([props.fileId], ctx))[0]
      : await getFileDetail(props.fileId, {
          skipErrorMessage: true,
        });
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
    const size = Number(data.size ?? data.file_size ?? 0);
    knownSize.value = Number.isFinite(size) ? size : 0;
    if (knownSize.value > MAX_LOAD_BYTES) {
      loadBlocked.value = true;
    }
  } catch (error: any) {
    // 无任何类型线索时 fail-closed，避免把非代码文件当文本打开
    if (!props.fileName && !props.fileExt) {
      throw new Error(
        resolveErrorMessage(error, $t('file-manager.previewFailed')),
      );
    }
    knownSize.value = 0;
    // 回退到轻量 file_info（可能无 parent_id）
    try {
      const info: any = await getFileInfo(props.fileId, {
        skipErrorMessage: true,
      });
      const data = info?.data ?? info ?? {};
      if (data.name) resolvedName.value = data.name;
      if (data.file_ext || data.fileExt) {
        resolvedExt.value = (data.file_ext || data.fileExt || '').replace(
          /^\./,
          '',
        );
      }
    } catch {
      /* ignore */
    }
  }
}

function ensureCodeFileType() {
  const name = resolvedName.value || props.fileName;
  const ext = resolvedExt.value || props.fileExt;
  if (!name && !ext) {
    throw new Error($t('file-manager.codeEditorUnsupportedType'));
  }
  if (!isCodeFile(name, ext)) {
    throw new Error($t('file-manager.codeEditorUnsupportedType'));
  }
}

async function loadContent() {
  if (loadBlocked.value) return;

  const ctx = props.formContext || undefined;
  clearFileUrlCache(props.fileId, ctx);
  const url = await getFileUrl(props.fileId, 3600, ctx);
  if (!url) throw new Error($t('file-manager.previewFailed'));

  const resp = await fetch(url);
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
    loadBlocked.value = true;
    return;
  }

  const buffer = await resp.arrayBuffer();
  if (buffer.byteLength > MAX_LOAD_BYTES) {
    loadBlocked.value = true;
    content.value = '';
    return;
  }

  content.value = new TextDecoder('utf-8').decode(buffer);
}

async function init() {
  const seq = ++loadSeq;
  loading.value = true;
  errorMsg.value = '';
  loadBlocked.value = false;
  content.value = '';
  resolvedName.value = props.fileName;
  resolvedExt.value = props.fileExt;
  knownSize.value = 0;
  canView.value = false;
  canEdit.value = false;
  parentId.value = undefined;

  try {
    await loadAccess();
    if (seq !== loadSeq) return;
    await loadMeta();
    if (seq !== loadSeq) return;
    ensureCodeFileType();
    await loadContent();
  } catch (error: any) {
    if (seq !== loadSeq) return;
    console.error(error);
    errorMsg.value = resolveErrorMessage(
      error,
      $t('file-manager.previewFailed'),
    );
  } finally {
    if (seq === loadSeq) {
      loading.value = false;
    }
  }
}

const handleClose = () => {
  dialogVisible.value = false;
};

async function handleDownload() {
  if (!props.fileId) return;
  try {
    await downloadFileById(
      props.fileId,
      displayName.value || 'download',
      3600,
      props.formContext || undefined,
    );
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.downloadFailed'));
  }
}

const handleOpenEditor = () => {
  if (!props.fileId) return;
  openFileCodeEditorPage(
    props.fileId,
    displayName.value,
    displayExt.value,
    props.mode === 'view' ? 'view' : 'edit',
    props.formContext || undefined,
    parentId.value
      ? { rootId: parentId.value }
      : undefined,
  );
};

watch(
  () => [props.modelValue, props.fileId, props.openSeq] as const,
  ([visible, id]) => {
    if (visible && id) {
      void init();
    }
  },
  { immediate: true },
);
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="displayName"
    width="78%"
    max-height="88vh"
    :show-footer="false"
    :show-fullscreen-button="false"
    :close-on-click-modal="true"
    :destroy-on-close="true"
    :append-to-body="true"
    @cancel="handleClose"
  >
    <template #title>
      <div class="flex min-w-0 items-center gap-2">
        <img :src="getFileTypeIcon(displayExt)" class="size-5 shrink-0" />
        <span
          class="truncate font-medium text-[var(--el-text-color-primary)]"
        >
          {{ displayName }}
        </span>
        <ElTag v-if="displayExt" size="small">{{ displayExt }}</ElTag>
        <ElTag v-if="sizeText" size="small" type="info">{{ sizeText }}</ElTag>
        <ElTag v-if="canView && !canEdit" size="small" type="info">
          {{ $t('file-manager.codeEditorReadonly') }}
        </ElTag>
      </div>
    </template>

    <template #header-extra>
      <div class="flex items-center gap-1">
        <ElButton
          text
          circle
          size="small"
          :disabled="!canView"
          :title="$t('file-manager.codePreviewOpenEditor')"
          @click="handleOpenEditor"
        >
          <ExternalLink class="size-4" />
        </ElButton>
        <ElButton
          text
          circle
          size="small"
          :title="$t('file-manager.download')"
          @click="handleDownload"
        >
          <Download class="size-4" />
        </ElButton>
      </div>
    </template>

    <div
      v-if="statusHint"
      class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
    >
      {{ statusHint }}
    </div>

    <div
      v-if="loading"
      class="flex items-center justify-center py-16 text-[var(--el-text-color-secondary)]"
    >
      {{ $t('common.loading') }}...
    </div>

    <div
      v-else-if="errorMsg || loadBlocked"
      class="flex items-center justify-center py-16"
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

    <div
      v-else
      class="h-[65vh] min-h-[420px] w-full overflow-hidden rounded border border-[var(--el-border-color)] [&_.code-editor]:h-full [&_.code-editor]:rounded-none [&_.code-editor]:border-0"
    >
      <CodeEditor
        v-model="content"
        :language="language"
        readonly
        theme="auto"
        height="100%"
        :autocompletion="false"
      />
    </div>
  </ZqDialog>
</template>
