<template>
  <view class="page" :style="themeVars">
    <!-- 透明导航栏 -->
    <zq-navbar transparent />

    <scroll-view
      class="page-scroll"
      scroll-y
      :show-scrollbar="false"
      :style="{ height: contentHeight }"
      :refresher-enabled="true"
      :refresher-triggered="refreshing"
      @refresherrefresh="handleRefresh"
    >
      <!-- 渐变背景头部（含快捷入口） -->
      <view class="header-bg">
        <view class="header-inner" :style="{ paddingTop: navbarHeight + 'px' }">
          <view class="header-greeting">
            <view class="header-title-row">
              <text class="header-title">{{ greetingText }}</text>
              <view v-if="pendingCount > 0" class="header-badge" @click="navigateTo('/pages-workflow/index')">
                <zq-icon name="bell" :size="18" color="#ffffff" />
                <text class="header-badge-text">{{ pendingCount > 99 ? '99+' : pendingCount }}</text>
              </view>
            </view>
            <text class="header-subtitle">{{ t('workbench.greetingSubtitle') }}</text>
          </view>
        </view>

        <!-- 快捷入口（渐变蓝背景内） -->
        <view class="quick-entry-wrap">
        <view class="form-group quick-entry-card">
          <view class="form-group__header" @click="quickEntryCollapsed = !quickEntryCollapsed">
            <text class="form-group__title">{{ t('common.quickEntry') }}</text>
            <zq-icon
              :name="quickEntryCollapsed ? 'chevron-down' : 'chevron-up'"
              :size="18"
              color="var(--color-text-placeholder)"
            />
          </view>
          <view v-if="!quickEntryCollapsed" class="quick-grid">
            <view class="quick-item" @click="navigateTo('/pages-workflow/index')">
              <view class="quick-item__icon" style="background-color: #f59e0b;">
                <zq-badge :value="pendingCount" :offset="[-8, -8]">
                  <zq-icon name="clipboard-check" :size="24" color="#ffffff" />
                </zq-badge>
              </view>
              <text class="quick-item__text">{{ t('workflow.approvalCenter') }}</text>
            </view>
            <view class="quick-item" @click="navigateTo('/pages-workflow/start')">
              <view class="quick-item__icon" style="background-color: #8b5cf6;">
                <zq-icon name="send" :size="24" color="#ffffff" />
              </view>
              <text class="quick-item__text">{{ t('workflow.startWorkflow') }}</text>
            </view>
            <view class="quick-item" @click="navigateTo('/pages/notification/index')">
              <view class="quick-item__icon" style="background-color: var(--color-primary);">
                <zq-icon name="bell" :size="24" color="#ffffff" />
              </view>
              <text class="quick-item__text">{{ t('notification.systemMessage') }}</text>
            </view>
            <view class="quick-item" @click="navigateTo('/pages-demo/index')">
              <view class="quick-item__icon" style="background-color: #10b981;">
                <zq-icon name="layout-grid" :size="24" color="#ffffff" />
              </view>
              <text class="quick-item__text">{{ t('demo.title') }}</text>
            </view>
          </view>
        </view>
        </view>
      </view>

      <view class="content-area">
        <view class="page-inner">
        <!-- 常用流程 -->
        <view class="section workflow-section">
          <view class="form-group">
            <view class="form-group__header">
              <text class="form-group__title">{{ t('workbench.frequentWorkflows') }}</text>
              <view class="view-all" @click="navigateTo('/pages-workflow/start')">
                <text class="view-all__text">{{ t('workbench.viewAll') }}</text>
                <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
              </view>
            </view>

            <view v-if="workflowLoading" class="wf-loading">
              <zq-skeleton :rows="1" :loading="true" />
            </view>
            <view v-else-if="topWorkflows.length" class="form-group__grid">
              <view
                v-for="wf in topWorkflows"
                :key="wf.id"
                class="form-grid-item"
                @click="handleWorkflowClick(wf)"
              >
                <view class="form-grid-item__icon" :style="getWfIconStyle(wf)">
                  <wf-icon :icon="wf.icon" :size="26" color="#ffffff" />
                </view>
                <text class="form-grid-item__name">{{ wf.name }}</text>
              </view>
            </view>
            <view v-else class="wf-empty">
              <text class="wf-empty__text">{{ t('workbench.noWorkflows') }}</text>
            </view>
          </view>
        </view>

        <!-- 表单应用分组 -->
        <view class="section">
          <!-- <view class="section__header">
            <text class="section__title">{{ t('workbench.formApps') }}</text>
          </view> -->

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
            <view v-for="i in 2" :key="i" class="skeleton-group">
              <zq-skeleton :rows="2" :loading="true" />
            </view>
          </view>

          <!-- 分组列表 -->
          <view v-else-if="displayGroups.length" class="groups-wrap">
            <view
              v-for="group in displayGroups"
              :key="group.appId"
              class="form-group"
            >
              <!-- 分组头部（可折叠） -->
              <view class="form-group__header" @click="toggleGroup(group.appId)">
                <text class="form-group__title">{{ group.appName }}</text>
                <zq-icon
                  :name="collapsedGroups[group.appId] ? 'chevron-down' : 'chevron-up'"
                  :size="18"
                  color="var(--color-text-placeholder)"
                />
              </view>

              <!-- 分组内容（4列宫格） -->
              <view v-if="!collapsedGroups[group.appId]" class="form-group__grid">
                <view
                  v-for="form in group.items"
                  :key="form.id"
                  class="form-grid-item"
                  @click="handleFormClick(form)"
                >
                  <view
                    class="form-grid-item__icon"
                    :style="getIconStyle(form)"
                  >
                    <zq-icon
                      :name="getFormIcon(form)"
                      :size="26"
                      color="#ffffff"
                    />
                  </view>
                  <text class="form-grid-item__name">{{ form.name }}</text>
                </view>
              </view>
            </view>
          </view>

          <!-- 空状态 -->
          <view v-else class="page-empty">
            <zq-empty :description="t('workbench.noForms')" />
          </view>
        </view>
        </view>
      </view>
    </scroll-view>

    <zq-tabbar ref="tabbarRef" />
  </view>
