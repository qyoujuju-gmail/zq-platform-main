<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.navigation')" show-back />

    <view class="page-content">
      <!-- Tabs -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.tabs') }}</text>
        <view class="demo-card">
          <text class="demo-label-inner">Line Style</text>
          <zq-tabs v-model="tabActive1" :tabs="tabs1" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">Card Style</text>
          <zq-tabs v-model="tabActive2" :tabs="tabs1" type="card" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">With Icon</text>
          <zq-tabs v-model="tabActive3" :tabs="tabs2" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">Many Tabs (Scrollable)</text>
          <zq-tabs v-model="tabActive4" :tabs="tabsMany" />
        </view>
      </view>

      <!-- Grid -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.grid') }}</text>
        <view class="demo-card">
          <text class="demo-label-inner">4 Columns</text>
          <zq-grid :items="gridItems" :column-num="4" @click="onGridClick" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">3 Columns</text>
          <zq-grid :items="gridItems.slice(0, 6)" :column-num="3" @click="onGridClick" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">No Border</text>
          <zq-grid :items="gridItems" :column-num="4" :border="false" @click="onGridClick" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">With Badge</text>
          <zq-grid :items="gridItemsBadge" :column-num="4" @click="onGridClick" />
        </view>
      </view>

      <!-- SearchBar -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.searchBar') }}</text>
        <view class="demo-card">
          <text class="demo-label-inner">Round (Default)</text>
          <zq-search-bar v-model="searchVal1" @search="onSearch" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">Square + Action</text>
          <zq-search-bar v-model="searchVal2" shape="square" show-action @search="onSearch" @action="onSearchAction" />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <text class="demo-label-inner">Custom Placeholder</text>
          <zq-search-bar v-model="searchVal3" placeholder="Search products..." @search="onSearch" />
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../composables/useTheme'

const { t } = useI18n()
const { themeVars } = useTheme()

const tabActive1 = ref(0)
const tabActive2 = ref(0)
const tabActive3 = ref(0)
const tabActive4 = ref(0)

const tabs1 = [
  { title: 'Tab 1' },
  { title: 'Tab 2' },
  { title: 'Tab 3' },
]

const tabs2 = [
  { title: 'Home', icon: 'home' },
  { title: 'Search', icon: 'search' },
  { title: 'Settings', icon: 'settings' },
]

const tabsMany = [
  { title: 'Tab 1' },
  { title: 'Tab 2' },
  { title: 'Tab 3' },
  { title: 'Tab 4' },
  { title: 'Tab 5' },
  { title: 'Tab 6' },
]

const gridItems = [
  { icon: 'home', text: 'Home' },
  { icon: 'search', text: 'Search' },
  { icon: 'bell', text: 'Notify' },
  { icon: 'settings', text: 'Settings' },
  { icon: 'user', text: 'Profile' },
  { icon: 'heart', text: 'Favorite' },
  { icon: 'star', text: 'Star' },
  { icon: 'mail', text: 'Mail' },
]

const gridItemsBadge = [
  { icon: 'home', text: 'Home' },
  { icon: 'bell', text: 'Notify', badge: 5 },
  { icon: 'mail', text: 'Mail', badge: 12 },
  { icon: 'user', text: 'Profile', dot: true, badge: '' },
]

const searchVal1 = ref('')
const searchVal2 = ref('')
const searchVal3 = ref('')

function onGridClick({ item, index }) {
  uni.showToast({ title: item.text, icon: 'none' })
}

function onSearch(val) {
  uni.showToast({ title: `Search: ${val}`, icon: 'none' })
}

function onSearchAction() {
  uni.showToast({ title: 'Action clicked', icon: 'none' })
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
  padding-bottom: 80rpx;
}

.demo-block {
  margin-bottom: 32rpx;
}

.demo-block__title {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 0 8rpx 20rpx;
  display: block;
}

.demo-card {
  border-radius: 16rpx;
  overflow: hidden;
  background-color: var(--color-bg-card);
}

.demo-label-inner {
  display: block;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  padding: 16rpx 24rpx 0;
}

.demo-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16rpx;
  margin-bottom: 20rpx;

  &:last-child { margin-bottom: 0; }
}
</style>
