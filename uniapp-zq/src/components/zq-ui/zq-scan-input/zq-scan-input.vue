<template>
  <view
    class="zq-scan-input"
    :class="[
      { 'zq-scan-input--disabled': disabled },
      { 'zq-scan-input--error': error },
      { 'zq-scan-input--border': border },
    ]"
  >
    <view v-if="label" class="zq-scan-input__label" :style="labelStyle">
      <text v-if="required" class="zq-scan-input__required">*</text>
      <text class="zq-scan-input__label-text">{{ label }}</text>
    </view>

    <view class="zq-scan-input__body">
      <input
        v-if="showManualInput"
        class="zq-scan-input__control"
        :value="modelValue"
        :placeholder="placeholderText"
        :placeholder-style="placeholderStyle"
        :disabled="disabled"
        :readonly="inputReadonly"
        :maxlength="maxlength"
        confirm-type="done"
        @input="handleInput"
      />
      <view
        class="zq-scan-input__scan-btn"
        hover-class="zq-scan-input__scan-btn--hover"
        @tap.stop="handleScan"
      >
        <zq-icon name="scan" :size="18" color="var(--color-primary)" />
        <text class="zq-scan-input__scan-text">{{ t('scanInput.scanButton') }}</text>
      </view>
    </view>

    <view v-if="errorMessage" class="zq-scan-input__error-msg">
      <text class="zq-scan-input__error-text">{{ errorMessage }}</text>
    </view>

    <!-- #ifdef H5 -->
    <scan-dialog-h5
      :show="scanDialogVisible"
      :scan-mode="scanMode"
      @update:show="scanDialogVisible = $event"
      @scan="handleH5Scan"
    />
    <!-- #endif -->
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
// #ifdef H5
import ScanDialogH5 from './scan-dialog-h5.vue'
// #endif

defineOptions({
  inheritAttrs: false,
})

const { t } = useI18n()

// #ifdef H5
const scanDialogVisible = ref(false)
// #endif

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  // 避免 uni-app 原生 readonly 属性冲突，仅控制手动输入
  inputReadonly: { type: Boolean, default: false },
  required: { type: Boolean, default: false },
  maxlength: { type: Number, default: -1 },
  scanMode: { type: String, default: 'all' },
  trimValue: { type: Boolean, default: true },
  uppercase: { type: Boolean, default: false },
  lowercase: { type: Boolean, default: false },
  validatePattern: { type: String, default: '' },
  dedupeInterval: { type: Number, default: 0 },
  showManualInput: { type: Boolean, default: true },
  border: { type: Boolean, default: true },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  labelWidth: { type: String, default: '180rpx' },
})

const emit = defineEmits(['update:modelValue', 'update:model-value', 'change', 'scan'])

const labelStyle = { width: props.labelWidth }
const placeholderStyle = 'color: var(--color-text-placeholder); font-size: 28rpx;'
const placeholderText = computed(() => props.placeholder || t('scanInput.placeholder'))

let lastScanValue = ''
let lastScanAt = 0

function normalizeValue(value) {
  let result = props.trimValue ? String(value).trim() : String(value)
  if (props.uppercase) result = result.toUpperCase()
  if (props.lowercase) result = result.toLowerCase()
  return result
}

function validateValue(value) {
  if (!props.validatePattern) return true
  try {
    return new RegExp(props.validatePattern).test(value)
  } catch {
    return true
  }
}

function updateValue(value) {
  emit('update:modelValue', value)
  emit('update:model-value', value)
  emit('change', value)
}

function handleInput(e) {
  updateValue(e.detail.value)
}

function getScanType() {
  switch (props.scanMode) {
    case 'qr':
      return ['qrCode']
    case 'barcode':
      return ['barCode']
    default:
      return ['qrCode', 'barCode']
  }
}

function applyScanResult(rawValue) {
  const value = normalizeValue(rawValue)
  if (!value) return

  const now = Date.now()
  if (
    props.dedupeInterval > 0 &&
    value === lastScanValue &&
    now - lastScanAt < props.dedupeInterval
  ) {
    return
  }

  if (!validateValue(value)) {
    uni.showToast({ title: t('scanInput.validateFailed'), icon: 'none' })
    return
  }

  lastScanValue = value
  lastScanAt = now
  updateValue(value)
  emit('scan', value)
  uni.showToast({ title: t('scanInput.scanSuccess'), icon: 'success' })
}

// #ifdef H5
function handleH5Scan(rawValue) {
  applyScanResult(rawValue)
  scanDialogVisible.value = false
}
// #endif

function handleScan() {
  // #ifdef H5
  scanDialogVisible.value = true
  return
  // #endif

  // #ifndef H5
  uni.scanCode({
    scanType: getScanType(),
    onlyFromCamera: false,
    success: (res) => {
      applyScanResult(res.result || '')
    },
    fail: (err) => {
      const errMsg = String(err?.errMsg || '')
      if (errMsg.includes('cancel')) return
      uni.showToast({ title: t('scanInput.scanFailed'), icon: 'none' })
    },
  })
  // #endif
}
</script>

<style scoped lang="scss">
.zq-scan-input {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 12rpx 32rpx;
  background-color: var(--color-bg-card);
  min-height: 88rpx;
  box-sizing: border-box;
}

.zq-scan-input--border {
  position: relative;

  &::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 32rpx;
    right: 32rpx;
    height: 1rpx;
    background-color: var(--color-divider);
  }
}

.zq-scan-input--disabled {
  opacity: 0.6;
}

.zq-scan-input__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-scan-input__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-scan-input__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
  word-break: break-all;
}

.zq-scan-input__body {
  flex: 1;
  display: flex;
  align-items: center;
  min-width: 0;
  gap: 12rpx;
}

.zq-scan-input__control {
  flex: 1;
  min-width: 0;
  height: 48rpx;
  line-height: 48rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-scan-input__scan-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  gap: 6rpx;
  padding: 0 16rpx;
  height: 56rpx;
  border: 1rpx solid var(--color-primary);
  border-radius: 8rpx;
  background-color: var(--color-bg-card);
}

.zq-scan-input__scan-btn--hover {
  opacity: 0.85;
}

.zq-scan-input__scan-btn--disabled {
  opacity: 0.5;
}

.zq-scan-input__scan-text {
  font-size: 24rpx;
  color: var(--color-primary);
  white-space: nowrap;
}

.zq-scan-input--error .zq-scan-input__control {
  color: var(--color-error);
}

.zq-scan-input__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-scan-input__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
