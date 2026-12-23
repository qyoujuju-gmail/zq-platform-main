<template>
  <view class="zq-datetime-picker" :class="[
    { 'zq-datetime-picker--disabled': disabled },
    { 'zq-datetime-picker--error': error },
    { 'zq-datetime-picker--border': border },
  ]">
    <view v-if="label || $slots.label" class="zq-datetime-picker__label" :style="labelStyle">
      <text v-if="required" class="zq-datetime-picker__required">*</text>
      <slot name="label">
        <text class="zq-datetime-picker__label-text">{{ label }}</text>
      </slot>
    </view>
    <view class="zq-datetime-picker__body" @click="handleClick">
      <text v-if="displayValue" class="zq-datetime-picker__value">{{ displayValue }}</text>
      <text v-else class="zq-datetime-picker__placeholder">{{ placeholder }}</text>
      <zq-icon v-if="!disabled" name="calendar" :size="16" color="var(--color-text-placeholder)" />
    </view>
    <view v-if="errorMessage" class="zq-datetime-picker__error-msg">
      <text class="zq-datetime-picker__error-text">{{ errorMessage }}</text>
    </view>

    <!-- 日期选择弹窗 -->
    <zq-popup :show="showDatePicker" position="bottom" round @update:show="showDatePicker = $event">
      <view class="zq-datetime-picker__popup">
        <view class="zq-datetime-picker__popup-header">
          <text class="zq-datetime-picker__popup-cancel" @click="handleCancel">{{ cancelText }}</text>
          <text class="zq-datetime-picker__popup-title">{{ title || placeholder }}</text>
          <text class="zq-datetime-picker__popup-confirm" @click="handleConfirm">{{ confirmText }}</text>
        </view>
        <view class="zq-datetime-picker__popup-body">
          <picker-view
            class="zq-datetime-picker__picker-view"
            :value="pickerValue"
            @change="handlePickerChange"
          >
            <!-- 年 -->
            <picker-view-column>
              <view v-for="year in years" :key="year" class="zq-datetime-picker__picker-item">
                {{ year }}{{ yearSuffix }}
              </view>
            </picker-view-column>
            <!-- 月 -->
            <picker-view-column>
              <view v-for="month in months" :key="month" class="zq-datetime-picker__picker-item">
                {{ String(month).padStart(2, '0') }}{{ monthSuffix }}
              </view>
            </picker-view-column>
            <!-- 日 -->
            <picker-view-column>
              <view v-for="day in days" :key="day" class="zq-datetime-picker__picker-item">
                {{ String(day).padStart(2, '0') }}{{ daySuffix }}
              </view>
            </picker-view-column>
            <!-- 时 -->
            <picker-view-column>
              <view v-for="hour in hours" :key="hour" class="zq-datetime-picker__picker-item">
                {{ String(hour).padStart(2, '0') }}{{ hourSuffix }}
              </view>
            </picker-view-column>
            <!-- 分 -->
            <picker-view-column>
              <view v-for="minute in minutes" :key="minute" class="zq-datetime-picker__picker-item">
                {{ String(minute).padStart(2, '0') }}{{ minuteSuffix }}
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
  placeholder: { type: String, default: '请选择日期时间' },
  disabled: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  labelWidth: { type: String, default: '180rpx' },
  title: { type: String, default: '' },
  confirmText: { type: String, default: '确定' },
  cancelText: { type: String, default: '取消' },
  minYear: { type: Number, default: 1900 },
  maxYear: { type: Number, default: 2100 },
  yearSuffix: { type: String, default: '年' },
  monthSuffix: { type: String, default: '月' },
  daySuffix: { type: String, default: '日' },
  hourSuffix: { type: String, default: '时' },
  minuteSuffix: { type: String, default: '分' },
  format: { type: String, default: '' },
  valueFormat: { type: String, default: '' },
  min: { type: String, default: '' },
  max: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change', 'confirm', 'cancel'])

const showDatePicker = ref(false)
const tempValue = ref([0, 0, 0, 0, 0])

const labelStyle = computed(() => ({ width: props.labelWidth }))

// 监听 min/max 变化，自动清空不合法的当前值
watch([() => props.min, () => props.max], () => {
  if (!props.modelValue) return
  const cur = props.modelValue.substring(0, 16)
  const minParts = parseDateTimeStr(props.min)
  const maxParts = parseDateTimeStr(props.max)
  if (minParts) {
    const minRaw = `${minParts[0]}-${String(minParts[1]).padStart(2,'0')}-${String(minParts[2]).padStart(2,'0')} ${String(minParts[3]).padStart(2,'0')}:${String(minParts[4]).padStart(2,'0')}`
    if (cur < minRaw) { emit('update:modelValue', ''); return }
  }
  if (maxParts) {
    const maxRaw = `${maxParts[0]}-${String(maxParts[1]).padStart(2,'0')}-${String(maxParts[2]).padStart(2,'0')} ${String(maxParts[3]).padStart(2,'0')}:${String(maxParts[4]).padStart(2,'0')}`
    if (cur > maxRaw) { emit('update:modelValue', '') }
  }
})

