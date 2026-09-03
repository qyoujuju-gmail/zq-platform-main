<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';
import {
  ElColorPicker,
  ElDivider,
  ElInputNumber,
  ElSelect,
  ElOption,
  ElSlider,
} from 'element-plus';
import * as fabric from 'fabric';

import { PRESET_COLORS, STROKE_WIDTHS } from '../constants';
import { useWhiteboardStore } from '../store/whiteboard-store';

const store = useWhiteboardStore();

const localFill = ref(store.fillColor);
const localStroke = ref(store.strokeColor);
const localStrokeWidth = ref(store.strokeWidth);
const localOpacity = ref(100);
const localFontSize = ref(16);
const isTextObject = ref(false);

const hasSelection = computed(() => store.selectedObjectCount > 0);

watch(
  () => store.selectionVersion,
  () => {
    const canvas = store.getCanvas();
    if (!canvas) return;
    const active = canvas.getActiveObject();
    if (!active) return;

    localFill.value = (active.get('fill') as string) || 'transparent';
    localStroke.value = (active.get('stroke') as string) || '#1e1e1e';
    localStrokeWidth.value = (active.get('strokeWidth') as number) || 2;
    localOpacity.value = Math.round(((active.get('opacity') as number) || 1) * 100);

    const hasFont = active instanceof fabric.IText ||
      active instanceof fabric.Textbox ||
      (active as any).fontSize !== undefined;
    isTextObject.value = hasFont;

    if (hasFont) {
      localFontSize.value = (active as any).fontSize ?? 16;
    }
  },
);

function getActiveObjects(): fabric.FabricObject[] {
  const canvas = store.getCanvas();
  if (!canvas) return [];
  return canvas.getActiveObjects();
}

function updateFill(color: string | null) {
  const val = color || 'transparent';
  localFill.value = val;
  store.setFillColor(val);
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of getActiveObjects()) {
    obj.set('fill', val);
  }
  canvas.requestRenderAll();
}

function updateStroke(color: string | null) {
  const val = color || '#1e1e1e';
  localStroke.value = val;
  store.setStrokeColor(val);
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of getActiveObjects()) {
    obj.set('stroke', val);
  }
  canvas.requestRenderAll();
}

function updateStrokeWidth(val: number | undefined) {
  if (val === undefined) return;
  localStrokeWidth.value = val;
  store.setStrokeWidth(val);
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of getActiveObjects()) {
    obj.set('strokeWidth', val);
  }
  canvas.requestRenderAll();
}

function updateOpacity(val: number | number[]) {
  const v = Array.isArray(val) ? val[0]! : val;
  localOpacity.value = v;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of getActiveObjects()) {
    obj.set('opacity', v / 100);
  }
  canvas.requestRenderAll();
}

function updateFontSize(val: number | undefined) {
  if (val === undefined) return;
  localFontSize.value = val;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of getActiveObjects()) {
    if ((obj as any).fontSize !== undefined) {
      (obj as any).set('fontSize', val);
    }
  }
  canvas.requestRenderAll();
}
</script>

<template>
  <Transition name="wb-slide-right">
    <div v-if="hasSelection" class="wb-property-panel">
      <div class="wb-property-panel__header">
        {{ $t('whiteboard.property.title') }}
      </div>

      <div class="wb-property-panel__section">
        <label class="wb-property-panel__label">
          {{ $t('whiteboard.property.fill') }}
        </label>
        <div class="wb-property-panel__row">
          <ElColorPicker
            :model-value="localFill"
            show-alpha
            size="small"
            @change="updateFill"
          />
          <div class="wb-property-panel__presets">
            <button
              v-for="c in PRESET_COLORS.slice(0, 8)"
              :key="c"
              class="wb-property-panel__preset"
              :style="{ backgroundColor: c }"
              @click="updateFill(c)"
            />
          </div>
        </div>
      </div>

      <ElDivider style="margin: 8px 0" />

      <div class="wb-property-panel__section">
        <label class="wb-property-panel__label">
          {{ $t('whiteboard.property.stroke') }}
        </label>
        <div class="wb-property-panel__row">
          <ElColorPicker
            :model-value="localStroke"
            size="small"
            @change="updateStroke"
          />
          <ElSelect
            :model-value="localStrokeWidth"
            size="small"
            style="width: 80px"
            @change="updateStrokeWidth"
          >
            <ElOption
              v-for="w in STROKE_WIDTHS"
              :key="w"
              :label="`${w}px`"
              :value="w"
            />
          </ElSelect>
        </div>
      </div>

      <ElDivider style="margin: 8px 0" />

      <div class="wb-property-panel__section">
        <label class="wb-property-panel__label">
          {{ $t('whiteboard.property.opacity') }}
        </label>
        <ElSlider
          :model-value="localOpacity"
          :min="0"
          :max="100"
          :step="1"
          size="small"
          @input="updateOpacity"
        />
      </div>

      <template v-if="isTextObject">
        <ElDivider style="margin: 8px 0" />

        <div class="wb-property-panel__section">
          <label class="wb-property-panel__label">
            {{ $t('whiteboard.property.fontSize') }}
          </label>
          <ElInputNumber
            :model-value="localFontSize"
            :min="8"
            :max="200"
            :step="1"
            size="small"
            @change="updateFontSize"
          />
        </div>
      </template>
    </div>
  </Transition>
</template>

<style scoped>
.wb-property-panel {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 10;
  width: 240px;
  max-height: calc(100% - 24px);
  padding: 12px;
  overflow-y: auto;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.wb-property-panel__header {
  margin-bottom: 12px;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.wb-property-panel__section {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.wb-property-panel__label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.wb-property-panel__row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.wb-property-panel__presets {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
}

.wb-property-panel__preset {
  width: 18px;
  height: 18px;
  cursor: pointer;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 3px;
  transition: transform 0.1s;
}

.wb-property-panel__preset:hover {
  transform: scale(1.2);
}

.wb-slide-right-enter-active,
.wb-slide-right-leave-active {
  transition: all 0.2s ease;
}

.wb-slide-right-enter-from,
.wb-slide-right-leave-to {
  opacity: 0;
  transform: translateX(12px);
}
</style>
