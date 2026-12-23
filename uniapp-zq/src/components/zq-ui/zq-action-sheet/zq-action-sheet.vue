<template>
  <zq-popup :show="show" position="bottom" round @update:show="handleClose">
    <view class="zq-action-sheet">
      <text v-if="title" class="zq-action-sheet__title">{{ title }}</text>
      <text v-if="description" class="zq-action-sheet__description">{{ description }}</text>
      <view class="zq-action-sheet__list">
        <view
          v-for="(item, index) in actions"
          :key="index"
          class="zq-action-sheet__item"
          :class="[
            { 'zq-action-sheet__item--disabled': item.disabled },
            { 'zq-action-sheet__item--loading': item.loading },
          ]"
          :style="{ color: item.color || '' }"
          hover-class="zq-action-sheet__item--active"
          @click="handleSelect(item, index)"
        >
          <zq-loading v-if="item.loading" :size="36" />
          <template v-else>
            <text class="zq-action-sheet__item-name">{{ item.name }}</text>
            <text v-if="item.subname" class="zq-action-sheet__item-subname">{{ item.subname }}</text>
          </template>
        </view>
      </view>
      <view v-if="cancelText" class="zq-action-sheet__gap" />
      <view v-if="cancelText" class="zq-action-sheet__cancel" hover-class="zq-action-sheet__item--active" @click="handleCancel">
        <text class="zq-action-sheet__cancel-text">{{ cancelText }}</text>
      </view>
      <view class="zq-action-sheet__safe-area" />
    </view>
  </zq-popup>
</template>

<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  show: { type: Boolean, default: false },
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  actions: { type: Array, default: () => [] },
  cancelText: { type: String, default: '' },
  closeOnClickAction: { type: Boolean, default: true },
})

const emit = defineEmits(['update:show', 'select', 'cancel', 'close'])

function handleSelect(item, index) {
  if (item.disabled || item.loading) return
  emit('select', { item, index })
  if (props.closeOnClickAction) {
    handleClose()
  }
}

function handleCancel() {
  emit('cancel')
  handleClose()
}

function handleClose() {
  emit('update:show', false)
  emit('close')
}
</script>

<style lang="scss" scoped>
.zq-action-sheet__title {
  display: block;
  text-align: center;
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 32rpx 32rpx 8rpx;
  line-height: 1.4;
}

.zq-action-sheet__description {
  display: block;
  text-align: center;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  padding: 8rpx 32rpx 16rpx;
  line-height: 1.5;
}

.zq-action-sheet__item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 28rpx 32rpx;
  font-size: 30rpx;
  color: var(--color-text-primary);
  background-color: var(--color-bg-card);
  position: relative;

  &::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 32rpx;
    right: 32rpx;
    height: 1rpx;
    background-color: var(--color-divider);
  }

  &:last-child::after { display: none; }
}

.zq-action-sheet__item--active {
  background-color: var(--color-bg-hover);
}

.zq-action-sheet__item--disabled {
  color: var(--color-text-disabled);
  opacity: 0.6;
}

.zq-action-sheet__item-name {
  font-size: 30rpx;
  line-height: 1.4;
}

.zq-action-sheet__item-subname {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-top: 4rpx;
}

.zq-action-sheet__gap {
  height: 16rpx;
  background-color: var(--color-bg-page);
}

.zq-action-sheet__cancel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
}

.zq-action-sheet__cancel-text {
  font-size: 30rpx;
  color: var(--color-text-secondary);
}

.zq-action-sheet__safe-area {
  padding-bottom: env(safe-area-inset-bottom);
}
</style>