</template>

<script setup>
import { ref, computed, reactive, nextTick } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '../../stores/user'
import { useTheme } from '../../composables/useTheme'
import { getStatusBarHeight, getNavContentHeight, getContentHeightCSS } from '../../utils/platform'
import { getPublishedFormsApi } from '../../api/form'
import { getPendingCountApi, getPublishedWorkflowsApi, getPublishedFormCode } from '../../api/workflow'
import WfIcon from '../../components/wf-icon/wf-icon.vue'

const { t } = useI18n()
const { themeVars } = useTheme()
const userStore = useUserStore()

const navbarHeight = getStatusBarHeight() + getNavContentHeight()

// 计算内容区域高度（透明导航栏不占位，所以 transparentNavbar = true）
const contentHeight = getContentHeightCSS(true, true, true)

const userName = computed(() => userStore.userInfo?.name || userStore.userInfo?.username || '')

// 问候语（兼容小程序和 H5）
const greetingText = computed(() => {
  // 先尝试使用 i18n 插值，如果失败则手动替换
  try {
    const result = t('workbench.greeting', { name: userName.value })
    // 如果结果包含 {name}，说明插值失败，手动替换
    if (typeof result === 'string' && result.includes('{name}')) {
      return result.replace('{name}', userName.value)
    }
    return result
  } catch (e) {
    return `你好，${userName.value}`
  }
})

const tabbarRef = ref(null)

const loading = ref(false)
const refreshing = ref(false)
const forms = ref([])
const pendingCount = ref(0)
const activeAppIdx = ref(0)
const collapsedGroups = reactive({})
const quickEntryCollapsed = ref(false)
const workflowLoading = ref(false)
const workflows = ref([])

// 图标背景色池（与 workflow/start.vue 风格一致）
const ICON_COLORS = [
  'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
  'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
  'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
  'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
  'linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)',
  'linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%)',
  'linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%)',
]

