<script lang="ts" setup>
import type {
  ContractTemplateListItem,
  ContractTemplateStatus,
} from '#/api/online-dev/contract';

/**
 * 合同模板管理页面
 */
import { ref } from 'vue';

import { Page } from '@vben/common-ui';
import { Copy, Edit, Play, Plus, Square, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage, ElMessageBox, ElTag } from 'element-plus';

import {
  batchDeleteTemplatesApi,
  copyTemplateApi,
  deleteTemplateApi,
  disableTemplateApi,
  getTemplateListApi,
  publishTemplateApi,
} from '#/api/online-dev/contract';
import { useZqTable } from '#/components/zq-table';

import TemplateDialog from './components/TemplateDialog.vue';

defineOptions({ name: 'ContractTemplateManager' });

// 弹窗状态
const showDialog = ref(false);
const dialogMode = ref<'add' | 'edit' | 'view'>('add');
const editingId = ref<null | string>(null);

// 选中的行
const selectedRows = ref<ContractTemplateListItem[]>([]);

// 状态标签配置
const statusConfig: Record<
  ContractTemplateStatus,
  { label: string; type: 'danger' | 'info' | 'success' | 'warning' }
> = {
  disabled: { type: 'warning', label: $t('contract.statusDisabled') },
  draft: { type: 'info', label: $t('contract.statusDraft') },
  published: { type: 'success', label: $t('contract.statusPublished') },
};

// 分类映射
const categoryMap: Record<string, string> = {
  sales: $t('contract.categorySales'),
  purchase: $t('contract.categoryPurchase'),
  labor: $t('contract.categoryLabor'),
  lease: $t('contract.categoryLease'),
  service: $t('contract.categoryService'),
  other: $t('contract.categoryOther'),
};

// 数据查询函数
const fetchTemplateList = async (params: any) => {
  const res = await getTemplateListApi({
    page: params.page.currentPage,
    pageSize: params.page.pageSize,
    name: params.form?.name,
    code: params.form?.code,
    status: params.form?.status,
    category: params.form?.category,
  });
  return {
    items: res.items,
    total: res.total,
  };
};

