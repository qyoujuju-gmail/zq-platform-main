<template>
  <view class="zq-avatar" :class="[`zq-avatar--${shape}`, `zq-avatar--${size}`]" :style="customStyle" @click="$emit('click', $event)">
    <image v-if="src" class="zq-avatar__image" :src="src" mode="aspectFill" @error="handleError" />
    <zq-icon v-else-if="icon" :name="icon" :size="iconSizeVal" :color="iconColor" />
    <text v-else class="zq-avatar__text" :style="{ fontSize: `${textSize}rpx` }"><slot>{{ text }}</slot></text>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  src: { type: String, default: '' },
  icon: { type: String, default: '' },
  text: { type: String, default: '' },
  shape: { type: String, default: 'circle', validator: (v) => ['circle', 'square'].includes(v) },
  size: { type: String, default: 'normal', validator: (v) => ['mini', 'small', 'normal', 'large'].includes(v) },
  bgColor: { type: String, default: '' },
})

const emit = defineEmits(['click', 'error'])

const sizeMap = { mini: 48, small: 64, normal: 80, large: 120 }
const iconSizeMap = { mini: 16, small: 20, normal: 28, large: 40 }
const textSizeMap = { mini: 20, small: 24, normal: 28, large: 36 }

const iconSizeVal = computed(() => iconSizeMap[props.size] || 28)
const textSize = computed(() => textSizeMap[props.size] || 28)
const iconColor = computed(() => '#ffffff')

const customStyle = computed(() => {
  const s = sizeMap[props.size] || 80
  return {
    width: `${s}rpx`,
    height: `${s}rpx`,
    backgroundColor: props.bgColor || 'var(--color-primary)',
  }
})

function handleError(e) {
  emit('error', e)
}
</script>

<style lang="scss" scoped>
.zq-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
}

.zq-avatar--circle { border-radius: 50%; }
.zq-avatar--square { border-radius: 12rpx; }
.zq-avatar--square.zq-avatar--mini { border-radius: 6rpx; }
.zq-avatar--square.zq-avatar--small { border-radius: 8rpx; }

.zq-avatar__image {
  width: 100%;
  height: 100%;
}

.zq-avatar__text {
  color: #ffffff;
  font-weight: 600;
  line-height: 1;
}
</style>
