<script setup lang="ts">
import type { ScanInputEmits, ScanInputProps } from './types';

import { computed, ref } from 'vue';

import { Scan } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElMessage } from 'element-plus';

import ScanDialog from './ScanDialog.vue';

defineOptions({
  name: 'ScanInput',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<ScanInputProps>(), {
  scanMode: 'all',
  autoClose: true,
  continuousScan: false,
  trimValue: true,
  uppercase: false,
  lowercase: false,
  dedupeInterval: 0,
  showManualInput: true,
  clearable: true,
});

const emit = defineEmits<ScanInputEmits>();

const scanDialogVisible = ref(false);
const lastScanValue = ref('');
const lastScanAt = ref(0);

const isReadonlyInput = computed(
  () => props.readonly || !props.showManualInput,
);

function normalizeValue(value: string): string {
  let result = props.trimValue ? value.trim() : value;
  if (props.uppercase) result = result.toUpperCase();
  if (props.lowercase) result = result.toLowerCase();
  return result;
}

function validateValue(value: string): boolean {
  if (!props.validatePattern) return true;
  try {
    return new RegExp(props.validatePattern).test(value);
  } catch {
    return true;
  }
}

function updateValue(value: null | string) {
  emit('update:modelValue', value);
  emit('change', value);
}

function handleInput(value: string) {
  updateValue(value);
}

function openScanDialog() {
  if (props.disabled || props.readonly) return;
  scanDialogVisible.value = true;
}

function handleScan(rawValue: string) {
  const value = normalizeValue(rawValue);
  if (!value) return;

  const now = Date.now();
  if (
    props.dedupeInterval > 0 &&
    value === lastScanValue.value &&
    now - lastScanAt.value < props.dedupeInterval
  ) {
    return;
  }

  if (!validateValue(value)) {
    ElMessage.warning($t('form-design.scanInput.validateFailed'));
    return;
  }

  lastScanValue.value = value;
  lastScanAt.value = now;

  updateValue(value);
  emit('scan', value);
  ElMessage.success($t('form-design.scanInput.scanSuccess'));

  if (props.autoClose && !props.continuousScan) {
    scanDialogVisible.value = false;
  }
}
</script>

<template>
  <div class="scan-input flex w-full items-center gap-2">
    <ElInput
      v-if="showManualInput"
      :model-value="modelValue ?? ''"
      class="flex-1"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="isReadonlyInput"
      :clearable="clearable"
      :maxlength="maxlength"
      @update:model-value="handleInput"
    />
    <ElButton
      :icon="Scan"
      :disabled="disabled || readonly"
      @click="openScanDialog"
    >
      {{ $t('form-design.scanInput.scanButton') }}
    </ElButton>

    <ScanDialog
      v-model="scanDialogVisible"
      :scan-mode="scanMode"
      :continuous-scan="continuousScan"
      @scan="handleScan"
    />
  </div>
</template>

<style scoped>
.scan-input {
  width: 100%;
}
</style>
