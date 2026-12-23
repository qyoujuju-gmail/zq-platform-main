<template>
  <button
    class="zq-button"
    :class="[
      `zq-button--${type}`,
      `zq-button--${size}`,
      { 'zq-button--plain': plain },
      { 'zq-button--round': round },
      { 'zq-button--square': square },
      { 'zq-button--block': block },
      { 'zq-button--disabled': disabled },
      { 'zq-button--loading': loading },
      { 'zq-button--hairline': hairline },
    ]"
    :disabled="disabled || loading"
    :hover-class="disabled || loading ? '' : 'zq-button--active'"
    @click="handleClick"
  >
    <view v-if="loading" class="zq-button__loading">
      <view class="zq-button__loading-icon" />
    </view>
    <view v-if="icon && !loading" class="zq-button__icon">
      <zq-icon :name="icon" :size="iconSize" :color="iconColor" />
    </view>
    <text v-if="$slots.default || text" class="zq-button__text">
      <slot>{{ text }}</slot>
    </text>
  </button>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    default: 'default',
    validator: (v) => ['default', 'primary', 'success', 'warning', 'danger', 'info'].includes(v),
  },
  size: {
    type: String,
    default: 'normal',
    validator: (v) => ['mini', 'small', 'normal', 'large'].includes(v),
  },
  text: { type: String, default: '' },
  icon: { type: String, default: '' },
  plain: { type: Boolean, default: false },
  round: { type: Boolean, default: false },
  square: { type: Boolean, default: false },
  block: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  hairline: { type: Boolean, default: false },
})

const emit = defineEmits(['click'])

const iconSize = computed(() => {
  const map = { mini: 12, small: 14, normal: 16, large: 18 }
  return map[props.size] || 16
})

const iconColor = computed(() => {
  if (props.disabled) return 'var(--color-text-disabled)'
  if (props.plain) {
    const map = {
      primary: 'var(--color-primary)',
      success: 'var(--color-success)',
      warning: 'var(--color-warning)',
      danger: 'var(--color-error)',
      info: 'var(--color-info)',
      default: 'var(--color-text-primary)',
    }
    return map[props.type] || 'var(--color-text-primary)'
  }
  if (props.type === 'default') return 'var(--color-text-primary)'
  return '#ffffff'
})

function handleClick(e) {
  if (!props.disabled && !props.loading) {
    emit('click', e)
  }
}
</script>

<style lang="scss" scoped>
.zq-button {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 30rpx;
  height: 80rpx;
  font-size: 28rpx;
  font-weight: 500;
  border-radius: 16rpx;
  border: 2rpx solid transparent;
  box-sizing: border-box;
  line-height: 1;
  transition: opacity 0.2s;

  &::after { border: none; }
}

.zq-button--block {
  display: flex;
  width: 100%;
}

.zq-button--round { border-radius: 999rpx; }
.zq-button--square { border-radius: 0; }

/* Sizes */
.zq-button--mini {
  height: 48rpx;
  padding: 0 16rpx;
  font-size: 22rpx;
  border-radius: 8rpx;
}
.zq-button--small {
  height: 60rpx;
  padding: 0 20rpx;
  font-size: 24rpx;
  border-radius: 12rpx;
}
.zq-button--large {
  height: 96rpx;
  padding: 0 40rpx;
  font-size: 32rpx;
  border-radius: 20rpx;
}

/* Types */
.zq-button--default {
  background-color: var(--color-bg-card);
  border-color: var(--color-border);
  color: var(--color-text-primary);
}
.zq-button--primary {
  background-color: var(--color-primary);
  color: #ffffff;
}
.zq-button--success {
  background-color: var(--color-success);
  color: #ffffff;
}
.zq-button--warning {
  background-color: var(--color-warning);
  color: #ffffff;
}
.zq-button--danger {
  background-color: var(--color-error);
  color: #ffffff;
}
.zq-button--info {
  background-color: var(--color-info);
  color: #ffffff;
}

/* Plain */
.zq-button--plain {
  background-color: transparent;
  &.zq-button--primary {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
  &.zq-button--success {
    color: var(--color-success);
    border-color: var(--color-success);
  }
  &.zq-button--warning {
    color: var(--color-warning);
    border-color: var(--color-warning);
  }
  &.zq-button--danger {
    color: var(--color-error);
    border-color: var(--color-error);
  }
  &.zq-button--info {
    color: var(--color-info);
    border-color: var(--color-info);
  }
}

/* Hairline */
.zq-button--hairline {
  border-width: 1rpx;
}

/* Disabled */
.zq-button--disabled {
  opacity: 0.5;
}

/* Active */
.zq-button--active {
  opacity: 0.7;
}

/* Loading */
.zq-button__loading {
  margin-right: 8rpx;
}
.zq-button__loading-icon {
  width: 32rpx;
  height: 32rpx;
  border: 3rpx solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: zq-spin 0.6s linear infinite;
}
@keyframes zq-spin {
  to { transform: rotate(360deg); }
}

.zq-button__icon {
  margin-right: 8rpx;
}

.zq-button__text {
  line-height: 1;
}
</style>
