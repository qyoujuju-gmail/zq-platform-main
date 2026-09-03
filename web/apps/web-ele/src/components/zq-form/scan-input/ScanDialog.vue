<script setup lang="ts">
import type { ScanMode } from '../shared/types';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import { QrcodeCapture, QrcodeStream } from 'vue-qrcode-reader';

import { ZqDialog } from '#/components/zq-dialog';

const props = withDefaults(
  defineProps<{
    modelValue?: boolean;
    scanMode?: ScanMode;
    continuousScan?: boolean;
  }>(),
  {
    modelValue: false,
    scanMode: 'all',
    continuousScan: false,
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void;
  (e: 'scan', value: string): void;
}>();

const lastScanAt = ref(0);
const errorMessage = ref('');

const scanFormats = computed(() => {
  switch (props.scanMode) {
    case 'barcode': {
      return [
        'code_128',
        'code_39',
        'ean_13',
        'ean_8',
        'upc_a',
        'upc_e',
      ] as const;
    }
    case 'qr': {
      return ['qr_code'] as const;
    }
    default: {
      return [
        'qr_code',
        'code_128',
        'code_39',
        'ean_13',
        'ean_8',
        'upc_a',
        'upc_e',
      ] as const;
    }
  }
});

function closeDialog() {
  emit('update:modelValue', false);
}

function handleDetect(detectedCodes: Array<{ rawValue: string }>) {
  const code = detectedCodes[0]?.rawValue;
  if (!code) return;

  const now = Date.now();
  if (now - lastScanAt.value < 800) return;
  lastScanAt.value = now;

  emit('scan', code);

  if (!props.continuousScan) {
    closeDialog();
  }
}

function handleError(error: Error) {
  errorMessage.value = error.message || $t('form-design.scanInput.scanFailed');
}

function handleCapture(detectedCodes: Array<{ rawValue: string }>) {
  if (detectedCodes[0]?.rawValue) {
    emit('scan', detectedCodes[0].rawValue);
    if (!props.continuousScan) {
      closeDialog();
    }
  }
}
</script>

<template>
  <ZqDialog
    :model-value="modelValue"
    :title="$t('form-design.scanInput.scanDialogTitle')"
    width="480px"
    :show-footer="false"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="scan-dialog">
      <QrcodeStream
        v-if="modelValue"
        class="scan-dialog__stream"
        :formats="[...scanFormats]"
        @detect="handleDetect"
        @error="handleError"
      />
      <div v-if="errorMessage" class="scan-dialog__error">
        {{ errorMessage }}
      </div>
      <div class="scan-dialog__fallback">
        <span class="scan-dialog__fallback-label">{{
          $t('form-design.scanInput.uploadImage')
        }}</span>
        <QrcodeCapture @detect="handleCapture" />
      </div>
    </div>
  </ZqDialog>
</template>

<style scoped>
.scan-dialog {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.scan-dialog__stream {
  width: 100%;
  max-height: 320px;
  overflow: hidden;
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
}

.scan-dialog__error {
  font-size: 12px;
  color: var(--el-color-danger);
}

.scan-dialog__fallback {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 8px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.scan-dialog__fallback-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
