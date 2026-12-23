<template>
  <view v-if="visible" class="zq-notice-bar" :class="[`zq-notice-bar--${type}`, { 'zq-notice-bar--wrapable': wrapable }]" @click="$emit('click', $event)">
    <view v-if="leftIcon" class="zq-notice-bar__left-icon">
      <zq-icon :name="leftIcon" :size="16" :color="iconColor" />
    </view>
    <view class="zq-notice-bar__wrap" ref="wrapRef">
      <view class="zq-notice-bar__content" :class="[{ 'zq-notice-bar__content--scrollable': scrollable && !wrapable }]" :style="contentStyle">
        <text class="zq-notice-bar__text"><slot>{{ text }}</slot></text>
      </view>
    </view>
    <view v-if="mode === 'closeable'" class="zq-notice-bar__right-icon" @click.stop="handleClose">
      <zq-icon name="x" :size="14" :color="iconColor" />
    </view>
    <view v-else-if="mode === 'link'" class="zq-notice-bar__right-icon">
      <zq-icon name="chevron-right" :size="14" :color="iconColor" />
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  text: { type: String, default: '' },
  type: {
    type: String,
    default: 'warning',
    validator: (v) => ['primary', 'success', 'warning', 'danger'].includes(v),
  },
  mode: {
    type: String,
    default: '',
    validator: (v) => ['', 'closeable', 'link'].includes(v),
  },
  leftIcon: { type: String, default: 'megaphone' },
  scrollable: { type: Boolean, default: false },
  wrapable: { type: Boolean, default: false },
  speed: { type: Number, default: 60 },
})

const emit = defineEmits(['click', 'close'])

const visible = ref(true)

const colorMap = {
  primary: { bg: 'rgba(99,102,241,0.08)', text: 'var(--color-primary)', icon: 'var(--color-primary)' },
  success: { bg: 'rgba(16,185,129,0.08)', text: 'var(--color-success)', icon: 'var(--color-success)' },
  warning: { bg: 'rgba(245,158,11,0.08)', text: '#b45309', icon: '#b45309' },
  danger: { bg: 'rgba(239,68,68,0.08)', text: 'var(--color-error)', icon: 'var(--color-error)' },
}

const iconColor = computed(() => colorMap[props.type]?.icon || '#b45309')

const contentStyle = computed(() => {
  if (props.scrollable && !props.wrapable) {
    return { animation: `zq-notice-scroll ${Math.max(props.text.length * 0.3, 5)}s linear infinite` }
  }
  return {}
})

function handleClose() {
  visible.value = false
  emit('close')
}
</script>

<style lang="scss" scoped>
.zq-notice-bar {
  display: flex;
  align-items: center;
  padding: 16rpx 24rpx;
  font-size: 24rpx;
  line-height: 1.5;
  border-radius: 16rpx;
}

.zq-notice-bar--warning { background-color: rgba(245, 158, 11, 0.08); color: #b45309; }
.zq-notice-bar--primary { background-color: rgba(99, 102, 241, 0.08); color: var(--color-primary); }
.zq-notice-bar--success { background-color: rgba(16, 185, 129, 0.08); color: var(--color-success); }
.zq-notice-bar--danger { background-color: rgba(239, 68, 68, 0.08); color: var(--color-error); }

.zq-notice-bar__left-icon {
  margin-right: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

.zq-notice-bar__wrap {
  flex: 1;
  overflow: hidden;
}

.zq-notice-bar__content--scrollable {
  white-space: nowrap;
}

.zq-notice-bar__text {
  font-size: 24rpx;
  line-height: 1.5;
}

.zq-notice-bar--wrapable .zq-notice-bar__text {
  word-wrap: break-word;
}

.zq-notice-bar__right-icon {
  margin-left: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

@keyframes zq-notice-scroll {
  0% { transform: translateX(100%); }
  100% { transform: translateX(-100%); }
}
</style>
