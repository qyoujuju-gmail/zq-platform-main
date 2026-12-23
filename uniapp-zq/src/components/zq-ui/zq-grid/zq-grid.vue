<template>
  <view class="zq-grid" :class="[{ 'zq-grid--border': border }]">
    <view
      v-for="(item, index) in items"
      :key="index"
      class="zq-grid__item"
      :style="{ flexBasis: `${100 / columnNum}%` }"
      :hover-class="clickable ? 'zq-grid__item--active' : ''"
      @click="handleClick(item, index)"
    >
      <view class="zq-grid__item-content" :class="[{ 'zq-grid__item-content--square': square }]" :style="{ flexDirection: direction }">
        <view v-if="item.icon" class="zq-grid__item-icon">
          <zq-icon :name="item.icon" :size="iconSize" :color="item.iconColor || iconColor" />
        </view>
        <view v-if="item.image" class="zq-grid__item-icon">
          <image :src="item.image" :style="{ width: `${iconSize * 2}rpx`, height: `${iconSize * 2}rpx` }" mode="aspectFit" />
        </view>
        <text class="zq-grid__item-text">{{ item.text }}</text>
        <zq-badge v-if="item.badge" :value="item.badge" :dot="item.dot" class="zq-grid__item-badge" />
      </view>
    </view>
  </view>
</template>

<script setup>
const props = defineProps({
  items: { type: Array, default: () => [] },
  columnNum: { type: Number, default: 4 },
  border: { type: Boolean, default: true },
  square: { type: Boolean, default: false },
  clickable: { type: Boolean, default: true },
  direction: {
    type: String,
    default: 'column',
    validator: (v) => ['column', 'row'].includes(v),
  },
  iconSize: { type: Number, default: 24 },
  iconColor: { type: String, default: 'var(--color-primary)' },
})

const emit = defineEmits(['click'])

function handleClick(item, index) {
  emit('click', { item, index })
  if (item.url) {
    uni.navigateTo({ url: item.url })
  }
}
</script>

<style lang="scss" scoped>
.zq-grid {
  display: flex;
  flex-wrap: wrap;
  background-color: var(--color-bg-card);
}

.zq-grid--border {
  &::after {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    pointer-events: none;
  }
}

.zq-grid__item {
  box-sizing: border-box;
  position: relative;
}

.zq-grid--border .zq-grid__item {
  border-right: 1rpx solid var(--color-divider);
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-grid__item-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32rpx 16rpx;
  gap: 12rpx;
  position: relative;
}

.zq-grid__item-content--square {
  padding: 0;
  &::before {
    content: '';
    display: block;
    padding-top: 100%;
  }
}

.zq-grid__item--active {
  background-color: var(--color-bg-hover);
}

.zq-grid__item-icon {
  display: flex;
  align-items: center;
  justify-content: center;
}

.zq-grid__item-text {
  font-size: 24rpx;
  color: var(--color-text-primary);
  line-height: 1.4;
  text-align: center;
}

.zq-grid__item-badge {
  position: absolute;
  top: 8rpx;
  right: 8rpx;
}
</style>
