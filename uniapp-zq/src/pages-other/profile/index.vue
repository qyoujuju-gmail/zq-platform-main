<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('profile.title')" show-back />

    <view class="page-content">
      <!-- 头像区域 -->
      <view class="avatar-section card" @click="handleChangeAvatar">
        <text class="section-label">{{ t('profile.avatar') }}</text>
        <view class="avatar-right">
          <view class="avatar-preview">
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
          <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
        </view>
      </view>

      <!-- 基本信息 -->
      <view class="info-section card">
        <view class="info-item" @click="handleEditField('name')">
          <text class="info-label">{{ t('profile.name') }}</text>
          <view class="info-right">
            <text class="info-value">{{ userProfile.name || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" @click="handleEditField('mobile')">
          <text class="info-label">{{ t('profile.mobile') }}</text>
          <view class="info-right">
            <text class="info-value">{{ formatMobile(userProfile.mobile) || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" @click="handleEditField('email')">
          <text class="info-label">{{ t('profile.email') }}</text>
          <view class="info-right">
            <text class="info-value">{{ userProfile.email || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" @click="handleEditGender">
          <text class="info-label">{{ t('profile.gender') }}</text>
          <view class="info-right">
            <text class="info-value">{{ genderText }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" @click="handleEditBirthday">
          <text class="info-label">{{ t('profile.birthday') }}</text>
          <view class="info-right">
            <text class="info-value">{{ userProfile.birthday || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" @click="handleEditField('city')">
          <text class="info-label">{{ t('profile.city') }}</text>
          <view class="info-right">
            <text class="info-value">{{ userProfile.city || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>

        <view class="info-item" :class="{ 'info-item--no-border': true }" @click="handleEditField('bio')">
          <text class="info-label">{{ t('profile.bio') }}</text>
          <view class="info-right">
            <text class="info-value info-value--ellipsis">{{ userProfile.bio || t('profile.notSet') }}</text>
            <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
          </view>
        </view>
      </view>

      <!-- 账号信息（只读） -->
      <view class="info-section card">
        <view class="info-item info-item--no-border">
          <text class="info-label">{{ t('profile.username') }}</text>
          <view class="info-right">
            <text class="info-value info-value--readonly">{{ userProfile.username || '--' }}</text>
          </view>
        </view>
      </view>
    </view>

    <!-- 编辑弹窗 -->
    <zq-popup v-model:show="showEditPopup" round>
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-cancel" @click="closeEditPopup">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ editTitle }}</text>
          <text class="popup-confirm" @click="confirmEdit">{{ t('common.confirm') }}</text>
        </view>
        <view class="popup-body">
          <textarea
            v-if="editField === 'bio'"
            v-model="editValue"
            class="edit-textarea"
            :placeholder="editPlaceholder"
            :maxlength="500"
          />
          <input
            v-else
            v-model="editValue"
            class="edit-input"
            :type="editInputType"
            :placeholder="editPlaceholder"
            :maxlength="editMaxLength"
          />
        </view>
      </view>
    </zq-popup>

    <!-- 性别选择 -->
    <zq-popup v-model:show="showGenderPopup" round>
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-cancel" @click="closeGenderPopup">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ t('profile.selectGender') }}</text>
          <text class="popup-confirm" @click="confirmGender">{{ t('common.confirm') }}</text>
        </view>
        <view class="popup-body">
          <view
            v-for="option in genderOptions"
            :key="option.value"
            class="picker-item"
            :class="{ 'picker-item--active': tempGender === option.value }"
            @click="tempGender = option.value"
          >
            <text>{{ option.label }}</text>
            <zq-icon v-if="tempGender === option.value" name="check" :size="20" color="var(--color-primary)" />
          </view>
        </view>
      </view>
    </zq-popup>

    <!-- 生日选择 -->
    <zq-popup v-model:show="showBirthdayPopup" round>
      <view class="popup-content">
        <view class="popup-header">
          <text class="popup-cancel" @click="closeBirthdayPopup">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ t('profile.selectBirthday') }}</text>
          <text class="popup-confirm" @click="confirmBirthday">{{ t('common.confirm') }}</text>
        </view>
        <view class="popup-body">
          <picker-view
            :value="birthdayPickerValue"
            class="birthday-picker"
            @change="handleBirthdayChange"
          >
            <picker-view-column>
              <view v-for="year in years" :key="year" class="picker-view-item">{{ year }}{{ t('profile.year') }}</view>
            </picker-view-column>
            <picker-view-column>
              <view v-for="month in months" :key="month" class="picker-view-item">{{ month }}{{ t('profile.month') }}</view>
            </picker-view-column>
            <picker-view-column>
              <view v-for="day in days" :key="day" class="picker-view-item">{{ day }}{{ t('profile.day') }}</view>
            </picker-view-column>
          </picker-view>
        </view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/stores/user'
import { useTheme } from '@/composables/useTheme'
import { useFileUrl } from '@/composables/useFileUrl'
import { useCachedImage } from '@/composables/useImageCache'
import { updateUserProfileApi } from '@/api/user'
import { chooseAndUploadImages } from '@/api/file'

const { t } = useI18n()
const userStore = useUserStore()
const { themeVars } = useTheme()

// 用户信息
const userProfile = reactive({
  username: '',
  name: '',
  email: '',
  mobile: '',
  avatar: '',
  gender: 0,
  birthday: '',
  city: '',
  address: '',
  bio: '',
})

// 头像相关
const avatarError = ref(false)
const avatarFileId = computed(() => userProfile.avatar || '')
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

const avatarFallbackText = computed(() => {
  const name = userProfile.name || userProfile.username || ''
  if (!name) return '?'
  return name.charAt(0).toUpperCase()
})

function handleAvatarError() {
  const handled = handleCacheError()
  if (!handled) {
    avatarError.value = true
  }
}

// 性别选项
const genderOptions = computed(() => [
  { label: t('profile.genderUnknown'), value: 0 },
  { label: t('profile.genderMale'), value: 1 },
  { label: t('profile.genderFemale'), value: 2 },
])

const genderText = computed(() => {
  const option = genderOptions.value.find((o) => o.value === userProfile.gender)
  return option ? option.label : t('profile.notSet')
})

// 编辑弹窗
const showEditPopup = ref(false)
const editField = ref('')
const editValue = ref('')
const editTitle = ref('')
const editPlaceholder = ref('')
const editInputType = ref('text')
const editMaxLength = ref(100)

// 性别选择弹窗
const showGenderPopup = ref(false)
const tempGender = ref(0)

// 生日选择弹窗
const showBirthdayPopup = ref(false)
const birthdayPickerValue = ref([0, 0, 0])
const tempBirthday = ref({ year: 2000, month: 1, day: 1 })

// 生成年月日数据
const currentYear = new Date().getFullYear()
const years = Array.from({ length: 100 }, (_, i) => currentYear - i)
const months = Array.from({ length: 12 }, (_, i) => i + 1)
const days = computed(() => {
  const year = tempBirthday.value.year
  const month = tempBirthday.value.month
  const daysInMonth = new Date(year, month, 0).getDate()
  return Array.from({ length: daysInMonth }, (_, i) => i + 1)
})

// 加载用户信息
function loadUserProfile() {
  const info = userStore.userInfo
  if (info) {
    Object.assign(userProfile, {
      username: info.username || '',
      name: info.name || '',
      email: info.email || '',
      mobile: info.mobile || '',
      avatar: info.avatar || '',
      gender: info.gender ?? 0,
      birthday: info.birthday || '',
      city: info.city || '',
      address: info.address || '',
      bio: info.bio || '',
    })
  }
}

// 格式化手机号（中间4位用*代替）
function formatMobile(mobile) {
  if (!mobile || mobile.length !== 11) return mobile
  return mobile.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2')
}

// 更换头像
async function handleChangeAvatar() {
  try {
    const results = await chooseAndUploadImages({
      count: 1,
      source: 'avatar',
    })
    if (results && results.length > 0) {
      const fileId = results[0].id
      userProfile.avatar = fileId
      avatarError.value = false
      await saveProfile({ avatar: fileId })
    }
  } catch (error) {
    console.error('上传头像失败:', error)
    uni.showToast({ title: t('profile.uploadAvatarFailed'), icon: 'none' })
  }
}

// 编辑字段
function handleEditField(field) {
  editField.value = field
  editValue.value = userProfile[field] || ''

  const fieldConfig = {
    name: { title: t('profile.name'), placeholder: t('profile.namePlaceholder'), type: 'text', maxLength: 64 },
    mobile: { title: t('profile.mobile'), placeholder: t('profile.mobilePlaceholder'), type: 'number', maxLength: 11 },
    email: { title: t('profile.email'), placeholder: t('profile.emailPlaceholder'), type: 'text', maxLength: 255 },
    city: { title: t('profile.city'), placeholder: t('profile.cityPlaceholder'), type: 'text', maxLength: 100 },
    bio: { title: t('profile.bio'), placeholder: t('profile.bioPlaceholder'), type: 'text', maxLength: 500 },
  }

  const config = fieldConfig[field] || {}
  editTitle.value = config.title || ''
  editPlaceholder.value = config.placeholder || ''
  editInputType.value = config.type || 'text'
  editMaxLength.value = config.maxLength || 100

  showEditPopup.value = true
}

function closeEditPopup() {
  showEditPopup.value = false
}

async function confirmEdit() {
  const field = editField.value
  const value = editValue.value.trim()

  // 验证
  if (field === 'mobile' && value && !/^1[3-9]\d{9}$/.test(value)) {
    uni.showToast({ title: t('profile.mobileFormatError'), icon: 'none' })
    return
  }
  if (field === 'email' && value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
    uni.showToast({ title: t('profile.emailFormatError'), icon: 'none' })
    return
  }

  userProfile[field] = value
  closeEditPopup()
  await saveProfile({ [field]: value })
}

// 编辑性别
function handleEditGender() {
  tempGender.value = userProfile.gender
  showGenderPopup.value = true
}

function closeGenderPopup() {
  showGenderPopup.value = false
}

async function confirmGender() {
  userProfile.gender = tempGender.value
  closeGenderPopup()
  await saveProfile({ gender: tempGender.value })
}

// 编辑生日
function handleEditBirthday() {
  if (userProfile.birthday) {
    const [year, month, day] = userProfile.birthday.split('-').map(Number)
    tempBirthday.value = { year, month, day }
    birthdayPickerValue.value = [
      years.indexOf(year),
      month - 1,
      day - 1,
    ]
  } else {
    const now = new Date()
    tempBirthday.value = { year: 2000, month: 1, day: 1 }
    birthdayPickerValue.value = [years.indexOf(2000), 0, 0]
  }
  showBirthdayPopup.value = true
}

function closeBirthdayPopup() {
  showBirthdayPopup.value = false
}

function handleBirthdayChange(e) {
  const [yearIdx, monthIdx, dayIdx] = e.detail.value
  tempBirthday.value = {
    year: years[yearIdx],
    month: months[monthIdx],
    day: days.value[dayIdx] || 1,
  }
}

async function confirmBirthday() {
  const { year, month, day } = tempBirthday.value
  const birthday = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
  userProfile.birthday = birthday
  closeBirthdayPopup()
  await saveProfile({ birthday })
}

// 保存用户信息
async function saveProfile(data) {
  try {
    uni.showLoading({ title: t('common.saving'), mask: true })
    // 接口返回更新后的完整用户信息，直接用它更新本地缓存
    const updatedUser = await updateUserProfileApi(data)
    // 用返回值更新 store，无需再请求一次接口
    userStore.updateUserInfo(updatedUser)
    uni.hideLoading()
    uni.showToast({ title: t('profile.saveSuccess'), icon: 'success' })
  } catch (error) {
    uni.hideLoading()
    console.error('保存失败:', error)
    uni.showToast({ title: t('profile.saveFailed'), icon: 'none' })
    // 回滚本地数据
    loadUserProfile()
  }
}

onMounted(() => {
  loadUserProfile()
})
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
}

.card {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  margin-bottom: 24rpx;
  overflow: hidden;
}

// 头像区域
.avatar-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
}

.section-label {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.avatar-right {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.avatar-preview {
  width: 100rpx;
  height: 100rpx;
  border-radius: 50%;
  overflow: hidden;
  background-color: var(--color-bg-input);
}

.avatar-image {
  width: 100%;
  height: 100%;
}

.avatar-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--color-primary) 0%, #60a5fa 100%);
}

.avatar-text {
  font-size: 40rpx;
  font-weight: 600;
  color: #ffffff;
}

// 信息列表
.info-section {
  padding: 0 32rpx;
}

.info-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 0;
  border-bottom: 1rpx solid var(--color-divider);
}

.info-item--no-border {
  border-bottom: none;
}

.info-label {
  font-size: 28rpx;
  color: var(--color-text-primary);
  flex-shrink: 0;
}

.info-right {
  display: flex;
  align-items: center;
  gap: 8rpx;
  flex: 1;
  justify-content: flex-end;
  min-width: 0;
}

.info-value {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  text-align: right;
}

.info-value--ellipsis {
  max-width: 300rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.info-value--readonly {
  color: var(--color-text-placeholder);
}

// 弹窗通用样式
.popup-content {
  padding-bottom: env(safe-area-inset-bottom);
}

.popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.popup-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
}

.popup-body {
  padding: 32rpx;
}

.edit-input {
  width: 100%;
  height: 88rpx;
  padding: 0 24rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
  background-color: var(--color-bg-input);
  border-radius: 12rpx;
  border: none;
}

.edit-textarea {
  width: 100%;
  height: 240rpx;
  padding: 24rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
  background-color: var(--color-bg-input);
  border-radius: 12rpx;
  border: none;
}

.picker-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 32rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.picker-item--active {
  color: var(--color-primary);
}

// 生日选择器
.birthday-picker {
  height: 400rpx;
}

.picker-view-item {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
  color: var(--color-text-primary);
}
</style>
