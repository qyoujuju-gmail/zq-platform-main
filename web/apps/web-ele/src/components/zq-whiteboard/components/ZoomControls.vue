<script setup lang="ts">
import { computed } from 'vue';

import { Minus, Plus } from '@vben/icons';
import { $t } from '@vben/locales';
import { ElButton, ElTooltip } from 'element-plus';

import { useWhiteboardStore } from '../store/whiteboard-store';

const store = useWhiteboardStore();

const zoomPercent = computed(() => Math.round(store.viewport.zoom * 100));
</script>

<template>
  <div class="wb-zoom">
    <ElTooltip :content="$t('whiteboard.action.zoomOut')" placement="top">
      <ElButton
        size="small"
        class="wb-zoom__btn"
        @click="store.zoomOut()"
      >
        <Minus class="wb-zoom__icon" />
      </ElButton>
    </ElTooltip>

    <ElTooltip :content="$t('whiteboard.action.resetZoom')" placement="top">
      <button class="wb-zoom__value" @click="store.resetZoom()">
        {{ zoomPercent }}%
      </button>
    </ElTooltip>

    <ElTooltip :content="$t('whiteboard.action.zoomIn')" placement="top">
      <ElButton
        size="small"
        class="wb-zoom__btn"
        @click="store.zoomIn()"
      >
        <Plus class="wb-zoom__icon" />
      </ElButton>
    </ElTooltip>
  </div>
</template>

<style scoped>
.wb-zoom {
  display: flex;
  gap: 2px;
  align-items: center;
  padding: 4px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: var(--el-box-shadow-light);
}

.wb-zoom__btn {
  width: 28px;
  height: 28px;
  padding: 0;
}

.wb-zoom__icon {
  width: 14px;
  height: 14px;
}

.wb-zoom__value {
  min-width: 48px;
  padding: 2px 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  text-align: center;
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 4px;
  transition: background 0.15s;
}

.wb-zoom__value:hover {
  background: var(--el-fill-color-light);
}
</style>