// 年份列表
const years = computed(() => {
  const arr = []
  for (let i = props.minYear; i <= props.maxYear; i++) {
    arr.push(i)
  }
  return arr
})

// 月份列表
const months = computed(() => {
  const arr = []
  for (let i = 1; i <= 12; i++) {
    arr.push(i)
  }
  return arr
})

// 日期列表（根据年月动态计算）
const days = computed(() => {
  const year = years.value[tempValue.value[0]] || new Date().getFullYear()
  const month = months.value[tempValue.value[1]] || 1
  const daysInMonth = new Date(year, month, 0).getDate()
  const arr = []
  for (let i = 1; i <= daysInMonth; i++) {
    arr.push(i)
  }
  return arr
})

// 小时列表
const hours = computed(() => {
  const arr = []
  for (let i = 0; i < 24; i++) {
    arr.push(i)
  }
  return arr
})

// 分钟列表
const minutes = computed(() => {
  const arr = []
  for (let i = 0; i < 60; i++) {
    arr.push(i)
  }
  return arr
})

// picker 当前值
const pickerValue = computed(() => tempValue.value)

// 通用格式化函数
function applyFormat(y, M, d, H, m, fmt) {
  const yStr = String(y)
  const MStr = String(M).padStart(2, '0')
  const dStr = String(d).padStart(2, '0')
  const HStr = String(H).padStart(2, '0')
  const mStr = String(m).padStart(2, '0')
  if (!fmt) return `${yStr}-${MStr}-${dStr} ${HStr}:${mStr}`
  return fmt
    .replace('YYYY', yStr).replace('MM', MStr).replace('DD', dStr)
    .replace('HH', HStr).replace('mm', mStr)
}

// 解析 min/max 字符串为 [year, month, day, hour, minute]
function parseDateTimeStr(str) {
  if (!str) return null
  const match = str.match(/(\d{4})-(\d{2})-(\d{2})(?:\s+(\d{2}):(\d{2}))?/)
  if (!match) return null
  return [
    parseInt(match[1]), parseInt(match[2]), parseInt(match[3]),
    parseInt(match[4] || '0'), parseInt(match[5] || '0')
  ]
}

// 显示值
const displayValue = computed(() => {
  if (!props.modelValue) return ''
  if (!props.format) return props.modelValue
  // 解析 modelValue 并用 format 格式化
  const parts = parseDateTime(props.modelValue)
  return applyFormat(parts[0], parts[1], parts[2], parts[3], parts[4], props.format)
})

// 解析日期时间字符串
function parseDateTime(str) {
  if (!str) {
    const now = new Date()
    return [now.getFullYear(), now.getMonth() + 1, now.getDate(), now.getHours(), now.getMinutes()]
  }
  // 支持 YYYY-MM-DD HH:mm 格式
  const match = str.match(/(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})/)
  if (match) {
    return [parseInt(match[1]), parseInt(match[2]), parseInt(match[3]), parseInt(match[4]), parseInt(match[5])]
  }
  // 支持 YYYY-MM-DD 格式
  const dateMatch = str.match(/(\d{4})-(\d{2})-(\d{2})/)
  if (dateMatch) {
    return [parseInt(dateMatch[1]), parseInt(dateMatch[2]), parseInt(dateMatch[3]), 0, 0]
  }
  const now = new Date()
  return [now.getFullYear(), now.getMonth() + 1, now.getDate(), now.getHours(), now.getMinutes()]
}

// 格式化日期时间
function formatDateTime(year, month, day, hour, minute) {
  const y = String(year)
  const m = String(month).padStart(2, '0')
  const d = String(day).padStart(2, '0')
  const h = String(hour).padStart(2, '0')
  const min = String(minute).padStart(2, '0')
  return `${y}-${m}-${d} ${h}:${min}`
}

