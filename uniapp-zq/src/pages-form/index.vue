<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('form.list')" show-back />

    <view class="page-content">
      <!-- 搜索栏 -->
      <view class="search-bar">
        <zq-search-bar
          v-model="searchKeyword"
          :placeholder="t('form.searchPlaceholder')"
          @search="handleSearch"
          @clear="handleSearch"
        />
      </view>

      <!-- 加载状态 -->
      <view v-if="loading && !formList.length" class="loading-state">
        <zq-loading type="zq" vertical :text="t('common.loading')" />
      </view>

      <!-- 空状态 -->
      <view v-else-if="!formList.length" class="empty-state">
        <zq-empty :description="t('form.noData')" />
      </view>

      <!-- 表单应用列表 -->
      <scroll-view
        v-else
        class="form-list-scroll"
        scroll-y
        :style="{ height: scrollHeight + 'px' }"
        :refresher-enabled="true"
        :refresher-triggered="refreshing"
        @refresherrefresh="handleRefresh"
      >
        <view class="form-list">
          <view
            v-for="form in filteredFormList"
            :key="form.id"
            class="form-card"
            @click="handleFormClick(form)"
          >
            <view class="form-card__icon" :style="{ backgroundColor: getIconBgColor(form) }">
              <zq-icon :name="getFormIcon(form)" :size="24" color="var(--color-white, #ffffff)" />
            </view>
            <view class="form-card__content">
              <view class="form-card__title">
                <text class="form-card__name">{{ form.name }}</text>
                <zq-tag v-if="form.form_type === 'workflow'" type="primary" size="small">
                  {{ t('form.workflow') }}
                </zq-tag>
              </view>
              <text v-if="form.description" class="form-card__desc">{{ form.description }}</text>
              <text class="form-card__code">{{ form.code }}</text>
            </view>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>
      </scroll-view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getContentHeight } from '@/utils/platform'
import { getPublishedFormsApi } from '@/api/form'

const { t } = useI18n()
const { themeVars } = useTheme()

// 搜索栏高度：padding(16rpx*2) + search-bar高度(72rpx) ≈ 104rpx
const SEARCH_BAR_HEIGHT = uni.upx2px(104)
const scrollHeight = getContentHeight(true, false, false, SEARCH_BAR_HEIGHT)

// 状态
const loading = ref(false)
const refreshing = ref(false)
const formList = ref([])
const searchKeyword = ref('')

// 过滤后的表单列表
const filteredFormList = computed(() => {
  if (!searchKeyword.value) return formList.value
  const keyword = searchKeyword.value.toLowerCase()
  return formList.value.filter(form => 
    form.name.toLowerCase().includes(keyword) ||
    form.code.toLowerCase().includes(keyword) ||
    (form.description && form.description.toLowerCase().includes(keyword))
  )
})

// 获取表单图标
function getFormIcon(form) {
  if (form.form_type === 'workflow') return 'git-branch'
  return 'file-text'
}

// 获取图标背景色
function getIconBgColor(form) {
  const colors = [
    'var(--color-primary)',
    '#10b981',
    '#f59e0b',
    '#ef4444',
    '#8b5cf6',
    '#06b6d4',
    '#ec4899',
    '#84cc16'
  ]
  // 根据表单 code 生成固定颜色
  const index = form.code.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0) % colors.length
  return colors[index]
}

// 加载表单列表
async function loadFormList(isRefresh = false) {
  if (isRefresh) {
    refreshing.value = true
  } else {
    loading.value = true
  }

  try {
    const res = await getPublishedFormsApi()
    formList.value = res || []
  } catch (e) {
    console.error('加载表单列表失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
    refreshing.value = false
  }
}

// 搜索
function handleSearch() {
  // 前端过滤，无需重新请求
}

// 下拉刷新
function handleRefresh() {
  loadFormList(true)
}

// 点击表单
function handleFormClick(form) {
  uni.navigateTo({
    url: `/pages-form/data?code=${form.code}&name=${encodeURIComponent(form.name)}`
  })
}

onLoad(() => {
  loadFormList()
})

onShow(() => {
  // 页面显示时刷新列表
})
</script>

<style lang="scss" scoped>
.page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.search-bar {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
}

.loading-state,
.empty-state {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.form-list-scroll {
  background-color: var(--color-bg-page);
}

.form-list {
  padding: 16rpx 24rpx;
}

.form-card {
  display: flex;
  align-items: center;
  padding: 24rpx;
  margin-bottom: 16rpx;
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.04);
}

.form-card__icon {
  width: 88rpx;
  height: 88rpx;
  border-radius: 16rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  flex-shrink: 0;
}

.form-card__content {
  flex: 1;
  margin-left: 24rpx;
  margin-right: 16rpx;
  min-width: 0;
}

.form-card__title {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 8rpx;
}

.form-card__name {
  font-size: 30rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.form-card__desc {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 4rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: block;
}

.form-card__code {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}
</style>
