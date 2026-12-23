<template>
  <view class="page" :style="themeVars">
    <!-- 透明导航栏 -->
    <zq-navbar transparent />

    <scroll-view 
      class="page-content" 
      scroll-y 
      :show-scrollbar="false"
      :style="{ height: contentHeight }"
    >
    <!-- 渐变背景头部 -->
    <view class="header-bg">
      <!-- 装饰性圆形元素 -->
      <view class="header-decoration">
        <view class="decoration-circle decoration-circle-1"></view>
        <view class="decoration-circle decoration-circle-2"></view>
      </view>
      
      <!-- 用户信息区（点击跳转到个人信息页） -->
      <view class="user-section" :style="{ paddingTop: navbarHeight + 'px' }" @click="goToProfile">
        <view class="user-avatar">
          <image
            v-if="avatarUrl && !avatarError"
            class="avatar-image"
            :src="avatarUrl"
            mode="aspectFill"
            @error="handleAvatarError"
          />
          <view v-else class="avatar-fallback">
            <text class="avatar-text">{{ avatarFallbackText }}</text>
          </view>
        </view>
        <view class="user-info">
          <text class="user-name">{{ userStore.userInfo?.name || userStore.userInfo?.username || '--' }}</text>
          <text class="user-account">{{ userStore.userInfo?.username || '' }}</text>
        </view>
        <zq-icon name="chevron-right" :size="18" color="var(--color-text-placeholder)" />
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
          :value="formatMobile(userStore.userInfo?.mobile) || t('userDetail.notSet')"
          @click="handleCopyOrCall('mobile', userStore.userInfo?.mobile)"
        >
          <template v-if="userStore.userInfo?.mobile" #right-icon>
            <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
          </template>
        </zq-cell>
        <zq-cell 
          :title="t('userDetail.email')" 
          icon="mail" 
          :value="userStore.userInfo?.email || t('userDetail.notSet')"
          @click="handleCopy(userStore.userInfo?.email)"
        >
          <template v-if="userStore.userInfo?.email" #right-icon>
            <zq-icon name="copy" :size="16" color="var(--color-text-placeholder)" />
          </template>
        </zq-cell>
        <zq-cell 
          :title="t('userDetail.city')" 
          icon="map-pin" 
          :value="userStore.userInfo?.city || t('userDetail.notSet')"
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
          v-if="userStore.userInfo?.dept_id"
          class="dept-cell"
          @click="handleViewDept"
        >
          <view class="dept-cell__left">
            <zq-icon name="network" :size="20" color="var(--color-text-secondary)" />
            <text class="dept-cell__title">{{ t('userDetail.department') }}</text>
          </view>
          <view class="dept-cell__right">
            <zq-dept-tag 
              :dept-id="userStore.userInfo?.dept_id"
              :name="userStore.userInfo?.dept_name"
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
          :value="userStore.userInfo?.post_name || t('userDetail.notSet')"
        />
        <zq-cell 
          v-if="userStore.userInfo?.role_names && userStore.userInfo?.role_names.length > 0"
          :title="t('userDetail.roles')" 
          icon="shield"
        >
          <template #value>
            <view class="role-tags">
              <zq-tag 
                v-for="(role, index) in userStore.userInfo?.role_names" 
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
          v-if="userStore.userInfo?.manager_id"
          class="manager-cell"
          @click="handleViewManager"
        >
          <view class="manager-cell__left">
            <zq-icon name="user-check" :size="20" color="var(--color-text-secondary)" />
            <text class="manager-cell__title">{{ t('userDetail.manager') }}</text>
          </view>
          <view class="manager-cell__right">
            <zq-user-avatar 
              :user-id="userStore.userInfo?.manager_id"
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
          :value="userStore.userInfo?.user_type_display || t('userDetail.notSet')"
          :border="false"
        />
      </view>

      <!-- 系统设置 -->
      <view class="section-card">
        <view class="section-title">
          <zq-icon name="settings" :size="18" color="var(--color-primary)" />
          <text>{{ t('mine.systemSettings') }}</text>
        </view>
        
        <zq-cell :title="t('mine.componentDemo')" icon="layout-grid" is-link url="/pages-demo/index" />
        <zq-cell :title="t('common.language')" icon="languages" is-link :value="currentLocaleName" url="/pages-settings/language" />
        <zq-cell :title="t('common.theme')" icon="palette" is-link :value="currentThemeName" url="/pages-settings/theme" />
        <zq-cell :title="t('mine.clearCache')" icon="trash-2" is-link @click="handleClearCache" />
        <zq-cell :title="t('mine.about')" icon="info" :value="`v${config.APP_VERSION}`" :border="false" />
      </view>

      <!-- 退出登录 -->
      <view class="logout-section">
        <zq-button type="danger" plain block icon="log-out" :text="t('auth.logout')" @click="handleLogout" />
      </view>
    </view>
    </scroll-view>

    <zq-tabbar ref="tabbarRef" />
  </view>
