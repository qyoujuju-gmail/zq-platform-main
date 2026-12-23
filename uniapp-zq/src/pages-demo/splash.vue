<template>
  <view class="splash" :style="themeVars">
    <!-- 背景装饰圆 -->
    <view class="bg-circle bg-circle--1" />
    <view class="bg-circle bg-circle--2" />
    <view class="bg-circle bg-circle--3" />

    <!-- 主体内容 -->
    <view class="content">
      <!-- Logo 区域 -->
      <view class="logo-wrap">
        <!-- 脉冲光圈 -->
        <view class="pulse-ring pulse-ring--1" />
        <view class="pulse-ring pulse-ring--2" />
        <view class="pulse-ring pulse-ring--3" />
        <!-- Logo 容器 -->
        <view class="logo-box">
          <text class="logo-text">ZQ</text>
        </view>
      </view>

      <!-- 品牌名 -->
      <view class="brand-wrap">
        <text class="brand-name">智企平台</text>
        <text class="brand-sub">ZQ Enterprise Platform</text>
      </view>

      <!-- 加载指示器 -->
      <view class="loading-wrap">
        <view class="loading-dots">
          <view class="dot dot--1" />
          <view class="dot dot--2" />
          <view class="dot dot--3" />
        </view>
        <text class="loading-text">{{ loadingText }}</text>
      </view>
    </view>

    <!-- 底部版权 -->
    <view class="footer">
      <text class="footer-text">© 2025 ZQ Enterprise · v1.0.0</text>
    </view>
  </view>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useTheme } from '../composables/useTheme'

const { themeVars } = useTheme()

const texts = ['正在初始化...', '加载资源中...', '准备就绪...']
const loadingText = ref(texts[0])
let timer = null
let idx = 0

onMounted(() => {
  timer = setInterval(() => {
    idx = (idx + 1) % texts.length
    loadingText.value = texts[idx]
  }, 1200)
})

onUnmounted(() => {
  clearInterval(timer)
})
</script>

<style lang="scss" scoped>
.splash {
  position: relative;
  width: 100vw;
  height: 100vh;
  background: linear-gradient(145deg, #0055cc 0%, #007aff 45%, #34aaff 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

/* ── 背景装饰圆 ── */
.bg-circle {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.06);
}

.bg-circle--1 {
  width: 700rpx;
  height: 700rpx;
  top: -200rpx;
  right: -180rpx;
  background: rgba(255, 255, 255, 0.08);
}

.bg-circle--2 {
  width: 500rpx;
  height: 500rpx;
  bottom: -100rpx;
  left: -150rpx;
  background: rgba(255, 255, 255, 0.06);
}

.bg-circle--3 {
  width: 300rpx;
  height: 300rpx;
  bottom: 200rpx;
  right: -60rpx;
  background: rgba(255, 255, 255, 0.04);
}

/* ── 主体 ── */
.content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 48rpx;
}

/* ── Logo ── */
.logo-wrap {
  position: relative;
  width: 200rpx;
  height: 200rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pulse-ring {
  position: absolute;
  border-radius: 50%;
  border: 2rpx solid rgba(255, 255, 255, 0.4);
}

.pulse-ring--1 {
  width: 200rpx;
  height: 200rpx;
  animation: pulse 2.4s ease-out infinite;
}

.pulse-ring--2 {
  width: 200rpx;
  height: 200rpx;
  animation: pulse 2.4s ease-out 0.8s infinite;
}

.pulse-ring--3 {
  width: 200rpx;
  height: 200rpx;
  animation: pulse 2.4s ease-out 1.6s infinite;
}

@keyframes pulse {
  0% {
    transform: scale(1);
    opacity: 0.8;
  }
  100% {
    transform: scale(2.2);
    opacity: 0;
  }
}

.logo-box {
  width: 160rpx;
  height: 160rpx;
  border-radius: 40rpx;
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(20rpx);
  border: 2rpx solid rgba(255, 255, 255, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    0 8rpx 32rpx rgba(0, 0, 0, 0.2),
    inset 0 2rpx 0 rgba(255, 255, 255, 0.3);
  animation: logo-in 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}

@keyframes logo-in {
  from {
    transform: scale(0.5);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

.logo-text {
  font-size: 64rpx;
  font-weight: 800;
  color: #ffffff;
  letter-spacing: 4rpx;
  text-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.2);
}

/* ── 品牌名 ── */
.brand-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
  animation: fade-up 0.6s ease 0.3s both;
}

@keyframes fade-up {
  from {
    transform: translateY(20rpx);
    opacity: 0;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}

.brand-name {
  font-size: 52rpx;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 6rpx;
  text-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.15);
}

.brand-sub {
  font-size: 24rpx;
  color: rgba(255, 255, 255, 0.7);
  letter-spacing: 2rpx;
}

/* ── 加载指示器 ── */
.loading-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20rpx;
  animation: fade-up 0.6s ease 0.5s both;
}

.loading-dots {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.9);
}

.dot--1 { animation: dot-bounce 1.2s ease-in-out 0s infinite; }
.dot--2 { animation: dot-bounce 1.2s ease-in-out 0.2s infinite; }
.dot--3 { animation: dot-bounce 1.2s ease-in-out 0.4s infinite; }

@keyframes dot-bounce {
  0%, 80%, 100% {
    transform: scale(0.6);
    opacity: 0.4;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

.loading-text {
  font-size: 24rpx;
  color: rgba(255, 255, 255, 0.65);
  letter-spacing: 1rpx;
}

/* ── 底部 ── */
.footer {
  position: absolute;
  bottom: 80rpx;
  left: 0;
  right: 0;
  display: flex;
  justify-content: center;
  animation: fade-up 0.6s ease 0.7s both;
}

.footer-text {
  font-size: 22rpx;
  color: rgba(255, 255, 255, 0.45);
  letter-spacing: 1rpx;
}
</style>
