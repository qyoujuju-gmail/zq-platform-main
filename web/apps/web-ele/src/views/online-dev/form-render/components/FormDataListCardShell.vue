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
  }>(),
  {
    dynamicOptions: () => ({}),
    filterModel: () => ({}),
    heightOffset: 24,
    showMargin: true,
    loading: false,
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
    :height-offset="heightOffset"
    :show-margin="showMargin"
    :loading="loading"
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
