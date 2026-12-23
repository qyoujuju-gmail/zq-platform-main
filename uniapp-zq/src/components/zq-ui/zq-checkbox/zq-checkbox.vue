<template>
  <view
    class="zq-checkbox"
    :class="[
      { 'zq-checkbox--checked': isChecked },
      { 'zq-checkbox--disabled': disabled },
      { 'zq-checkbox--label-left': labelPosition === 'left' },
    ]"
    @click="handleClick"
  >
    <view class="zq-checkbox__icon" :class="[`zq-checkbox__icon--${shape}`]" :style="iconStyle">
      <zq-icon v-if="isChecked" name="check" :size="iconSize" :color="checkIconColor" />
    </view>
    <text v-if="$slots.default || label" class="zq-checkbox__label">
      <slot>{{ label }}</slot>
    </text>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  label: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  shape: {
    type: String,
    default: 'round',
    validator: (v) => ['round', 'square'].includes(v),
  },
  checkedColor: { type: String, default: '' },
  iconSize: { type: Number, default: 14 },
  labelPosition: {
    type: String,
    default: 'right',
    validator: (v) => ['left', 'right'].includes(v),
  },
})

const emit = defineEmits(['update:modelValue', 'change'])

const isChecked = computed(() => props.modelValue)

const iconStyle = computed(() => {
  if (isChecked.value) {
    return {
      backgroundColor: props.checkedColor || 'var(--color-primary)',
      borderColor: props.checkedColor || 'var(--color-primary)',
    }
  }
  return {}
})

const checkIconColor = computed(() => '#ffffff')

function handleClick() {
  if (props.disabled) return
  const newVal = !isChecked.value
  emit('update:modelValue', newVal)
  emit('change', newVal)
}
</script>

<style lang="scss" scoped>
.zq-checkbox {
  display: inline-flex;
  align-items: center;
  gap: 12rpx;
}

.zq-checkbox--label-left {
  flex-direction: row-reverse;
}

.zq-checkbox__icon {
  width: 40rpx;
  height: 40rpx;
  border: 2rpx solid var(--color-border);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  flex-shrink: 0;
  box-sizing: border-box;
  line-height: 1;
}

.zq-checkbox__icon--round {
  border-radius: 50%;
}

.zq-checkbox__icon--square {
  border-radius: 6rpx;
}

.zq-checkbox--checked .zq-checkbox__icon {
  background-color: var(--color-primary);
  border-color: var(--color-primary);
}

.zq-checkbox--disabled {
  opacity: 0.5;
}

.zq-checkbox__label {
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.4;
}

.zq-checkbox--disabled .zq-checkbox__label {
  color: var(--color-text-disabled);
}
</style>
