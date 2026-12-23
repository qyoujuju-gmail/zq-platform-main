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

      <!-- 用户信息 -->
      <template v-else-if="userDetail">
        <!-- 渐变背景头部 -->
        <view class="header-bg">
          <!-- 装饰性圆形元素 -->
          <view class="header-decoration">
            <view class="decoration-circle decoration-circle-1"></view>
            <view class="decoration-circle decoration-circle-2"></view>
          </view>
          
          <view class="user-card" :style="{ paddingTop: navbarHeight + 'px' }">
            <!-- 头像 -->
            <view class="avatar-wrapper">
              <zq-user-avatar 
                :user-id="userDetail.id"
                :user="userDetail"
                :size="160"
                :font-size="56"
                :clickable="false"
              />
            </view>
            
            <!-- 基本信息 -->
            <view class="user-basic">
              <text class="user-name">{{ userDetail.name || userDetail.username }}</text>
              <text class="user-username">@{{ userDetail.username }}</text>
              <text v-if="userDetail.bio" class="user-bio">{{ userDetail.bio }}</text>
            </view>
          </view>
        </view>

        <!-- 内容区域 -->
        <view class="content-area">
        <!-- 联系信息 -->
        <view class="section-card">
          <view class="section-title">
            <zq-icon name="phone" :size="18" color="var(--color-primary)" />
            <text>{{ t('userDetail.contactInfo') }}</text>
          </view>
          
          <zq-cell 
            :title="t('userDetail.mobile')" 
            icon="smartphone" 
            :value="formatMobile(userDetail.mobile) || t('userDetail.notSet')"
            @click="handleCopyOrCall('mobile', userDetail.mobile)"
          >
            <template v-if="userDetail.mobile" #right-icon>
              <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
            </template>
          </zq-cell>
          <zq-cell 
            :title="t('userDetail.email')" 
            icon="mail" 
            :value="userDetail.email || t('userDetail.notSet')"
            @click="handleCopy(userDetail.email)"
          >
            <template v-if="userDetail.email" #right-icon>
              <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
            </template>
          </zq-cell>
          <zq-cell 
            :title="t('userDetail.city')" 
            icon="map-pin" 
            :value="userDetail.city || t('userDetail.notSet')"
            :border="false"
          />
        </view>

        <!-- 组织信息 -->
        <view class="section-card">
          <view class="section-title">
            <zq-icon name="building-2" :size="18" color="var(--color-primary)" />
            <text>{{ t('userDetail.orgInfo') }}</text>
          </view>
          
          <view 
            v-if="userDetail.dept_id"
            class="dept-cell"
            @click="handleViewDept"
          >
            <view class="dept-cell__left">
              <zq-icon name="network" :size="20" color="var(--color-text-secondary)" />
              <text class="dept-cell__title">{{ t('userDetail.department') }}</text>
            </view>
            <view class="dept-cell__right">
              <zq-dept-tag 
                :dept-id="userDetail.dept_id"
                :name="userDetail.dept_name"
                :size="48"
                :icon-size="18"
                :auto-load="true"
                :clickable="false"
              />
              <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
            </view>
          </view>
          <zq-cell 
            v-else
            :title="t('userDetail.department')" 
            icon="network" 
            :value="t('userDetail.notSet')"
          />
          <zq-cell 
            :title="t('userDetail.post')" 
            icon="briefcase" 
            :value="userDetail.post_name || t('userDetail.notSet')"
          />
          <zq-cell 
            v-if="userDetail.role_names && userDetail.role_names.length > 0"
            :title="t('userDetail.roles')" 
            icon="shield"
          >
            <template #value>
              <view class="role-tags">
                <zq-tag 
                  v-for="(role, index) in userDetail.role_names" 
                  :key="index"
                  :text="role"
                  size="small"
                  type="primary"
                  plain
                />
              </view>
            </template>
          </zq-cell>
          <view 
            v-if="userDetail.manager_id"
            class="manager-cell"
            @click="handleViewManager"
          >
            <view class="manager-cell__left">
              <zq-icon name="user-check" :size="20" color="var(--color-text-secondary)" />
              <text class="manager-cell__title">{{ t('userDetail.manager') }}</text>
            </view>
            <view class="manager-cell__right">
              <zq-user-avatar 
                :user-id="userDetail.manager_id"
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
            :title="t('userDetail.manager')" 
            icon="user-check"
            :value="t('userDetail.notSet')"
            :border="false"
          />
        </view>

        <!-- 其他信息 -->
        <view class="section-card">
          <view class="section-title">
            <zq-icon name="info" :size="18" color="var(--color-primary)" />
            <text>{{ t('userDetail.otherInfo') }}</text>
          </view>
          
          <zq-cell 
            :title="t('userDetail.gender')" 
            icon="user" 
            :value="genderText"
          />
          <zq-cell 
            :title="t('userDetail.userType')" 
            icon="tag" 
            :value="userDetail.user_type_display || t('userDetail.notSet')"
            :border="false"
          />
        </view>

        <!-- 底部间距 -->
        <view class="bottom-space"></view>
        </view>
      </template>

      <!-- 空状态 -->
      <view v-else class="empty-container">
        <zq-empty :description="t('userDetail.notFound')" />
      </view>
    </scroll-view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getUserDetailApi } from '@/api/user'
