<template>
  <view class="zq-navbar" :class="{ 'zq-navbar--transparent': transparent }" :style="[themeVars, bgColor ? { backgroundColor: bgColor } : {}]">
    <view class="navbar-status-bar" :style="{ height: statusBarHeight + 'px' }" />
    <view class="navbar-content" :style="{ height: navHeight + 'px' }">
      <view v-if="showBack" class="navbar-left" @click="handleBack">
        <zq-icon name="arrow-left" :size="20" :color="iconColor" />
      </view>
      <view v-else class="navbar-left">
        <slot name="left" />
      </view>
      <view class="navbar-title">
        <slot name="title">
          <text class="navbar-title-text" :style="{ color: textColor }">{{ title }}</text>
        </slot>
      </view>
      <view class="navbar-right">
        <slot name="right">
          <text 
            v-if="rightText" 
            class="navbar-right-text"
            :class="{ 'navbar-right-text--disabled': rightDisabled }"
            :style="{ color: rightDisabled ? 'var(--color-text-disabled)' : 'var(--color-primary)' }"
            @click="handleRightClick"
          >{{ rightText }}</text>
        </slot>
      </view>
    </view>
  </view>
  <!-- 占位（透明模式不需要占位） -->
  <view v-if="!transparent" :style="{ height: (statusBarHeight + navHeight) + 'px' }" />
</template>

<script setup>
import { computed } from 'vue'
import { getStatusBarHeight, getNavContentHeight } from '../../utils/platform'
import { useTheme } from '../../composables/useTheme'

const { themeVars } = useTheme()

const props = defineProps({
  title: {
    type: String,
    default: '',
  },
  showBack: {
    type: Boolean,
    default: false,
  },
  transparent: {
    type: Boolean,
    default: false,
  },
  bgColor: {
    type: String,
    default: '',
  },
  textColor: {
    type: String,
    default: '',
  },
  iconColor: {
    type: String,
    default: '',
  },
  rightText: {
    type: String,
    default: '',
  },
  rightDisabled: {
    type: Boolean,
    default: false,
  },
})

const textColor = computed(() => props.textColor || (props.transparent ? '#ffffff' : 'var(--color-text-primary)'))
const iconColor = computed(() => props.iconColor || (props.transparent ? '#ffffff' : 'var(--color-text-primary)'))

const emit = defineEmits(['back', 'right-click'])

const statusBarHeight = getStatusBarHeight()
const navHeight = getNavContentHeight()

function handleBack() {
  emit('back')
  const pages = getCurrentPages()
  if (pages.length > 1) {
    uni.navigateBack()
  } else {
    // 没有历史页面时，返回工作台
    uni.switchTab({ url: '/pages/workbench/index' })
  }
}

function handleRightClick() {
  if (!props.rightDisabled) {
    emit('right-click')
  }
}
</script>

<style lang="scss" scoped>
.zq-navbar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background-color: v-bind('props.bgColor || "var(--color-bg-card)"');
}

.zq-navbar--transparent {
  background-color: transparent;
}

.navbar-status-bar {
  width: 100%;
}

.navbar-content {
  display: flex;
  align-items: center;
  padding: 0 24rpx;
  position: relative;
}

.navbar-left {
  width: 80rpx;
  display: flex;
  align-items: center;
}

.navbar-title {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.navbar-title-text {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.navbar-right {
  width: 80rpx;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.navbar-right-text {
  font-size: 28rpx;
  padding: 8rpx 16rpx;
  
  &--disabled {
    opacity: 0.5;
  }
}
</style>
