<template>
  <view
    class="zq-cell"
    :class="[
      { 'zq-cell--clickable': clickable || isLink },
      { 'zq-cell--center': center },
      { 'zq-cell--large': large },
    ]"
    :style="{ '--show-border': border ? '1' : '0', '--border-left': (icon || $slots.icon) ? '88rpx' : '32rpx' }"
    :hover-class="clickable || isLink ? 'zq-cell--active' : ''"
    @click="handleClick"
  >
    <view v-if="icon || $slots.icon" class="zq-cell__icon">
      <slot name="icon">
        <zq-icon v-if="icon" :name="icon" :size="large ? 22 : 20" color="var(--color-text-secondary)" />
      </slot>
    </view>

    <view class="zq-cell__content">
      <view class="zq-cell__title-wrap">
        <text v-if="title || $slots.title" class="zq-cell__title">
          <text v-if="required" class="zq-cell__required">*</text>
          <slot name="title">{{ title }}</slot>
        </text>
        <text v-if="label || $slots.label" class="zq-cell__label">
          <slot name="label">{{ label }}</slot>
        </text>
      </view>

      <view class="zq-cell__value-wrap">
        <slot>
          <text v-if="value" class="zq-cell__value">{{ value }}</text>
          <text v-else-if="placeholder" class="zq-cell__placeholder">{{ placeholder }}</text>
        </slot>
      </view>
    </view>

    <view v-if="isLink || $slots['right-icon']" class="zq-cell__right-icon">
      <slot name="right-icon">
        <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
      </slot>
    </view>
  </view>
</template>

<script setup>
const props = defineProps({
  title: { type: [String, Number], default: '' },
  value: { type: [String, Number], default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  icon: { type: String, default: '' },
  isLink: { type: Boolean, default: false },
  clickable: { type: Boolean, default: false },
  center: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  large: { type: Boolean, default: false },
  url: { type: String, default: '' },
  required: { type: Boolean, default: false },
})

const emit = defineEmits(['click'])

function handleClick(e) {
  emit('click', e)
  if (props.url) {
    uni.navigateTo({ url: props.url })
  }
}
</script>

<style lang="scss" scoped>
.zq-cell {
  display: flex;
  align-items: center;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
  --show-border: 1;
  --border-left: 32rpx;
}

.zq-cell::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: var(--border-left);
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
  opacity: var(--show-border);
}

.zq-cell--center {
  align-items: center;
}

.zq-cell--large {
  padding: 28rpx 32rpx;
}

.zq-cell--active {
  background-color: var(--color-bg-hover);
}

.zq-cell__icon {
  margin-right: 16rpx;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.zq-cell__content {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-width: 0;
}

.zq-cell__title-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.zq-cell__title {
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.2;
}

.zq-cell__label {
  display: block;
  margin-top: 6rpx;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  line-height: 1.4;
}

.zq-cell__value-wrap {
  flex-shrink: 0;
  margin-left: 16rpx;
  display: flex;
  align-items: center;
  position: relative;
  z-index: 1;
}

.zq-cell__value {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  text-align: right;
  line-height: 1.2;
}

.zq-cell__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
  text-align: right;
  line-height: 1.2;
}

.zq-cell__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.zq-cell--large .zq-cell__title {
  font-size: 30rpx;
}

.zq-cell__right-icon {
  margin-left: 8rpx;
  display: flex;
  align-items: center;
  flex-shrink: 0;
  line-height: 1;
}
</style>
