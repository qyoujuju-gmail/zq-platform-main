<template>
  <view class="zq-textarea" :class="[
    { 'zq-textarea--disabled': disabled },
    { 'zq-textarea--readonly': readonly },
    { 'zq-textarea--error': error },
    { 'zq-textarea--border': border },
  ]">
    <view v-if="label || $slots.label" class="zq-textarea__label">
      <text v-if="required" class="zq-textarea__required">*</text>
      <slot name="label">
        <text class="zq-textarea__label-text">{{ label }}</text>
      </slot>
    </view>
    <view class="zq-textarea__body">
      <textarea
        class="zq-textarea__control"
        :value="modelValue"
        :placeholder="placeholder"
        :placeholder-style="`color: var(--color-text-placeholder); font-size: 28rpx;`"
        :disabled="disabled || readonly"
        :maxlength="maxlength"
        :focus="focus"
        :auto-height="autoHeight"
        :style="{ height: autoHeight ? 'auto' : `${height}rpx` }"
        @input="handleInput"
        @focus="handleFocus"
        @blur="handleBlur"
      />
      <view v-if="showWordLimit && maxlength > 0" class="zq-textarea__limit">
        <text class="zq-textarea__limit-text">{{ currentLength }}/{{ maxlength }}</text>
      </view>
    </view>
    <view v-if="errorMessage" class="zq-textarea__error-msg">
      <text class="zq-textarea__error-text">{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
  maxlength: { type: Number, default: -1 },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  autoHeight: { type: Boolean, default: false },
  height: { type: Number, default: 200 },
  showWordLimit: { type: Boolean, default: false },
  focus: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'input', 'focus', 'blur'])

const currentLength = computed(() => (props.modelValue || '').length)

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
</script>

<style lang="scss" scoped>
.zq-textarea {
  padding: 24rpx 0rpx;
  background-color: var(--color-bg-card);
}

.zq-textarea--border {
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

.zq-textarea--disabled {
  opacity: 0.6;
}

.zq-textarea--readonly {
  .zq-textarea__control {
    background-color: var(--color-bg-page);
  }
}

.zq-textarea__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
}

.zq-textarea__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-textarea__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-textarea__body {
  position: relative;
}

.zq-textarea__control {
  width: 100%;
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.6;
  padding: 16rpx;
  background-color: var(--color-bg-input);
  border-radius: 12rpx;
  box-sizing: border-box;
}

.zq-textarea--error .zq-textarea__control {
  border: 1rpx solid var(--color-error);
}

.zq-textarea__limit {
  display: flex;
  justify-content: flex-end;
  padding-top: 8rpx;
}

.zq-textarea__limit-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.zq-textarea__error-msg {
  padding-top: 8rpx;
}

.zq-textarea__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
