<script lang="ts" setup>
import type { ZqColorPickerEmits, ZqColorPickerProps } from './types';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import { ElColorPicker, ElPopover } from 'element-plus';

import {
  findMatchingElColorPreset,
  ZQ_EL_COLOR_PRESETS,
} from './constants';

defineOptions({
  name: 'ZqColorPicker',
});

const props = withDefaults(defineProps<ZqColorPickerProps>(), {
  modelValue: '',
  showAlpha: false,
  size: 'small',
  disabled: false,
});

const emit = defineEmits<ZqColorPickerEmits>();

const popoverVisible = ref(false);

const currentColor = computed(() => String(props.modelValue || '').trim());

const activePresetKey = computed(
  () => findMatchingElColorPreset(currentColor.value)?.key,
);

const triggerStyle = computed(() => {
  if (!currentColor.value) {
    return {};
  }
  return {
    backgroundColor: currentColor.value,
  };
});

function emitColor(value: string) {
  const next = String(value || '');
  emit('update:modelValue', next);
  emit('change', next);
}

function handlePresetSelect(color: string) {
  emitColor(color);
  popoverVisible.value = false;
}

function handleCustomChange(value: string | null) {
  emitColor(String(value || ''));
}

function handleClearColor() {
  emitColor('');
  popoverVisible.value = false;
}
</script>

<template>
  <ElPopover
    v-model:visible="popoverVisible"
    trigger="click"
    placement="bottom-start"
    :width="168"
    :disabled="disabled"
    popper-class="zq-color-picker-popper"
  >
    <template #reference>
      <button
        type="button"
        class="zq-color-picker__trigger"
        :class="{
          'zq-color-picker__trigger--small': size === 'small',
          'zq-color-picker__trigger--disabled': disabled,
          'zq-color-picker__trigger--empty': !currentColor,
        }"
        :disabled="disabled"
      >
        <span class="zq-color-picker__swatch" :style="triggerStyle" />
      </button>
    </template>

    <div class="zq-color-picker__panel">
      <button
        v-for="preset in ZQ_EL_COLOR_PRESETS"
        :key="preset.key"
        type="button"
        class="zq-color-picker__option"
        :class="{ 'is-active': activePresetKey === preset.key }"
        @click="handlePresetSelect(preset.color)"
      >
        <span
          class="zq-color-picker__option-dot"
          :style="{ backgroundColor: preset.color }"
        />
        <span class="zq-color-picker__option-label">
          {{ $t(preset.labelKey) }}
        </span>
      </button>

      <div class="zq-color-picker__divider" />

      <div class="zq-color-picker__custom">
        <span class="zq-color-picker__custom-label">
          {{ $t('zq-color-picker.customColor') }}
        </span>
        <ElColorPicker
          :model-value="currentColor"
          :show-alpha="showAlpha"
          size="small"
          @update:model-value="handleCustomChange"
        />
      </div>

      <button
        v-if="currentColor"
        type="button"
        class="zq-color-picker__clear"
        @click="handleClearColor"
      >
        {{ $t('zq-color-picker.clearColor') }}
      </button>
    </div>
  </ElPopover>
</template>

<style scoped>
.zq-color-picker__trigger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 4px;
  border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
  background: var(--el-fill-color-blank);
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease;
}

.zq-color-picker__trigger--small {
  width: 28px;
  height: 28px;
}

.zq-color-picker__trigger:hover:not(.zq-color-picker__trigger--disabled) {
  border-color: var(--el-color-primary);
}

.zq-color-picker__trigger--disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.zq-color-picker__trigger--empty .zq-color-picker__swatch {
  background:
    linear-gradient(45deg, var(--el-border-color-lighter) 25%, transparent 25%),
    linear-gradient(-45deg, var(--el-border-color-lighter) 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, var(--el-border-color-lighter) 75%),
    linear-gradient(-45deg, transparent 75%, var(--el-border-color-lighter) 75%);
  background-position:
    0 0,
    0 4px,
    4px -4px,
    -4px 0;
  background-size: 8px 8px;
}

.zq-color-picker__swatch {
  display: block;
  width: 100%;
  height: 100%;
  border-radius: calc(var(--el-border-radius-base) - 2px);
}

.zq-color-picker__panel {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.zq-color-picker__option {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  min-height: 32px;
  padding: 6px 8px;
  border: none;
  border-radius: var(--el-border-radius-base);
  background: transparent;
  color: var(--el-text-color-primary);
  cursor: pointer;
  text-align: left;
  transition: background-color 0.15s ease;
}

.zq-color-picker__option:hover {
  background: var(--el-fill-color-light);
}

.zq-color-picker__option.is-active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.zq-color-picker__option-dot {
  flex-shrink: 0;
  width: 14px;
  height: 14px;
  border-radius: 9999px;
  border: 1px solid rgb(255 255 255 / 24%);
  box-shadow: inset 0 0 0 1px rgb(0 0 0 / 8%);
}

.zq-color-picker__option-label {
  font-size: 13px;
  line-height: 1.4;
}

.zq-color-picker__divider {
  height: 1px;
  margin: 4px 0;
  background: var(--el-border-color-lighter);
}

.zq-color-picker__custom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 4px 8px;
}

.zq-color-picker__custom-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.zq-color-picker__clear {
  margin-top: 2px;
  padding: 4px 8px;
  border: none;
  border-radius: var(--el-border-radius-base);
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  font-size: 12px;
  text-align: left;
  transition:
    color 0.15s ease,
    background-color 0.15s ease;
}

.zq-color-picker__clear:hover {
  color: var(--el-color-danger);
  background: var(--el-color-danger-light-9);
}
</style>

<style>
.zq-color-picker-popper {
  padding: 8px !important;
}
</style>
