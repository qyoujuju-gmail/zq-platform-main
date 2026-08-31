<script setup lang="ts">
import { $t } from '@vben/locales';

import { SHAPE_SUB_TYPES } from '../../constants';
import { useWhiteboardStore } from '../../store/whiteboard-store';
import type { ShapeSubType } from '../../types';

const store = useWhiteboardStore();

const emit = defineEmits<{
  close: [];
}>();

function handleSelect(subType: ShapeSubType) {
  store.setShapeSubType(subType);
  emit('close');
}
</script>

<template>
  <div class="shape-dropdown">
    <button
      v-for="(config, subType) in SHAPE_SUB_TYPES"
      :key="subType"
      class="shape-dropdown__item"
      :class="{
        'shape-dropdown__item--active':
          store.currentShapeSubType === subType,
      }"
      @click="handleSelect(subType as ShapeSubType)"
    >
      <span>{{ $t(config.label) }}</span>
    </button>
  </div>
</template>

<style scoped>
.shape-dropdown {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 4px;
}

.shape-dropdown__item {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 6px 12px;
  font-size: 13px;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 6px;
  transition: background 0.15s;
}

.shape-dropdown__item:hover {
  background: var(--el-fill-color-light);
}

.shape-dropdown__item--active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
</style>
