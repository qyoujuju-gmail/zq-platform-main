<template>
  <view class="zq-tabbar" :style="themeVars">
    <view class="tabbar-inner">
      <view
        v-for="(item, index) in tabs"
        :key="item.path"
        class="tabbar-item"
        :class="{ 'tabbar-item-active': currentIndex === index }"
        @click="switchTab(index)"
      >
        <view class="tabbar-icon">
          <zq-badge :value="item.badge || 0" :dot="item.dot" :offset="[0, -6]">
            <zq-icon
              :name="currentIndex === index ? item.activeIcon : item.icon"
              :size="22"
              :color="currentIndex === index ? primaryColor : placeholderColor"
            />
          </zq-badge>
        </view>
        <text
          class="tabbar-label"
          :style="{ color: currentIndex === index ? 'var(--color-primary)' : 'var(--color-text-placeholder)' }"
        >{{ item.label }}</text>
      </view>
    </view>
    <view class="tabbar-safe-area" />
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../../composables/useTheme'
import { useNotificationStore } from '../../stores/notification'

const { t } = useI18n()
const { themeVars, theme } = useTheme()
const notificationStore = useNotificationStore()

// SVG 图标颜色（CSS 变量在 data URI 中无法解析，需要使用具体颜色值）
const primaryColor = computed(() => theme.value.primary)
const placeholderColor = computed(() => theme.value.textPlaceholder)

const tabs = computed(() => [
  {
    path: '/pages/notification/index',
    icon: 'message-square',
    activeIcon: 'message-square',
    label: t('tabbar.message'),
    badge: notificationStore.totalUnreadCount,
    dot: false,
  },
  {
    path: '/pages/workbench/index',
    icon: 'layout-grid',
    activeIcon: 'layout-grid',
    label: t('tabbar.workbench'),
    badge: 0,
    dot: false,
  },

  {
    path: '/pages/mine/index',
    icon: 'user',
    activeIcon: 'user',
    label: t('tabbar.mine'),
    badge: 0,
    dot: false,
  },
])

const currentIndex = ref(0)
let isUpdating = false

// 监听页面路由变化来更新选中状态
function updateCurrentIndex() {
  if (isUpdating) return
  
  const pages = getCurrentPages()
  if (pages.length > 0) {
    const currentPage = pages[pages.length - 1]
    const route = `/${currentPage.route}`
    const index = tabs.value.findIndex((tab) => tab.path === route)
    if (index >= 0 && currentIndex.value !== index) {
      currentIndex.value = index
    }
  }
}

function switchTab(index) {
  if (currentIndex.value === index || isUpdating) return
  
  isUpdating = true
  
  uni.switchTab({
    url: tabs.value[index].path,
    success: () => {
      currentIndex.value = index
      setTimeout(() => {
        isUpdating = false
      }, 300)
    },
    fail: () => {
      isUpdating = false
    }
  })
}

onMounted(() => {
  notificationStore.init()
  updateCurrentIndex()
})

onShow(() => {
  updateCurrentIndex()
})

// 暴露方法供外部设置 badge
function setBadge(index, count) {
  if (tabs.value[index]) {
    tabs.value[index].badge = count
  }
}

function setDot(index, show) {
  if (tabs.value[index]) {
    tabs.value[index].dot = show
  }
}

defineExpose({
  setBadge,
  setDot,
  updateCurrentIndex,
})
</script>

<style lang="scss" scoped>
.zq-tabbar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 999;
  background-color: var(--color-bg-card);
}

.tabbar-inner {
  display: flex;
  align-items: center;
  height: 100rpx;
}

.tabbar-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  position: relative;
}

.tabbar-icon {
  position: relative;
  margin-bottom: 4rpx;
}

.tabbar-label {
  font-size: 20rpx;
  line-height: 1;
}


.tabbar-safe-area {
  padding-bottom: constant(safe-area-inset-bottom);
  padding-bottom: env(safe-area-inset-bottom);
}
</style>
