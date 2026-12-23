<script setup lang="ts">
import { computed } from 'vue';

import { ArrowDownWideNarrow, Check } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
} from 'element-plus';

import {
  BROWSE_SORT_FIELDS,
  type BrowseSortBy,
  type BrowseSortOrder,
} from '../composables/browseQuery';

const props = defineProps<{
  sortBy: BrowseSortBy;
  sortOrder: BrowseSortOrder;
  /** 非默认排序时高亮 */
  active?: boolean;
}>();

const emit = defineEmits<{
  change: [payload: { sortBy: BrowseSortBy; sortOrder: BrowseSortOrder }];
}>();

const fieldOptions = computed(() =>
  BROWSE_SORT_FIELDS.map((field) => ({
    value: field,
    label: $t(`file-manager.sortBy.${field}`),
  })),
);

const isActive = computed(
  () =>
    props.active ||
    props.sortBy !== 'default' ||
    props.sortOrder !== 'desc',
);

const handleCommand = (cmd: string | number) => {
  const key = String(cmd);
  if (key === 'asc' || key === 'desc') {
    emit('change', { sortBy: props.sortBy, sortOrder: key });
    return;
  }
  if (BROWSE_SORT_FIELDS.includes(key as BrowseSortBy)) {
    emit('change', {
      sortBy: key as BrowseSortBy,
      sortOrder: props.sortOrder,
    });
  }
};
</script>

<template>
  <ElDropdown trigger="click" @command="handleCommand">
    <!-- span 包裹保证 Dropdown 能正确挂载触发器（ElButton 插槽场景） -->
    <span class="inline-flex">
      <ElButton
        circle
        size="default"
        :type="isActive ? 'primary' : 'default'"
        :title="$t('file-manager.sort')"
      >
        <template #icon>
          <ArrowDownWideNarrow class="size-4" />
        </template>
      </ElButton>
    </span>
    <template #dropdown>
      <ElDropdownMenu class="file-sort-menu min-w-[180px]">
        <ElDropdownItem
          v-for="opt in fieldOptions"
          :key="opt.value"
          :command="opt.value"
        >
          <span class="flex w-full items-center justify-between gap-6">
            <span>{{ opt.label }}</span>
            <Check
              v-if="sortBy === opt.value"
              class="text-primary size-4 shrink-0"
            />
          </span>
        </ElDropdownItem>
        <ElDropdownItem command="asc" divided>
          <span class="flex w-full items-center justify-between gap-6">
            <span>{{ $t('file-manager.sortOrder.asc') }}</span>
            <Check
              v-if="sortOrder === 'asc'"
              class="text-primary size-4 shrink-0"
            />
          </span>
        </ElDropdownItem>
        <ElDropdownItem command="desc">
          <span class="flex w-full items-center justify-between gap-6">
            <span>{{ $t('file-manager.sortOrder.desc') }}</span>
            <Check
              v-if="sortOrder === 'desc'"
              class="text-primary size-4 shrink-0"
            />
          </span>
        </ElDropdownItem>
      </ElDropdownMenu>
    </template>
  </ElDropdown>
</template>
