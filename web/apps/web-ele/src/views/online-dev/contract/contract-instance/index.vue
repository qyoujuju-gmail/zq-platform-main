<script lang="ts" setup>
import type {
  ContractInstanceListItem,
  ContractInstanceStatus,
} from '#/api/online-dev/contract';

/**
 * 合同管理页面
 */
import { ref } from 'vue';

import { Page } from '@vben/common-ui';
import {
  Check,
  Copy,
  Edit,
  Eye,
  FileText,
  Plus,
  Smartphone,
  Trash2,
  X,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage, ElMessageBox, ElTag } from 'element-plus';

import {
  cancelInstanceApi,
  completeInstanceApi,
  deleteInstanceApi,
  getInstanceListApi,
  submitInstanceApi,
} from '#/api/online-dev/contract';
import { useZqTable } from '#/components/zq-table';

import CreateDialog from './components/CreateDialog.vue';
import DetailDialog from './components/DetailDialog.vue';
import MobileSignDialog from './components/MobileSignDialog.vue';

defineOptions({ name: 'ContractInstanceManager' });

// 弹窗状态
const showCreateDialog = ref(false);
const showDetailDialog = ref(false);
const showMobileSignDialog = ref(false);
const detailId = ref<null | string>(null);
const mobileSignContractId = ref<null | string>(null);
const mobileSignContractTitle = ref('');

// 编辑弹窗状态
const editContractId = ref<null | string>(null);
const editMode = ref<'copy' | 'create' | 'edit'>('create');

// 选中的行
const selectedRows = ref<ContractInstanceListItem[]>([]);

// 状态标签配置
const statusConfig: Record<
  ContractInstanceStatus,
  { label: string; type: 'danger' | 'info' | 'success' | 'warning' }
> = {
  canceled: { type: 'info', label: $t('contract.statusCanceled') },
  completed: { type: 'success', label: $t('contract.statusCompleted') },
  draft: { type: 'info', label: $t('contract.statusDraft') },
  expired: { type: 'danger', label: $t('contract.statusExpired') },
  pending: { type: 'warning', label: $t('contract.statusPending') },
  signing: { type: 'warning', label: $t('contract.statusSigning') },
};

// 数据查询函数
const fetchInstanceList = async (params: any) => {
  const res = await getInstanceListApi({
    page: params.page.currentPage,
    pageSize: params.page.pageSize,
    title: params.form?.title,
    contract_no: params.form?.contract_no,
    status: params.form?.status,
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
      { key: 'contract_no', title: $t('contract.contractNo'), width: 160 },
      { key: 'title', title: $t('contract.contractTitle'), minWidth: 200 },
      {
        key: 'template_name',
        title: $t('contract.templateNameUsed'),
        width: 150,
      },
      {
        key: 'status',
        title: $t('contract.statusLabel'),
        width: 100,
        align: 'center',
      },
      { key: 'creator_name', title: $t('contract.creatorName'), width: 100 },
      {
        key: 'created_at',
        title: $t('contract.createdTimeInstance'),
        width: 170,
      },
      { key: 'completed_at', title: $t('contract.completedTime'), width: 170 },
      {
        key: 'actions',
        title: $t('contract.actions'),
        width: 410,
        fixed: 'right',
        align: 'left',
      },
    ],
    border: true,
    stripe: true,
    showSelection: true,
    showIndex: true,
    proxyConfig: {
      autoLoad: true,
      ajax: {
        query: fetchInstanceList,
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
        fieldName: 'title',
        label: $t('contract.contractTitle'),
        component: 'Input',
        componentProps: {
          placeholder: $t('contract.inputContractTitle'),
        },
      },
      {
        fieldName: 'contract_no',
        label: $t('contract.contractNo'),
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
            { label: $t('contract.statusPending'), value: 'pending' },
            { label: $t('contract.statusSigning'), value: 'signing' },
            { label: $t('contract.statusCompleted'), value: 'completed' },
            { label: $t('contract.statusCanceled'), value: 'canceled' },
            { label: $t('contract.statusExpired'), value: 'expired' },
          ],
        },
      },
    ],
    showCollapseButton: false,
    submitOnChange: false,
  },
});

// 处理选择变更
function handleSelectionChange(rows: ContractInstanceListItem[]) {
  selectedRows.value = rows;
}

// 操作函数
function handleCreate() {
  editContractId.value = null;
  editMode.value = 'create';
  showCreateDialog.value = true;
}

function handleEdit(row: ContractInstanceListItem) {
  editContractId.value = row.id;
  editMode.value = 'edit';
  showCreateDialog.value = true;
}