// 校验当前值是否满足 min/max 约束，不满足则清空并提示
function validateCurrentValue() {
  if (!props.modelValue) return
  const minParts = parseDateTimeStr(props.min)
  const maxParts = parseDateTimeStr(props.max)
  // 取 modelValue 的 YYYY-MM-DD HH:mm 前缀做比较
  const cur = props.modelValue.substring(0, 16)
  if (minParts) {
    const minRaw = `${minParts[0]}-${String(minParts[1]).padStart(2,'0')}-${String(minParts[2]).padStart(2,'0')} ${String(minParts[3]).padStart(2,'0')}:${String(minParts[4]).padStart(2,'0')}`
    if (cur < minRaw) {
      emit('update:modelValue', '')
      uni.showToast({ title: `不能早于 ${props.min}`, icon: 'none' })
      return
    }
  }
  if (maxParts) {
    const maxRaw = `${maxParts[0]}-${String(maxParts[1]).padStart(2,'0')}-${String(maxParts[2]).padStart(2,'0')} ${String(maxParts[3]).padStart(2,'0')}:${String(maxParts[4]).padStart(2,'0')}`
    if (cur > maxRaw) {
      emit('update:modelValue', '')
      uni.showToast({ title: `不能晚于 ${props.max}`, icon: 'none' })
      return
    }
  }
}

function handleClick() {
  if (props.disabled) return
  // 打开前先校验当前值是否合法（关联字段可能已变化）
  validateCurrentValue()
  // 初始化 tempValue
  const [year, month, day, hour, minute] = parseDateTime(props.modelValue)
  const yearIndex = years.value.indexOf(year)
  const monthIndex = month - 1
  const dayIndex = day - 1
  const hourIndex = hour
  const minuteIndex = minute
  tempValue.value = [
    yearIndex >= 0 ? yearIndex : 0,
    monthIndex >= 0 ? monthIndex : 0,
    dayIndex >= 0 ? dayIndex : 0,
    hourIndex >= 0 ? hourIndex : 0,
    minuteIndex >= 0 ? minuteIndex : 0
  ]
  showDatePicker.value = true
}

function handlePickerChange(e) {
  const val = e.detail.value
  // 检查日期是否超出当月天数
  const year = years.value[val[0]]
  const month = months.value[val[1]]
  const daysInMonth = new Date(year, month, 0).getDate()
  if (val[2] >= daysInMonth) {
    val[2] = daysInMonth - 1
  }
  tempValue.value = val
}

function handleConfirm() {
  const year = years.value[tempValue.value[0]]
  const month = months.value[tempValue.value[1]]
  const day = days.value[tempValue.value[2]] || 1
  const hour = hours.value[tempValue.value[3]]
  const minute = minutes.value[tempValue.value[4]]

  // min/max 约束校验
  const minParts = parseDateTimeStr(props.min)
  const maxParts = parseDateTimeStr(props.max)
  const raw = `${year}-${String(month).padStart(2,'0')}-${String(day).padStart(2,'0')} ${String(hour).padStart(2,'0')}:${String(minute).padStart(2,'0')}`
  if (minParts) {
    const minRaw = `${minParts[0]}-${String(minParts[1]).padStart(2,'0')}-${String(minParts[2]).padStart(2,'0')} ${String(minParts[3]).padStart(2,'0')}:${String(minParts[4]).padStart(2,'0')}`
    if (raw < minRaw) {
      uni.showToast({ title: `不能早于 ${props.min}`, icon: 'none' })
      return
    }
  }
  if (maxParts) {
    const maxRaw = `${maxParts[0]}-${String(maxParts[1]).padStart(2,'0')}-${String(maxParts[2]).padStart(2,'0')} ${String(maxParts[3]).padStart(2,'0')}:${String(maxParts[4]).padStart(2,'0')}`
    if (raw > maxRaw) {
      uni.showToast({ title: `不能晚于 ${props.max}`, icon: 'none' })
      return
    }
  }

  // 根据 valueFormat 格式化输出值
  const value = props.valueFormat
    ? applyFormat(year, month, day, hour, minute, props.valueFormat)
    : formatDateTime(year, month, day, hour, minute)
  emit('update:modelValue', value)
  emit('change', value)
  emit('confirm', value)
  showDatePicker.value = false
}

function handleCancel() {
  emit('cancel')
  showDatePicker.value = false
}
</script>

<style lang="scss" scoped>
.zq-datetime-picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
}

.zq-datetime-picker--border {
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

.zq-datetime-picker--disabled {
  opacity: 0.6;
}

.zq-datetime-picker__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-datetime-picker__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-datetime-picker__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-datetime-picker__body {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-width: 0;
}

.zq-datetime-picker__value {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  text-align: right;
}

.zq-datetime-picker__placeholder {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-placeholder);
  text-align: right;
}

.zq-datetime-picker--error .zq-datetime-picker__value {
  color: var(--color-error);
}

.zq-datetime-picker__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-datetime-picker__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}

.zq-datetime-picker__popup {
  background-color: var(--color-bg-card);
}

.zq-datetime-picker__popup-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-datetime-picker__popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.zq-datetime-picker__popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.zq-datetime-picker__popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
}

.zq-datetime-picker__popup-body {
  padding: 0 32rpx;
}

.zq-datetime-picker__picker-view {
  height: 400rpx;
}

.zq-datetime-picker__picker-item {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
}
</style>
