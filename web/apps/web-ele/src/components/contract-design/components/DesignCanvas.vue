<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';

import {
  Code,
  Download,
  Eye,
  FileText,
  RotateCcw,
  RotateCw,
  Save,
  Trash2,
  Upload,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElIcon,
  ElScrollbar,
  ElTooltip,
} from 'element-plus';
import { storeToRefs } from 'pinia';
import draggable from 'vuedraggable';

import { useContractDesignStore } from '../store/contractDesignStore';
import ElementWrapper from './ElementWrapper.vue';

const emit = defineEmits<{
  (e: 'preview'): void;
  (e: 'view-code'): void;
  (e: 'clear'): void;
  (e: 'import'): void;
  (e: 'export'): void;
  (e: 'save'): void;
}>();

const store = useContractDesignStore();
const { templateConfig, canUndo, canRedo, isDragging } = storeToRefs(store);

// 页面尺寸映射（单位：px，96dpi）
const pageSizeMap = {
  A4: { width: 794, height: 1123 },
  A5: { width: 559, height: 794 },
  Letter: { width: 816, height: 1056 },
};

// 画布引用
const canvasPaperRef = ref<HTMLElement | null>(null);

// 分页线位置列表
const pageBreakLines = ref<number[]>([]);

// 计算内容区域高度（减去上下边距）
const contentAreaHeight = computed(() => {
  const size = pageSizeMap[templateConfig.value.pageSize];
  const margin = templateConfig.value.pageMargin;
  return size.height - margin.top - margin.bottom;
});

// 画布样式
const canvasStyle = computed(() => {
  const size = pageSizeMap[templateConfig.value.pageSize];
  const margin = templateConfig.value.pageMargin;
  return {
    width: `${size.width}px`,
    minHeight: `${size.height}px`,
    padding: `${margin.top}px ${margin.right}px ${margin.bottom}px ${margin.left}px`,
  };
});

// 计算分页线位置
const calculatePageBreaks = () => {
  if (!canvasPaperRef.value) return;

  const pageHeight = pageSizeMap[templateConfig.value.pageSize].height;
  const margin = templateConfig.value.pageMargin;

  // 获取内容区域的实际高度（不包含 padding）
  const contentEl = canvasPaperRef.value.querySelector(
    '.sortable-content',
  ) as HTMLElement;
  const actualContentHeight = contentEl ? contentEl.scrollHeight : 0;

  // 每页内容区域高度（不含边距）
  const pageContentHeight = pageHeight - margin.top - margin.bottom;

  // 计算需要多少页
  const pageCount = Math.ceil(actualContentHeight / pageContentHeight);

  // 生成分页线位置
  // 分页线应该在每页内容区域结束的位置（相对于画布顶部）
  const lines: number[] = [];
  for (let i = 1; i < pageCount; i++) {
    // 分页线位置 = 顶部边距 + 每页内容高度 * 页数
    lines.push(margin.top + pageContentHeight * i);
  }

  pageBreakLines.value = lines;
};

// 监听元素变化，重新计算分页
watch(
  () => templateConfig.value.elements,
  () => {
    nextTick(() => {
      calculatePageBreaks();
    });
  },
  { deep: true },
);

// 使用 ResizeObserver 监听画布大小变化
let resizeObserver: null | ResizeObserver = null;

onMounted(() => {
  nextTick(() => {
    calculatePageBreaks();

    if (canvasPaperRef.value) {
      resizeObserver = new ResizeObserver(() => {
        calculatePageBreaks();
      });
      resizeObserver.observe(canvasPaperRef.value);
    }
  });
});

onUnmounted(() => {
  if (resizeObserver) {
    resizeObserver.disconnect();
  }
});

// 点击画布空白处取消选中
const handleCanvasClick = () => {
  store.setActive(null);
};

// 拖拽结束后记录快照
const handleDragEnd = () => {
  store.setDragging(false);
  store.recordSnapshot();
};

// 处理拖拽添加
const handleDragAdd = () => {
  store.recordSnapshot();
};
</script>

