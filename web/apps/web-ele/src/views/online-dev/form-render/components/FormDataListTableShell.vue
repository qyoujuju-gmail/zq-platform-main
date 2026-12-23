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
    formCode?: string;
    /** 嵌入弹窗等容器时撑满父级高度，不依赖 layout CSS 变量 */
    fillContainer?: boolean;
  }>(),
  {
    dynamicOptions: () => ({}),
    filterModel: () => ({}),
    heightOffset: 26,
    showMargin: true,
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
    class="pb-3"
    :split="split"
    :fields="fields"
    :form-code="formCode"
    :dynamic-options="dynamicOptions"
    :model-value="filterModel"
    :height-offset="fillContainer ? 0 : heightOffset"
    :show-margin="showMargin"
    :fill-container="fillContainer"
    @update:model-value="emit('update:filterModel', $event)"
    @search="emit('search')"
    @reset="emit('reset')"
  >
    <slot></slot>
  </FormDataSplitLayout>

  <div
    v-else-if="fillContainer"
    class="flex h-full min-h-0 flex-col overflow-hidden pb-3"
    :class="showMargin ? 'mx-3 mt-3' : ''"
  >
    <div class="flex min-h-0 flex-1 flex-col overflow-hidden">
      <slot></slot>
    </div>
  </div>

  <Page
    v-else
    auto-content-height
    class="pb-3"
    :height-offset="heightOffset"
    :show-margin="showMargin"
  >
    <slot></slot>
  </Page>
</template>
