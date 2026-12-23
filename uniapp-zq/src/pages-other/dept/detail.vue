<template>
  <view class="page" :style="themeVars">
    <!-- 透明导航栏带返回按钮 -->
    <zq-navbar transparent show-back />

    <scroll-view 
      class="page-content" 
      scroll-y 
      :show-scrollbar="false"
      :style="{ height: contentHeight + 'px' }"
    >
      <!-- 加载状态 -->
      <view v-if="loading" class="loading-container">
        <zq-loading type="zq" :size="80" />
      </view>

      <!-- 部门信息 -->
      <template v-else-if="deptDetail">
        <!-- 渐变背景头部 -->
        <view class="header-bg">
          <!-- 装饰性圆形元素 -->
          <view class="header-decoration">
            <view class="decoration-circle decoration-circle-1"></view>
            <view class="decoration-circle decoration-circle-2"></view>
          </view>
          
          <view class="dept-card" :style="{ paddingTop: navbarHeight + 'px' }">
            <!-- 图标 -->
            <view class="dept-icon">
              <zq-icon name="building-2" :size="48" color="var(--color-primary)" />
            </view>
            
            <!-- 基本信息 -->
            <view class="dept-basic">
              <text class="dept-name">{{ deptDetail.name }}</text>
              <text v-if="deptDetail.code" class="dept-code">{{ deptDetail.code }}</text>
              <view v-if="deptDetail.dept_type_display" class="dept-type-tag">
                <zq-tag :text="deptDetail.dept_type_display" size="small" type="primary" plain />
              </view>
            </view>
          </view>
        </view>

        <!-- 内容区域 -->
        <view class="content-area">
          <!-- 基本信息 -->
          <view class="section-card">
            <view class="section-title">
              <zq-icon name="info" :size="18" color="var(--color-primary)" />
              <text>{{ t('deptDetail.basicInfo') }}</text>
            </view>
            
            <zq-cell 
              :title="t('deptDetail.deptName')" 
              icon="building-2" 
              :value="deptDetail.name"
            />
            <zq-cell 
              v-if="deptDetail.code"
              :title="t('deptDetail.deptCode')" 
              icon="hash" 
              :value="deptDetail.code"
            />
            <zq-cell 
              :title="t('deptDetail.deptType')" 
              icon="tag" 
              :value="deptDetail.dept_type_display || t('deptDetail.notSet')"
            />
<!--            <zq-cell 
              :title="t('deptDetail.status')" 
              icon="toggle-left"
            >
              <template #value>
                <zq-tag 
                  :text="deptDetail.status ? t('common.enabled') : t('common.disabled')" 
                  :type="deptDetail.status ? 'success' : 'danger'"
                  size="small"
                />
              </template>
            </zq-cell> -->
            <zq-cell 
              v-if="deptDetail.description"
              :title="t('deptDetail.description')" 
              icon="file-text" 
              :value="deptDetail.description"
              :border="false"
            />
          </view>

          <!-- 联系信息 -->
          <view v-if="deptDetail.phone || deptDetail.email" class="section-card">
            <view class="section-title">
              <zq-icon name="phone" :size="18" color="var(--color-primary)" />
              <text>{{ t('deptDetail.contactInfo') }}</text>
            </view>
            
            <zq-cell 
              v-if="deptDetail.phone"
              :title="t('deptDetail.phone')" 
              icon="phone" 
              :value="deptDetail.phone"
              @click="handleCopyOrCall('phone', deptDetail.phone)"
            >
              <template #right-icon>
                <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
              </template>
            </zq-cell>
            <zq-cell 
              v-if="deptDetail.email"
              :title="t('deptDetail.email')" 
              icon="mail" 
              :value="deptDetail.email"
              :border="false"
              @click="handleCopy(deptDetail.email)"
            >
              <template #right-icon>
                <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
              </template>
            </zq-cell>
          </view>

          <!-- 组织信息 -->
          <view class="section-card">
            <view class="section-title">
              <zq-icon name="users" :size="18" color="var(--color-primary)" />
              <text>{{ t('deptDetail.orgInfo') }}</text>
            </view>
            
            <view 
              v-if="deptDetail.lead_id"
              class="lead-cell"
              @click="handleViewLead"
            >
              <view class="lead-cell__left">
                <zq-icon name="user-check" :size="20" color="var(--color-text-secondary)" />
                <text class="lead-cell__title">{{ t('deptDetail.lead') }}</text>
              </view>
              <view class="lead-cell__right">
                <zq-user-avatar 
                  :user-id="deptDetail.lead_id"
                  :size="48"
                  :font-size="18"
                  :auto-load="true"
                  :show-name="true"
                  :clickable="false"
                />
                <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
              </view>
            </view>
            <zq-cell 
              v-else
              :title="t('deptDetail.lead')" 
              icon="user-check"
              :value="t('deptDetail.notSet')"
            />
            
            <zq-cell 
              v-if="deptDetail.user_count !== undefined"
              :title="t('deptDetail.userCount')" 
              icon="users" 
              :value="String(deptDetail.user_count)"
            />
            <zq-cell 
              v-if="deptDetail.child_count !== undefined"
              :title="t('deptDetail.childCount')" 
              icon="git-branch" 
              :value="String(deptDetail.child_count)"
              :border="false"
            />
          </view>

          <!-- 底部间距 -->
          <view class="bottom-space"></view>
        </view>
      </template>

      <!-- 空状态 -->
      <view v-else class="empty-container">
        <zq-empty :description="t('deptDetail.notFound')" />
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getDeptDetailApi } from '@/api/dept'
import { getStatusBarHeight, getNavContentHeight, getContentHeight } from '@/utils/platform'

