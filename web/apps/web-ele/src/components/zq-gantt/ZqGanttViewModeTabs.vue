<script lang="ts" setup>
import type { ZqGanttViewMode } from './types';

import { computed } from 'vue';

import { $t } from '@vben/locales';

const props = defineProps<{
  modelValue: ZqGanttViewMode;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: ZqGanttViewMode];
  change: [value: ZqGanttViewMode];
}>();

const items = computed(() => [
  {
    key: 'Day' as ZqGanttViewMode,
    label: $t('form-manager.views.ganttDesigner.viewModeDay'),
  },
  {
    key: 'Week' as ZqGanttViewMode,
    label: $t('form-manager.views.ganttDesigner.viewModeWeek'),
  },
  {
    key: 'Month' as ZqGanttViewMode,
    label: $t('form-manager.views.ganttDesigner.viewModeMonth'),
  },
  {
    key: 'Year' as ZqGanttViewMode,
    label: $t('form-manager.views.ganttDesigner.viewModeYear'),
  },
]);

function handleClick(key: ZqGanttViewMode) {
  if (key === props.modelValue) return;
  emit('update:modelValue', key);
  emit('change', key);
}
</script>

<template>
  <div class="zq-gantt-view-mode-tabs zq-tabs shrink-0">
    <button
      v-for="item in items"
      :key="item.key"
      type="button"
      class="zq-tabs__item"
      :class="{ active: modelValue === item.key }"
      @click="handleClick(item.key)"
    >
      <span>{{ item.label }}</span>
    </button>
  </div>
</template>

<style scoped>
/* 与 zq-tabs 保持一致，toolbar 内略紧凑 */
.zq-gantt-view-mode-tabs {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 4px;
  background: var(--el-bg-color-page);
  border-radius: 10px;
}

.zq-gantt-view-mode-tabs .zq-tabs__item {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  padding: 4px 12px;
  font-size: 12px;
  line-height: 1.25;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 6px;
  transition: all 0.2s;
}

.zq-gantt-view-mode-tabs .zq-tabs__item:hover {
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
}

.zq-gantt-view-mode-tabs .zq-tabs__item.active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-8);
}
</style>