import { getStatusBarHeight, getNavContentHeight, getContentHeight } from '@/utils/platform'

const { t } = useI18n()
const { themeVars } = useTheme()

// 获取导航栏总高度
const navbarHeight = getStatusBarHeight() + getNavContentHeight()
// 计算内容区域高度（透明导航栏不占位，所以 transparentNavbar = true）
const contentHeight = getContentHeight(true, false, true)

const userId = ref('')
const userDetail = ref(null)
const loading = ref(true)

const genderText = computed(() => {
  if (!userDetail.value) return ''
  const gender = userDetail.value.gender
  if (gender === 1) return t('userDetail.genderMale')
  if (gender === 2) return t('userDetail.genderFemale')
  return t('userDetail.genderUnknown')
})

onLoad((options) => {
  if (options.id) {
    userId.value = options.id
    loadUserDetail()
  } else {
    loading.value = false
  }
})

async function loadUserDetail() {
  if (!userId.value) return
  
  loading.value = true
  try {
    const res = await getUserDetailApi(userId.value)
    userDetail.value = res
  } catch (error) {
    console.error('Failed to load user detail:', error)
    uni.showToast({
      title: t('userDetail.loadFailed'),
      icon: 'none'
    })
  } finally {
    loading.value = false
  }
}

function formatMobile(mobile) {
  if (!mobile || mobile.length !== 11) return mobile
  return mobile.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2')
}

function handleCopy(text) {
  if (!text) return
  
  uni.setClipboardData({
    data: text,
    success: () => {
      uni.showToast({
        title: t('userDetail.copySuccess'),
        icon: 'success'
      })
    }
  })
}

function handleCopyOrCall(type, value) {
  if (!value) return
  
  if (type === 'mobile') {
    uni.showActionSheet({
      itemList: [t('userDetail.callPhone'), t('userDetail.copyNumber')],
      success: (res) => {
        if (res.tapIndex === 0) {
          uni.makePhoneCall({
            phoneNumber: value,
            fail: () => {
              uni.showToast({
                title: t('userDetail.callFailed'),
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

function handleViewManager() {
  if (!userDetail.value?.manager_id) return
  
  uni.navigateTo({
    url: `/pages-other/user/detail?id=${userDetail.value.manager_id}`
  })
}

function handleViewDept() {
  if (!userDetail.value?.dept_id) return
  
  uni.navigateTo({
    url: `/pages-other/dept/detail?id=${userDetail.value.dept_id}`
  })
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  height: 100vh;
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

// 用户卡片
.user-card {
  position: relative;
  z-index: 1;
  padding: 32rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24rpx;
}

.avatar-wrapper {
  margin-bottom: 20rpx;
  border-radius: 50%;
  box-shadow: 0 8rpx 32rpx rgba(0, 0, 0, 0.15);
  border: 4rpx solid rgba(255, 255, 255, 0.3);
}

.user-basic {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.user-name {
  font-size: 44rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 8rpx;
}

.user-username {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  margin-bottom: 16rpx;
}

.user-bio {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
  line-height: 1.5;
  max-width: 600rpx;
  text-align: center;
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

// 角色标签
.role-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  justify-content: flex-end;
}

// 部门单元格
.dept-cell {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 32rpx;
  background-color: var(--color-bg-card);
  cursor: pointer;
  position: relative;

  &::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 88rpx;
    right: 32rpx;
    height: 1rpx;
    background-color: var(--color-divider);
  }

  &:active {
    background-color: var(--color-bg-hover);
  }
}

.dept-cell__left {
  display: flex;
  align-items: center;
  gap: 16rpx;
  flex-shrink: 0;
}

.dept-cell__title {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.dept-cell__right {
  display: flex;
  align-items: center;
  gap: 12rpx;
  flex: 1;
  justify-content: flex-end;
  min-width: 0;
}

// 直属经理单元格
.manager-cell {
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

.manager-cell__left {
  display: flex;
  align-items: center;
  gap: 16rpx;
  flex-shrink: 0;
}

.manager-cell__title {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.manager-cell__right {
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