// 使用 ZqTable
const [Grid, gridApi] = useZqTable({
  gridOptions: {
    columns: [
      { key: 'name', title: $t('contract.templateName'), minWidth: 150 },
      { key: 'code', title: $t('contract.templateCode'), minWidth: 120 },
      { key: 'category', title: $t('contract.categoryLabel2'), width: 100 },
      {
        key: 'status',
        title: $t('contract.statusLabel'),
        width: 100,
        align: 'center',
      },
      {
        key: 'version',
        title: $t('contract.version'),
        width: 80,
        align: 'center',
      },
      {
        key: 'sys_create_datetime',
        title: $t('contract.createTimeTemplate'),
        width: 170,
      },
      {
        key: 'actions',
        title: $t('contract.actions'),
        width: 280,
        fixed: 'right',
        align: 'center',
      },
    ],
    border: true,
    stripe: true,
    showSelection: true,
    showIndex: true,
    proxyConfig: {
      autoLoad: true,
      ajax: {
        query: fetchTemplateList,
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
    schema: [
      {
        fieldName: 'name',
        label: $t('contract.templateName'),
        component: 'Input',
        componentProps: {
          placeholder: $t('contract.inputContractTitle'),
        },
      },
      {
        fieldName: 'code',
        label: $t('contract.templateCode'),
        component: 'Input',
        componentProps: {
          placeholder: $t('contract.inputContractNo'),
        },
      },
      {
        fieldName: 'status',
        label: $t('contract.statusLabel'),
        component: 'Select',
        componentProps: {
          placeholder: $t('contract.pleaseSelectTemplate'),
          options: [
            { label: $t('contract.statusDraft'), value: 'draft' },
            { label: $t('contract.statusPublished'), value: 'published' },
            { label: $t('contract.statusDisabled'), value: 'disabled' },
          ],
        },
      },
    ],
    showCollapseButton: false,
    submitOnChange: false,
  },
});

// 处理选择变更
function handleSelectionChange(rows: ContractTemplateListItem[]) {
  selectedRows.value = rows;
}

// 操作函数
function handleAdd() {
  dialogMode.value = 'add';
  editingId.value = null;
  showDialog.value = true;
}

function handleEdit(row: ContractTemplateListItem) {
  dialogMode.value = 'edit';
  editingId.value = row.id;
  showDialog.value = true;
}

async function handleDelete(row: ContractTemplateListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.deleteConfirm'),
      $t('contract.deleteConfirmTitle'),
      {
        type: 'warning',
      },
    );
    await deleteTemplateApi(row.id);
    ElMessage.success($t('contract.deleteSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleBatchDelete() {
  if (selectedRows.value.length === 0) {
    ElMessage.warning($t('contract.selectNothingWarning'));
    return;
  }

  try {
    await ElMessageBox.confirm(
      $t('contract.batchDeleteConfirm').replace(
        '{count}',
        selectedRows.value.length.toString(),
      ),
      $t('contract.batchDeleteConfirmTitle'),
      { type: 'warning' },
    );
    const ids = selectedRows.value.map((row) => row.id);
    await batchDeleteTemplatesApi(ids);
    ElMessage.success($t('contract.deleteSuccess'));
    selectedRows.value = [];
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handlePublish(row: ContractTemplateListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.publishConfirm'),
      $t('contract.publishConfirmTitle'),
      {
        type: 'info',
      },
    );
    await publishTemplateApi(row.id);
    ElMessage.success($t('contract.publishSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleDisable(row: ContractTemplateListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.disableConfirm'),
      $t('contract.disableConfirmTitle'),
      {
        type: 'warning',
      },
    );
    await disableTemplateApi(row.id);
    ElMessage.success($t('contract.disableSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleCopy(row: ContractTemplateListItem) {
  try {
    const { value: newCode } = await ElMessageBox.prompt(
      $t('contract.copyPrompt'),
      $t('contract.copyTemplate'),
      {
        confirmButtonText: $t('contract.copyConfirm'),
        cancelButtonText: $t('contract.copyCancel'),
        inputPattern: /^[a-z]\w*$/i,
        inputErrorMessage: $t('contract.copyCodePattern'),
        inputValue: `${row.code}_copy`,
      },
    );

    await copyTemplateApi(row.id, newCode, `${row.name}_副本`);
    ElMessage.success($t('contract.copiedSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

function handleSaved() {
  gridApi.reload();
}
</script>

<template>
  <Page auto-content-height>
    <Grid @selection-change="handleSelectionChange">
      <!-- 工具栏操作按钮 -->
      <template #toolbar-actions>
        <ElButton type="primary" :icon="Plus" @click="handleAdd">
          {{ $t('contract.addTemplate') }}
        </ElButton>
        <ElButton
          :disabled="selectedRows.length === 0"
          type="danger"
          plain
          :icon="Trash2"
          @click="handleBatchDelete"
        >
          {{
            selectedRows.length > 0
              ? `${$t('contract.batchDelete')} (${selectedRows.length})`
              : $t('contract.batchDelete')
          }}
        </ElButton>
      </template>

      <!-- 分类列 -->
      <template #cell-category="{ row }">
        {{ categoryMap[row.category] || row.category || '-' }}
      </template>

      <!-- 状态列 -->
      <template #cell-status="{ row }">
        <ElTag
          :type="
            statusConfig[row.status as ContractTemplateStatus]?.type || 'info'
          "
          size="small"
        >
          {{
            statusConfig[row.status as ContractTemplateStatus]?.label ||
            row.status
          }}
        </ElTag>
      </template>

      <!-- 版本列 -->
      <template #cell-version="{ row }"> v{{ row.version }} </template>

      <!-- 操作列 -->
      <template #cell-actions="{ row }">
        <ElButton link type="primary" :icon="Edit" @click="handleEdit(row)">
          {{ $t('contract.edit') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'draft' || row.status === 'disabled'"
          link
          type="success"
          :icon="Play"
          @click="handlePublish(row)"
        >
          {{ $t('contract.publish') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'published'"
          link
          type="warning"
          :icon="Square"
          @click="handleDisable(row)"
        >
          {{ $t('contract.disable') }}
        </ElButton>
        <ElButton link type="info" :icon="Copy" @click="handleCopy(row)">
          {{ $t('contract.copy') }}
        </ElButton>
        <ElButton link type="danger" :icon="Trash2" @click="handleDelete(row)">
          {{ $t('contract.delete') }}
        </ElButton>
      </template>
    </Grid>

    <!-- 模板弹窗 -->
    <TemplateDialog
      v-model="showDialog"
      :mode="dialogMode"
      :edit-id="editingId"
      @saved="handleSaved"
    />
  </Page>
</template>
