<template>
  <view class="zq-date-picker" :class="[
    { 'zq-date-picker--disabled': disabled },
    { 'zq-date-picker--error': error },
    { 'zq-date-picker--border': border },
  ]">
    <view v-if="label || $slots.label" class="zq-date-picker__label" :style="labelStyle">
      <text v-if="required" class="zq-date-picker__required">*</text>
      <slot name="label">
        <text class="zq-date-picker__label-text">{{ label }}</text>
      </slot>
    </view>
    <view class="zq-date-picker__body" @click="handleClick">
      <text v-if="displayValue" class="zq-date-picker__value">{{ displayValue }}</text>
      <text v-else class="zq-date-picker__placeholder">{{ placeholder }}</text>
      <zq-icon v-if="!disabled" name="calendar" :size="16" color="var(--color-text-placeholder)" />
    </view>
    <view v-if="errorMessage" class="zq-date-picker__error-msg">
      <text class="zq-date-picker__error-text">{{ errorMessage }}</text>
    </view>

    <!-- 日期选择弹窗 -->
    <zq-popup :show="showPicker" position="bottom" round @update:show="showPicker = $event">
      <view class="zq-date-picker__popup">
        <view class="zq-date-picker__popup-header">
          <text class="zq-date-picker__popup-cancel" @click="handleCancel">{{ cancelText }}</text>
          <text class="zq-date-picker__popup-title">{{ title || placeholder }}</text>
          <text class="zq-date-picker__popup-confirm" @click="handleConfirm">{{ confirmText }}</text>
        </view>
        <view class="zq-date-picker__popup-body">
          <picker-view
            class="zq-date-picker__picker-view"
            :value="pickerValue"
            @change="handlePickerChange"
          >
            <!-- 年 -->
            <picker-view-column>
              <view v-for="year in years" :key="year" class="zq-date-picker__picker-item">
                {{ year }}{{ yearSuffix }}
              </view>
            </picker-view-column>
            <!-- 月 -->
            <picker-view-column>
              <view v-for="month in months" :key="month" class="zq-date-picker__picker-item">
                {{ String(month).padStart(2, '0') }}{{ monthSuffix }}
              </view>
            </picker-view-column>
            <!-- 日 -->
            <picker-view-column>
              <view v-for="day in days" :key="day" class="zq-date-picker__picker-item">
                {{ String(day).padStart(2, '0') }}{{ daySuffix }}
              </view>
            </picker-view-column>
          </picker-view>
        </view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '请选择日期' },
  disabled: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  labelWidth: { type: String, default: '180rpx' },
  start: { type: String, default: '' },
  end: { type: String, default: '' },
  format: { type: String, default: '' },
  valueFormat: { type: String, default: '' },
  min: { type: String, default: '' },
  max: { type: String, default: '' },
  title: { type: String, default: '' },
  confirmText: { type: String, default: '确定' },
  cancelText: { type: String, default: '取消' },
  minYear: { type: Number, default: 1900 },
  maxYear: { type: Number, default: 2100 },
  yearSuffix: { type: String, default: '年' },
  monthSuffix: { type: String, default: '月' },
  daySuffix: { type: String, default: '日' },
})

const emit = defineEmits(['update:modelValue', 'change', 'confirm', 'cancel'])

const showPicker = ref(false)
const tempValue = ref([0, 0, 0])

const labelStyle = computed(() => ({ width: props.labelWidth }))

// 优先 min/max，其次 start/end
const effectiveMin = computed(() => props.min || props.start || '')
const effectiveMax = computed(() => props.max || props.end || '')

// 年份列表
const years = computed(() => {
  const arr = []
  for (let i = props.minYear; i <= props.maxYear; i++) arr.push(i)
  return arr
})

// 月份列表
const months = computed(() => {
  const arr = []
  for (let i = 1; i <= 12; i++) arr.push(i)
  return arr
})

// 日期列表（根据年月动态计算）
const days = computed(() => {
  const year = years.value[tempValue.value[0]] || new Date().getFullYear()
  const month = months.value[tempValue.value[1]] || 1
  const count = new Date(year, month, 0).getDate()
  const arr = []
  for (let i = 1; i <= count; i++) arr.push(i)
  return arr
})

