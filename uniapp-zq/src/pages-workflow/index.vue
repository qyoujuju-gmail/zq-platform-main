<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('workflow.approvalCenter')" show-back bg-color="var(--color-bg-page)">
      <template #right>
        <view class="navbar-right" @click="navigateToStart">
          <zq-icon name="plus" :size="20" color="var(--color-text-primary)" />
        </view>
      </template>
    </zq-navbar>

    <!-- Tab 切换 -->
    <zq-tabs
      v-model="activeTab"
      :tabs="tabList"
      bg-color="var(--color-bg-page)"
      @change="handleTabChange"
    />

    <!-- 筛选栏 -->
    <view class="filter-bar">
      <!-- 全部审批单 -->
      <view class="filter-btn" :class="{ 'filter-btn--active': selectedWorkflowId }" @click="openDropdown('workflow')">
        <text class="filter-btn__text">{{ selectedWorkflowName }}</text>
        <zq-icon name="chevron-down" :size="14" :color="selectedWorkflowId ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
      </view>

      <!-- 抄送我的：仅查看未读 -->
      <view v-if="currentTabType === 'copy'" class="filter-btn" :class="{ 'filter-btn--active': onlyUnread }" @click="openDropdown('unread')">
        <text class="filter-btn__text">{{ onlyUnread ? t('workflow.onlyUnread') : t('workflow.allStatus') }}</text>
        <zq-icon name="chevron-down" :size="14" :color="onlyUnread ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
      </view>

      <!-- 我发起的：审批状态 -->
      <view v-else-if="currentTabType === 'initiated'" class="filter-btn" :class="{ 'filter-btn--active': selectedStatus }" @click="openDropdown('status')">
        <text class="filter-btn__text">{{ selectedStatusName }}</text>
        <zq-icon name="chevron-down" :size="14" :color="selectedStatus ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
      </view>
    </view>

    <!-- 下拉遮罩 -->
    <view v-if="dropdownVisible" class="dropdown-mask" @click="closeDropdown" />

    <!-- 下拉面板 -->
    <view v-if="dropdownVisible" class="dropdown-panel" :style="{ top: dropdownTop + 'px' }">
      <!-- 审批单列表 -->
      <view v-if="dropdownType === 'workflow'">
        <view
          v-for="item in workflowOptions"
          :key="item.id"
          class="dropdown-item"
          @click="selectWorkflow(item)"
        >
          <text class="dropdown-item__text">{{ item.name }}</text>
          <zq-icon v-if="selectedWorkflowId === item.id" name="check" :size="18" color="var(--color-primary)" />
        </view>
      </view>
      <!-- 未读过滤（抄送我的） -->
      <view v-else-if="dropdownType === 'unread'">
        <view class="dropdown-item" @click="selectUnread(false)">
          <text class="dropdown-item__text">{{ t('workflow.allStatus') }}</text>
          <zq-icon v-if="!onlyUnread" name="check" :size="18" color="var(--color-primary)" />
        </view>
        <view class="dropdown-item" @click="selectUnread(true)">
          <text class="dropdown-item__text">{{ t('workflow.onlyUnread') }}</text>
          <zq-icon v-if="onlyUnread" name="check" :size="18" color="var(--color-primary)" />
        </view>
      </view>
      <!-- 审批状态（我发起的） -->
      <view v-else>
        <view
          v-for="item in statusOptions"
          :key="item.value"
          class="dropdown-item"
          @click="selectStatus(item)"
        >
          <text class="dropdown-item__text">{{ item.label }}</text>
          <zq-icon v-if="selectedStatus === item.value" name="check" :size="18" color="var(--color-primary)" />
        </view>
      </view>
    </view>

    <!-- 列表内容 -->
    <scroll-view
      class="list-scroll"
      scroll-y
      :style="{ height: scrollHeight + 'px' }"
      :refresher-enabled="true"
      :refresher-triggered="refreshing"
      @refresherrefresh="handleRefresh"
      @scrolltolower="handleLoadMore"
    >
      <!-- 初次加载 -->
      <view v-if="loading && !list.length" class="loading-container">
        <zq-loading type="zq" vertical :text="t('common.loading')" />
      </view>

      <!-- 列表 -->
      <view v-else-if="list.length" class="list-content">
        <!-- 切换过滤时的加载遮罩 -->
        <view v-if="loading" class="loading-overlay">
          <zq-loading type="zq" vertical :text="t('common.loading')" />
        </view>
        <workflow-card
          v-for="item in list"
          :key="item.id"
          :item="item"
          :type="currentTabType"
          @click="handleCardClick"
        />
        <view v-if="loadingMore" class="list-loading">
          <zq-loading type="zq" />
          <text class="list-loading__text">{{ t('common.loading') }}</text>
        </view>
        <view v-if="noMore && list.length > 0" class="list-nomore">
          <text>{{ t('common.noMoreData') }}</text>
        </view>
      </view>

      <!-- 空状态 -->
      <view v-else class="list-empty">
        <zq-empty :description="emptyText" />
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import WorkflowCard from './components/workflow-card.vue'
import { getContentHeight, getNavBarHeight } from '@/utils/platform'
import {
  getMyPendingTasksApi,
  getMyHandledTasksApi,
  getMyInitiatedApi,
  getMyCopyTasksApi,
  getPendingCountApi,
  getPublishedWorkflowsApi,
} from '@/api/workflow'

