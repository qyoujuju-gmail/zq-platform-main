<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type {
  ContractInstance,
  ContractInstanceStatus,
  ContractLog,
} from '#/api/online-dev/contract';

/**
 * 合同详情弹窗
 */
import { computed, nextTick, ref, watch } from 'vue';

import { Check, Download } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDescriptions,
  ElDescriptionsItem,
  ElIcon,
  ElMessage,
  ElScrollbar,
  ElTabPane,
  ElTabs,
  ElTag,
  ElTimeline,
  ElTimelineItem,
} from 'element-plus';

import {
  completeInstanceApi,
  getInstanceDetailApi,
  getInstanceLogsApi,
  signInstanceApi,
} from '#/api/online-dev/contract';
import {
  ContractRenderer,
  ElementRenderer,
} from '#/components/contract-design/index';
import { exportPagesToPdf } from '#/components/contract-design/utils/exportPdf';

const props = defineProps<{
  contractId?: null | string;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
}>();

const visible = defineModel<boolean>({ default: false });

// 合同数据
const contract = ref<ContractInstance | null>(null);
const logs = ref<ContractLog[]>([]);
const loading = ref(false);

// 当前 Tab
const activeTab = ref('preview');

// 导出状态
const exporting = ref(false);

// 分页相关
const pageRefs = ref<HTMLElement[]>([]);
const measureContainerRef = ref<HTMLElement | null>(null);
const pageCount = ref(1);

// 页面尺寸映射
const pageSizeMap = {
  A4: { width: 794, height: 1123 },
  A5: { width: 559, height: 794 },
  Letter: { width: 816, height: 1056 },
};

// 单页样式（完整页面，包含边距）
const pageStyle = computed(() => {
  if (!templateConfig.value) return {};
  const size =
    pageSizeMap[templateConfig.value.pageSize as keyof typeof pageSizeMap] ||
    pageSizeMap.A4;
  const margin = templateConfig.value.pageMargin || {
    top: 60,
    right: 40,
    bottom: 60,
    left: 40,
  };
  return {
    width: `${size.width}px`,
    height: `${size.height}px`,
    padding: `${margin.top}px ${margin.right}px ${margin.bottom}px ${margin.left}px`,
  };
});

// 内容区域高度（不含边距）
const contentHeight = computed(() => {
  if (!templateConfig.value) return 1000;
  const size =
    pageSizeMap[templateConfig.value.pageSize as keyof typeof pageSizeMap] ||
    pageSizeMap.A4;
  const margin = templateConfig.value.pageMargin || {
    top: 60,
    right: 40,
    bottom: 60,
    left: 40,
  };
  return size.height - margin.top - margin.bottom;
});

// 计算页数
const calculatePages = () => {
  nextTick(() => {
    if (!measureContainerRef.value) return;
    const totalHeight = measureContainerRef.value.scrollHeight;
    const pageContentHeight = contentHeight.value;
    pageCount.value = Math.max(1, Math.ceil(totalHeight / pageContentHeight));
  });
};

// 设置页面引用
const setPageRef = (el: any, index: number) => {
  if (el) {
    pageRefs.value[index] = el;
  }
};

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

// 操作类型标签
const actionLabels: Record<string, string> = {
  cancel: $t('contract.cancel'),
  complete: $t('contract.complete'),
  create: $t('contract.createContract'),
  export: $t('contract.delete'),
  reject: $t('contract.cancel'),
  sign: $t('contract.submit'),
  submit: $t('contract.submit'),
  update: $t('contract.edit'),
  view: $t('contract.view'),
};

// 模板配置
const templateConfig = computed(() => {
  if (!contract.value) return null;
  return contract.value.contract_config;
});

// 签名数据映射
const signatureMap = computed(() => {
  return contract.value?.signature_data || {};
});

// 变量数据映射
const variableMap = computed(() => {
  return contract.value?.variable_data || {};
});

// 是否可签署
const canSign = computed(() => {
  return (
    contract.value?.status === 'pending' || contract.value?.status === 'signing'
  );
});

// 加载合同数据
async function loadContract() {
  if (!props.contractId) return;

  loading.value = true;
  try {
    const [contractData, logsData] = await Promise.all([
      getInstanceDetailApi(props.contractId),
      getInstanceLogsApi(props.contractId),
    ]);
    contract.value = contractData;
    logs.value = logsData;
  } catch (error) {
    console.error('Load contract failed:', error);
    ElMessage.error($t('contract.loadContractFailed'));
  } finally {
    loading.value = false;
  }
}