</template>

<script setup>
import { computed, ref, watch, nextTick } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '../../stores/user'
import { useAppStore } from '../../stores/app'
import { useTheme } from '../../composables/useTheme'
import { useFileUrl } from '../../composables/useFileUrl'
import { useCachedImage } from '../../composables/useImageCache'
import { clearStorage } from '../../utils/storage'
import { LOCALE_OPTIONS } from '../../i18n/index'
import { getStatusBarHeight, getNavContentHeight, getContentHeightCSS } from '../../utils/platform'
import config from '../../utils/config'

// 获取导航栏总高度
const navbarHeight = getStatusBarHeight() + getNavContentHeight()

// 计算内容区域高度（透明导航栏不占位，所以 transparentNavbar = true）
const contentHeight = getContentHeightCSS(true, true, true)

const { t } = useI18n()
const userStore = useUserStore()
const appStore = useAppStore()
const { themeVars } = useTheme()

const tabbarRef = ref(null)

// 上次刷新时间，用于节流（避免频繁切换 Tab 时重复请求）
let lastRefreshTime = 0
const REFRESH_INTERVAL = 60 * 1000 // 60秒内不重复刷新

// 页面显示时静默刷新用户信息（缓存优先 + 后台静默刷新策略）
// 先显示缓存数据，后台请求最新数据，有变化时自动更新 UI
onShow(() => {
  nextTick(() => tabbarRef.value?.updateCurrentIndex())
  const now = Date.now()
  // 节流：60秒内不重复刷新
  if (now - lastRefreshTime < REFRESH_INTERVAL) {
    return
  }
  lastRefreshTime = now

  // 静默刷新，不显示 loading，不阻塞 UI
  userStore.fetchUserInfo().catch(() => {
    // 静默失败，不提示用户（可能是网络问题）
  })
})

// 头像相关
const avatarError = ref(false)
const avatarFileId = computed(() => userStore.userInfo?.avatar || '')
const { url: remoteAvatarUrl } = useFileUrl(() => avatarFileId.value, { immediate: true })

// 使用带缓存的图片加载
const { 
  imageUrl: avatarUrl, 
  handleError: handleCacheError 
} = useCachedImage(
  () => avatarFileId.value,
  () => remoteAvatarUrl.value,
  { immediate: true }
)

// 头像加载失败时的回退文本（用户名首字母）
const avatarFallbackText = computed(() => {
  const name = userStore.userInfo?.name || userStore.userInfo?.username || ''
  if (!name) return '?'
  // 如果是中文，取第一个字
  const firstChar = name.charAt(0)
  // 如果是英文，取首字母大写
  return firstChar.toUpperCase()
})

// 监听头像ID变化，重置错误状态
watch(avatarFileId, () => {
  avatarError.value = false
})

function handleAvatarError() {
  // 使用缓存错误处理
  const handled = handleCacheError()
  if (!handled) {
    avatarError.value = true
  }
}

const currentLocaleName = computed(() => {
  if (appStore.localeMode === 'system') return t('common.followSystem')
  const option = LOCALE_OPTIONS.find((o) => o.value === appStore.activeLocale)
  return option ? option.label : appStore.activeLocale
})