const { t } = useI18n()
const { themeVars } = useTheme()

const activeTab = ref(0)
const keyword = ref('')
const loading = ref(false)

// 筛选状态
const dropdownVisible = ref(false)
const dropdownType = ref('') // 'workflow' | 'status'
const selectedWorkflowId = ref('')
const selectedWorkflowName = computed(() => {
  if (!selectedWorkflowId.value) return t('workflow.allWorkflows')
  return workflowOptions.value.find(w => w.id === selectedWorkflowId.value)?.name || t('workflow.allWorkflows')
})
const selectedStatus = ref('')
const selectedStatusName = computed(() => {
  if (!selectedStatus.value) return t('workflow.approvalStatus')
  return statusOptions.value.find(s => s.value === selectedStatus.value)?.label || t('workflow.approvalStatus')
})
const onlyUnread = ref(false)
const workflowOptions = ref([])
const loadingMore = ref(false)
const refreshing = ref(false)
const list = ref([])
const page = ref(1)
const pageSize = 20
const total = ref(0)
const noMore = ref(false)
const pendingCount = ref(0)

// 状态选项（根据当前 tab 动态变化）
const statusOptions = computed(() => {
  const base = [{ value: '', label: t('workflow.allStatus') }]
  if (currentTabType.value === 'initiated') {
    return [
      ...base,
      { value: 'pending',  label: t('workflow.status.pending') },
      { value: 'approved', label: t('workflow.status.approved') },
      { value: 'rejected', label: t('workflow.status.rejected') },
      { value: 'canceled', label: t('workflow.status.canceled') },
    ]
  }
  return base
})

const tabList = computed(() => [
  { title: t('workflow.pending'), badge: pendingCount.value > 0 ? pendingCount.value : '' },
  { title: t('workflow.handled') },
  { title: t('workflow.initiated') },
  { title: t('workflow.copyToMe') },
])

const currentTabType = computed(() => {
  return ['pending', 'handled', 'initiated', 'copy'][activeTab.value] || 'pending'
})

const emptyText = computed(() => {
  const map = {
    pending: t('workflow.noPending'),
    handled: t('workflow.noHandled'),
    initiated: t('workflow.noInitiated'),
    copy: t('workflow.noCopy'),
  }
  return map[currentTabType.value] || t('common.noData')
})

// tabs 高度约 80rpx，filter-bar 高度约 84rpx（padding 28rpx + btn 56rpx）
const TABS_HEIGHT = uni.upx2px(80)
const FILTER_BAR_HEIGHT = uni.upx2px(84)
const navBarHeight = getNavBarHeight()
const dropdownTop = navBarHeight + TABS_HEIGHT + FILTER_BAR_HEIGHT
const scrollHeight = getContentHeight(true, false, false, TABS_HEIGHT + FILTER_BAR_HEIGHT)

function handleTabChange() {
  selectedWorkflowId.value = ''
  selectedStatus.value = ''
  onlyUnread.value = false
  resetAndLoad()
}

function openDropdown(type) {
  if (dropdownVisible.value && dropdownType.value === type) {
    closeDropdown()
    return
  }
  dropdownType.value = type
  dropdownVisible.value = true
}

function closeDropdown() {
  dropdownVisible.value = false
}

function selectWorkflow(item) {
  selectedWorkflowId.value = item.id
  closeDropdown()
  resetAndLoad()
}

function selectStatus(item) {
  selectedStatus.value = item.value
  closeDropdown()
  resetAndLoad()
}

function selectUnread(val) {
  onlyUnread.value = val
  closeDropdown()
  resetAndLoad()
}

function handleSearch() {
  resetAndLoad()
}

function handleRefresh() {
  refreshing.value = true
  resetAndLoad().finally(() => {
    refreshing.value = false
  })
}

function handleLoadMore() {
  if (loadingMore.value || noMore.value) return
  page.value++
  loadList(true)
}

let loadSeq = 0

function resetAndLoad() {
  page.value = 1
  noMore.value = false
  list.value = []
  return loadList(false)
}

