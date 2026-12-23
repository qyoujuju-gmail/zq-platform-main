<template>
  <view class="zq-input" :class="[
    `zq-input--${type}`,
    { 'zq-input--disabled': disabled },
    { 'zq-input--error': error },
    { 'zq-input--border': border },
    { 'zq-input--center': inputAlign === 'center' },
    { 'zq-input--right': inputAlign === 'right' },
  ]">
    <view v-if="label || $slots.label" class="zq-input__label" :style="labelStyle">
      <text v-if="required" class="zq-input__required">*</text>
      <slot name="label">
        <text class="zq-input__label-text">{{ label }}</text>
      </slot>
    </view>
    <view class="zq-input__body">
      <view v-if="prefixIcon || $slots.prefix" class="zq-input__prefix">
        <slot name="prefix">
          <zq-icon :name="prefixIcon" :size="16" color="var(--color-text-secondary)" />
        </slot>
      </view>
      <input
        class="zq-input__control"
        :type="type"
        :value="modelValue"
        :placeholder="placeholder"
        :placeholder-style="`color: var(--color-text-placeholder); font-size: 28rpx;`"
        :disabled="disabled"
        :readonly="readonly"
        :maxlength="maxlength"
        :focus="focus"
        :password="password"
        :confirm-type="confirmType"
        @input="handleInput"
        @focus="handleFocus"
        @blur="handleBlur"
        @confirm="handleConfirm"
      />
      <view v-if="clearable && modelValue && !disabled && !readonly" class="zq-input__clear" @click="handleClear">
        <zq-icon name="x-circle" :size="14" color="var(--color-text-placeholder)" />
      </view>
      <view v-if="suffixIcon || $slots.suffix" class="zq-input__suffix">
        <slot name="suffix">
          <zq-icon :name="suffixIcon" :size="16" color="var(--color-text-secondary)" />
        </slot>
      </view>
    </view>
    <view v-if="errorMessage" class="zq-input__error-msg">
      <text class="zq-input__error-text">{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  type: { type: String, default: 'text' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
  clearable: { type: Boolean, default: false },
  maxlength: { type: Number, default: -1 },
  prefixIcon: { type: String, default: '' },
  suffixIcon: { type: String, default: '' },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  inputAlign: { type: String, default: 'right' },
  labelWidth: { type: String, default: '180rpx' },
  focus: { type: Boolean, default: false },
  password: { type: Boolean, default: false },
  confirmType: { type: String, default: 'done' },
})

const emit = defineEmits(['update:modelValue', 'input', 'focus', 'blur', 'clear', 'confirm'])

const labelStyle = { width: props.labelWidth }

function handleInput(e) {
  const val = e.detail.value
  emit('update:modelValue', val)
  emit('input', val)
}

function handleFocus(e) {
  emit('focus', e)
}

function handleBlur(e) {
  emit('blur', e)
}

function handleClear() {
  emit('update:modelValue', '')
  emit('clear')
}

function handleConfirm(e) {
  emit('confirm', e)
}
</script>

<style lang="scss" scoped>
.zq-input {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 12rpx 32rpx;
  background-color: var(--color-bg-card);
  min-height: 88rpx;
}

.zq-input--border {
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

.zq-input--disabled {
  opacity: 0.6;
}

.zq-input__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-input__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-input__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-input__body {
  flex: 1;
  display: flex;
  align-items: center;
  min-width: 0;
}

.zq-input__prefix {
  margin-right: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

.zq-input__control {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  min-width: 0;
  height: 48rpx;
  line-height: 48rpx;
}

.zq-input--center .zq-input__control {
  text-align: center;
}

.zq-input--right .zq-input__control {
  text-align: right;
}

.zq-input__clear {
  margin-left: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 4rpx;
}

.zq-input__suffix {
  margin-left: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

.zq-input--error .zq-input__control {
  color: var(--color-error);
}

.zq-input__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-input__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
