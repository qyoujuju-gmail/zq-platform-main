<template>
  <view class="zq-image" :style="containerStyle">
    <!-- 加载中 -->
    <view v-if="loading && showLoading" class="zq-image__loading">
      <zq-loading :size="loadingSize" />
    </view>
    
    <!-- 图片 -->
    <image 
      v-if="displayUrl && !hasError"
      class="zq-image__img"
      :src="displayUrl"
      :mode="mode"
      :lazy-load="lazyLoad"
      :webp="webp"
      @load="handleLoad"
      @error="handleError"
    />
    
    <!-- 错误/空状态 -->
    <view v-if="hasError || (!displayUrl && !loading)" class="zq-image__fallback" :style="fallbackStyle">
      <slot name="error">
        <zq-icon v-if="errorIcon" :name="errorIcon" :size="errorIconSize" color="var(--color-text-placeholder)" />
        <text v-else-if="errorText" class="zq-image__error-text">{{ errorText }}</text>
      </slot>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useFileUrl } from '@/composables/useFileUrl'
import { useCachedImage } from '@/composables/useImageCache'

const props = defineProps({
  src: { type: String, default: '' },
  fileId: { type: String, default: '' },
  width: { type: [Number, String], default: '' },
  height: { type: [Number, String], default: '' },
  mode: { type: String, default: 'aspectFill' },
  lazyLoad: { type: Boolean, default: true },
  webp: { type: Boolean, default: true },
  showLoading: { type: Boolean, default: true },
  loadingSize: { type: Number, default: 40 },
  enableCache: { type: Boolean, default: true },
  errorIcon: { type: String, default: 'image-off' },
  errorIconSize: { type: Number, default: 48 },
  errorText: { type: String, default: '' },
  radius: { type: [Number, String], default: 0 },
  fallbackBg: { type: String, default: 'var(--color-bg-secondary)' },
})

const emit = defineEmits(['load', 'error'])

const hasError = ref(false)
const isLoaded = ref(false)

const effectiveFileId = computed(() => props.fileId || '')

const { url: remoteUrl } = useFileUrl(() => effectiveFileId.value, { immediate: !!effectiveFileId.value })

const { 
  imageUrl: cachedUrl, 
  loading: cacheLoading, 
  handleError: handleCacheError 
} = useCachedImage(
  () => effectiveFileId.value,
  () => remoteUrl.value,
  { immediate: false }
)

const displayUrl = computed(() => {
  if (props.src) {
    return props.src
  }
  
  if (props.fileId && props.enableCache) {
    return cachedUrl.value
  }
  
  if (props.fileId) {
    return remoteUrl.value
  }
  
  return ''
})

const loading = computed(() => {
  if (props.src) return false
  if (props.fileId && props.enableCache) return cacheLoading.value
  return false
})

const containerStyle = computed(() => {
  const style = {}
  
  if (props.width) {
    style.width = typeof props.width === 'number' ? `${props.width}rpx` : props.width
  }
  if (props.height) {
    style.height = typeof props.height === 'number' ? `${props.height}rpx` : props.height
  }
  if (props.radius) {
    style.borderRadius = typeof props.radius === 'number' ? `${props.radius}rpx` : props.radius
  }
  
  return style
})

const fallbackStyle = computed(() => ({
  backgroundColor: props.fallbackBg
}))

watch(() => props.fileId, (newId) => {
  if (newId) {
    hasError.value = false
    isLoaded.value = false
  }
})

watch(() => props.src, (newSrc) => {
  if (newSrc) {
    hasError.value = false
    isLoaded.value = false
  }
})

function handleLoad(e) {
  isLoaded.value = true
  hasError.value = false
  emit('load', e)
}

function handleError(e) {
  if (props.fileId && props.enableCache) {
    const handled = handleCacheError()
    if (handled) {
      return
    }
  }
  
  hasError.value = true
  emit('error', e)
}

onMounted(() => {
  if (effectiveFileId.value && props.enableCache) {
    useCachedImage(
      () => effectiveFileId.value,
      () => remoteUrl.value,
      { immediate: true }
    )
  }
})
</script>

<style lang="scss" scoped>
.zq-image {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background-color: var(--color-bg-secondary);
}

.zq-image__img {
  width: 100%;
  height: 100%;
}

.zq-image__loading {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-secondary);
}

.zq-image__fallback {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  gap: 8rpx;
}

.zq-image__error-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}
</style>