function getIconStyle(form) {
  if (form.icon_bg_color) {
    return { background: form.icon_bg_color }
  }
  if (!form.code) {
    return { background: ICON_COLORS[0] }
  }
  const idx = form.code.split('').reduce((acc, c) => acc + c.charCodeAt(0), 0) % ICON_COLORS.length
  return { background: ICON_COLORS[idx] }
}

function getFormIcon(form) {
  if (form.icon) {
    // icon 格式为 'lucide:xxx'，取冒号后面的部分
    const parts = form.icon.split(':')
    return parts.length > 1 ? parts[1] : parts[0]
  }
  return form.form_type === 'workflow' ? 'git-branch' : 'file-text'
}

const topWorkflows = computed(() => workflows.value.slice(0, 8))

function getWfIconStyle(wf) {
  const bg = wf.icon_bg_color || 'var(--color-primary)'
  if (bg.includes('gradient')) {
    return { background: bg }
  }
  return { backgroundColor: bg }
}

function handleWorkflowClick(wf) {
  const formCode = getPublishedFormCode(wf)
  uni.navigateTo({
    url: `/pages-form/detail?code=${formCode}&mode=add&workflow=true&workflowCode=${wf.code}&workflowName=${encodeURIComponent(wf.name)}`,
  })
}

async function loadWorkflows() {
  workflowLoading.value = true
  try {
    const res = await getPublishedWorkflowsApi()
    workflows.value = res?.items || res || []
  } catch (e) {
    console.error('加载流程列表失败:', e)
  } finally {
    workflowLoading.value = false
  }
}

// 按应用分组
const appGroups = computed(() => {
  const groups = {}
  for (const form of forms.value) {
    const appId = form.application_id || '__default__'
    const appName = form.application_name || t('workflow.defaultApp')
    if (!groups[appId]) {
      groups[appId] = { appId, appName, items: [] }
    }
    groups[appId].items.push(form)
  }
  return Object.values(groups).sort((a, b) => {
    if (a.appId === '__default__') return 1
    if (b.appId === '__default__') return -1
    return a.appName.localeCompare(b.appName)
  })
})

// 应用 Tab 列表
const appTabs = computed(() => {
  const tabs = [{ id: '__all__', name: t('workbench.allApps') }]
  for (const group of appGroups.value) {
    tabs.push({ id: group.appId, name: group.appName })
  }
  return tabs
})

// 根据当前 Tab 计算显示的分组
const displayGroups = computed(() => {
  const selectedTab = appTabs.value[activeAppIdx.value]
  let source = forms.value

  if (selectedTab && selectedTab.id !== '__all__') {
    source = source.filter(f => (f.application_id || '__default__') === selectedTab.id)
  }

  const groups = {}
  for (const form of source) {
    const appId = form.application_id || '__default__'
    const appName = form.application_name || t('workflow.defaultApp')
    if (!groups[appId]) {
      groups[appId] = { appId, appName, items: [] }
    }
    groups[appId].items.push(form)
  }

  return Object.values(groups).sort((a, b) => {
    if (a.appId === '__default__') return 1
    if (b.appId === '__default__') return -1
    return a.appName.localeCompare(b.appName)
  })
})

function toggleGroup(appId) {
  collapsedGroups[appId] = !collapsedGroups[appId]
}

