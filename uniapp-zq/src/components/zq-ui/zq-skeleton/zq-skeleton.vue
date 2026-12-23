<template>
  <view v-if="loading" class="zq-skeleton" :class="[{ 'zq-skeleton--animate': animate }]">
    <view v-if="avatar" class="zq-skeleton__avatar" :class="[`zq-skeleton__avatar--${avatarShape}`]" :style="avatarStyle" />
    <view class="zq-skeleton__content">
      <view v-if="title" class="zq-skeleton__title" :style="{ width: titleWidth }" />
      <view v-for="i in row" :key="i" class="zq-skeleton__row" :style="{ width: getRowWidth(i) }" />
    </view>
  </view>
  <slot v-else />
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  loading: { type: Boolean, default: true },
  row: { type: Number, default: 3 },
  title: { type: Boolean, default: false },
  titleWidth: { type: String, default: '40%' },
  avatar: { type: Boolean, default: false },
  avatarSize: { type: Number, default: 64 },
  avatarShape: { type: String, default: 'round', validator: (v) => ['round', 'square'].includes(v) },
  animate: { type: Boolean, default: true },
  rowWidth: { type: [String, Array], default: '100%' },
})

const avatarStyle = computed(() => ({
  width: `${props.avatarSize}rpx`,
  height: `${props.avatarSize}rpx`,
}))

function getRowWidth(index) {
  if (Array.isArray(props.rowWidth)) {
    return props.rowWidth[index - 1] || '100%'
  }
  if (index === props.row) return '60%'
  return props.rowWidth
}
</script>

<style lang="scss" scoped>
.zq-skeleton {
  display: flex;
  padding: 24rpx;
}

.zq-skeleton__avatar {
  flex-shrink: 0;
  margin-right: 24rpx;
  background-color: var(--color-bg-input);
}

.zq-skeleton__avatar--round { border-radius: 50%; }
.zq-skeleton__avatar--square { border-radius: 8rpx; }

.zq-skeleton__content {
  flex: 1;
}

.zq-skeleton__title {
  height: 32rpx;
  margin-bottom: 24rpx;
  background-color: var(--color-bg-input);
  border-radius: 6rpx;
}

.zq-skeleton__row {
  height: 24rpx;
  margin-bottom: 16rpx;
  background-color: var(--color-bg-input);
  border-radius: 6rpx;

  &:last-child { margin-bottom: 0; }
}

.zq-skeleton--animate .zq-skeleton__avatar,
.zq-skeleton--animate .zq-skeleton__title,
.zq-skeleton--animate .zq-skeleton__row {
  animation: zq-skeleton-pulse 1.5s ease-in-out infinite;
}

@keyframes zq-skeleton-pulse {
  0% { opacity: 1; }
  50% { opacity: 0.4; }
  100% { opacity: 1; }
}
</style>
