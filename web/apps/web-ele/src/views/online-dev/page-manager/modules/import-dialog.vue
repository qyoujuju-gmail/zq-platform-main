<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  PageImportCheckResult,
  PageImportInput,
} from '#/api/online-dev/page-manager';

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
  checkImportPageApi,
  importPageConfigApi,
} from '#/api/online-dev/page-manager';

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
const importData = ref<PageImportInput | null>(null);
const checkResult = ref<PageImportCheckResult | null>(null);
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

function readFileAsJson(file: File): Promise<PageImportInput> {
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
      ElMessage.error($t('page-manager.importExport.fileParseError'));
      return;
    }
    importData.value = data;
    newCode.value = data.code;
    step.value = 'check';
    await runCheck();
  } catch {
    ElMessage.error($t('page-manager.importExport.fileParseError'));
  } finally {
    loading.value = false;
  }
}

async function runCheck() {
  if (!importData.value) return;
  loading.value = true;
  try {
    checkResult.value = await checkImportPageApi({
      code: importData.value.code,
    });
    step.value = 'result';
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('page-manager.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}

async function handleConfirmImport() {
  if (!importData.value || !canConfirmImport.value) return;
  loading.value = true;
  try {
    const payload: PageImportInput = {
      ...importData.value,
      application_id: appContextStore.currentApp?.id,
      code: checkResult.value?.code_exists
        ? newCode.value.trim()
        : importData.value.code,
    };
    await importPageConfigApi(payload);
    ElMessage.success($t('page-manager.importExport.importSuccess'));
    dialogVisible.value = false;
    emit('imported');
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('page-manager.importExport.importFailed'),
    );
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('page-manager.importExport.importTitle')"
    :confirm-loading="loading"
    width="520px"
    :show-footer="showFooter"
    @confirm="handleConfirmImport"
  >
    <template #footer>
      <ElButton @click="resetState">
        {{ $t('page-manager.importExport.reselect') }}
      </ElButton>
      <ElButton
        type="primary"
        :loading="loading"
        :disabled="!canConfirmImport"
        @click="handleConfirmImport"
      >
        {{ $t('page-manager.importExport.confirmImport') }}
      </ElButton>
    </template>

    <!-- 上传 -->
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
            {{ $t('page-manager.importExport.dragOrClick') }}
          </div>
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('page-manager.importExport.onlyJson') }}
          </div>
        </div>
      </ElUpload>
      <div
        v-if="loading && step === 'check'"
        class="text-muted-foreground mt-4 text-center text-sm"
      >
        {{ $t('page-manager.importExport.checking') }}
      </div>
    </div>

    <!-- 检查结果 -->
    <div v-if="step === 'result' && importData && checkResult" class="space-y-4">
      <ElAlert
        :title="$t('page-manager.importExport.appTip')"
        type="info"
        show-icon
        :closable="false"
      />

      <div>
        <div class="mb-2 text-sm font-medium">
          {{ $t('page-manager.importExport.pageInfo') }}
        </div>
        <ElDescriptions :column="1" border size="small">
          <ElDescriptionsItem :label="$t('page-manager.name')">
            {{ importData.name }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('page-manager.code')">
            {{ importData.code }}
          </ElDescriptionsItem>
          <ElDescriptionsItem :label="$t('page-manager.pageType.label')">
            {{
              $t(
                importData.page_type === 'custom'
                  ? 'page-manager.pageType.custom'
                  : 'page-manager.pageType.dashboard',
              )
            }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            v-if="importData.category"
            :label="$t('page-manager.category')"
          >
            {{ importData.category }}
          </ElDescriptionsItem>
          <ElDescriptionsItem
            v-if="importData.description"
            :label="$t('page-manager.description')"
          >
            {{ importData.description }}
          </ElDescriptionsItem>
        </ElDescriptions>
      </div>

      <div v-if="checkResult.code_exists">
        <ElAlert
          :title="$t('page-manager.importExport.codeConflictTip')"
          type="warning"
          show-icon
          :closable="false"
          class="mb-3"
        />
        <ElInput
          v-model="newCode"
          :placeholder="$t('page-manager.importExport.newCodePlaceholder')"
        />
      </div>
      <ElAlert
        v-else
        :title="$t('page-manager.importExport.codeAvailable')"
        type="success"
        show-icon
        :closable="false"
      />
    </div>
  </ZqDialog>
</template>
