<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { OperationLog } from '#/api/core/operation-log';

import { ref } from 'vue';

import { Page } from '@vben/common-ui';
import { Download, Eraser, FileText, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInputNumber,
  ElMessage,
  ElMessageBox,
  ElTag,
} from 'element-plus';

import {
  batchDeleteOperationLogApi,
  cleanOperationLogsApi,
  deleteOperationLogApi,
  exportOperationLogsApi,
  getOperationLogDetailApi,
  getOperationLogListApi,
} from '#/api/core/operation-log';
import { getPreferencesConfigApi } from '#/api/core/ui-config';

import { useZqTable } from '#/components/zq-table';

import {
  getBusinessTypeOptions,
  getModuleOptions,
  getStatusOptions,
  useSearchFormSchema,
  useZqTableColumns,
} from './data';
import DetailDrawer from './modules/detail-drawer.vue';

defineOptions({ name: 'SystemOperationLog' });

const selectedRows = ref<OperationLog[]>([]);
const detailDrawerRef = ref<InstanceType<typeof DetailDrawer>>();
const currentLog = ref<OperationLog>();

const cleanDialogVisible = ref(false);
const cleanDays = ref(90);
const cleanLoading = ref(false);
const exportLoading = ref(false);

const statusOptions = getStatusOptions();
const moduleOptions = getModuleOptions();
const businessTypeOptions = getBusinessTypeOptions();

type TagType = 'danger' | 'info' | 'primary' | 'success' | 'warning';

function getTagType(value: any, options: any[]): TagType {
  const option = options.find((o) => o.value === value);
  return (option?.type as TagType) || 'info';
}

function getTagLabel(value: any, options: any[]): string {
  const option = options.find((o) => o.value === value);
  return option?.label || String(value ?? '-');
}

async function onDetail(row: OperationLog) {
  try {
    const log = await getOperationLogDetailApi(row.id);
    currentLog.value = log;
    detailDrawerRef.value?.open();
  } catch (error) {
    ElMessage.error($t('operationLog.getDetailError'));
    console.error($t('operationLog.getDetailError'), error);
  }
}

function onDelete(row: OperationLog) {
  ElMessageBox.confirm(
    $t('operationLog.deleteConfirm', [row.operator_name || '-']),
    $t('common.delete'),
    {
      confirmButtonText: $t('common.confirm'),
      cancelButtonText: $t('common.cancel'),
      type: 'warning',
    },
  )
    .then(async () => {
      try {
        await deleteOperationLogApi(row.id);
        ElMessage.success($t('operationLog.deleteSuccess'));
        refreshGrid();
      } catch {
        ElMessage.error($t('operationLog.deleteError'));
      }
    })
    .catch(() => {});
}

function onBatchDelete() {
  if (selectedRows.value.length === 0) {
    ElMessage.warning($t('operationLog.selectLogsToDelete'));
    return;
  }

  ElMessageBox.confirm(
    $t('operationLog.batchDeleteConfirm', [selectedRows.value.length]),
    $t('operationLog.batchDeleteTitle'),
    {
      confirmButtonText: $t('common.confirm'),
      cancelButtonText: $t('common.cancel'),
      type: 'warning',
    },
  )
    .then(async () => {
      try {
        const ids = selectedRows.value.map((row) => row.id);
        await batchDeleteOperationLogApi(ids);
        ElMessage.success($t('operationLog.deleteSuccess'));
        selectedRows.value = [];
        refreshGrid();
      } catch {
        ElMessage.error($t('operationLog.deleteError'));
      }
    })
    .catch(() => {});
}

function openCleanDialog() {
  getPreferencesConfigApi()
    .then((config) => {
      cleanDays.value = config?.logConfig?.retentionDays ?? 90;
    })
    .catch(() => {
      cleanDays.value = 90;
    })
    .finally(() => {
      cleanDialogVisible.value = true;
    });
}

async function onConfirmClean() {
  cleanLoading.value = true;
  try {
    const res = await cleanOperationLogsApi(cleanDays.value);
    ElMessage.success(
      $t('operationLog.cleanLogsSuccess', [res.data?.deleted_count || 0]),
    );
    cleanDialogVisible.value = false;
    refreshGrid();
  } catch {
    ElMessage.error($t('operationLog.cleanLogsError'));
  } finally {
    cleanLoading.value = false;
  }
}

