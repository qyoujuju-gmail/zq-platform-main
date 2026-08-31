<script setup lang="ts">
import { $t } from '@vben/locales';
import { Undo2, Redo2 } from '@vben/icons';
import { useDrawStore } from '../store/draw-store';

const store = useDrawStore();
</script>

<template>
  <div class="zq-draw-undo-redo">
    <button
      class="zq-draw-undo-btn"
      :class="{ 'is-disabled': !store.canUndo }"
      :disabled="!store.canUndo"
      :title="`${$t('draw.action.undo')} (Ctrl+Z)`"
      @click="store.undo()"
    >
      <Undo2 class="zq-draw-undo-icon" />
    </button>
    <button
      class="zq-draw-undo-btn"
      :class="{ 'is-disabled': !store.canRedo }"
      :disabled="!store.canRedo"
      :title="`${$t('draw.action.redo')} (Ctrl+Y)`"
      @click="store.redo()"
    >
      <Redo2 class="zq-draw-undo-icon" />
    </button>
  </div>
</template>

<style scoped lang="scss">
.zq-draw-undo-redo {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgb(0 0 0 / 8%);
}

.zq-draw-undo-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--el-text-color-regular);
  transition: all 0.15s;

  &:hover:not(.is-disabled) {
    background: var(--el-fill-color-light);
  }

  &.is-disabled {
    opacity: 0.3;
    cursor: not-allowed;
  }
}

.zq-draw-undo-icon {
  width: 16px;
  height: 16px;
}
</style>
