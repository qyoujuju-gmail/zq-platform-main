<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  DataSourceImportCheckResult,
  DataSourceImportInput,
} from '#/api/core/data-source';

import { computed, ref, watch } from 'vue';

import { Upload } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElDescriptions,
  ElDescriptionsItem,
  ElInput,
  ElMessage,
  ElUpload,
} from 'element-plus';

import {
  checkImportDataSourceApi,
  importDataSourceConfigApi,
} from '#/api/core/data-source';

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

type Step = 'check' | 'result' | 'upload';

const step = ref<Step>('upload');
const loading = ref(false);
const importData = ref<DataSourceImportInput | null>(null);
const checkResult = ref<DataSourceImportCheckResult | null>(null);
const newCode = ref('');

function resetState() {
  step.value = 'upload';
  loading.value = false;
  importData.value = null;
  checkResult.value = null;
  newCode.value = '';
}

watch(dialogVisible, (val) => {
  if (!val) resetState();
});

const canConfirmImport = computed(() => {
  if (!checkResult.value || !importData.value) return false;
  if (checkResult.value.code_exists && !newCode.value.trim()) return false;
  return true;
});

const showFooter = computed(() => step.value === 'result');

function readFileAsJson(file: File): Promise<DataSourceImportInput> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      try {
        resolve(JSON.parse(reader.result as string));
      } catch {
        reject(new Error('parse'));
      }
    };
    reader.onerror = () => reject(new Error('read'));
    reader.readAsText(file);
  });
}

async function handleFileChange(file: any) {
  const rawFile = (file.raw || file) as File;
  if (!rawFile) return;

  loading.value = true;
  try {
    const data = await readFileAsJson(rawFile);
    if (!data.name || !data.code) {
      ElMessage.error($t('data-source.importExport.fileParseError'));
      return;
    }
    importData.value = data;
    newCode.value = data.code;
    step.value = 'check';
    await runCheck();
  } catch {
    ElMessage.error($t('data-source.importExport.fileParseError'));
  } finally {
    loading.value = false;
  }
}

async function runCheck() {
  if (!importData.value) return;
  loading.value = true;
  try {
    checkResult.value = await checkImportDataSourceApi({
      code: importData.value.code,
    });
    step.value = 'result';
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('data-source.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}

async function handleConfirmImport() {
  if (!importData.value || !canConfirmImport.value) return;
  loading.value = true;
  try {
    const payload: DataSourceImportInput = {
      ...importData.value,
      application_id: appContextStore.currentApp?.id,
      code: checkResult.value?.code_exists
        ? newCode.value.trim()
        : importData.value.code,
    };
    await importDataSourceConfigApi(payload);
    ElMessage.success($t('data-source.importExport.importSuccess'));
    dialogVisible.value = false;
    emit('imported');
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('data-source.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('data-source.importExport.importTitle')"
    :confirm-loading="loading"
    width="520px"
    :show-footer="showFooter"
    @confirm="handleConfirmImport"
  >
    <template #footer>
      <ElButton @click="resetState">
        {{ $t('data-source.importExport.reselect') }}
      </ElButton>
      <ElButton
        type="primary"
        :loading="loading"
        :disabled="!canConfirmImport"
        @click="handleConfirmImport"
      >
        {{ $t('data-source.importExport.confirmImport') }}
      </ElButton>
    </template>

    <div v-if="step === 'upload' || step === 'check'" class="py-4">
      <ElUpload
        drag
        :auto-upload="false"
        :show-file-list="false"
        accept=".json"
        :disabled="loading"
        @change="handleFileChange"
      >
        <div class="flex flex-col items-center py-6">
          <Upload class="text-muted-foreground mb-3 h-10 w-10" />
          <div class="text-sm">
            {{ $t('data-source.importExport.dragOrClick') }}
          </div>
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('data-source.importExport.onlyJson') }}
          </div>
        </div>
      </ElUpload>
      <div
        v-if="loading && step === 'check'"
        class="text-muted-foreground mt-4 text-center text-sm"
      >
        {{ $t('data-source.importExport.checking') }}
      </div>
    </div>

    <div v-if="step === 'result' && importData && checkResult" class="space-y-4">
      <ElAlert
        :title="$t('data-source.importExport.appTip')"
        type="info"
        show-icon
        :closable="false"
      />
      <ElAlert
        :title="$t('data-source.importExport.dbConnectionTip')"
        type="warning"
        show-icon
        :closable="false"
      />

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('data-source.importExport.dataSourceInfo') }}
        </div>
        <ElDescriptions :column="1" border size="small">
          <ElDescriptionsItem :label="$t('data-source.name')">
            {{ importData.name }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('data-source.code')">
            {{ importData.code }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('data-source.type')">
            {{ importData.source_type }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            v-if="importData.description"
            :label="$t('data-source.dataSourceDescription')"
          >
            {{ importData.description }}
          </ElDescriptionsItem>
        </ElDescriptions>
      </div>

      <div v-if="checkResult.code_exists">
        <ElAlert
          :title="$t('data-source.importExport.codeConflictTip')"
          type="warning"
          show-icon
          :closable="false"
          class="mb-3"
        />
        <ElInput
          v-model="newCode"
          :placeholder="$t('data-source.importExport.newCodePlaceholder')"
        />
      </div>
      <ElAlert
        v-else
        :title="$t('data-source.importExport.codeAvailable')"
        type="success"
        show-icon
        :closable="false"
      />
    </div>
  </ZqDialog>
</template>
