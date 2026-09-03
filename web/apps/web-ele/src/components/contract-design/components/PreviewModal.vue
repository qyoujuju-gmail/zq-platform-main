<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';

import { Download, Eye } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElIcon,
  ElMessage,
  ElScrollbar,
} from 'element-plus';
import { storeToRefs } from 'pinia';

import { useContractDesignStore } from '../store/contractDesignStore';
import { exportPagesToPdf } from '../utils/exportPdf';
import ElementRenderer from './ElementRenderer.vue';

const props = defineProps<{
  visible: boolean;
}>();

const emit = defineEmits<{
  (e: 'update:visible', value: boolean): void;
}>();

const store = useContractDesignStore();
const { templateConfig } = storeToRefs(store);

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val),
});

// 导出中状态
const exporting = ref(false);

// 页面元素引用数组
const pageRefs = ref<HTMLElement[]>([]);

// 隐藏的测量容器引用
const measureContainerRef = ref<HTMLElement | null>(null);

// 页面尺寸映射
const pageSizeMap = {
  A4: { width: 794, height: 1123 },
  A5: { width: 559, height: 794 },
  Letter: { width: 816, height: 1056 },
};

// 页面数量
const pageCount = ref(1);

// 单页样式（完整页面，包含边距）
const pageStyle = computed(() => {
  const size = pageSizeMap[templateConfig.value.pageSize];
  const margin = templateConfig.value.pageMargin;
  return {
    width: `${size.width}px`,
    height: `${size.height}px`,
    padding: `${margin.top}px ${margin.right}px ${margin.bottom}px ${margin.left}px`,
  };
});

// 内容区域高度（不含边距）
const contentHeight = computed(() => {
  const size = pageSizeMap[templateConfig.value.pageSize];
  const margin = templateConfig.value.pageMargin;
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

// 监听弹窗打开时计算页数
watch(dialogVisible, (val) => {
  if (val) {
    pageRefs.value = [];
    nextTick(() => {
      calculatePages();
    });
  }
});

// 导出 PDF
const handleExportPdf = async () => {
  if (pageRefs.value.length === 0) {
    ElMessage.error($t('contract-design.exportFailed'));
    return;
  }

  exporting.value = true;
  try {
    // 获取所有页面元素
    const pages = pageRefs.value.filter(Boolean);

    await exportPagesToPdf(pages, {
      filename: `${templateConfig.value.name || $t('contract-design.contract')}-${Date.now()}.pdf`,
      pageSize: templateConfig.value.pageSize,
    });
    ElMessage.success($t('contract-design.exportSuccess'));
  } catch (error) {
    console.error('Export PDF failed:', error);
    ElMessage.error($t('contract-design.exportFailed'));
  } finally {
    exporting.value = false;
  }
};
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="$t('contract-design.contractPreview')"
    width="900px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <template #header>
      <div class="flex items-center gap-2">
        <ElIcon :size="18" class="text-[var(--el-color-primary)]">
          <Eye />
        </ElIcon>
        <span
          >{{ $t('contract-design.contractPreview') }} -
          {{ templateConfig.name }}</span
        >
        <span
          v-if="pageCount > 1"
          class="ml-2 rounded bg-[var(--el-color-primary-light-9)] px-2 py-0.5 text-xs text-[var(--el-color-primary)]"
        >
          {{ $t('contract-design.totalPages', { count: pageCount }) }}
        </span>
      </div>
    </template>

    <ElScrollbar max-height="70vh">
      <div class="preview-pages-container bg-[var(--el-fill-color-light)] p-6">
        <!-- 隐藏的测量容器，用于计算总高度 -->
        <div
          ref="measureContainerRef"
          class="measure-container"
          :style="{
            width: `${pageSizeMap[templateConfig.pageSize].width - templateConfig.pageMargin.left - templateConfig.pageMargin.right}px`,
          }"
        >
          <div
            v-for="element in templateConfig.elements"
            :key="`measure-${element.id}`"
            class="preview-element"
          >
            <ElementRenderer :element="element" :is-design="false" />
          </div>
        </div>

        <!-- 多页显示 -->
        <div class="preview-pages flex flex-col items-center gap-6">
          <template v-if="templateConfig.elements.length > 0">
            <div
              v-for="page in pageCount"
              :key="page"
              class="preview-page relative"
            >
              <!-- 页码标签 -->
              <div class="page-number">
                {{
                  $t('contract-design.pageLabel', {
                    current: page,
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
                    <div
                      v-for="element in templateConfig.elements"
                      :key="`page-${page}-${element.id}`"
                      class="preview-element"
                    >
                      <ElementRenderer :element="element" :is-design="false" />
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </template>
          <div
            v-else
            :ref="(el) => setPageRef(el, 0)"
            class="preview-paper flex items-center justify-center bg-[var(--el-bg-color)] shadow-lg"
            :style="pageStyle"
          >
            <span class="text-[var(--el-text-color-placeholder)]">{{
              $t('contract-design.noContent')
            }}</span>
          </div>
        </div>
      </div>
    </ElScrollbar>

    <template #footer>
      <ElButton @click="dialogVisible = false">
        {{ $t('contract-design.close') }}
      </ElButton>
      <ElButton type="primary" :loading="exporting" @click="handleExportPdf">
        <ElIcon v-if="!exporting" class="mr-1"><Download /></ElIcon>
        {{
          exporting
            ? $t('contract-design.exporting')
            : $t('contract-design.exportPdf')
        }}
      </ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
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
