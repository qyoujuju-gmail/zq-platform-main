<template>
  <view class="zq-collapse">
    <view
      class="zq-collapse__header"
      :class="[{ 'zq-collapse__header--expanded': isExpanded, 'zq-collapse__header--border': border }]"
      @click="toggle"
    >
      <view class="zq-collapse__title-wrap">
        <zq-icon v-if="icon" :name="icon" :size="18" color="var(--color-text-secondary)" class="zq-collapse__icon" />
        <text class="zq-collapse__title">{{ title }}</text>
      </view>
      <view class="zq-collapse__arrow" :class="[{ 'zq-collapse__arrow--up': isExpanded }]">
        <zq-icon name="chevron-down" :size="16" color="var(--color-text-placeholder)" />
      </view>
    </view>
    <view class="zq-collapse__body" :class="[{ 'zq-collapse__body--expanded': isExpanded }]">
      <view class="zq-collapse__content">
        <slot />
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  title: { type: String, default: '' },
  icon: { type: String, default: '' },
  expanded: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['change', 'update:expanded'])

const isExpanded = ref(props.expanded)

watch(() => props.expanded, (val) => {
  isExpanded.value = val
})

function toggle() {
  if (props.disabled) return
  isExpanded.value = !isExpanded.value
  emit('update:expanded', isExpanded.value)
  emit('change', isExpanded.value)
}
</script>

<style lang="scss" scoped>
.zq-collapse {
  background-color: var(--color-bg-card);
}

.zq-collapse__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
}

.zq-collapse__header--border {
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-collapse__header--expanded.zq-collapse__header--border {
  border-bottom-color: var(--color-divider);
}

.zq-collapse__title-wrap {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.zq-collapse__icon {
  margin-right: 12rpx;
}

.zq-collapse__title {
  font-size: 28rpx;
  color: var(--color-text-primary);
  font-weight: 500;
}

.zq-collapse__arrow {
  transition: transform 0.3s;
  flex-shrink: 0;
}

.zq-collapse__arrow--up {
  transform: rotate(180deg);
}

.zq-collapse__body {
  max-height: 0;
  overflow: hidden;
  transition: max-height 0.3s ease;
}

.zq-collapse__body--expanded {
  max-height: 2000rpx;
}

.zq-collapse__content {
  padding: 24rpx 32rpx;
  font-size: 26rpx;
  color: var(--color-text-secondary);
  line-height: 1.6;
}
</style>
