<template>
  <view class="page" :style="themeVars">
    <!-- 透明导航栏，保留返回按钮 -->
    <zq-navbar transparent show-back icon-color="#ffffff" />

    <scroll-view
      class="page-scroll"
      scroll-y
      :style="{ height: scrollHeight }"
      :refresher-enabled="true"
      :refresher-triggered="refreshing"
      @refresherrefresh="handleRefresh"
    >
      <!-- 渐变背景头部 -->
      <view class="header-bg">
        <view class="header-inner" :style="{ paddingTop: navbarHeight + 'px' }">
          <view class="header-content">
            <text class="header-title">{{ t('workflow.oaApproval') }}</text>
            <text class="header-subtitle">{{ t('workflow.startWorkflowDesc') }}</text>
          </view>
        </view>

        <!-- 快捷统计入口（在渐变背景内） -->
        <view class="stats-wrap">
          <view class="stats-card">
            <view class="stats-item" @click="goToApprovalCenter('pending')">
              <view class="stats-item__icon-wrap">
                <text class="stats-item__count">{{ pendingCount }}</text>
              </view>
              <text class="stats-item__label">{{ t('workflow.pendingOf') }}</text>
            </view>
            <view class="stats-item" @click="goToApprovalCenter('handled')">
              <view class="stats-item__icon-wrap">
                <zq-icon name="clipboard-check" :size="24" color="var(--color-text-secondary)" />
              </view>
              <text class="stats-item__label">{{ t('workflow.handledOf') }}</text>
            </view>
            <view class="stats-item" @click="goToApprovalCenter('initiated')">
              <view class="stats-item__icon-wrap">
                <zq-icon name="clipboard-pen" :size="24" color="var(--color-text-secondary)" />
              </view>
              <text class="stats-item__label">{{ t('workflow.initiatedOf') }}</text>
            </view>
            <view class="stats-item" @click="goToApprovalCenter('copy')">
              <view class="stats-item__icon-wrap">
                <zq-icon name="clipboard-copy" :size="24" color="var(--color-text-secondary)" />
              </view>
              <text class="stats-item__label">{{ t('workflow.copyOf') }}</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 内容区域 -->
      <view class="content-area">
        <view class="page-inner">
          <!-- 应用 Tab 横向滚动 -->
          <view class="app-tabs-wrap">
            <scroll-view class="app-tabs-scroll" scroll-x :show-scrollbar="false">
              <view class="app-tabs">
                <view
                  v-for="(tab, idx) in appTabs"
                  :key="tab.id"
                  class="app-tab"
                  :class="{ 'app-tab--active': activeAppIdx === idx }"
                  @click="activeAppIdx = idx"
                >
                  <text class="app-tab__text">{{ tab.name }}</text>
                  <view v-if="activeAppIdx === idx" class="app-tab__line" />
                </view>
              </view>
            </scroll-view>
          </view>

          <!-- 骨架屏 -->
          <view v-if="loading" class="page-loading">
            <view v-for="i in 3" :key="i" class="skeleton-group">
              <zq-skeleton :rows="2" :loading="true" />
            </view>
          </view>

          <!-- 流程分组列表 -->
          <view v-else-if="displayGroups.length" class="groups-wrap">
            <view
              v-for="group in displayGroups"
              :key="group.appName"
              class="wf-group"
            >
              <!-- 分组头部（可折叠） -->
              <view class="wf-group__header" @click="toggleGroup(group.appName)">
                <text class="wf-group__title">{{ group.appName }}</text>
                <zq-icon
                  :name="collapsedGroups[group.appName] ? 'chevron-down' : 'chevron-up'"
                  :size="18"
                  color="var(--color-text-placeholder)"
                />
              </view>

              <!-- 分组内容（4列宫格） -->
              <view v-if="!collapsedGroups[group.appName]" class="wf-group__grid">
                <view
                  v-for="wf in group.items"
                  :key="wf.id"
                  class="wf-grid-item"
                  @click="handleSelect(wf)"
                >
                  <view
                    class="wf-grid-item__icon"
                    :style="getIconStyle(wf)"
                  >
                    <wf-icon :icon="wf.icon" :size="26" color="#ffffff" />
                  </view>
                  <text class="wf-grid-item__name">{{ wf.name }}</text>
                </view>
              </view>
            </view>
          </view>

          <!-- 空状态 -->
          <view v-else class="page-empty">
            <zq-empty :description="t('workflow.noWorkflows')" />
          </view>
        </view>
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed, reactive } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeightCSS, getStatusBarHeight, getNavContentHeight } from '@/utils/platform'
import { getPublishedWorkflowsApi, getPendingCountApi, getPublishedFormCode } from '@/api/workflow'
import WfIcon from '@/components/wf-icon/wf-icon.vue'

