<script setup lang="ts">
import { Redo2, Undo2 } from '@vben/icons';
import { $t } from '@vben/locales';
import { ElButton, ElTooltip } from 'element-plus';

import { useWhiteboardStore } from '../store/whiteboard-store';

const store = useWhiteboardStore();
</script>

<template>
  <div class="wb-history-controls">
    <ElTooltip :content="$t('whiteboard.action.undo')" placement="top">
      <ElButton
        size="small"
        class="wb-history-controls__btn"
        :disabled="!store.canUndo"
        @click="store.undo()"
      >
        <Undo2 class="wb-history-controls__icon" />
      </ElButton>
    </ElTooltip>
    <ElTooltip :content="$t('whiteboard.action.redo')" placement="top">
      <ElButton
        size="small"
        class="wb-history-controls__btn"
        :disabled="!store.canRedo"
        @click="store.redo()"
      >
        <Redo2 class="wb-history-controls__icon" />
      </ElButton>
    </ElTooltip>
  </div>
</template>

<style scoped>
.wb-history-controls {
  display: flex;
  gap: 2px;
  align-items: center;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: var(--el-box-shadow-light);
}

.wb-history-controls__btn {
  width: 28px;
  height: 28px;
  padding: 0;
}

.wb-history-controls__icon {
  width: 14px;
  height: 14px;
}
</style>
