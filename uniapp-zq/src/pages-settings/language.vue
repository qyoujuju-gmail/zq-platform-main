<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('common.language')" show-back />

    <view class="page-content">
      <view class="card" style="border-radius: 40rpx; overflow: hidden;">
        <zq-cell :title="t('common.followSystem')" icon="monitor" clickable @click="selectLocale('system')">
          <template #right-icon>
            <zq-icon v-if="appStore.localeMode === 'system'" name="check" :size="20" color="var(--color-primary)" />
          </template>
        </zq-cell>
        
        <zq-cell
          v-for="(item, index) in localeOptions"
          :key="item.value"
          :title="item.label"
          :icon="item.icon"
          clickable
          :border="index < localeOptions.length - 1"
          @click="selectLocale(item.value)"
        >
          <template #right-icon>
            <zq-icon v-if="appStore.localeMode === item.value" name="check" :size="20" color="var(--color-primary)" />
          </template>
        </zq-cell>
      </view>
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useAppStore } from '../stores/app'
import { useTheme } from '../composables/useTheme'
import { LOCALE_OPTIONS } from '../i18n/index'

const { t } = useI18n()
const appStore = useAppStore()
const { themeVars } = useTheme()
const localeOptions = LOCALE_OPTIONS

function selectLocale(mode) {
  appStore.setLocaleMode(mode)
  uni.showToast({
    title: t('common.success'),
    icon: 'none',
    duration: 1000,
  })
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
}
</style>
