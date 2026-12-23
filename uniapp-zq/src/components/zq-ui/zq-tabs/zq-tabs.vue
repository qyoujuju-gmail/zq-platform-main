<template>
  <view class="zq-tabs">
    <scroll-view class="zq-tabs__wrap" scroll-x :scroll-left="scrollLeft" scroll-with-animation>
      <view class="zq-tabs__nav" :class="[`zq-tabs__nav--${type}`]">
        <view
          v-for="(item, index) in tabs"
          :key="index"
          class="zq-tabs__tab"
          :class="[
            { 'zq-tabs__tab--active': modelValue === index },
            { 'zq-tabs__tab--disabled': item.disabled },
          ]"
          @click="handleClick(index, item)"
        >
          <zq-icon v-if="item.icon" :name="item.icon" :size="16" :color="modelValue === index ? activeColor : 'var(--color-text-secondary)'" class="zq-tabs__tab-icon" />
          <text class="zq-tabs__tab-text" :style="modelValue === index ? { color: activeColor } : {}">{{ item.title || item }}</text>
          <zq-badge v-if="item.badge" :value="item.badge" :dot="item.dot" />
        </view>
        <view v-if="type === 'line'" class="zq-tabs__line" :style="lineStyle" />
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  modelValue: { type: Number, default: 0 },
  tabs: { type: Array, default: () => [] },
  type: {
    type: String,
    default: 'line',
    validator: (v) => ['line', 'card'].includes(v),
  },
  activeColor: { type: String, default: 'var(--color-primary)' },
  bgColor: { type: String, default: '' },
  swipeable: { type: Boolean, default: false },
  sticky: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'change', 'click'])

const scrollLeft = ref(0)

const lineStyle = computed(() => {
  const count = props.tabs.length
  if (count === 0) return {}
  const width = Math.min(100 / count, 25)
  const left = (100 / count) * props.modelValue + (100 / count - width) / 2
  return {
    width: `${width}%`,
    left: `${left}%`,
  }
})

function handleClick(index, item) {
  if (item.disabled) return
  emit('update:modelValue', index)
  emit('change', index)
  emit('click', { index, item })
}
</script>

<style lang="scss" scoped>
.zq-tabs__wrap {
  white-space: nowrap;
}

.zq-tabs__nav {
  position: relative;
  display: flex;
  background-color: v-bind('props.bgColor || "var(--color-bg-card)"');
}

.zq-tabs__nav--card {
  // margin: 0 24rpx;
  border-radius: 40rpx;
  background-color: v-bind('props.bgColor || "var(--color-bg-input)"');
  padding: 12rpx;
}

.zq-tabs__tab {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 12rpx;
  font-size: 28rpx;
  color: var(--color-text-secondary);
  position: relative;
  transition: color 0.2s;
  white-space: nowrap;
}

.zq-tabs__tab--active {
  color: var(--color-primary);
  font-weight: 600;
}

.zq-tabs__nav--card .zq-tabs__tab--active {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  box-shadow: 0 1rpx 4rpx rgba(0, 0, 0, 0.08);
}

.zq-tabs__tab--disabled {
  color: var(--color-text-disabled);
  opacity: 0.6;
}

.zq-tabs__tab-icon {
  margin-right: 6rpx;
}

.zq-tabs__tab-text {
  line-height: 1.4;
}

.zq-tabs__line {
  position: absolute;
  bottom: 0;
  height: 6rpx;
  background-color: var(--color-primary);
  border-radius: 6rpx;
  transition: left 0.3s ease, width 0.3s ease;
}
</style>
