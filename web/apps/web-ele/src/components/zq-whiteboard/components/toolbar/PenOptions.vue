<script setup lang="ts">
import { ref, watch } from 'vue';

import { ElSlider } from 'element-plus';

import { PRESET_COLORS } from '../../constants';
import { useWhiteboardStore } from '../../store/whiteboard-store';

const store = useWhiteboardStore();

const penWidth = ref(2);
const penColor = ref('#1e1e1e');

watch(penWidth, (val) => {
  store.setStrokeWidth(val);
});

watch(penColor, (val) => {
  store.setStrokeColor(val);
});

function selectColor(color: string) {
  penColor.value = color;
}
</script>

<template>
  <div class="pen-options">
    <div class="pen-options__section">
      <span class="pen-options__label">{{ $t('whiteboard.penWidth') }}</span>
      <ElSlider
        v-model="penWidth"
        :min="1"
        :max="20"
        :step="1"
        :show-tooltip="true"
        size="small"
      />
    </div>

    <div class="pen-options__section">
      <span class="pen-options__label">{{ $t('whiteboard.penColor') }}</span>
      <div class="pen-options__colors">
        <button
          v-for="color in PRESET_COLORS"
          :key="color"
          class="pen-options__color-btn"
          :class="{ 'pen-options__color-btn--active': penColor === color }"
          :style="{ backgroundColor: color }"
          @click="selectColor(color)"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.pen-options {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 8px;
}

.pen-options__section {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.pen-options__label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.pen-options__colors {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.pen-options__color-btn {
  width: 24px;
  height: 24px;
  cursor: pointer;
  border: 2px solid var(--el-border-color-lighter);
  border-radius: 4px;
  transition: border-color 0.15s;
}

.pen-options__color-btn:hover {
  border-color: var(--el-color-primary);
}

.pen-options__color-btn--active {
  border-color: var(--el-color-primary);
  box-shadow: 0 0 0 2px var(--el-color-primary-light-7);
}
</style>
