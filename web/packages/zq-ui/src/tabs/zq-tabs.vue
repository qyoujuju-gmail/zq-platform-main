<script lang="ts" setup>
import type { ZqTabItem } from './types';

import { computed } from 'vue';

const props = withDefaults(
  defineProps<{
    items: ZqTabItem[];
    modelValue?: string;
    vertical?: boolean;
    /** 容器宽度，如 240、'240px'、'fit-content' */
    width?: number | string;
    /** 每个 tab 项固定宽度，如 120、'120px' */
    itemWidth?: number | string;
  }>(),
  {
    modelValue: '',
    vertical: false,
    width: undefined,
    itemWidth: undefined,
  },
);

function toCssSize(value: number | string | undefined) {
  if (value === undefined || value === null || value === '') return undefined;
  return typeof value === 'number' ? `${value}px` : value;
}

const containerStyle = computed(() => {
  const width = toCssSize(props.width);
  return width ? { width } : undefined;
});

const itemStyle = computed(() => {
  const width = toCssSize(props.itemWidth);
  return width ? { width, flex: 'none' } : undefined;
});

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'change', value: string): void;
}>();

function handleClick(key: string) {
  emit('update:modelValue', key);
  emit('change', key);
}
</script>

<template>
  <div
    class="zq-tabs"
    :class="{
      'zq-tabs--vertical': vertical,
      'zq-tabs--fixed-item': !!itemWidth,
    }"
    :style="containerStyle"
  >
    <div
      v-for="item in items"
      :key="item.key"
      class="zq-tabs__item"
      :class="{ active: modelValue === item.key }"
      :style="itemStyle"
      @click="handleClick(item.key)"
    >
      <component :is="item.icon" v-if="item.icon" class="zq-tabs__icon" />
      <span>{{ item.label }}</span>
    </div>
  </div>
</template>

<style scoped>
.zq-tabs {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 7px;
  background: var(--el-bg-color-page);
  border-radius: 10px;
}

.zq-tabs--vertical {
  flex-direction: column;
  align-items: stretch;
  height: 100%;
}

.zq-tabs__item {
  display: flex;
  flex: 1;
  gap: 4px;
  align-items: center;
  justify-content: center;
  padding: 6px 16px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
  cursor: pointer;
  border-radius: 6px;
  transition: all 0.2s;
}

.zq-tabs--vertical .zq-tabs__item {
  flex: none;
  flex-direction: column;
  justify-content: center;
  padding: 12px 8px;
  gap: 6px;
}

.zq-tabs--fixed-item .zq-tabs__item {
  flex: none;
}

.zq-tabs__item:hover {
  color: var(--el-text-color-primary);
  background: var(--el-fill-color-light);
}

.zq-tabs__item.active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-8);
}

.zq-tabs__icon {
  width: 16px;
  height: 16px;
}

.zq-tabs--vertical .zq-tabs__icon {
  width: 18px;
  height: 18px;
}
</style>
