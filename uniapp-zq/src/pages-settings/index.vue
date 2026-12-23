<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('common.settings')" show-back />

    <view class="page-content">
      <view class="card" style="border-radius: 16rpx; overflow: hidden;">
        <zq-cell :title="t('common.language')" icon="languages" is-link :value="currentLocaleName" url="/pages-settings/language" />
        <zq-cell :title="t('common.theme')" icon="palette" is-link :value="currentThemeName" url="/pages-settings/theme" :border="false" />
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAppStore } from '../stores/app'
import { useTheme } from '../composables/useTheme'
import { LOCALE_OPTIONS } from '../i18n/index'

const { t } = useI18n()
const appStore = useAppStore()
const { themeVars } = useTheme()

const currentLocaleName = computed(() => {
  if (appStore.localeMode === 'system') return t('common.followSystem')
  const option = LOCALE_OPTIONS.find((o) => o.value === appStore.activeLocale)
  return option ? option.label : appStore.activeLocale
})

const currentThemeName = computed(() => {
  if (appStore.themeMode === 'system') return t('common.followSystem')
  if (appStore.themeMode === 'light') return t('common.light')
  return t('common.dark')
})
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
