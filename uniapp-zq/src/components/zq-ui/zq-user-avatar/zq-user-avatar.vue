<template>
  <view class="zq-user-avatar-wrapper" :class="{ 'zq-user-avatar-wrapper--with-name': showName }" @click="handleClick">
    <view class="zq-user-avatar" :style="containerStyle">
      <!-- 有头像图片 -->
      <image 
        v-if="avatarUrl" 
        class="zq-user-avatar__image" 
        :src="avatarUrl" 
        mode="aspectFill"
        @error="handleImageError"
      />
      <!-- 无头像，显示渐变背景 + 首字母 -->
      <view v-else class="zq-user-avatar__fallback" :style="fallbackStyle">
        <text class="zq-user-avatar__text" :style="textStyle">{{ initials }}</text>
      </view>
    </view>
    <!-- 显示用户名 -->
    <text v-if="showName" class="zq-user-avatar__name">{{ effectiveName }}</text>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { getUserDetailApi } from '@/api/user'
import { useFileUrl } from '@/composables/useFileUrl'
import { useCachedImage } from '@/composables/useImageCache'

const props = defineProps({
  userId: { type: String, default: '' },
  user: { type: Object, default: null },
  name: { type: String, default: '' },
  avatar: { type: String, default: '' },
  size: { type: [Number, String], default: 80 },
  fontSize: { type: [Number, String], default: 28 },
  autoLoad: { type: Boolean, default: false },
  clickable: { type: Boolean, default: true },
  showName: { type: Boolean, default: false },
})

const emit = defineEmits(['click', 'error', 'loaded'])

const userDetail = ref(null)
const loading = ref(false)
const hasLoaded = ref(false)
const imageError = ref(false)

const effectiveUserId = computed(() => props.userId || props.user?.id)

const effectiveName = computed(() => {
  return props.name || props.user?.name || props.user?.nickname || props.user?.realName || userDetail.value?.name || userDetail.value?.nickname || userDetail.value?.realName || ''
})

const effectiveAvatarFileId = computed(() => {
  if (imageError.value) return ''
  return props.avatar || props.user?.avatar || userDetail.value?.avatar || ''
})

const { url: remoteAvatarUrl } = useFileUrl(() => effectiveAvatarFileId.value)

const { 
  imageUrl: cachedAvatarUrl, 
  handleError: handleCacheError,
  usingCache
} = useCachedImage(
  () => effectiveAvatarFileId.value,
  () => remoteAvatarUrl.value,
  { immediate: true }
)

const avatarUrl = computed(() => cachedAvatarUrl.value)

const sizeValue = computed(() => {
  const s = props.size
  if (typeof s === 'number') return s
  if (typeof s === 'string') {
    const num = parseInt(s, 10)
    if (!isNaN(num)) return num
  }
  return 80
})

const fontSizeValue = computed(() => {
  const s = props.fontSize
  if (typeof s === 'number') return s
  if (typeof s === 'string') {
    const num = parseInt(s, 10)
    if (!isNaN(num)) return num
  }
  return Math.round(sizeValue.value * 0.35)
})

const initials = computed(() => {
  const name = effectiveName.value
  if (!name) return '?'
  const trimmed = name.trim()
  if (!trimmed) return '?'
  
  const isChinese = /[\u4e00-\u9fa5]/.test(trimmed)
  if (isChinese) {
    return trimmed.slice(-2)
  }
  
  const words = trimmed.split(/\s+/).filter(Boolean)
  if (words.length >= 2) {
    return (words[0][0] + words[words.length - 1][0]).toUpperCase()
  }
  return trimmed.slice(0, 2).toUpperCase()
})

// 动态计算字体大小，确保2个字符能完整显示
const dynamicFontSize = computed(() => {
  // 字体大小约为容器宽度的 40%，确保2个字符能放下
  return Math.round(sizeValue.value * 0.4)
})

const containerStyle = computed(() => ({
  width: `${sizeValue.value}rpx`,
  height: `${sizeValue.value}rpx`,
}))

const fallbackStyle = computed(() => ({
  backgroundColor: 'var(--color-primary-bg)',
}))

const textStyle = computed(() => ({
  fontSize: `${dynamicFontSize.value}rpx`,
}))

async function loadUserDetail() {
  if (hasLoaded.value || !effectiveUserId.value) return
  
  loading.value = true
  try {
    const res = await getUserDetailApi(effectiveUserId.value)
    if (res) {
      userDetail.value = res
      hasLoaded.value = true
      emit('loaded', res)
    }
  } catch (error) {
    console.error('Failed to load user detail:', error)
  } finally {
    loading.value = false
  }
}

function handleImageError(e) {
  // 使用 useCachedImage 的错误处理
  const handled = handleCacheError()
  if (handled) {
    // 缓存失败已处理，已回退到远程 URL
    return
  }
  
  // 远程 URL 也加载失败，显示 fallback
  imageError.value = true
  emit('error', e)
}

function handleClick(e) {
  emit('click', e)
  
  if (props.clickable && effectiveUserId.value) {
    uni.navigateTo({
      url: `/pages-other/user/detail?id=${effectiveUserId.value}`
    })
  }
}

watch(() => props.userId, (newId, oldId) => {
  if (props.autoLoad && newId && newId !== oldId) {
    hasLoaded.value = false
    userDetail.value = null
    imageError.value = false
    loadUserDetail()
  }
})

watch(() => effectiveAvatarFileId.value, () => {
  imageError.value = false
})

onMounted(() => {
  if (props.autoLoad && props.userId && !props.user) {
    loadUserDetail()
  }
})
</script>

<style lang="scss" scoped>
.zq-user-avatar-wrapper {
  display: inline-flex;
  align-items: center;
  gap: 12rpx;

  &--with-name {
    cursor: pointer;
  }
}

.zq-user-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
  border-radius: 50%;
}

.zq-user-avatar__name {
  font-size: 28rpx;
  color: var(--color-text-primary);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-user-avatar__image {
  width: 100%;
  height: 100%;
  border-radius: 50%;
}

.zq-user-avatar__fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.zq-user-avatar__text {
  color: var(--color-primary);
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  transform: scale(0.75);
}
</style>