function handleCopy(row: ContractInstanceListItem) {
  editContractId.value = row.id;
  editMode.value = 'copy';
  showCreateDialog.value = true;
}

function handleView(row: ContractInstanceListItem) {
  detailId.value = row.id;
  showDetailDialog.value = true;
}

async function handleSubmit(row: ContractInstanceListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.submitConfirm'),
      $t('contract.submitConfirmTitle'),
      {
        type: 'info',
      },
    );
    await submitInstanceApi(row.id);
    ElMessage.success($t('contract.submitSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleComplete(row: ContractInstanceListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.completeConfirm'),
      $t('contract.completeConfirmTitle'),
      {
        type: 'info',
      },
    );
    await completeInstanceApi(row.id);
    ElMessage.success($t('contract.completeSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleCancel(row: ContractInstanceListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.cancelConfirm'),
      $t('contract.cancelConfirmTitle'),
      {
        type: 'warning',
      },
    );
    await cancelInstanceApi(row.id);
    ElMessage.success($t('contract.cancelSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

async function handleDelete(row: ContractInstanceListItem) {
  try {
    await ElMessageBox.confirm(
      $t('contract.deleteConfirm'),
      $t('contract.deleteConfirmTitle'),
      {
        type: 'warning',
      },
    );
    await deleteInstanceApi(row.id);
    ElMessage.success($t('contract.deleteSuccess'));
    gridApi.reload();
  } catch {
    // 用户取消
  }
}

function handleSaved() {
  gridApi.reload();
}

// 手机签署
function handleMobileSign(row: ContractInstanceListItem) {
  mobileSignContractId.value = row.id;
  mobileSignContractTitle.value = row.title;
  showMobileSignDialog.value = true;
}
</script>

<template>
  <Page auto-content-height>
    <Grid @selection-change="handleSelectionChange">
      <!-- 工具栏操作按钮 -->
      <template #toolbar-actions>
        <ElButton type="primary" :icon="Plus" @click="handleCreate">
          {{ $t('contract.createContract') }}
        </ElButton>
      </template>

      <!-- 状态列 -->
      <template #cell-status="{ row }">
        <ElTag
          :type="
            statusConfig[row.status as ContractInstanceStatus]?.type || 'info'
          "
          size="small"
        >
          {{
            statusConfig[row.status as ContractInstanceStatus]?.label ||
            row.status
          }}
        </ElTag>
      </template>

      <!-- 完成时间列 -->
      <template #cell-completed_at="{ row }">
        {{ row.completed_at || '-' }}
      </template>

      <!-- 操作列 -->
      <template #cell-actions="{ row }">
        <ElButton link type="primary" :icon="Eye" @click="handleView(row)">
          {{ $t('contract.view') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'draft'"
          link
          type="primary"
          :icon="Edit"
          @click="handleEdit(row)"
        >
          {{ $t('contract.edit') }}
        </ElButton>
        <ElButton link type="primary" :icon="Copy" @click="handleCopy(row)">
          {{ $t('contract.copy') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'pending' || row.status === 'signing'"
          link
          type="primary"
          :icon="Smartphone"
          @click="handleMobileSign(row)"
        >
          {{ $t('contract.mobileSign') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'draft'"
          link
          type="success"
          :icon="FileText"
          @click="handleSubmit(row)"
        >
          {{ $t('contract.submit') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'signing'"
          link
          type="success"
          :icon="Check"
          @click="handleComplete(row)"
        >
          {{ $t('contract.complete') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'draft' || row.status === 'pending'"
          link
          type="warning"
          :icon="X"
          @click="handleCancel(row)"
        >
          {{ $t('contract.cancel') }}
        </ElButton>
        <ElButton
          v-if="row.status === 'draft' || row.status === 'canceled'"
          link
          type="danger"
          :icon="Trash2"
          @click="handleDelete(row)"
        >
          {{ $t('contract.delete') }}
        </ElButton>
      </template>
    </Grid>

    <!-- 创建/编辑/复制合同弹窗 -->
    <CreateDialog
      v-model="showCreateDialog"
      :contract-id="editContractId"
      :mode="editMode"
      @saved="handleSaved"
    />

    <!-- 合同详情弹窗 -->
    <DetailDialog v-model="showDetailDialog" :contract-id="detailId" />

    <!-- 手机签署弹窗 -->
    <MobileSignDialog
      v-model="showMobileSignDialog"
      :contract-id="mobileSignContractId"
      :contract-title="mobileSignContractTitle"
    />
  </Page>
</template>
