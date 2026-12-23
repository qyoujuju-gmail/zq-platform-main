<script lang="ts" setup>
import type { SplitSidebarConfig } from './ListFilterSidebar.vue';

import { computed, ref } from 'vue';

import { PanelLeft, RotateCcw, Search } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElTooltip } from 'element-plus';

import { FuPage } from '#/components/fu-page';

import ListFilterSidebar from './ListFilterSidebar.vue';

const props = withDefaults(
  defineProps<{
    split: SplitSidebarConfig & { width?: number };
    fields: any[];
    dynamicOptions?: Record<string, any[]>;
    modelValue?: Record<string, any>;
    heightOffset?: number;
    showMargin?: boolean;
    loading?: boolean;
    formCode?: string;
    class?: string;
    /** 嵌入弹窗等容器时撑满父级高度，不依赖 layout CSS 变量 */
    fillContainer?: boolean;
  }>(),
  {
    dynamicOptions: () => ({}),
    modelValue: () => ({}),
    heightOffset: 26,
    showMargin: true,
    loading: false,
    fillContainer: false,
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: Record<string, any>): void;
  (e: 'search'): void;
  (e: 'reset'): void;
}>();

const fuPageRef = ref<InstanceType<typeof FuPage> | null>(null);
/** 递增后通知侧栏选项组件清空本地搜索框 */
const facetResetKey = ref(0);

/** 与 FuPage 折叠状态同步（含边缘展开箭头触发的展开） */
const isLeftCollapsed = ref(props.split?.defaultCollapsed ?? false);

function onLeftCollapsedChange(collapsed: boolean) {
  isLeftCollapsed.value = collapsed;
}

/** 设计器自定义侧栏标题，未配置时 header 左侧显示「筛选」 */
const customLeftTitle = computed(() => props.split?.title?.trim() || '');

const headerTitle = computed(
  () =>
    customLeftTitle.value ||
    $t('form-manager.listDesign.sidebarFilterTitle'),
);

const leftWidth = computed(() => {
  const w = props.split?.width ?? 280;
  return typeof w === 'number' ? `${w}px` : w;
});

const leftMinWidth = computed(() => props.split?.minWidth ?? 220);
const leftMaxWidth = computed(() => props.split?.maxWidth ?? 400);

const showSidebarReset = computed(() => props.split?.showReset !== false);

/** 点击查询：header 显示查询图标；变更即查询：不显示 */
const showHeaderSearch = computed(() => props.split?.submitMode !== 'auto');

const sidebarCollapsible = computed(() => props.split?.collapsible !== false);

function toggleSidebar() {
  fuPageRef.value?.toggleLeftPanel();
}

function handleSearch() {
  emit('search');
}

function handleReset() {
  facetResetKey.value += 1;
  emit('reset');
}
</script>

<template>
  <FuPage
    ref="fuPageRef"
    class="form-data-split-layout"
    :class="[props.class, fillContainer ? 'h-full min-h-0' : '']"
    :auto-content-height="!fillContainer"
    :left-width="leftWidth"
    :left-min-width="leftMinWidth"
    :left-max-width="leftMaxWidth"
    :left-collapsible="sidebarCollapsible"
    :left-collapsed="split.defaultCollapsed ?? false"
    :left-resizable="true"
    :left-padding="false"
    left-content-class="form-data-split-left flex h-full min-h-0 flex-col overflow-hidden"
    :right-padding="false"
    :left-use-scrollbar="false"
    :right-use-scrollbar="false"
    :show-left-toggle="false"
    :show-collapsed-expand-rail="sidebarCollapsible"
    :collapsed-expand-label="$t('form-manager.listDesign.sidebarExpand')"
    :height-offset="fillContainer ? 0 : heightOffset"
    :show-margin="showMargin"
    @left-collapsed-change="onLeftCollapsedChange"
  >
    <template #left-header>
      <div class="flex min-w-0 items-center justify-between gap-2 px-1 pt-2">
        <span class="truncate text-sm font-medium">{{ headerTitle }}</span>
        <div class="flex shrink-0 items-center gap-0.5">
          <ElTooltip
            v-if="showHeaderSearch"
            :content="$t('common.search')"
            placement="top"
          >
            <span
              class="text-muted-foreground hover:text-primary inline-flex cursor-pointer items-center rounded p-1 transition-colors"
              role="button"
              tabindex="0"
              @click="handleSearch"
              @keydown.enter="handleSearch"
            >
              <Search class="h-4 w-4" />
            </span>
          </ElTooltip>
          <ElTooltip
            v-if="showSidebarReset"
            :content="$t('common.reset')"
            placement="top"
          >
            <span
              class="text-muted-foreground hover:text-primary inline-flex cursor-pointer items-center rounded p-1 transition-colors"
              role="button"
              tabindex="0"
              @click="handleReset"
              @keydown.enter="handleReset"
            >
              <RotateCcw class="h-4 w-4" />
            </span>
          </ElTooltip>
          <ElTooltip
            v-if="sidebarCollapsible && !isLeftCollapsed"
            :content="$t('form-manager.listDesign.sidebarCollapse')"
            placement="top"
          >
            <span
              class="text-muted-foreground hover:text-primary inline-flex cursor-pointer items-center rounded p-1 transition-colors"
              role="button"
              tabindex="0"
              @click="toggleSidebar"
              @keydown.enter="toggleSidebar"
            >
              <PanelLeft class="h-4 w-4" />
            </span>
          </ElTooltip>
        </div>
      </div>
    </template>

    <template #left>
      <div class="flex h-full min-h-0 flex-col overflow-hidden px-5 pb-4">
        <ListFilterSidebar
          embedded
          :fields="fields"
          :form-code="formCode"
          :dynamic-options="dynamicOptions"
          :config="split"
          :model-value="modelValue"
          :facet-reset-key="facetResetKey"
          @update:model-value="emit('update:modelValue', $event)"
          @search="emit('search')"
          @reset="emit('reset')"
        />
      </div>
    </template>

    <template v-if="$slots.extra" #extra>
      <slot name="extra"></slot>
    </template>

    <template #right>
      <div
        v-loading="loading"
        class="flex h-full min-h-0 flex-col overflow-hidden"
      >
        <slot></slot>
      </div>
    </template>

    <template v-if="$slots.footer" #footer>
      <slot name="footer"></slot>
    </template>
  </FuPage>
</template>

<style scoped>
/* 侧栏充满剩余高度时：锁定外层高度，仅选项区内部滚动 */
.form-data-split-layout :deep(.left-panel-transition .el-card) {
  display: flex;
  flex-direction: column;
}

.form-data-split-layout :deep(.left-panel-transition .el-card__body) {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.form-data-split-layout :deep(.form-data-split-left) {
  flex: 1;
  min-height: 0;
  overflow: hidden !important;
}
</style>
