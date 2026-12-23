<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { ApplicationListItem } from '#/api/core/application';
import type { ApplicationExportOptions } from '#/api/core/application-import-export';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElCheckbox, ElMessage } from 'element-plus';

import {
  downloadApplicationPackage,
  exportApplicationPackageApi,
} from '#/api/core/application-import-export';

interface Props {
  modelValue: boolean;
  application: ApplicationListItem | null;
}

const props = defineProps<Props>();
const emit = defineEmits<{
  'update:modelValue': [value: boolean];
}>();

const loading = ref(false);
const options = ref<ApplicationExportOptions>({
  includeDatabaseConnections: true,
  includeDicts: true,
  includeDataSources: true,
  includeForms: true,
  includeFormDdlMetadata: true,
  includePages: true,
  includeWorkflows: true,
  includeWorkflowMatrices: true,
  includeReports: true,
  includeDocuments: true,
  includePrints: true,
  includeScreens: true,
  includeAiWorkflows: true,
  includeAgents: true,
  includeKnowledgeBases: true,
  includeSchedulerJobs: true,
  includeUiConfigs: true,
  includeMenus: true,
});

const optionItems = [
  { key: 'includeDatabaseConnections', labelKey: 'exportOptionDatabaseConnections' },
  { key: 'includeDicts', labelKey: 'exportOptionDicts' },
  { key: 'includeDataSources', labelKey: 'exportOptionDataSources' },
  { key: 'includeForms', labelKey: 'exportOptionForms' },
  { key: 'includeFormDdlMetadata', labelKey: 'exportOptionFormDdl' },
  { key: 'includePages', labelKey: 'exportOptionPages' },
  { key: 'includeWorkflows', labelKey: 'exportOptionWorkflows' },
  { key: 'includeWorkflowMatrices', labelKey: 'exportOptionWorkflowMatrices' },
  { key: 'includeReports', labelKey: 'exportOptionReports' },
  { key: 'includeDocuments', labelKey: 'exportOptionDocuments' },
  { key: 'includePrints', labelKey: 'exportOptionPrints' },
  { key: 'includeScreens', labelKey: 'exportOptionScreens' },
  { key: 'includeAiWorkflows', labelKey: 'exportOptionAiWorkflows' },
  { key: 'includeAgents', labelKey: 'exportOptionAgents' },
  { key: 'includeKnowledgeBases', labelKey: 'exportOptionKnowledgeBases' },
  { key: 'includeSchedulerJobs', labelKey: 'exportOptionSchedulerJobs' },
  { key: 'includeUiConfigs', labelKey: 'exportOptionUiConfigs' },
  { key: 'includeMenus', labelKey: 'exportOptionMenus' },
] as const;

async function handleExport() {
  if (!props.application) return;
  loading.value = true;
  try {
    const blob = await exportApplicationPackageApi(props.application.id, options.value);
    downloadApplicationPackage(blob, `${props.application.code}.zqapp`);
    ElMessage.success($t('application.importExport.exportSuccess'));
    emit('update:modelValue', false);
  } catch {
    ElMessage.error($t('application.importExport.exportFailed'));
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ZqDialog
    :model-value="modelValue"
    :title="$t('application.importExport.exportTitle')"
    width="520px"
    :confirm-loading="loading"
    :confirm-text="$t('application.importExport.exportConfirm')"
    @update:model-value="emit('update:modelValue', $event)"
    @confirm="handleExport"
    @cancel="emit('update:modelValue', false)"
  >
    <div class="mx-4 space-y-3">
      <p class="text-muted-foreground text-sm">
        {{ $t('application.importExport.exportDesc', { name: application?.name }) }}
      </p>
      <div class="grid grid-cols-2 gap-2">
        <ElCheckbox
          v-for="item in optionItems"
          :key="item.key"
          v-model="(options as any)[item.key]"
        >
          {{ $t(`application.importExport.${item.labelKey}`) }}
        </ElCheckbox>
      </div>
    </div>
  </ZqDialog>
</template>