const { t } = useI18n()
const { themeVars } = useTheme()

// 获取导航栏总高度
const navbarHeight = getStatusBarHeight() + getNavContentHeight()
// 计算内容区域高度（透明导航栏不占位）
const contentHeight = getContentHeight(true, false, false)

const deptId = ref('')
const deptDetail = ref(null)
const loading = ref(true)

onLoad((options) => {
  if (options.id) {
    deptId.value = options.id
    loadDeptDetail()
  } else {
    loading.value = false
  }
})

async function loadDeptDetail() {
  if (!deptId.value) return
  
  loading.value = true
  try {
    const res = await getDeptDetailApi(deptId.value)
    deptDetail.value = res
  } catch (error) {
    console.error('Failed to load dept detail:', error)
    uni.showToast({
      title: t('deptDetail.loadFailed'),
      icon: 'none'
    })
  } finally {
    loading.value = false
  }
}

function handleCopy(text) {
  if (!text) return
  
  uni.setClipboardData({
    data: text,
    success: () => {
      uni.showToast({
        title: t('deptDetail.copySuccess'),
        icon: 'success'
      })
    }
  })
}

function handleCopyOrCall(type, value) {
  if (!value) return
  
  if (type === 'phone') {
    uni.showActionSheet({
      itemList: [t('deptDetail.callPhone'), t('deptDetail.copyNumber')],
      success: (res) => {
        if (res.tapIndex === 0) {
          uni.makePhoneCall({
            phoneNumber: value,
            fail: () => {
              uni.showToast({
                title: t('deptDetail.callFailed'),
                icon: 'none'
              })
            }
          })
        } else if (res.tapIndex === 1) {
          handleCopy(value)
        }
      }
    })
  } else {
    handleCopy(value)
  }
}

function handleViewLead() {
  if (!deptDetail.value?.lead_id) return
  
  uni.navigateTo({
    url: `/pages-other/user/detail?id=${deptDetail.value.lead_id}`
  })
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  background-color: var(--color-bg-page);
}

.loading-container {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 999;
}

.empty-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
}

// 渐变背景头部
.header-bg {
  position: relative;
  background: linear-gradient(180deg, 
    var(--color-primary) 0%, 
    var(--color-primary-light) 35%, 
    var(--color-primary-bg) 65%, 
    var(--color-bg-page) 100%
  );
  padding-bottom: 60rpx;
}

// 装饰层
.header-decoration {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  overflow: hidden;
  pointer-events: none;
  z-index: 0;
}

.decoration-circle {
  position: absolute;
  border-radius: 50%;
  background: var(--color-bg-card);
  opacity: 0.15;
}

.decoration-circle-1 {
  width: 350rpx;
  height: 350rpx;
  top: -30%;
  right: -15%;
}

.decoration-circle-2 {
  width: 280rpx;
  height: 280rpx;
  bottom: -20%;
  left: -10%;
  opacity: 0.1;
}

// 部门卡片
.dept-card {
  position: relative;
  z-index: 1;
  padding: 32rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24rpx;
}

.dept-icon {
  width: 120rpx;
  height: 120rpx;
  border-radius: 24rpx;
  background-color: var(--color-bg-card);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20rpx;
  box-shadow: 0 8rpx 32rpx rgba(0, 0, 0, 0.08);
}

.dept-basic {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.dept-name {
  font-size: 44rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 8rpx;
}

.dept-code {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 16rpx;
  font-family: monospace;
}

.dept-type-tag {
  margin-top: 8rpx;
}

// 内容区域
.content-area {
  margin-top: -24rpx;
  position: relative;
  z-index: 1;
}

// 信息卡片
.section-card {
  margin: 0 24rpx 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 28rpx 32rpx 16rpx;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

// 负责人单元格
.lead-cell {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
  cursor: pointer;

  &:active {
    background-color: var(--color-bg-hover);
  }
}

.lead-cell__left {
  display: flex;
  align-items: center;
  gap: 16rpx;
  flex-shrink: 0;
}

.lead-cell__title {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.lead-cell__right {
  display: flex;
  align-items: center;
  gap: 12rpx;
  flex: 1;
  justify-content: flex-end;
  min-width: 0;
}

// 底部间距
.bottom-space {
  height: 48rpx;
}
</style>
