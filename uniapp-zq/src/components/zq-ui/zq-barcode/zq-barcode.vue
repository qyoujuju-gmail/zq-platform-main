<template>
  <view class="zq-barcode" :class="{ 'zq-barcode--border': border }">
    <view v-if="label" class="zq-barcode__label">
      <text>{{ label }}</text>
    </view>

    <view class="zq-barcode__container" :style="containerStyle">
      <view v-if="barcodeContent && isValid" class="zq-barcode__bars">
        <view
          v-for="(bar, index) in barPattern"
          :key="index"
          class="zq-barcode__bar"
          :style="{
            width: `${bar.width}rpx`,
            height: `${height}rpx`,
            backgroundColor: lineColor,
            marginRight: `${bar.gap}rpx`,
          }"
        />
      </view>
      <view v-else class="zq-barcode__placeholder">
        <zq-icon name="scan" :size="48" color="var(--color-text-placeholder)" />
        <text class="zq-barcode__placeholder-text">{{ placeholderText }}</text>
      </view>
    </view>

    <view v-if="(displayValue || showContent) && barcodeContent" class="zq-barcode__content">
      <text class="zq-barcode__content-text">{{ barcodeContent }}</text>
    </view>

    <view
      v-if="(enableDownload || enableCopy) && barcodeContent && !disabled && isValid"
      class="zq-barcode__actions"
    >
      <view v-if="enableCopy" class="zq-barcode__action" @click="handleCopy">
        <zq-icon name="copy" :size="18" color="var(--color-primary)" />
        <text class="zq-barcode__action-text">{{ t('barcode.copy') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { resolveCodeContent } from '@/utils/code-content.js'

const { t } = useI18n()

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  dataSource: { type: String, default: 'static' },
  boundField: { type: String, default: '' },
  formula: { type: String, default: '' },
  formData: { type: Object, default: () => ({}) },
  format: { type: String, default: 'code128' },
  height: { type: Number, default: 80 },
  displayValue: { type: Boolean, default: true },
  showContent: { type: Boolean, default: false },
  lineColor: { type: String, default: '#000000' },
  backgroundColor: { type: String, default: '#FFFFFF' },
  enableDownload: { type: Boolean, default: false },
  enableCopy: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
})

const emit = defineEmits(['update:model-value', 'generated', 'copied'])

const barcodeContent = computed(() =>
  resolveCodeContent({
    dataSource: props.dataSource,
    modelValue: props.modelValue,
    boundField: props.boundField,
    formula: props.formula,
    formData: props.formData,
    contentType: 'barcode',
  }),
)

const isValid = computed(() => {
  const content = barcodeContent.value
  if (!content) return false
  switch (props.format) {
    case 'ean13':
      return /^\d{13}$/.test(content)
    case 'ean8':
      return /^\d{8}$/.test(content)
    case 'upc':
      return /^\d{12}$/.test(content)
    case 'code39':
      return /^[0-9A-Z\-.$/+% ]+$/.test(content)
    case 'code128':
    default:
      return /^[\u0000-\u007F]+$/.test(content)
  }
})

const invalidMessageKey = computed(() => {
  const content = barcodeContent.value
  if (!content || isValid.value) return ''
  if (props.format === 'code128' || props.format === 'code39') {
    return 'invalidCharset'
  }
  return 'invalidFormat'
})

const barPattern = computed(() => {
  const content = barcodeContent.value
  if (!content) return []
  return content.split('').map((char, index) => ({
    width: (char.charCodeAt(0) % 5) + 2,
    gap: index % 2 === 0 ? 2 : 4,
  }))
})

const placeholderText = computed(() => {
  if (invalidMessageKey.value) {
    return t(`barcode.${invalidMessageKey.value}`)
  }
  return props.placeholder || t('barcode.placeholder')
})

const containerStyle = computed(() => ({
  backgroundColor: props.backgroundColor,
}))

function handleCopy() {
  if (!barcodeContent.value) return
  uni.setClipboardData({
    data: barcodeContent.value,
    success: () => {
      emit('copied')
      uni.showToast({ title: t('barcode.copySuccess'), icon: 'success' })
    },
  })
}
</script>

<style scoped lang="scss">
.zq-barcode {
  width: 100%;
}

.zq-barcode__label {
  margin-bottom: 12rpx;
  font-size: 28rpx;
  color: var(--color-text);
}

.zq-barcode__container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 120rpx;
  padding: 16rpx;
  border-radius: 12rpx;
}

.zq-barcode--border .zq-barcode__container {
  border: 1px dashed var(--color-border);
}

.zq-barcode__bars {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: nowrap;
  overflow: hidden;
}

.zq-barcode__placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
  color: var(--color-text-placeholder);
}

.zq-barcode__placeholder-text {
  font-size: 24rpx;
}

.zq-barcode__content {
  margin-top: 12rpx;
  text-align: center;
}

.zq-barcode__content-text {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  word-break: break-all;
}

.zq-barcode__actions {
  display: flex;
  justify-content: center;
  gap: 24rpx;
  margin-top: 16rpx;
}

.zq-barcode__action {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.zq-barcode__action-text {
  font-size: 24rpx;
  color: var(--color-primary);
}
</style>
