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
  }>(),
  {
    dynamicOptions: () => ({}),
    filterModel: () => ({}),
    heightOffset: 26,
    showMargin: true,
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
    :height-offset="heightOffset"
    :show-margin="showMargin"
    @update:model-value="emit('update:filterModel', $event)"
    @search="emit('search')"
    @reset="emit('reset')"
  >
    <slot></slot>
  </FormDataSplitLayout>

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