// 处理签名
async function handleSign(elementId: string, signatureData: string) {
  if (!contract.value) return;

  try {
    await signInstanceApi(contract.value.id, {
      element_id: elementId,
      signature_image: signatureData,
    });
    ElMessage.success($t('contract.submitSuccess'));
    loadContract();
  } catch (error: any) {
    console.error('Sign failed:', error);
    ElMessage.error(error.message || $t('contract.saveFailed'));
  }
}

// 完成合同
async function handleComplete() {
  if (!contract.value) return;

  try {
    await completeInstanceApi(contract.value.id);
    ElMessage.success($t('contract.completeSuccess'));
    loadContract();
  } catch (error: any) {
    console.error('Complete failed:', error);
    ElMessage.error(error.message || $t('contract.saveFailed'));
  }
}

// 导出 PDF
async function handleExportPdf() {
  if (pageRefs.value.length === 0 || !contract.value) {
    ElMessage.error($t('contract.saveFailed'));
    return;
  }

  exporting.value = true;
  try {
    // 获取所有页面元素
    const pages = pageRefs.value.filter(Boolean);

    await exportPagesToPdf(pages, {
      filename: `${contract.value.title}.pdf`,
      pageSize: templateConfig.value?.pageSize || 'A4',
    });
    ElMessage.success($t('contract.saveSuccess'));
  } catch (error) {
    console.error('Export failed:', error);
    ElMessage.error($t('contract.saveFailed'));
  } finally {
    exporting.value = false;
  }
}

// 监听弹窗打开
watch(visible, (val) => {
  if (val && props.contractId) {
    activeTab.value = 'preview';
    pageRefs.value = [];
    loadContract();
  }
});

