<template>
  <view class="zq-search-bar" :class="[{ 'zq-search-bar--round': shape === 'round' }]">
    <view class="zq-search-bar__content">
      <view class="zq-search-bar__icon">
        <zq-icon name="search" :size="16" color="var(--color-text-placeholder)" />
      </view>
      <input
        class="zq-search-bar__input"
        type="text"
        :value="modelValue"
        :placeholder="placeholder || t('component.searchPlaceholder')"
        :placeholder-style="`color: var(--color-text-placeholder); font-size: 28rpx;`"
        :focus="focus"
        confirm-type="search"
        @input="handleInput"
        @focus="handleFocus"
        @blur="handleBlur"
        @confirm="handleSearch"
      />
      <view v-if="modelValue" class="zq-search-bar__clear" @click="handleClear">
        <zq-icon name="x-circle" :size="14" color="var(--color-text-placeholder)" />
      </view>
    </view>
    <text v-if="showAction" class="zq-search-bar__action" @click="handleAction">
      {{ actionText || t('common.cancel') }}
    </text>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: '' },
  shape: { type: String, default: 'round', validator: (v) => ['round', 'square'].includes(v) },
  showAction: { type: Boolean, default: false },
  actionText: { type: String, default: '' },
  focus: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'search', 'focus', 'blur', 'clear', 'action'])

function handleInput(e) {
  emit('update:modelValue', e.detail.value)
}

function handleFocus(e) {
  emit('focus', e)
}

function handleBlur(e) {
  emit('blur', e)
}

function handleSearch() {
  emit('search', props.modelValue)
}

function handleClear() {
  emit('update:modelValue', '')
  emit('clear')
}

function handleAction() {
  emit('action')
}
</script>

<style lang="scss" scoped>
.zq-search-bar {
  display: flex;
  align-items: center;
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
}

.zq-search-bar__content {
  flex: 1;
  display: flex;
  align-items: center;
  height: 68rpx;
  padding: 0 20rpx;
  background-color: var(--color-bg-input);
  border-radius: 12rpx;
}

.zq-search-bar--round .zq-search-bar__content {
  border-radius: 999rpx;
}

.zq-search-bar__icon {
  margin-right: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

.zq-search-bar__input {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  height: 100%;
}

.zq-search-bar__clear {
  margin-left: 12rpx;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 4rpx;
}

.zq-search-bar__action {
  margin-left: 16rpx;
  font-size: 28rpx;
  color: var(--color-primary);
  white-space: nowrap;
  flex-shrink: 0;
}
</style>
