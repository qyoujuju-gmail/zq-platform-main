<template>
  <view
    v-if="visible"
    class="zq-tag"
    :class="[
      `zq-tag--${type}`,
      `zq-tag--${size}`,
      { 'zq-tag--plain': plain },
      { 'zq-tag--round': round },
      { 'zq-tag--mark': mark },
    ]"
    @click="$emit('click', $event)"
  >
    <zq-icon v-if="icon" :name="icon" :size="iconSize" :color="iconColor" class="zq-tag__icon" />
    <text class="zq-tag__text"><slot>{{ text }}</slot></text>
    <view v-if="closeable" class="zq-tag__close" @click.stop="handleClose">
      <zq-icon name="x" :size="10" :color="iconColor" />
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    default: 'default',
    validator: (v) => ['default', 'primary', 'success', 'warning', 'danger'].includes(v),
  },
  size: {
    type: String,
    default: 'normal',
    validator: (v) => ['small', 'normal', 'large'].includes(v),
  },
  text: { type: String, default: '' },
  icon: { type: String, default: '' },
  plain: { type: Boolean, default: false },
  round: { type: Boolean, default: false },
  mark: { type: Boolean, default: false },
  closeable: { type: Boolean, default: false },
})

const emit = defineEmits(['click', 'close'])

const visible = ref(true)

const iconSize = computed(() => {
  const map = { small: 10, normal: 12, large: 14 }
  return map[props.size] || 12
})

const iconColor = computed(() => {
  if (props.plain) {
    const map = {
      primary: 'var(--color-primary)',
      success: 'var(--color-success)',
      warning: 'var(--color-warning)',
      danger: 'var(--color-error)',
      default: 'var(--color-text-secondary)',
    }
    return map[props.type] || 'var(--color-text-secondary)'
  }
  if (props.type === 'default') return 'var(--color-text-secondary)'
  return '#ffffff'
})

function handleClose() {
  visible.value = false
  emit('close')
}
</script>

<style lang="scss" scoped>
.zq-tag {
  display: inline-flex;
  align-items: center;
  padding: 4rpx 12rpx;
  font-size: 22rpx;
  border-radius: 8rpx;
  border: 2rpx solid transparent;
  line-height: 1.4;
}

.zq-tag--round { border-radius: 999rpx; padding: 4rpx 16rpx; }
.zq-tag--mark { border-radius: 0 999rpx 999rpx 0; padding: 4rpx 16rpx 4rpx 12rpx; }

.zq-tag--small { font-size: 20rpx; padding: 2rpx 8rpx; }
.zq-tag--large { font-size: 26rpx; padding: 6rpx 16rpx; }

.zq-tag--default { background-color: var(--color-bg-hover); color: var(--color-text-secondary); }
.zq-tag--primary { background-color: var(--color-primary); color: #ffffff; }
.zq-tag--success { background-color: var(--color-success); color: #ffffff; }
.zq-tag--warning { background-color: var(--color-warning); color: #ffffff; }
.zq-tag--danger { background-color: var(--color-error); color: #ffffff; }

.zq-tag--plain {
  background-color: transparent;
  &.zq-tag--default { border-color: var(--color-border); color: var(--color-text-secondary); }
  &.zq-tag--primary { border-color: var(--color-primary); color: var(--color-primary); background-color: rgba(99, 102, 241, 0.08); }
  &.zq-tag--success { border-color: var(--color-success); color: var(--color-success); background-color: rgba(16, 185, 129, 0.08); }
  &.zq-tag--warning { border-color: var(--color-warning); color: var(--color-warning); background-color: rgba(245, 158, 11, 0.08); }
  &.zq-tag--danger { border-color: var(--color-error); color: var(--color-error); background-color: rgba(239, 68, 68, 0.08); }
}

.zq-tag__icon { margin-right: 4rpx; }
.zq-tag__text { line-height: 1.4; }
.zq-tag__close { margin-left: 6rpx; display: flex; align-items: center; }
</style>