// 监听合同数据加载完成后计算页数
watch(contract, (val) => {
  if (val) {
    nextTick(() => {
      calculatePages();
    });
  }
});
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('contract.contractDetail')"
    width="90%"
    :loading="loading"
    :show-footer="false"
    :show-fullscreen-button="true"
    :default-fullscreen="true"
  >
    <div class="contract-detail-content">
      <ElTabs v-model="activeTab">
        <!-- 合同预览 -->
        <ElTabPane :label="$t('contract.contractPreview')" name="preview">
          <div class="flex gap-4">
            <!-- 左侧：合同内容 -->
            <div
              class="flex-1 overflow-hidden rounded border border-[var(--el-border-color)]"
            >
              <ElScrollbar height="calc(100vh - 190px)">
                <div
                  class="preview-pages-container bg-[var(--el-fill-color-light)]"
                >
                  <!-- 隐藏的测量容器，用于计算总高度 -->
                  <div
                    v-if="templateConfig"
                    ref="measureContainerRef"
                    class="measure-container"
                    :style="{
                      width: `${(pageSizeMap[templateConfig.pageSize as keyof typeof pageSizeMap] || pageSizeMap.A4).width - (templateConfig.pageMargin?.left || 40) - (templateConfig.pageMargin?.right || 40)}px`,
                    }"
                  >
                    <div
                      v-for="element in templateConfig.elements"
                      :key="`measure-${element.id}`"
                      class="preview-element"
                    >
                      <ElementRenderer
                        :element="element"
                        :is-design="false"
                        :variables="variableMap"
                      />
                    </div>
                  </div>

                  <!-- 多页显示（用于导出 PDF） -->
                  <div class="preview-pages flex flex-col items-center gap-6">
                    <template
                      v-if="
                        templateConfig && templateConfig.elements.length > 0
                      "
                    >
                      <div
                        v-for="page in pageCount"
                        :key="page"
                        class="preview-page relative"
                      >
                        <!-- 页码标签 -->
                        <div class="page-number">
                          {{
                            $t('contract.pageNumber', {
                              page,
                              total: pageCount,
                            })
                          }}
                        </div>

                        <!-- 页面内容（完整的一页，包含边距） -->
                        <div
                          :ref="(el) => setPageRef(el, page - 1)"
                          class="preview-paper bg-[var(--el-bg-color)] shadow-lg"
                          :style="pageStyle"
                        >
                          <div class="preview-content-wrapper">
                            <div
                              class="preview-content"
                              :style="{
                                marginTop: `-${(page - 1) * contentHeight}px`,
                              }"
                            >
                              <!-- 使用 ContractRenderer 支持签名交互 -->
                              <ContractRenderer
                                :config="templateConfig"
                                :variables="variableMap"
                                :signatures="signatureMap"
                                :signable="canSign"
                                @sign="handleSign"
                              />
                            </div>
                          </div>
                        </div>
                      </div>
                    </template>
                    <div
                      v-else-if="templateConfig"
                      :ref="(el) => setPageRef(el, 0)"
                      class="preview-paper flex items-center justify-center bg-[var(--el-bg-color)] shadow-lg"
                      :style="pageStyle"
                    >
                      <span class="text-[var(--el-text-color-placeholder)]">{{
                        $t('contract.noContent')
                      }}</span>
                    </div>
                  </div>
                </div>
              </ElScrollbar>
            </div>

            <!-- 右侧：合同信息 -->
            <div class="w-80 flex-shrink-0">
              <ElDescriptions :column="1" border size="small" class="mb-4">
                <ElDescriptionsItem :label="$t('contract.contractNumber')">
                  {{ contract?.contract_no }}
                </ElDescriptionsItem>
                <ElDescriptionsItem :label="$t('contract.contractTitle')">
                  {{ contract?.title }}
                </ElDescriptionsItem>
                <ElDescriptionsItem :label="$t('contract.status')">
                  <ElTag
                    v-if="contract"
                    :type="statusConfig[contract.status]?.type || 'info'"
                    size="small"
                  >
                    {{
                      statusConfig[contract.status]?.label || contract.status
                    }}
                  </ElTag>
                </ElDescriptionsItem>
                <ElDescriptionsItem :label="$t('contract.usedTemplate')">
                  {{ contract?.template_name }}
                </ElDescriptionsItem>
                <ElDescriptionsItem :label="$t('contract.creator')">
                  {{ contract?.creator_name }}
                </ElDescriptionsItem>
                <ElDescriptionsItem :label="$t('contract.createdTime')">
                  {{ contract?.created_at }}
                </ElDescriptionsItem>
                <ElDescriptionsItem
                  v-if="contract?.completed_at"
                  :label="$t('contract.completedTime')"
                >
                  {{ contract?.completed_at }}
                </ElDescriptionsItem>
              </ElDescriptions>

              <!-- 操作按钮 -->
              <div class="space-y-2">
                <ElButton
                  v-if="contract?.status === 'signing'"
                  type="primary"
                  class="w-full"
                  @click="handleComplete"
                >
                  <ElIcon class="mr-1"><Check /></ElIcon>
                  {{ $t('contract.completeSign') }}
                </ElButton>
                <ElButton
                  class="w-full"
                  :loading="exporting"
                  @click="handleExportPdf"
                >
                  <ElIcon class="mr-1"><Download /></ElIcon>
                  {{ $t('contract.exportPdf') }}
                </ElButton>
              </div>
            </div>
          </div>
        </ElTabPane>

        <!-- 操作日志 -->
        <ElTabPane :label="$t('contract.operationLog')" name="logs">
          <ElScrollbar height="calc(80vh - 200px)">
            <ElTimeline v-if="logs.length > 0" class="p-4">
              <ElTimelineItem
                v-for="log in logs"
                :key="log.id"
                :timestamp="log.sys_create_datetime"
                placement="top"
              >
                <div
                  class="rounded border border-[var(--el-border-color)] bg-[var(--el-bg-color)] p-3"
                >
                  <div class="mb-1 flex items-center gap-2">
                    <span class="font-medium">{{ log.operator_name }}</span>
                    <ElTag size="small" type="info">
                      {{ actionLabels[log.action] || log.action }}
                    </ElTag>
                  </div>
                  <div
                    v-if="log.comment"
                    class="text-sm text-[var(--el-text-color-secondary)]"
                  >
                    {{ log.comment }}
                  </div>
                </div>
              </ElTimelineItem>
            </ElTimeline>
            <div
              v-else
              class="flex h-40 items-center justify-center text-[var(--el-text-color-placeholder)]"
            >
              {{ $t('contract.noOperationLog') }}
            </div>
          </ElScrollbar>
        </ElTabPane>
      </ElTabs>
    </div>
  </ZqDialog>
</template>

<style scoped>
.contract-detail-content {
  min-height: 400px;
}

:deep(.contract-detail-dialog .el-dialog__body) {
  padding: 16px;
}

.preview-element {
  margin-bottom: 4px;
}

.preview-page {
  position: relative;
}

.preview-paper {
  box-sizing: border-box;
  overflow: hidden;
}

.preview-content-wrapper {
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.page-number {
  position: absolute;
  top: -24px;
  right: 0;
  padding: 2px 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-bg-color);
  border-radius: 4px;
}

/* 隐藏测量容器 */
.measure-container {
  position: absolute;
  top: 0;
  left: -9999px;
  visibility: hidden;
}
</style>
