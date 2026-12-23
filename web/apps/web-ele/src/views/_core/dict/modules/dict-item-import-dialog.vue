<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { DictItemImportConflictMode } from '#/api/core/dict';

import { computed, ref, watch } from 'vue';

import { Upload } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElMessage,
  ElRadio,
  ElRadioGroup,
  ElUpload,
} from 'element-plus';

import { importDictItemExcelApi } from '#/api/core/dict';

interface Props {
  modelValue: boolean;
  dictId?: string;
  dictCode?: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  imported: [];
  'update:modelValue': [value: boolean];
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const loading = ref(false);
const conflictMode = ref<DictItemImportConflictMode>('append');
const selectedFile = ref<File | null>(null);

function resetState() {
  loading.value = false;
  conflictMode.value = 'append';
  selectedFile.value = null;
}

watch(dialogVisible, (val) => {
  if (!val) resetState();
});

function handleFileChange(file: any) {
  const rawFile = (file.raw || file) as File;
  if (!rawFile) return;
  selectedFile.value = rawFile;
}

async function handleConfirmImport() {
  if (!props.dictId) {
    ElMessage.warning($t('dict.selectDictFirst'));
    return;
  }
  if (!selectedFile.value) {
    ElMessage.warning($t('dict.itemImportExport.selectFileFirst'));
    return;
  }

  loading.value = true;
  try {
    const result = await importDictItemExcelApi(
      selectedFile.value,
      props.dictId,
      conflictMode.value,
    );
    ElMessage.success(
      result.message || $t('dict.itemImportExport.importSuccess'),
    );
    dialogVisible.value = false;
    emit('imported');
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('dict.itemImportExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('dict.itemImportExport.importTitle')"
    :confirm-loading="loading"
    width="520px"
  >
    <div class="space-y-4 py-2">
      <ElAlert
        v-if="dictCode"
        :title="$t('dict.itemImportExport.targetDict', [dictCode])"
        type="info"
        show-icon
        :closable="false"
      />
      <ElAlert
        :title="$t('dict.itemImportExport.formatTip')"
        type="warning"
        show-icon
        :closable="false"
      />

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('dict.itemImportExport.conflictMode') }}
        </div>
        <ElRadioGroup v-model="conflictMode">
          <ElRadio value="append">
            {{ $t('dict.itemImportExport.conflictAppend') }}
          </ElRadio>
          <ElRadio value="overwrite">
            {{ $t('dict.itemImportExport.conflictOverwrite') }}
          </ElRadio>
        </ElRadioGroup>
      </div>

      <ElUpload
        drag
        :auto-upload="false"
        :show-file-list="true"
        :limit="1"
        accept=".xlsx"
        :disabled="loading"
        @change="handleFileChange"
        @remove="selectedFile = null"
      >
        <div class="flex flex-col items-center py-6">
          <Upload class="text-muted-foreground mb-3 h-10 w-10" />
          <div class="text-sm">
            {{ $t('dict.itemImportExport.dragOrClick') }}
          </div>
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('dict.itemImportExport.onlyXlsx') }}
          </div>
        </div>
      </ElUpload>
    </div>

    <template #footer>
      <ElButton @click="dialogVisible = false">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton
        type="primary"
        :loading="loading"
        :disabled="!selectedFile || !dictId"
        @click="handleConfirmImport"
      >
        {{ $t('dict.itemImportExport.confirmImport') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