<template>
  <div
    class="design-canvas flex h-full flex-col rounded border border-[var(--el-border-color)] bg-[var(--el-bg-color)]"
  >
    <!-- 工具栏 -->
    <div
      class="canvas-toolbar flex flex-shrink-0 items-center justify-between border-b border-[var(--el-border-color)] px-4 py-2"
    >
      <div class="flex items-center gap-2">
        <ElIcon :size="18" class="text-[var(--el-color-primary)]">
          <FileText />
        </ElIcon>
        <span class="text-sm font-bold">{{
          templateConfig.name || $t('contract-design.contractTemplate')
        }}</span>
        <span class="text-xs text-[var(--el-text-color-placeholder)]">
          ({{ templateConfig.elements.length }}
          {{ $t('contract-design.elements') }})
        </span>
      </div>

      <div class="flex items-center gap-1">
        <!-- 撤销/重做 -->
        <ElTooltip
          :content="`${$t('contract-design.undo')} (Ctrl+Z)`"
          placement="bottom"
        >
          <ElButton text :disabled="!canUndo" @click="store.undo()">
            <ElIcon :size="16"><RotateCcw /></ElIcon>
          </ElButton>
        </ElTooltip>
        <ElTooltip
          :content="`${$t('contract-design.redo')} (Ctrl+Y)`"
          placement="bottom"
        >
          <ElButton text :disabled="!canRedo" @click="store.redo()">
            <ElIcon :size="16"><RotateCw /></ElIcon>
          </ElButton>
        </ElTooltip>

        <div class="mx-2 h-4 w-px bg-[var(--el-border-color)]"></div>

        <!-- 预览 -->
        <ElTooltip :content="$t('contract-design.preview')" placement="bottom">
          <ElButton text @click="emit('preview')">
            <ElIcon :size="16"><Eye /></ElIcon>
          </ElButton>
        </ElTooltip>

        <!-- 查看代码 -->
        <ElTooltip :content="$t('contract-design.viewJSON')" placement="bottom">
          <ElButton text @click="emit('view-code')">
            <ElIcon :size="16"><Code /></ElIcon>
          </ElButton>
        </ElTooltip>

        <div class="mx-2 h-4 w-px bg-[var(--el-border-color)]"></div>

        <!-- 导入 -->
        <ElTooltip :content="$t('contract-design.import')" placement="bottom">
          <ElButton text @click="emit('import')">
            <ElIcon :size="16"><Upload /></ElIcon>
          </ElButton>
        </ElTooltip>

        <!-- 导出 -->
        <ElTooltip :content="$t('contract-design.export')" placement="bottom">
          <ElButton text @click="emit('export')">
            <ElIcon :size="16"><Download /></ElIcon>
          </ElButton>
        </ElTooltip>

        <!-- 清空 -->
        <ElTooltip :content="$t('contract-design.clear')" placement="bottom">
          <ElButton text @click="emit('clear')">
            <ElIcon :size="16"><Trash2 /></ElIcon>
          </ElButton>
        </ElTooltip>

        <div class="mx-2 h-4 w-px bg-[var(--el-border-color)]"></div>

        <!-- 保存 -->
        <ElButton type="primary" size="small" @click="emit('save')">
          <ElIcon :size="14" class="mr-1"><Save /></ElIcon>
          {{ $t('contract-design.save') }}
        </ElButton>
      </div>
    </div>

    <!-- 画布区域 -->
    <ElScrollbar class="flex-1">
      <div
        class="canvas-container flex justify-center bg-[var(--el-fill-color-light)] p-6"
      >
        <div class="canvas-paper-wrapper relative">
          <div
            ref="canvasPaperRef"
            class="canvas-paper relative bg-[var(--el-bg-color)] shadow-lg"
            :style="canvasStyle"
            :class="{ 'is-dragging': isDragging }"
            @click.self="handleCanvasClick"
          >
            <!-- 空状态 -->
            <ElEmpty
              v-if="templateConfig.elements.length === 0 && !isDragging"
              :description="$t('contract-design.dragOrClickToAdd')"
              :image-size="80"
            />

            <!-- 元素列表 -->
            <draggable
              v-model="templateConfig.elements"
              group="contract-design"
              item-key="id"
              handle=".drag-handle"
              ghost-class="ghost-element"
              chosen-class="chosen-element"
              class="sortable-content"
              :animation="200"
              @start="store.setDragging(true)"
              @end="handleDragEnd"
              @add="handleDragAdd"
            >
              <template #item="{ element, index }">
                <ElementWrapper
                  :element="element"
                  :index="index"
                  :total="templateConfig.elements.length"
                />
              </template>
            </draggable>

            <!-- 拖拽提示 -->
            <div
              v-if="isDragging && templateConfig.elements.length === 0"
              class="drop-hint flex h-20 items-center justify-center rounded border-2 border-dashed border-[var(--el-color-primary)] bg-[var(--el-color-primary-light-9)]"
            >
              <span class="text-sm text-[var(--el-color-primary)]">{{
                $t('contract-design.releaseToAdd')
              }}</span>
            </div>

            <!-- 分页线 -->
            <div
              v-for="(linePos, index) in pageBreakLines"
              :key="`page-break-${index}`"
              class="page-break-line"
              :style="{ top: `${linePos}px` }"
            >
              <div class="page-break-label">
                {{
                  $t('contract-design.pageBreakLabel', {
                    page1: index + 1,
                    page2: index + 2,
                  })
                }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </ElScrollbar>

    <!-- 底部状态栏 -->
    <div
      class="canvas-footer flex flex-shrink-0 items-center justify-between border-t border-[var(--el-border-color)] px-4 py-1.5 text-xs text-[var(--el-text-color-secondary)]"
    >
      <div>
        {{ $t('contract-design.pageSize') }}: {{ templateConfig.pageSize }}
      </div>
      <div>
        {{ $t('contract-design.margin') }}:
        {{ templateConfig.pageMargin.top }}px /
        {{ templateConfig.pageMargin.right }}px /
        {{ templateConfig.pageMargin.bottom }}px /
        {{ templateConfig.pageMargin.left }}px
      </div>
    </div>
  </div>
</template>

<style scoped>
.canvas-paper {
  transition: box-shadow 0.2s;
}

.canvas-paper.is-dragging {
  box-shadow: 0 0 0 2px var(--el-color-primary);
}

.ghost-element {
  background: var(--el-color-primary-light-9);
  border: 1px dashed var(--el-color-primary);
  opacity: 0.5;
}

.chosen-element {
  opacity: 0.8;
}

/* 分页线样式 */
.page-break-line {
  position: absolute;
  right: -20px;
  left: -20px;
  z-index: 100;
  height: 0;
  pointer-events: none;
  border-top: 2px dashed var(--el-color-danger);
}

.page-break-label {
  position: absolute;
  top: -10px;
  left: 50%;
  padding: 2px 12px;
  font-size: 11px;
  color: var(--el-color-danger);
  white-space: nowrap;
  background-color: var(--el-color-danger-light-9);
  border-radius: 10px;
  transform: translateX(-50%);
}
</style>
