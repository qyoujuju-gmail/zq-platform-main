<script lang="ts" setup>
import type { SplitSidebarConfig } from './ListFilterSidebar.vue';

import { Page } from '@vben/common-ui';

import FormDataSplitLayout from './FormDataSplitLayout.vue';

const props = withDefaults(
  defineProps<{
    isSplit: boolean;
    split: SplitSidebarConfig & { width?: number };
    fields: any[];
    dynamicOptions?: Record<string, any[]>;
    filterModel: Record<string, any>;
    heightOffset?: number;
    showMargin?: boolean;
    loading?: boolean;
    formCode?: string;
    /** 嵌入弹窗等容器时撑满父级高度，不依赖 layout CSS 变量 */
    fillContainer?: boolean;
  }>(),
  {
    dynamicOptions: () => ({}),
    filterModel: () => ({}),
    heightOffset: 24,
    showMargin: true,
    loading: false,
    fillContainer: false,
  },
);

const emit = defineEmits<{
  (e: 'update:filterModel', value: Record<string, any>): void;
  (e: 'search'): void;
  (e: 'reset'): void;
}>();
</script>

<template>
  <FormDataSplitLayout
    v-if="isSplit"
    :split="split"
    :fields="fields"
    :form-code="formCode"
    :dynamic-options="dynamicOptions"
    :model-value="filterModel"
    :height-offset="fillContainer ? 0 : heightOffset"
    :show-margin="showMargin"
    :loading="loading"
    :fill-container="fillContainer"
    @update:model-value="emit('update:filterModel', $event)"
    @search="emit('search')"
    @reset="emit('reset')"
  >
    <template v-if="$slots.title" #extra>
      <slot name="title"></slot>
    </template>
    <slot></slot>
    <template v-if="$slots.footer" #footer>
      <slot name="footer"></slot>
    </template>
  </FormDataSplitLayout>

  <div
    v-else-if="fillContainer"
    v-loading="loading"
    class="flex h-full min-h-0 flex-col overflow-hidden"
    :class="showMargin ? 'mx-3 mt-3' : ''"
  >
    <template v-if="$slots.title">
      <div class="bg-card mb-3 flex shrink-0 items-end rounded-[8px] px-6 py-3">
        <slot name="title"></slot>
      </div>
    </template>
    <div class="flex min-h-0 flex-1 flex-col overflow-hidden rounded-[8px]">
      <slot></slot>
    </div>
    <template v-if="$slots.footer">
      <div class="bg-card my-3 flex shrink-0 rounded-[8px] px-6 py-3">
        <slot name="footer"></slot>
      </div>
    </template>
  </div>

  <Page
    v-else
    auto-content-height
    v-loading="loading"
    :height-offset="heightOffset"
    :show-margin="showMargin"
  >
    <template v-if="$slots.title" #title>
      <slot name="title"></slot>
    </template>
    <slot></slot>
    <template v-if="$slots.footer" #footer>
      <slot name="footer"></slot>
    </template>
  </Page>
</template>
