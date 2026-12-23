<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElForm, ElFormItem, ElInput, ElMessage } from 'element-plus';

import { uploadFile } from '#/api/core/file';
import { ZqDialog } from '#/components/zq-dialog';
import {
  isCodeFile,
  isMarkdownFile,
  isOfficeFile,
  openFileSmart,
} from '#/utils/file-preview';
import {
  createBlankOfficeFile,
  normalizeBlankOfficeFileName,
} from '#/utils/office-blank-templates';

import {
  customNameNeedsExt,
  fileExtOf,
  getCreateFileType,
  hasInvalidFileNameChars,
  isBlockedCreateExt,
  normalizeCreateFileName,
  type CreateFileTypeOption,
} from '../composables/createFileTypes';
import { useFileManager } from '../composables/useFileManager';

const FALLBACK_TYPE_ID = 'custom';

const {
  createFileDialogVisible,
  pendingCreateFileTypeId,
  currentFolderId,
  fetchFiles,
  bumpTree,
  canUploadHere,
} = useFileManager();

const fileName = ref('');
const loading = ref(false);

/** 仅这些扩展名需要空白 OOXML 模板；txt/html 等虽可被 OnlyOffice 打开，但应建成文本文件 */
const OFFICE_BLANK_EXTS = new Set([
  'doc',
  'docx',
  'odp',
  'ods',
  'odt',
  'ppt',
  'pptx',
  'xls',
  'xlsx',
]);

function needsOfficeBlank(name: string, type: CreateFileTypeOption): boolean {
  return Boolean(type.office) || OFFICE_BLANK_EXTS.has(fileExtOf(name));
}

const selectedType = computed(
  () =>
    getCreateFileType(pendingCreateFileTypeId.value) ||
    getCreateFileType(FALLBACK_TYPE_ID)!,
);

const dialogTitle = computed(() =>
  selectedType.value.id === 'custom'
    ? $t('file-manager.newFile')
    : $t('file-manager.createFileTitle', {
        type: $t(selectedType.value.labelKey),
      }),
);

const previewName = computed(() => {
  const name = normalizeCreateFileName(fileName.value, selectedType.value);
  if (!name) return '';
  if (needsOfficeBlank(name, selectedType.value)) {
    return normalizeBlankOfficeFileName(name) || name;
  }
  return name;
});

const placeholder = computed(() => {
  const type = selectedType.value;
  if (type.id === 'custom') {
    return $t('file-manager.createFileCustomPlaceholder');
  }
  return $t('file-manager.createFileNamePlaceholder', { ext: type.ext });
});

watch(createFileDialogVisible, (val) => {
  if (val) {
    fileName.value = '';
  }
});

const handleClose = () => {
  createFileDialogVisible.value = false;
};

function guessCustomMime(name: string): string {
  const ext = fileExtOf(name);
  if (ext === 'json') return 'application/json';
  if (ext === 'md' || ext === 'markdown') return 'text/markdown';
  if (ext === 'html' || ext === 'htm') return 'text/html';
  if (ext === 'css') return 'text/css';
  if (ext === 'js' || ext === 'mjs' || ext === 'cjs') return 'text/javascript';
  if (ext) return 'text/plain';
  return 'application/octet-stream';
}

function emptyContent(type: CreateFileTypeOption, name?: string): string {
  const ext = type.ext || fileExtOf(name || '');
  if (type.id === 'json' || ext === 'json') return '{}\n';
  return '';
}

function buildUploadFile(name: string, type: CreateFileTypeOption): File {
  if (needsOfficeBlank(name, type)) {
    return createBlankOfficeFile(name);
  }
  const mime =
    type.id === 'custom' && type.mime === 'application/octet-stream'
      ? guessCustomMime(name)
      : type.mime;
  return new File([emptyContent(type, name)], name, { type: mime });
}

const handleSubmit = async () => {
  if (!canUploadHere.value) {
    ElMessage.warning($t('file-manager.dragUploadDisabled'));
    return;
  }

  const type = selectedType.value;
  let name = normalizeCreateFileName(fileName.value, type);
  if (!name) {
    ElMessage.warning($t('file-manager.pleaseEnterFileName'));
    return;
  }
  if (hasInvalidFileNameChars(name) || name === '.' || name === '..') {
    ElMessage.warning($t('file-manager.createFileInvalidName'));
    return;
  }
  if (type.id === 'custom' && customNameNeedsExt(name)) {
    ElMessage.warning($t('file-manager.createFileExtRequired'));
    return;
  }
  if (isBlockedCreateExt(name)) {
    ElMessage.warning($t('file-manager.createFileBlockedExt'));
    return;
  }
  if (needsOfficeBlank(name, type)) {
    name = normalizeBlankOfficeFileName(name) || name;
  }

  loading.value = true;
  try {
    const file = buildUploadFile(name, type);
    const result: any = await uploadFile(file, {
      parentId: currentFolderId.value || undefined,
      nameConflictPolicy: 'reject',
    });
    const data = result?.data ?? result ?? {};
    const id = String(data.id || data.file_id || '');
    const createdName = String(data.name || name);
    const createdExt = String(data.file_ext || data.fileExt || '');
    if (!id) throw new Error('create failed');

    ElMessage.success($t('file-manager.createSuccess'));
    createFileDialogVisible.value = false;
    bumpTree();
    await fetchFiles();

    if (
      isMarkdownFile(createdName, createdExt) ||
      isCodeFile(createdName, createdExt) ||
      isOfficeFile(createdName, createdExt)
    ) {
      await openFileSmart(id, createdName, createdExt, {
        mode: 'edit',
        rootId: currentFolderId.value || undefined,
      });
    }
  } catch (error) {
    console.error(error);
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <ZqDialog
    v-model="createFileDialogVisible"
    :title="dialogTitle"
    width="400px"
    :confirm-loading="loading"
    :confirm-text="$t('file-manager.confirm')"
    :cancel-text="$t('file-manager.cancel')"
    :show-fullscreen-button="false"
    @confirm="handleSubmit"
    @cancel="handleClose"
  >
    <ElForm :model="{ fileName }" @submit.prevent="handleSubmit">
      <ElFormItem :label="$t('file-manager.fileName')">
        <ElInput
          v-model="fileName"
          :placeholder="placeholder"
          autofocus
          @keyup.enter="handleSubmit"
        />
      </ElFormItem>
      <p
        v-if="selectedType.id === 'custom'"
        class="text-muted-foreground -mt-2 mb-1 text-xs"
      >
        {{ $t('file-manager.createFileCustomHint') }}
      </p>
      <p
        v-else-if="previewName"
        class="text-muted-foreground -mt-2 mb-1 text-xs"
      >
        {{ $t('file-manager.createFilePreviewName', { name: previewName }) }}
      </p>
    </ElForm>
  </ZqDialog>
</template>