const pickerValue = computed(() => tempValue.value)

// 格式化
function applyFormat(y, M, d, fmt) {
  const yStr = String(y)
  const MStr = String(M).padStart(2, '0')
  const dStr = String(d).padStart(2, '0')
  if (!fmt) return `${yStr}-${MStr}-${dStr}`
  return fmt.replace('YYYY', yStr).replace('MM', MStr).replace('DD', dStr)
}

// 解析日期字符串为 [year, month, day]
function parseDate(str) {
  if (!str) {
    const now = new Date()
    return [now.getFullYear(), now.getMonth() + 1, now.getDate()]
  }
  const match = str.match(/(\d{4})-(\d{2})-(\d{2})/)
  if (match) return [parseInt(match[1]), parseInt(match[2]), parseInt(match[3])]
  const now = new Date()
  return [now.getFullYear(), now.getMonth() + 1, now.getDate()]
}

const displayValue = computed(() => {
  if (!props.modelValue) return ''
  if (!props.format) return props.modelValue.substring(0, 10)
  const [y, M, d] = parseDate(props.modelValue)
  return applyFormat(y, M, d, props.format)
})

// 监听 min/max 变化，自动清空不合法值
watch([() => props.min, () => props.max], () => {
  if (!props.modelValue) return
  const cur = props.modelValue.substring(0, 10)
  if (effectiveMin.value && cur < effectiveMin.value.substring(0, 10)) {
    emit('update:modelValue', ''); return
  }
  if (effectiveMax.value && cur > effectiveMax.value.substring(0, 10)) {
    emit('update:modelValue', '')
  }
})

function handleClick() {
  if (props.disabled) return
  const [year, month, day] = parseDate(props.modelValue)
  const yearIdx = years.value.indexOf(year)
  tempValue.value = [
    yearIdx >= 0 ? yearIdx : 0,
    month - 1,
    day - 1,
  ]
  showPicker.value = true
}

function handlePickerChange(e) {
  const val = [...e.detail.value]
  const year = years.value[val[0]]
  const month = months.value[val[1]]
  const daysInMonth = new Date(year, month, 0).getDate()
  if (val[2] >= daysInMonth) val[2] = daysInMonth - 1
  tempValue.value = val
}

function handleConfirm() {
  const year = years.value[tempValue.value[0]]
  const month = months.value[tempValue.value[1]]
  const day = days.value[tempValue.value[2]] || 1
  const raw = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`

  // min/max 校验
  if (effectiveMin.value) {
    const minDate = effectiveMin.value.substring(0, 10)
    if (raw < minDate) {
      uni.showToast({ title: `不能早于 ${minDate}`, icon: 'none' })
      return
    }
  }
  if (effectiveMax.value) {
    const maxDate = effectiveMax.value.substring(0, 10)
    if (raw > maxDate) {
      uni.showToast({ title: `不能晚于 ${maxDate}`, icon: 'none' })
      return
    }
  }

  const value = props.valueFormat ? applyFormat(year, month, day, props.valueFormat) : raw
  emit('update:modelValue', value)
  emit('change', value)
  emit('confirm', value)
  showPicker.value = false
}

function handleCancel() {
  emit('cancel')
  showPicker.value = false
}
</script>

<style lang="scss" scoped>
.zq-date-picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
}

.zq-date-picker--border {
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

.zq-date-picker--disabled {
  opacity: 0.6;
}

.zq-date-picker__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-date-picker__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-date-picker__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-date-picker__body {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-width: 0;
}

.zq-date-picker__value {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  text-align: right;
}

.zq-date-picker__placeholder {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-placeholder);
  text-align: right;
}

.zq-date-picker--error .zq-date-picker__value {
  color: var(--color-error);
}

.zq-date-picker__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-date-picker__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}

.zq-date-picker__popup {
  background-color: var(--color-bg-card);
}

.zq-date-picker__popup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-date-picker__popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.zq-date-picker__popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.zq-date-picker__popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
}

.zq-date-picker__popup-body {
  padding: 0 32rpx;
}

.zq-date-picker__picker-view {
  height: 400rpx;
}

.zq-date-picker__picker-item {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
}
</style>
