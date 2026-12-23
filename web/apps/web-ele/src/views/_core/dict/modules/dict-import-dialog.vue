<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { DictImportConflictMode } from '#/api/core/dict';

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

import { importDictExcelApi } from '#/api/core/dict';

import { useAppContextStore } from '#/store/app-context';

interface Props {
  modelValue: boolean;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  imported: [];
  'update:modelValue': [value: boolean];
}>();

const appContextStore = useAppContextStore();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const loading = ref(false);
const conflictMode = ref<DictImportConflictMode>('skip');
const selectedFile = ref<File | null>(null);

function resetState() {
  loading.value = false;
  conflictMode.value = 'skip';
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
  if (!selectedFile.value) {
    ElMessage.warning($t('dict.importExport.selectFileFirst'));
    return;
  }

  loading.value = true;
  try {
    const result = await importDictExcelApi(selectedFile.value, {
      applicationId: appContextStore.currentApp?.id,
      conflictMode: conflictMode.value,
    });
    ElMessage.success(result.message || $t('dict.importExport.importSuccess'));
    dialogVisible.value = false;
    emit('imported');
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('dict.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('dict.importExport.importTitle')"
    :confirm-loading="loading"
    width="520px"
    @confirm="handleConfirmImport"
  >
    <div class="space-y-4 py-2">
      <ElAlert
        :title="$t('dict.importExport.appTip')"
        type="info"
        show-icon
        :closable="false"
      />
      <ElAlert
        :title="$t('dict.importExport.formatTip')"
        type="warning"
        show-icon
        :closable="false"
      />

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('dict.importExport.conflictMode') }}
        </div>
        <ElRadioGroup v-model="conflictMode">
          <ElRadio value="skip">
            {{ $t('dict.importExport.conflictSkip') }}
          </ElRadio>
          <ElRadio value="overwrite">
            {{ $t('dict.importExport.conflictOverwrite') }}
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
            {{ $t('dict.importExport.dragOrClick') }}
          </div>
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('dict.importExport.onlyXlsx') }}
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
        :disabled="!selectedFile"
        @click="handleConfirmImport"
      >
        {{ $t('dict.importExport.confirmImport') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
