<script lang="ts" setup>
import { computed } from 'vue';

import { $t } from '@vben/locales';

export type ZqCalendarViewModeKey = 'day' | 'month-grid' | 'week';

const props = defineProps<{
  modelValue: ZqCalendarViewModeKey;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: ZqCalendarViewModeKey];
  change: [value: ZqCalendarViewModeKey];
}>();

const items = computed(() => [
  {
    key: 'month-grid' as ZqCalendarViewModeKey,
    label: $t('form-manager.views.calendarDesigner.modeMonth'),
  },
  {
    key: 'week' as ZqCalendarViewModeKey,
    label: $t('form-manager.views.calendarDesigner.modeWeek'),
  },
  {
    key: 'day' as ZqCalendarViewModeKey,
    label: $t('form-manager.views.calendarDesigner.modeDay'),
  },
]);

function handleClick(key: ZqCalendarViewModeKey) {
  if (key === props.modelValue) return;
  emit('update:modelValue', key);
  emit('change', key);
}
</script>

<template>
  <div class="zq-calendar-view-mode-tabs zq-tabs shrink-0">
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
.zq-calendar-view-mode-tabs {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 4px;
  background: var(--el-bg-color-page);
  border-radius: 10px;
}

.zq-calendar-view-mode-tabs .zq-tabs__item {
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

.zq-calendar-view-mode-tabs .zq-tabs__item:hover {
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
}

.zq-calendar-view-mode-tabs .zq-tabs__item.active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-8);
}
</style>
