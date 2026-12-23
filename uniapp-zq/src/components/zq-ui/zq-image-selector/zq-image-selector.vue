<template>
  <view class="zq-image-selector" :class="{ 'zq-image-selector--border': border }">
    <view v-if="label" class="zq-image-selector__label">
      <text v-if="required" class="zq-image-selector__required">*</text>
      <text>{{ label }}</text>
    </view>
    <view class="zq-image-selector__content">
      <!-- 已选图片列表 -->
      <view class="zq-image-selector__list">
        <!-- 已上传完成的图片 -->
        <view
          v-for="(img, index) in displayImages"
          :key="img.key"
          class="zq-image-selector__item"
        >
          <image
            class="zq-image-selector__image"
            :src="img.url"
            mode="aspectFill"
            @click="handlePreview(index)"
          />
          <!-- 上传进度遮罩 -->
          <view v-if="img.uploading" class="zq-image-selector__progress">
            <view class="zq-image-selector__progress-bar" :style="{ width: img.progress + '%' }" />
            <text class="zq-image-selector__progress-text">{{ img.progress }}%</text>
          </view>
          <!-- 上传失败 -->
          <view v-if="img.error" class="zq-image-selector__error-mask" @click.stop="handleRetry(index)">
            <zq-icon name="refresh-cw" :size="24" color="#fff" />
            <text class="zq-image-selector__error-text">{{ t('form.uploadFailed') }}</text>
          </view>
          <!-- 删除按钮 -->
          <view
            v-if="!disabled && !readonly && !img.uploading"
            class="zq-image-selector__delete"
            @click.stop="handleDelete(index)"
          >
            <zq-icon name="x" :size="12" color="#fff" />
          </view>
        </view>
        <!-- 添加按钮 -->
        <view
          v-if="canAdd && !disabled && !readonly"
          class="zq-image-selector__add"
          @click="handleChoose"
        >
          <zq-icon name="plus" :size="24" color="var(--color-text-placeholder)" />
          <text class="zq-image-selector__add-text">{{ t('form.selectImage') }}</text>
        </view>
      </view>
    </view>
    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-image-selector__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { getFileUrl } from '@/composables/useFileUrl'
import { uploadFile } from '@/api/file'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [String, Array],
    default: ''
  },
  label: {
    type: String,
    default: ''
  },
  placeholder: {
    type: String,
    default: ''
  },
  multiple: {
    type: Boolean,
    default: false
  },
  maxCount: {
    type: Number,
    default: 9
  },
  maxSize: {
    type: Number,
    default: 10 // MB
  },
  disabled: {
    type: Boolean,
    default: false
  },
  readonly: {
    type: Boolean,
    default: false
  },
  required: {
    type: Boolean,
    default: false
  },
  error: {
    type: Boolean,
    default: false
  },
  errorMessage: {
    type: String,
    default: ''
  },
  border: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

// 内部图片列表（包含上传中的图片）
const internalImages = ref([])

// 已上传完成的文件ID列表
const uploadedIds = computed(() => {
  return internalImages.value
    .filter(img => img.fileId && !img.uploading && !img.error)
    .map(img => img.fileId)
})

// 显示的图片列表
const displayImages = computed(() => internalImages.value)

// 是否可以继续添加
const canAdd = computed(() => {
  const totalCount = internalImages.value.length
  if (!props.multiple) return totalCount === 0
  return totalCount < props.maxCount
})

// 解析 modelValue 为文件ID数组
function parseModelValue(val) {
  if (!val) return []
  if (Array.isArray(val)) return val.filter(Boolean)
  if (typeof val === 'string') {
    return val.split(',').filter(Boolean)
  }
  return []
}

// 初始化/同步 modelValue
async function syncFromModelValue() {
  const ids = parseModelValue(props.modelValue)
  
  // 保留正在上传的图片
  const uploadingImages = internalImages.value.filter(img => img.uploading)
  
  // 为已有的文件ID创建图片对象
  const existingImages = []
  for (const fileId of ids) {
    // 检查是否已存在
    const existing = internalImages.value.find(img => img.fileId === fileId)
    if (existing) {
      existingImages.push(existing)
    } else {
      // 新的文件ID，获取URL
      const url = await getFileUrl(fileId)
      existingImages.push({
        key: fileId,
        fileId,
        url: url || '',
        uploading: false,
        progress: 100,
        error: false
      })
    }
  }
  
  internalImages.value = [...existingImages, ...uploadingImages]
}