const { t } = useI18n()
const { themeVars } = useTheme()

const loading = ref(false)
const refreshing = ref(false)
const keyword = ref('')
const workflows = ref([])
const pendingCount = ref(0)
const activeAppIdx = ref(0)
const collapsedGroups = reactive({})

const navbarHeight = getStatusBarHeight() + getNavContentHeight()
const scrollHeight = getContentHeightCSS(true, false, true)

// 获取图标样式，支持渐变背景
function getIconStyle(wf) {
  const bg = wf.icon_bg_color || 'var(--color-primary)'
  if (bg.includes('gradient')) {
    return { background: bg }
  }
  return { backgroundColor: bg }
}

// 按应用分组
const appGroups = computed(() => {
  const groups = {}
  for (const wf of workflows.value) {
    const appName = wf.application_name || t('workflow.defaultApp')
    const appId = wf.application_id || '__default__'
    if (!groups[appId]) {
      groups[appId] = { appId, appName, items: [] }
    }
    groups[appId].items.push(wf)
  }
  // 排序：有应用名的在前，默认在后
  return Object.values(groups).sort((a, b) => {
    if (a.appId === '__default__') return 1
    if (b.appId === '__default__') return -1
    return a.appName.localeCompare(b.appName)
  })
})

// 应用 Tab 列表
const appTabs = computed(() => {
  const tabs = [{ id: '__all__', name: t('workflow.allApps') }]
  for (const group of appGroups.value) {
    tabs.push({ id: group.appId, name: group.appName })
  }
  return tabs
})

// 根据搜索关键词过滤
const filteredWorkflows = computed(() => {
  if (!keyword.value) return workflows.value
  const kw = keyword.value.toLowerCase()
  return workflows.value.filter(
    wf => wf.name.toLowerCase().includes(kw) || (wf.description || '').toLowerCase().includes(kw)
  )
})

// 根据当前选中的 Tab 和搜索词，计算要显示的分组
const displayGroups = computed(() => {
  const selectedTab = appTabs.value[activeAppIdx.value]
  let source = filteredWorkflows.value

  // 如果选中了某个应用 Tab，则只显示该应用下的流程
  if (selectedTab && selectedTab.id !== '__all__') {
    source = source.filter(wf => {
      const appId = wf.application_id || '__default__'
      return appId === selectedTab.id
    })
  }

  // 按应用分组
  const groups = {}
  for (const wf of source) {
    const appName = wf.application_name || t('workflow.defaultApp')
    if (!groups[appName]) {
      groups[appName] = { appName, items: [] }
    }
    groups[appName].items.push(wf)
  }

  return Object.values(groups).sort((a, b) => {
    if (a.appName === t('workflow.defaultApp')) return 1
    if (b.appName === t('workflow.defaultApp')) return -1
    return a.appName.localeCompare(b.appName)
  })
})

function toggleGroup(appName) {
  collapsedGroups[appName] = !collapsedGroups[appName]
}