async function getExportParams() {
  const formValues =
    gridApi.formApi && typeof gridApi.formApi.getValues === 'function'
      ? await gridApi.formApi.getValues()
      : {};
  return {
    operatorName: formValues.operatorName,
    module: formValues.module,
    businessType: formValues.businessType,
    status: formValues.status,
    method: formValues.method,
    keyword: formValues.keyword,
    clientIp: formValues.clientIp,
  };
}

async function onExport() {
  exportLoading.value = true;
  try {
    const params = await getExportParams();
    const blob = await exportOperationLogsApi(params);
    const url = window.URL.createObjectURL(blob as Blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'operation_logs.xlsx';
    link.click();
    window.URL.revokeObjectURL(url);
    ElMessage.success($t('operationLog.exportSuccess'));
  } catch {
    ElMessage.error($t('operationLog.exportError'));
  } finally {
    exportLoading.value = false;
  }
}

function handleSelectionChange(items: Record<string, any>[]) {
  selectedRows.value = items as OperationLog[];
}

const fetchOperationLogList = async (params: any) => {
  const res = await getOperationLogListApi({
    page: params.page.currentPage,
    pageSize: params.page.pageSize,
    operatorName: params.form?.operatorName,
    module: params.form?.module,
    businessType: params.form?.businessType,
    status: params.form?.status,
    method: params.form?.method,
    keyword: params.form?.keyword,
    clientIp: params.form?.clientIp,
  });
  return {
    items: res.items,
    total: res.total,
  };
};

const [Grid, gridApi] = useZqTable({
  gridOptions: {
    columns: useZqTableColumns(),
    border: true,
    stripe: true,
    showSelection: true,
    showIndex: true,
    proxyConfig: {
      autoLoad: true,
      ajax: {
        query: fetchOperationLogList,
      },
    },
    pagerConfig: {
      enabled: true,
      pageSize: 20,
    },
    toolbarConfig: {
      search: true,
      refresh: true,
      zoom: true,
      custom: true,
    },
  },
  formOptions: {
    schema: useSearchFormSchema(),
    submitOnChange: true,
  },
});

function refreshGrid() {
  gridApi.reload();
}
</script>

<template>
  <Page auto-content-height>
    <DetailDrawer ref="detailDrawerRef" :log="currentLog" />

    <ZqDialog
      v-model="cleanDialogVisible"
      :title="$t('operationLog.cleanLogsTitle')"
      width="420px"
      :confirm-loading="cleanLoading"
      @confirm="onConfirmClean"
    >
      <div class="flex items-center gap-3">
        <span>{{ $t('operationLog.retentionDays') }}</span>
        <ElInputNumber v-model="cleanDays" :min="1" :max="3650" />
      </div>
      <p class="mt-3 text-sm text-[var(--el-text-color-secondary)]">
        {{ $t('operationLog.cleanLogsConfirm', [cleanDays]) }}
      </p>
    </ZqDialog>

    <Grid @selection-change="handleSelectionChange">
      <template #toolbar-actions>
        <ElButton type="primary" plain :loading="exportLoading" @click="onExport">
          <Download class="size-4" />
          {{ $t('operationLog.exportLogs') }}
        </ElButton>
        <ElButton type="warning" plain @click="openCleanDialog">
          <Eraser class="size-4" />
          {{ $t('operationLog.cleanLogs') }}
        </ElButton>
        <ElButton type="danger" plain @click="onBatchDelete">
          <Trash2 class="size-4" />
          {{ $t('operationLog.batchDelete') }}
          {{ selectedRows.length > 0 ? `(${selectedRows.length})` : '' }}
        </ElButton>
      </template>

      <template #cell-module="{ row }">
        <ElTag :type="getTagType(row.module, moduleOptions)" size="small">
          {{ row.module_display || getTagLabel(row.module, moduleOptions) }}
        </ElTag>
      </template>

      <template #cell-business_type="{ row }">
        <ElTag
          :type="getTagType(row.business_type, businessTypeOptions)"
          size="small"
        >
          {{
            row.business_type_display ||
            getTagLabel(row.business_type, businessTypeOptions)
          }}
        </ElTag>
      </template>

      <template #cell-status="{ row }">
        <ElTag :type="getTagType(row.status, statusOptions)" size="small">
          {{ row.status_display || getTagLabel(row.status, statusOptions) }}
        </ElTag>
      </template>

      <template #cell-actions="{ row }">
        <ElButton link type="primary" :icon="FileText" @click="onDetail(row)">
          {{ $t('operationLog.detail') }}
        </ElButton>
        <ElButton link type="danger" :icon="Trash2" @click="onDelete(row)">
          {{ $t('common.delete') }}
        </ElButton>
      </template>
    </Grid>
  </Page>
</template>