async function loadList(append = false) {
  const seq = ++loadSeq
  if (!append) loading.value = true
  else loadingMore.value = true

  try {
    const params = {
      page: page.value,
      pageSize,
    }

    if (keyword.value) {
      if (currentTabType.value === 'initiated') {
        params.title = keyword.value
      } else {
        params.instance_title = keyword.value
      }
    }

    if (selectedWorkflowId.value) {
      params.workflowName = workflowOptions.value.find(w => w.id === selectedWorkflowId.value)?.name || ''
    }

    if (selectedStatus.value && currentTabType.value === 'initiated') {
      params.status = selectedStatus.value
    }

    if (currentTabType.value === 'copy' && onlyUnread.value) {
      params.isRead = false
    }

    let res
    switch (currentTabType.value) {
      case 'pending':
        res = await getMyPendingTasksApi(params)
        break
      case 'handled':
        res = await getMyHandledTasksApi(params)
        break
      case 'initiated':
        res = await getMyInitiatedApi(params)
        break
      case 'copy':
        res = await getMyCopyTasksApi(params)
        break
    }

    if (seq !== loadSeq) return

    const items = res?.items || res || []
    total.value = res?.total || items.length

    if (append) {
      list.value = [...list.value, ...items]
    } else {
      list.value = items
    }

    if (items.length < pageSize) {
      noMore.value = true
    }
  } catch (e) {
    if (seq !== loadSeq) return
    console.error('加载列表失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    if (seq !== loadSeq) return
    loading.value = false
    loadingMore.value = false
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

function handleCardClick(item) {
  if (currentTabType.value === 'pending') {
    uni.navigateTo({
      url: `/pages-workflow/task-detail?taskId=${item.id}`,
    })
  } else if (currentTabType.value === 'initiated') {
    uni.navigateTo({
      url: `/pages-workflow/instance-detail?instanceId=${item.id}`,
    })
  } else if (currentTabType.value === 'handled' || currentTabType.value === 'copy') {
    uni.navigateTo({
      url: `/pages-workflow/instance-detail?instanceId=${item.instance_id}&taskId=${item.id}&type=${currentTabType.value}`,
    })
  }
}

function navigateToStart() {
  uni.navigateTo({ url: '/pages-workflow/start' })
}

onLoad((options) => {
  if (options?.tab) {
    const tabMap = { pending: 0, handled: 1, initiated: 2, copy: 3 }
    activeTab.value = tabMap[options.tab] || 0
  }
})

async function loadWorkflowOptions() {
  try {
    const res = await getPublishedWorkflowsApi({})
    const items = res?.items || res || []
    workflowOptions.value = [{ id: '', name: t('workflow.allWorkflows') }, ...items]
  } catch (e) {
    console.error('加载流程列表失败:', e)
  }
}

onShow(() => {
  loadPendingCount()
  loadWorkflowOptions()
  resetAndLoad()
})
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.navbar-right {
  padding: 8rpx;
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 16rpx 24rpx 12rpx;
}

.filter-btn {
  display: flex;
  align-items: center;
  gap: 6rpx;
  height: 56rpx;
  padding: 0 20rpx;
  background-color: var(--color-bg-card);
  border-radius: 28rpx;
  border: 1rpx solid var(--color-border);

  &--active {
    border-color: var(--color-primary);
    background-color: rgba(59, 130, 246, 0.06);
  }
}

.filter-btn__text {
  font-size: 26rpx;
  color: var(--color-text-primary);
  max-width: 200rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;

  .filter-btn--active & {
    color: var(--color-primary);
  }
}

/* 下拉遮罩 */
.dropdown-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
}

/* 下拉面板 */
.dropdown-panel {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background-color: var(--color-bg-card);
  border-radius: 0 0 40rpx 40rpx;
  box-shadow: 0 8rpx 32rpx rgba(0, 0, 0, 0.12);
  overflow: hidden;
  max-height: 70vh;
  overflow-y: auto;
}

.dropdown-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 32rpx 40rpx;
  border-bottom: 1rpx solid var(--color-divider);

  &:last-child {
    border-bottom: none;
  }
}

.dropdown-item__text {
  font-size: 30rpx;
  color: var(--color-text-primary);
}

.list-scroll {
  background-color: var(--color-bg-page);
}

.loading-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100%;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-page);
  opacity: 0.95;
  z-index: 10;
}

.list-content {
  padding: 0 24rpx;
}

.list-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24rpx 0;
  gap: 8rpx;
}

.list-loading__text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.list-nomore {
  text-align: center;
  padding: 24rpx 0;
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.list-empty {
  padding: 120rpx 0;
}
</style>