// 选择图片
function handleChoose() {
  if (props.disabled || props.readonly) return
  
  const remainCount = props.multiple ? (props.maxCount - internalImages.value.length) : 1
  if (remainCount <= 0) return
  
  uni.chooseImage({
    count: remainCount,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: (res) => {
      const maxBytes = props.maxSize * 1024 * 1024
      const validFiles = res.tempFiles.filter(file => {
        if (file.size > maxBytes) {
          uni.showToast({
            title: t('form.fileTooLarge', { size: props.maxSize }),
            icon: 'none'
          })
          return false
        }
        return true
      })
      
      if (validFiles.length === 0) return
      
      // 立即添加到列表并显示
      for (const file of validFiles) {
        const tempKey = `temp_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
        internalImages.value.push({
          key: tempKey,
          fileId: null,
          url: file.path,
          tempPath: file.path,
          uploading: true,
          progress: 0,
          error: false
        })
        
        // 开始上传
        uploadSingleImage(tempKey, file.path)
      }
    }
  })
}

// 上传单个图片
async function uploadSingleImage(tempKey, filePath) {
  const imgIndex = internalImages.value.findIndex(img => img.key === tempKey)
  if (imgIndex === -1) return
  
  try {
    const result = await uploadFile(filePath, {
      source: 'form',
      onProgress: (progressInfo) => {
        const idx = internalImages.value.findIndex(img => img.key === tempKey)
        if (idx !== -1) {
          internalImages.value[idx].progress = progressInfo.progress
        }
      }
    })
    
    if (result?.id) {
      const idx = internalImages.value.findIndex(img => img.key === tempKey)
      if (idx !== -1) {
        // 获取文件URL
        const url = await getFileUrl(result.id)
        internalImages.value[idx] = {
          ...internalImages.value[idx],
          key: result.id,
          fileId: result.id,
          url: url || internalImages.value[idx].url,
          uploading: false,
          progress: 100,
          error: false
        }
        
        // 更新 modelValue
        emitValue()
      }
    } else {
      throw new Error('上传失败')
    }
  } catch (e) {
    console.error('上传图片失败:', e)
    const idx = internalImages.value.findIndex(img => img.key === tempKey)
    if (idx !== -1) {
      internalImages.value[idx].uploading = false
      internalImages.value[idx].error = true
    }
  }
}

// 重试上传
function handleRetry(index) {
  const img = internalImages.value[index]
  if (!img || !img.tempPath) return
  
  img.uploading = true
  img.progress = 0
  img.error = false
  
  uploadSingleImage(img.key, img.tempPath)
}

// 发送值更新
function emitValue() {
  const ids = uploadedIds.value
  let newValue
  if (props.multiple) {
    newValue = ids
  } else {
    newValue = ids[0] || ''
  }
  emit('update:modelValue', newValue)
  emit('change', newValue)
}

// 预览图片
function handlePreview(index) {
  const urls = internalImages.value
    .filter(img => !img.error)
    .map(img => img.url)
  
  if (urls.length === 0) return
  
  const currentUrl = internalImages.value[index]?.url
  const currentIndex = urls.indexOf(currentUrl)
  
  uni.previewImage({
    urls,
    current: currentIndex >= 0 ? currentIndex : 0
  })
}

// 删除图片
function handleDelete(index) {
  internalImages.value.splice(index, 1)
  emitValue()
}

// 监听 modelValue 变化
watch(() => props.modelValue, () => {
  syncFromModelValue()
}, { deep: true })

// 初始化
onMounted(() => {
  syncFromModelValue()
})
</script>

<style lang="scss" scoped>
.zq-image-selector {
  background-color: var(--color-bg-card);
  padding: 24rpx 32rpx;
  position: relative;
}

.zq-image-selector--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-image-selector__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-image-selector__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.zq-image-selector__content {
  width: 100%;
}

.zq-image-selector__list {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}

.zq-image-selector__item {
  position: relative;
  width: 160rpx;
  height: 160rpx;
  border-radius: 8rpx;
  overflow: hidden;
}

.zq-image-selector__image {
  width: 100%;
  height: 100%;
}

.zq-image-selector__delete {
  position: absolute;
  top: 0;
  right: 0;
  width: 36rpx;
  height: 36rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: rgba(0, 0, 0, 0.5);
  border-radius: 0 0 0 8rpx;
}

.zq-image-selector__add {
  width: 160rpx;
  height: 160rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-page);
  border: 2rpx dashed var(--color-border);
  border-radius: 8rpx;
}

.zq-image-selector__add-text {
  margin-top: 8rpx;
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.zq-image-selector__error {
  margin-top: 8rpx;
  font-size: 24rpx;
  color: var(--color-error);
}

.zq-image-selector__progress {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: rgba(0, 0, 0, 0.5);
}

.zq-image-selector__progress-bar {
  position: absolute;
  bottom: 0;
  left: 0;
  height: 6rpx;
  background-color: var(--color-primary);
  transition: width 0.2s ease;
}

.zq-image-selector__progress-text {
  font-size: 24rpx;
  color: #fff;
  font-weight: 500;
}

.zq-image-selector__error-mask {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background-color: rgba(0, 0, 0, 0.6);
}

.zq-image-selector__error-text {
  margin-top: 8rpx;
  font-size: 20rpx;
  color: #fff;
}
</style>