async function loadForms() {
  loading.value = true
  try {
    const res = await getPublishedFormsApi({ allApps: true })
    forms.value = res || []
  } catch (e) {
    console.error('加载表单失败:', e)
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
  Promise.all([loadForms(), loadPendingCount(), loadWorkflows()]).finally(() => {
    refreshing.value = false
  })
}

// Tabbar 页面列表（与 pages.json 中的 tabBar.list 保持一致）
const TABBAR_PAGES = [
  '/pages/notification/index',
  '/pages/workbench/index',
  '/pages/mine/index'
]

function navigateTo(url) {
  // 提取路径（去除查询参数）
  const path = url.split('?')[0]
  
  // 判断是否是 tabbar 页面
  if (TABBAR_PAGES.includes(path)) {
    uni.switchTab({ url })
  } else {
    uni.navigateTo({ url })
  }
}

function handleFormClick(form) {
  uni.navigateTo({
    url: `/pages-form/data?code=${form.code}&name=${encodeURIComponent(form.name)}`
  })
}

onLoad(() => {
  loadForms()
  loadPendingCount()
  loadWorkflows()
})

onShow(() => {
  loadPendingCount()
  nextTick(() => tabbarRef.value?.updateCurrentIndex())
})
</script>

<style lang="scss" scoped>
.page {
  background-color: var(--color-bg-page);
}

.page-scroll {
  background-color: var(--color-bg-page);
}

// 渐变背景头部
.header-bg {
  background: linear-gradient(180deg, 
    var(--color-primary) 0%, 
    var(--color-primary-light) 40%, 
    var(--color-primary-bg) 70%, 
    var(--color-bg-page) 100%
  );
  position: relative;
  overflow: hidden;
  // padding-bottom: 60rpx;
  
  &::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -20%;
    width: 400rpx;
    height: 400rpx;
    background: var(--color-bg-card);
    opacity: 0.15;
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
    opacity: 0.1;
    border-radius: 50%;
    pointer-events: none;
  }
}

.header-inner {
  position: relative;
  z-index: 1;
  padding: 24rpx 32rpx 0;
}

.header-greeting {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.header-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.header-title {
  font-size: 44rpx;
  font-weight: 700;
  color: #ffffff;
  text-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.1);
}

.header-subtitle {
  font-size: 26rpx;
  color: rgba(255, 255, 255, 0.85);
  text-shadow: 0 1rpx 4rpx rgba(0, 0, 0, 0.1);
}

.header-badge {
  display: flex;
  align-items: center;
  gap: 8rpx;
  background-color: var(--color-error);
  border-radius: 32rpx;
  padding: 10rpx 20rpx;
  margin-bottom: 8rpx;
}

.header-badge-text {
  font-size: 24rpx;
  color: #ffffff;
  font-weight: 600;
}

// 快捷入口包裹
.quick-entry-wrap {
  position: relative;
  z-index: 1;
  padding: 16rpx 24rpx 0;
  margin-top: 24rpx;
}

.quick-entry-card {
  margin-bottom: 0;
}

// 内容区域
.content-area {
  margin-top: 0;
}

.page-inner {
  padding: 0 24rpx 24rpx;
}

// 通用 section
.section {
  margin-bottom: 32rpx;
}

.section__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16rpx;
}

.section__title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

// 快捷入口宫格
.quick-grid {
  display: flex;
  flex-wrap: wrap;
  padding: 0 12rpx 16rpx;
}

.quick-item {
  width: 25%;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0;
}

.quick-item__icon {
  position: relative;
  width: 96rpx;
  height: 96rpx;
  border-radius: 24rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 12rpx;
}

.quick-item__text {
  font-size: 24rpx;
  color: var(--color-text-primary);
  text-align: center;
}


// 常用流程区域
.workflow-section {
  margin-bottom: 16rpx;
}

.view-all {
  display: flex;
  align-items: center;
  gap: 4rpx;
}

.view-all__text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.wf-loading {
  padding: 16rpx 28rpx 24rpx;
}

.wf-empty {
  padding: 32rpx 0 40rpx;
  display: flex;
  justify-content: center;
}

.wf-empty__text {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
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
  padding: 12rpx 24rpx;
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
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.skeleton-group {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  padding: 24rpx;
}

// 分组列表
.groups-wrap {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.form-group {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  margin-bottom: 16rpx;
}

.form-group__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24rpx 28rpx;
}

.form-group__title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

// 4列宫格
.form-group__grid {
  display: flex;
  flex-wrap: wrap;
  padding: 0 12rpx 16rpx;
}

.form-grid-item {
  width: 25%;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0;
}

.form-grid-item__icon {
  width: 96rpx;
  height: 96rpx;
  border-radius: 24rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  margin-bottom: 12rpx;
}

.form-grid-item__name {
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
  padding: 80rpx 0;
}
</style>
