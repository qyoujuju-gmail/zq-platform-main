<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.title')" show-back />

    <view class="page-content">
      <!-- 基础组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.basic') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.button')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.cell')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.tag')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.badge')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.divider')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.loading')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.empty')" is-link url="/pages-demo/basic" />
          <zq-cell :title="t('demo.overlay')" is-link :border="false" url="/pages-demo/basic" />
        </view>
      </view>

      <!-- 表单组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.form') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.input')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.textarea')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.switchComp')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.checkbox')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.radio')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.stepper')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.rate')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.slider')" is-link url="/pages-demo/form" />
          <zq-cell :title="t('demo.searchBar')" is-link :border="false" url="/pages-demo/form" />
        </view>
      </view>

      <!-- 反馈组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.feedback') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.popup')" is-link url="/pages-demo/feedback" />
          <zq-cell :title="t('demo.actionSheet')" is-link url="/pages-demo/feedback" />
          <zq-cell :title="t('demo.noticeBar')" is-link :border="false" url="/pages-demo/feedback" />
        </view>
      </view>

      <!-- 展示组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.display') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.card')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.avatar')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.progress')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.skeleton')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.steps')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.collapse')" is-link url="/pages-demo/display" />
          <zq-cell :title="t('demo.countDown')" is-link :border="false" url="/pages-demo/display" />
        </view>
      </view>

      <!-- 导航组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.navigation') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.tabs')" is-link url="/pages-demo/navigation" />
          <zq-cell :title="t('demo.grid')" is-link url="/pages-demo/navigation" />
          <zq-cell :title="t('demo.searchBar')" is-link :border="false" url="/pages-demo/navigation" />
        </view>
      </view>

      <!-- 高级组件 -->
      <view class="section">
        <text class="section-title">{{ t('demo.advanced') }}</text>
        <view class="card">
          <zq-cell :title="t('demo.imageSelector')" is-link url="/pages-demo/advanced" />
          <zq-cell :title="t('demo.fileSelector')" is-link url="/pages-demo/advanced" />
          <zq-cell :title="t('demo.userSelector')" is-link url="/pages-demo/advanced" />
          <zq-cell :title="t('demo.deptSelector')" is-link url="/pages-demo/advanced" />
          <zq-cell :title="t('demo.regionSelector')" is-link url="/pages-demo/advanced" />
          <zq-cell :title="t('demo.cascader')" is-link :border="false" url="/pages-demo/advanced" />
        </view>
      </view>

      <!-- 其他 -->
      <view class="section">
        <text class="section-title">其他</text>
        <view class="card">
          <zq-cell title="加载启动页 Splash" is-link :border="false" url="/pages-demo/splash" />
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useTheme } from '../composables/useTheme'

const { t } = useI18n()
const { themeVars } = useTheme()
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
}

.section {
  margin-bottom: 32rpx;
}

.section-title {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--color-text-secondary);
  padding: 0 8rpx 16rpx;
  display: block;
}

.card {
  border-radius: 16rpx;
  overflow: hidden;
}
</style>