async function loadWorkflows() {
  loading.value = true
  try {
    const res = await getPublishedWorkflowsApi()
    workflows.value = res?.items || res || []
  } catch (e) {
    console.error('加载流程列表失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
  }
}

async function loadPendingCount() {
  try {
    const res = await getPendingCountApi()
    pendingCount.value = res?.count || 0
  } catch (e) {
    console.error('获取待办数量失败:', e)
  }
}

function handleRefresh() {
  refreshing.value = true
  Promise.all([loadWorkflows(), loadPendingCount()]).finally(() => {
    refreshing.value = false
  })
}

function handleSearchClick() {
  // 使用 uni 的搜索输入
  uni.showModal({
    title: t('workflow.searchWorkflow'),
    editable: true,
    placeholderText: t('workflow.searchApprovalName'),
    content: keyword.value,
    success: (res) => {
      if (res.confirm) {
        keyword.value = res.content || ''
      }
    },
  })
}

function handleSelect(wf) {
  const formCode = getPublishedFormCode(wf)
  uni.navigateTo({
    url: `/pages-form/detail?code=${formCode}&mode=add&workflow=true&workflowCode=${wf.code}&workflowName=${encodeURIComponent(wf.name)}`,
  })
}

function goToApprovalCenter(tab) {
  uni.navigateTo({
    url: `/pages-workflow/index?tab=${tab}`,
  })
}

onLoad(() => {
  loadWorkflows()
  loadPendingCount()
})

onShow(() => {
  loadPendingCount()
})
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-scroll {
  background-color: var(--color-bg-page);
}

// 渐变背景头部（比 workbench 稍浅）
.header-bg {
  background: linear-gradient(180deg, 
    var(--color-primary-light) 0%, 
    var(--color-primary-bg) 50%, 
    var(--color-bg-page) 100%
  );
  position: relative;
  overflow: hidden;
  
  &::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -20%;
    width: 400rpx;
    height: 400rpx;
    background: var(--color-bg-card);
    opacity: 0.12;
    border-radius: 50%;
    pointer-events: none;
  }
  
  &::after {
    content: '';
    position: absolute;
    bottom: -30%;
    left: -10%;
    width: 300rpx;
    height: 300rpx;
    background: var(--color-bg-card);
    opacity: 0.08;
    border-radius: 50%;
    pointer-events: none;
  }
}

.header-inner {
  position: relative;
  z-index: 1;
  padding: 24rpx 32rpx 0;
}

.header-content {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.header-title {
  font-size: 40rpx;
  font-weight: 700;
  color: #ffffff;
  text-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.1);
}

.header-subtitle {
  font-size: 26rpx;
  color: rgba(255, 255, 255, 0.85);
  text-shadow: 0 1rpx 4rpx rgba(0, 0, 0, 0.1);
}

// 快捷统计入口包裹
.stats-wrap {
  position: relative;
  z-index: 1;
  padding: 16rpx 24rpx 0;
  margin-top: 24rpx;
}

.stats-card {
  display: flex;
  padding: 28rpx 0;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  margin-bottom: 0;
}

.stats-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
}

.stats-item__icon-wrap {
  width: 56rpx;
  height: 56rpx;
  display: flex;
  justify-content: center;
  align-items: center;
}

.stats-item__count {
  font-size: 40rpx;
  font-weight: 700;
  color: var(--color-text-primary);
  line-height: 1;
}

.stats-item__label {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

// 内容区域
.content-area {
  margin-top: 0;
}

.page-inner {
  padding: 0 24rpx 24rpx;
}

// 应用 Tab
.app-tabs-wrap {
  margin-bottom: 20rpx;
}

.app-tabs-scroll {
  white-space: nowrap;
}

.app-tabs {
  display: inline-flex;
  gap: 8rpx;
}

.app-tab {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 24rpx;
  position: relative;
  flex-shrink: 0;
}

.app-tab__text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  white-space: nowrap;
}

.app-tab--active .app-tab__text {
  font-weight: 600;
  color: var(--color-text-primary);
}

.app-tab__line {
  position: absolute;
  bottom: 4rpx;
  left: 50%;
  transform: translateX(-50%);
  width: 40rpx;
  height: 6rpx;
  border-radius: 3rpx;
  background-color: var(--color-text-primary);
}

// 骨架屏
.page-loading {
  padding: 0;
}

.skeleton-group {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
}

// 分组列表
.groups-wrap {
  padding: 8rpx 0 24rpx;
}

.wf-group {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  margin-bottom: 20rpx;
  overflow: hidden;
}

.wf-group__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24rpx 28rpx;
}

.wf-group__title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

// 4列宫格
.wf-group__grid {
  display: flex;
  flex-wrap: wrap;
  padding: 0 12rpx 16rpx;
}

.wf-grid-item {
  width: 25%;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0;
}

.wf-grid-item__icon {
  width: 96rpx;
  height: 96rpx;
  border-radius: 24rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 12rpx;
}

.wf-grid-item__name {
  font-size: 24rpx;
  color: var(--color-text-primary);
  text-align: center;
  max-width: 140rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

// 空状态
.page-empty {
  padding: 120rpx 0;
}
</style>
