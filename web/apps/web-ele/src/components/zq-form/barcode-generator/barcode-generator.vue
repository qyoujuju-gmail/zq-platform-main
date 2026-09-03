<script setup lang="ts">
import type { BarcodeGeneratorEmits, BarcodeGeneratorProps } from './types';

import { computed, nextTick, ref, watch } from 'vue';

import { Barcode, Copy, Download } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage, ElTooltip } from 'element-plus';
import JsBarcode from 'jsbarcode';

import { useCodeContent } from '../shared/useCodeContent';
import {
  getBarcodeValidationErrorKey,
  validateBarcodeContent,
} from '../shared/validateBarcode';

defineOptions({
  name: 'BarcodeGenerator',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<BarcodeGeneratorProps>(), {
  dataSource: 'static',
  format: 'code128',
  height: 80,
  width: 2,
  margin: 10,
  displayValue: true,
  lineColor: '#000000',
  backgroundColor: '#FFFFFF',
  showContent: false,
  enableDownload: false,
  enableCopy: false,
  downloadFilename: 'barcode',
  disabled: false,
  readonly: false,
  placeholder: '',
});

const emit = defineEmits<BarcodeGeneratorEmits>();

const barcodeUrl = ref<string>('');
const isGenerating = ref(false);
const svgRef = ref<SVGElement>();

const contentOptions = computed(() => ({
  dataSource: props.dataSource,
  modelValue: props.modelValue,
  boundField: props.boundField,
  formula: props.formula,
  formData: props.formData,
  contentType: 'barcode' as const,
}));

const barcodeContent = useCodeContent(contentOptions);

const isValid = computed(() =>
  validateBarcodeContent(props.format ?? 'code128', barcodeContent.value),
);

const invalidMessageKey = computed(() =>
  getBarcodeValidationErrorKey(props.format ?? 'code128', barcodeContent.value),
);

function generateBarcode() {
  const content = barcodeContent.value;
  if (!content || !isValid.value) {
    barcodeUrl.value = '';
    return;
  }

  isGenerating.value = true;

  try {
    const svg = svgRef.value;
    if (!svg) return;

    JsBarcode(svg, content, {
      format: props.format,
      height: props.height,
      width: props.width,
      margin: props.margin,
      displayValue: props.displayValue,
      lineColor: props.lineColor,
      background: props.backgroundColor,
      font: 'monospace',
      fontSize: 14,
    });

    const serializer = new XMLSerializer();
    const svgStr = serializer.serializeToString(svg);
    const blob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
    barcodeUrl.value = URL.createObjectURL(blob);
    emit('generated', content);
  } catch (error) {
    console.warn('Generate barcode failed:', error);
    barcodeUrl.value = '';
  } finally {
    isGenerating.value = false;
  }
}

function downloadBarcode() {
  if (!barcodeUrl.value) return;

  const link = document.createElement('a');
  link.download = `${props.downloadFilename}.svg`;
  link.href = barcodeUrl.value;
  link.click();

  emit('downloaded');
  ElMessage.success($t('form-design.barcode.downloadSuccess'));
}

async function copyContent() {
  const content = barcodeContent.value;
  if (!content) return;

  try {
    await navigator.clipboard.writeText(content);
    emit('copied');
    ElMessage.success($t('form-design.barcode.copySuccess'));
  } catch (error) {
    console.error('Copy failed:', error);
    ElMessage.error($t('form-design.barcode.copyError'));
  }
}

const placeholderText = computed(
  () => props.placeholder || $t('form-design.barcode.placeholder'),
);

watch(
  () => [
    barcodeContent.value,
    props.format,
    props.height,
    props.width,
    props.margin,
    props.displayValue,
    props.lineColor,
    props.backgroundColor,
  ],
  () => {
    nextTick(() => {
      generateBarcode();
    });
  },
  { immediate: true },
);
</script>

<template>
  <div class="barcode-generator">
    <div
      class="barcode-generator__container"
      :class="{
        'barcode-generator__container--empty': !barcodeContent || !isValid,
        'barcode-generator__container--disabled': disabled,
      }"
      :style="{ backgroundColor }"
    >
      <svg ref="svgRef" style="display: none"></svg>

      <img
        v-if="barcodeUrl && isValid"
        :src="barcodeUrl"
        alt="Barcode"
        class="barcode-generator__image"
      />

      <div v-else class="barcode-generator__placeholder">
        <Barcode class="barcode-generator__placeholder-icon" />
        <span class="barcode-generator__placeholder-text">{{
          invalidMessageKey
            ? $t(`form-design.barcode.${invalidMessageKey}`)
            : placeholderText
        }}</span>
      </div>

      <div v-if="isGenerating" class="barcode-generator__loading">
        <div class="barcode-generator__spinner"></div>
      </div>
    </div>

    <div v-if="showContent && barcodeContent" class="barcode-generator__content">
      <ElTooltip :content="barcodeContent" placement="top" :show-after="300">
        <span class="barcode-generator__content-text">{{ barcodeContent }}</span>
      </ElTooltip>
    </div>

    <div
      v-if="(enableDownload || enableCopy) && barcodeUrl && !disabled && isValid"
      class="barcode-generator__actions"
    >
      <ElButton
        v-if="enableDownload"
        type="primary"
        size="small"
        :icon="Download"
        @click="downloadBarcode"
      >
        {{ $t('form-design.barcode.download') }}
      </ElButton>
      <ElButton
        v-if="enableCopy"
        size="small"
        :icon="Copy"
        @click="copyContent"
      >
        {{ $t('form-design.barcode.copy') }}
      </ElButton>
    </div>
  </div>
</template>

<style scoped>
.barcode-generator {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.barcode-generator__container {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 80px;
  padding: 8px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
}

.barcode-generator__container--empty {
  border-style: dashed;
}

.barcode-generator__container--disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.barcode-generator__image {
  display: block;
  max-width: 100%;
  height: auto;
}

.barcode-generator__placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--el-text-color-placeholder);
}

.barcode-generator__placeholder-icon {
  width: 48px;
  height: 48px;
  opacity: 0.5;
}

.barcode-generator__placeholder-text {
  font-size: 12px;
  text-align: center;
  max-width: 80%;
}

.barcode-generator__loading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: color-mix(in srgb, var(--el-bg-color) 80%, transparent);
}

.barcode-generator__spinner {
  width: 24px;
  height: 24px;
  border: 2px solid var(--el-border-color);
  border-top-color: var(--el-color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.barcode-generator__content {
  max-width: 100%;
  padding: 0 8px;
}

.barcode-generator__content-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  word-break: break-all;
}

.barcode-generator__actions {
  display: flex;
  gap: 8px;
}
</style>