const currentThemeName = computed(() => {
  if (appStore.themeMode === 'system') return t('common.followSystem')
  if (appStore.themeMode === 'light') return t('common.light')
  return t('common.dark')
})

// 性别显示文本
const genderText = computed(() => {
  const gender = userStore.userInfo?.gender
  if (gender === 1) return t('userDetail.genderMale')
  if (gender === 2) return t('userDetail.genderFemale')
  return t('userDetail.genderUnknown')
})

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

function handleViewDept() {
  if (!userStore.userInfo?.dept_id) return
  
  uni.navigateTo({
    url: `/pages-other/dept/detail?id=${userStore.userInfo.dept_id}`
  })
}

function handleViewManager() {
  if (!userStore.userInfo?.manager_id) return
  
  uni.navigateTo({
    url: `/pages-other/user/detail?id=${userStore.userInfo.manager_id}`
  })
}

function navigateTo(url) {
  uni.navigateTo({ url })
}

function goToProfile() {
  uni.navigateTo({ url: '/pages-other/profile/index' })
}

function handleClearCache() {
  uni.showModal({
    title: t('mine.clearCache'),
    content: t('mine.clearCacheConfirm'),
    confirmText: t('common.confirm'),
    cancelText: t('common.cancel'),
    success: (res) => {
      if (res.confirm) {
        clearStorage()
        uni.showToast({
          title: t('mine.clearCacheSuccess'),
          icon: 'none',
        })
      }
    },
  })
}

function handleLogout() {
  uni.showModal({
    title: t('auth.logout'),
    content: t('auth.logoutConfirm'),
    confirmText: t('common.confirm'),
    cancelText: t('common.cancel'),
    success: (res) => {
      if (res.confirm) {
        userStore.logout()
      }
    },
  })
}
</script>

<style lang="scss" scoped>
.page {
  background-color: var(--color-bg-page);
}

.page-content {
  background-color: var(--color-bg-page);
}

// 导航栏操作按钮
.navbar-actions {
  display: flex;
  align-items: center;
  gap: 24rpx;
}

.navbar-action {
  width: 64rpx;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background-color: rgba(0, 0, 0, 0.05);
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

// 用户信息区
.user-section {
  position: relative;
  z-index: 1;
  padding: 32rpx;
  display: flex;
  align-items: center;
  gap: 24rpx;
}

.user-avatar {
  width: 120rpx;
  height: 120rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  overflow: hidden;
  box-shadow: 0 8rpx 24rpx rgba(0, 0, 0, 0.15);
  border: 4rpx solid rgba(255, 255, 255, 0.3);
}

.avatar-image {
  width: 100%;
  height: 100%;
  border-radius: 50%;
}

.avatar-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.3) 0%, rgba(255, 255, 255, 0.1) 100%);
}

.avatar-text {
  font-size: 48rpx;
  font-weight: 600;
  color: #ffffff;
}

.user-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.user-name {
  font-size: 40rpx;
  font-weight: 600;
  color: #ffffff;
  text-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.1);
}

.user-account {
  font-size: 26rpx;
  color: rgba(255, 255, 255, 0.85);
  text-shadow: 0 1rpx 4rpx rgba(0, 0, 0, 0.1);
}

// 内容区域
.content-area {
  position: relative;
  z-index: 2;
  padding: 0 24rpx;
  margin-top: -20rpx;
}

// 信息卡片
.section-card {
  margin-bottom: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  box-shadow: 0 4rpx 16rpx rgba(0, 0, 0, 0.04);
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

// 菜单卡片
.menu-card {
  background-color: var(--color-bg-card);
  border-radius: 24rpx;
  overflow: hidden;
  box-shadow: 0 4rpx 16rpx rgba(0, 0, 0, 0.04);
}

.menu-title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 32rpx 32rpx 16rpx;
}

.logout-section {
  margin-top: 32rpx;
  padding-bottom: 32rpx;
}
</style>
