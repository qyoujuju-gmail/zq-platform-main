<template>
  <view class="zq-stepper" :class="[{ 'zq-stepper--disabled': disabled }, `zq-stepper--${theme}`]">
    <view
      class="zq-stepper__btn zq-stepper__minus"
      :class="[{ 'zq-stepper__btn--disabled': minusDisabled }]"
      @click.stop="handleMinus"
    >
      <zq-icon name="minus" :size="14" :color="minusDisabled ? 'var(--color-text-disabled)' : 'var(--color-text-primary)'" />
    </view>
    <input
      class="zq-stepper__input"
      type="number"
      :value="currentValue"
      :disabled="disabled || disableInput"
      @blur="handleInput"
      @click.stop
    />
    <view
      class="zq-stepper__btn zq-stepper__plus"
      :class="[{ 'zq-stepper__btn--disabled': plusDisabled }]"
      @click.stop="handlePlus"
    >
      <zq-icon name="plus" :size="14" :color="plusDisabled ? 'var(--color-text-disabled)' : plusIconColor" />
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: Number, default: 0 },
  min: { type: Number, default: 0 },
  max: { type: Number, default: Infinity },
  step: { type: Number, default: 1 },
  disabled: { type: Boolean, default: false },
  disableInput: { type: Boolean, default: false },
  integer: { type: Boolean, default: false },
  theme: {
    type: String,
    default: 'default',
    validator: (v) => ['default', 'round'].includes(v),
  },
})

const emit = defineEmits(['update:modelValue', 'change', 'plus', 'minus'])

const currentValue = computed(() => props.modelValue)
const minusDisabled = computed(() => props.disabled || currentValue.value <= props.min)
const plusDisabled = computed(() => props.disabled || currentValue.value >= props.max)
const plusIconColor = computed(() => props.theme === 'round' ? '#ffffff' : 'var(--color-text-primary)')

function clamp(val) {
  return Math.min(Math.max(val, props.min), props.max)
}

function handleMinus() {
  if (minusDisabled.value) return
  const val = clamp(currentValue.value - props.step)
  emit('update:modelValue', val)
  emit('change', val)
  emit('minus')
}

function handlePlus() {
  if (plusDisabled.value) return
  const val = clamp(currentValue.value + props.step)
  emit('update:modelValue', val)
  emit('change', val)
  emit('plus')
}

function handleInput(e) {
  let val = Number(e.detail.value)
  if (isNaN(val)) val = props.min
  if (props.integer) val = Math.round(val)
  val = clamp(val)
  emit('update:modelValue', val)
  emit('change', val)
}
</script>

<style lang="scss" scoped>
.zq-stepper {
  display: inline-flex;
  align-items: center;
}

.zq-stepper__btn {
  width: 64rpx;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-input);
  border-radius: 8rpx;
  flex-shrink: 0;
}

.zq-stepper__btn--disabled {
  opacity: 0.4;
}

.zq-stepper__input {
  width: 100rpx;
  height: 64rpx;
  margin: 0 4rpx;
  text-align: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
  background-color: var(--color-bg-input);
  border-radius: 8rpx;
  border: none;
}

/* Round theme */
.zq-stepper--round .zq-stepper__btn {
  border-radius: 50%;
}

.zq-stepper--round .zq-stepper__plus {
  background-color: var(--color-primary);
}

.zq-stepper--round .zq-stepper__input {
  background-color: transparent;
}

.zq-stepper--disabled {
  opacity: 0.5;
}
</style>
