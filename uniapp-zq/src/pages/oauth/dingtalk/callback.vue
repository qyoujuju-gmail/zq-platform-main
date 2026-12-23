<template>
  <view class="oauth-callback" :style="themeVars">
    <view class="callback-content">
      <view v-if="error" class="callback-error">
        <zq-icon name="x-circle" :size="64" color="var(--color-error)" />
        <text class="error-title">{{ t('auth.dingtalkLoginFailed') }}</text>
        <text class="error-msg">{{ error }}</text>
        <button class="retry-btn" @click="goLogin">
          <text class="retry-btn-text">{{ t('auth.backToLogin') }}</text>
        </button>
      </view>
      <view v-else class="callback-loading">
        <zq-loading type="zq" />
        <text class="loading-text">{{ t('auth.dingtalkLoggingIn') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '../../../stores/user'
import { useTheme } from '../../../composables/useTheme'

const { t } = useI18n()
const userStore = useUserStore()
const { themeVars } = useTheme()

const error = ref('')

function goLogin() {
  uni.reLaunch({ url: '/pages/login/index' })
}

onLoad(async (query) => {
  // #ifdef H5
  const urlParams = new URLSearchParams(window.location.search)
  const code = urlParams.get('authCode') || urlParams.get('code') || query?.code
  const state = urlParams.get('state') || query?.state
  // #endif
  // #ifndef H5
  const code = query?.code
  const state = query?.state
  // #endif

  if (!code) {
    error.value = t('auth.dingtalkNoCode')
    return
  }

  try {
    await userStore.dingtalkLogin(code, state)
    uni.showToast({
      title: t('auth.loginSuccess'),
      icon: 'none',
      duration: 1500,
    })
    setTimeout(() => {
      uni.switchTab({ url: '/pages/workbench/index' })
    }, 500)
  } catch (e) {
    error.value = e.message || t('auth.loginFailed')
  }
})
</script>

<style lang="scss" scoped>
.oauth-callback {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--color-bg-page);
}

.callback-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48rpx;
}

.callback-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 32rpx;
}

.loading-text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.callback-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24rpx;
}

.error-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.error-msg {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  text-align: center;
  max-width: 500rpx;
}

.retry-btn {
  margin-top: 32rpx;
  padding: 0 48rpx;
  height: 80rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-dark) 100%);
  border-radius: 16rpx;
  border: none;
}

.retry-btn::after {
  border: none;
}

.retry-btn-text {
  font-size: 28rpx;
  color: #ffffff;
  font-weight: 500;
}
</style>
