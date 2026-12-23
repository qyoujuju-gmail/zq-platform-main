<template>
  <view class="zq-empty">
    <view class="zq-empty__image">
      <slot name="image">
        <zq-icon :name="icon" :size="iconSize" color="var(--color-text-disabled)" />
      </slot>
    </view>
    <text v-if="description || $slots.description" class="zq-empty__description">
      <slot name="description">{{ description || t('component.empty') }}</slot>
    </text>
    <view v-if="$slots.default" class="zq-empty__bottom">
      <slot />
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

defineProps({
  icon: { type: String, default: 'inbox' },
  iconSize: { type: Number, default: 48 },
  description: { type: String, default: '' },
})
</script>

<style lang="scss" scoped>
.zq-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 64rpx 32rpx;
}

.zq-empty__image {
  margin-bottom: 24rpx;
}

.zq-empty__description {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
  line-height: 1.5;
  text-align: center;
}

.zq-empty__bottom {
  margin-top: 32rpx;
}
</style>
