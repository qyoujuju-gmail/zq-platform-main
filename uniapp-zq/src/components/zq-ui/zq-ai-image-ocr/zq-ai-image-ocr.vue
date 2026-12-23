<template>
  <view class="zq-ai-ocr">
    <!-- 上传区域 -->
    <view
      class="zq-ai-ocr__upload"
      :class="{
        'zq-ai-ocr__upload--has-file': hasFile,
        'zq-ai-ocr__upload--disabled': disabled || readonly,
        'zq-ai-ocr__upload--loading': isUploading || isRecognizing,
      }"
      @click="handleAreaClick"
    >
      <!-- 空状态 -->
      <template v-if="!hasFile && !isUploading && !isRecognizing">
        <view class="zq-ai-ocr__placeholder">
          <view class="zq-ai-ocr__icon-wrap">
            <zq-icon name="zap" :size="20" color="var(--color-warning)" class="zq-ai-ocr__sparkle" />
            <zq-icon name="image" :size="40" color="var(--color-primary)" />
          </view>
          <text class="zq-ai-ocr__placeholder-text">{{ placeholder || t('form.aiOcr.uploadPlaceholder') }}</text>
          <view class="zq-ai-ocr__tags">
            <view class="zq-ai-ocr__tag zq-ai-ocr__tag--primary">
              <text>{{ templateTypeLabel }}</text>
            </view>
            <view class="zq-ai-ocr__tag zq-ai-ocr__tag--info">
              <text>{{ acceptedFileTypesLabel }}</text>
            </view>
          </view>
        </view>
      </template>

      <!-- 上传中 -->
      <template v-else-if="isUploading">
        <view class="zq-ai-ocr__loading">
          <zq-progress :percentage="uploadProgress" :show-pivot="true" class="zq-ai-ocr__progress" />
          <text class="zq-ai-ocr__loading-text">{{ t('form.aiOcr.uploading') }}</text>
        </view>
      </template>

      <!-- 识别中 -->
      <template v-else-if="isRecognizing">
        <view class="zq-ai-ocr__loading">
          <view class="zq-ai-ocr__recognizing-icon">
            <zq-icon name="zap" :size="36" color="var(--color-primary)" />
          </view>
          <text class="zq-ai-ocr__loading-text">{{ t('form.aiOcr.recognizing') }}</text>
        </view>
      </template>

      <!-- 已上传文件 -->
      <template v-else-if="hasFile">
        <view class="zq-ai-ocr__preview">
          <!-- 图片预览 -->
          <image
            v-if="isImageFile"
            class="zq-ai-ocr__preview-img"
            :src="currentFileUrl"
            mode="aspectFit"
            @click.stop="handlePreview"
          />
          <!-- 非图片文件：显示对应类型图标 -->
          <view v-else class="zq-ai-ocr__file-icon" @click.stop="handlePreview">
            <view class="zq-ai-ocr__file-icon-wrap" :class="`zq-ai-ocr__file-icon-wrap--${fileTypeClass}`">
              <zq-icon :name="fileIconName" :size="40" color="#fff" />
            </view>
            <text class="zq-ai-ocr__file-name">{{ currentFileName || t('form.aiOcr.fileUploaded') }}</text>
            <text class="zq-ai-ocr__file-ext">{{ fileExtLabel }}</text>
            <view class="zq-ai-ocr__file-preview-hint">
              <zq-icon name="eye" :size="14" color="var(--color-text-placeholder)" />
              <text class="zq-ai-ocr__file-preview-hint-text">{{ t('form.aiOcr.tapToPreview') }}</text>
            </view>
          </view>

          <!-- AI 标识 -->
          <view v-if="aiOcrConfig && aiOcrConfig.enabled" class="zq-ai-ocr__ai-badge">
            <zq-icon name="zap" :size="12" color="#fff" />
            <text class="zq-ai-ocr__ai-badge-text">AI</text>
          </view>
        </view>

        <!-- 操作按钮行 -->
        <view v-if="!disabled && !readonly" class="zq-ai-ocr__actions">
          <view
            class="zq-ai-ocr__action-btn"
            @click.stop="chooseFile"
          >
            <zq-icon name="upload" :size="16" color="var(--color-primary)" />
            <text class="zq-ai-ocr__action-text">{{ t('form.aiOcr.reUpload') }}</text>
          </view>
          <view
            v-if="aiOcrConfig && aiOcrConfig.enabled"
            class="zq-ai-ocr__action-btn"
            @click.stop="handleReRecognize"
          >
            <zq-icon name="zap" :size="16" color="var(--color-primary)" />
            <text class="zq-ai-ocr__action-text">{{ t('form.aiOcr.reRecognize') }}</text>
          </view>
          <view class="zq-ai-ocr__action-btn zq-ai-ocr__action-btn--danger" @click.stop="handleDelete">
            <zq-icon name="trash-2" :size="16" color="var(--color-error)" />
            <text class="zq-ai-ocr__action-text zq-ai-ocr__action-text--danger">{{ t('form.aiOcr.deleteFile') }}</text>
          </view>
        </view>
      </template>
    </view>

  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { uploadFile, uploadFileH5, getFileUrlWithTokenApi } from '../../../api/file'
import { post, get } from '../../../utils/request'
import { config } from '../../../utils/config'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [String, Array],
    default: null,
  },
  placeholder: {
    type: String,
    default: '',
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  readonly: {
    type: Boolean,
    default: false,
  },
  maxSize: {
    type: Number,
    default: 10,
  },
  aiOcrConfig: {
    type: Object,
    default: null,
  },
  formData: {
    type: Object,
    default: () => ({}),
  },
  border: {
    type: Boolean,
    default: true,
  },
  label: {
    type: String,
    default: '',
  },
  required: {
    type: Boolean,
    default: false,
  },
  error: {
    type: Boolean,
    default: false,
  },
  errorMessage: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['update:modelValue', 'change', 'ocr-success', 'fill-fields'])

// 状态
const isUploading = ref(false)
const isRecognizing = ref(false)
const uploadProgress = ref(0)
const currentFileId = ref('')
const currentFileUrl = ref('')
const currentFileMimeType = ref('')
const currentFileName = ref('')
const ocrResult = ref(null)

// 文件类型映射（参考 web 端）
const FILE_TYPE_ACCEPT_MAP = {
  image: ['image/*'],
  text: ['.txt', '.md', '.log', '.py', '.js', '.ts', '.jsx', '.tsx', '.vue', '.html', '.css', '.json', '.yaml', '.yml', '.xml', '.csv'],
  pdf: ['.pdf', 'application/pdf'],
  word: ['.doc', '.docx', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
  excel: ['.xls', '.xlsx', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
}

const hasFile = computed(() => !!currentFileId.value)

const isImageFile = computed(() => {
  if (currentFileMimeType.value) return currentFileMimeType.value.startsWith('image/')
  return /\.(jpg|jpeg|png|gif|bmp|webp)$/i.test(currentFileName.value || currentFileUrl.value)
})

const isPdfFile = computed(() => {
  if (currentFileMimeType.value) return currentFileMimeType.value === 'application/pdf'
  return /\.pdf$/i.test(currentFileName.value)
})

const fileTypeClass = computed(() => {
  if (isPdfFile.value) return 'pdf'
  const mime = currentFileMimeType.value
  const name = currentFileName.value
  if (mime.includes('word') || /\.docx?$/i.test(name)) return 'word'
  if (mime.includes('excel') || mime.includes('spreadsheet') || /\.xlsx?$/i.test(name)) return 'excel'
  if (mime.startsWith('text/') || /\.(txt|md|csv|log)$/i.test(name)) return 'text'
  return 'file'
})

const fileIconName = computed(() => {
  const map = { pdf: 'file-text', word: 'file-text', excel: 'table', text: 'file-text', file: 'file' }
  return map[fileTypeClass.value] || 'file'
})

const fileExtLabel = computed(() => {
  const map = { pdf: 'PDF', word: 'Word', excel: 'Excel', text: 'TXT', file: 'FILE' }
  return map[fileTypeClass.value] || ''
})

const templateTypeLabel = computed(() => {
  const labels = {
    custom: t('form.aiOcr.uploadPlaceholder'),
    id_card: 'ID Card',
    business_license: 'Business License',
    invoice: 'Invoice',
    receipt: 'Receipt',
    contract: 'Contract',
  }
  return labels[props.aiOcrConfig?.templateType || 'custom'] || labels.custom
})

const acceptedFileTypesLabel = computed(() => {
  const types = props.aiOcrConfig?.acceptFileTypes || ['image']
  if (types.includes('all')) return t('form.selectFile')
  const labels = { image: t('form.selectImage'), text: 'Text', pdf: 'PDF', word: 'Word', excel: 'Excel' }
  return types.map((type) => labels[type] || type).join(', ')
})

// 监听 modelValue 变化，回显文件
watch(
  () => props.modelValue,
  async (val) => {
    const id = Array.isArray(val) ? val[0] : val
    if (!id || typeof id !== 'string') {
      if (id && typeof id === 'object') {
        console.warn('[zq-ai-image-ocr] modelValue is object, skipping:', JSON.stringify(id))
      }
      if (!id) {
        currentFileId.value = ''
        currentFileUrl.value = ''
        currentFileMimeType.value = ''
      }
      return
    }
    if (id !== currentFileId.value) {
      currentFileId.value = id
      // 获取带临时令牌的 URL 和文件信息
      try {
        const [urlRes, info] = await Promise.all([
          getFileUrlWithTokenApi(id),
          get(`/api/core/file_manager/${id}`),
        ])
        currentFileUrl.value = urlRes?.url ? `${config.BASE_URL}${urlRes.url}` : ''
        currentFileMimeType.value = info?.mime_type || ''
        currentFileName.value = info?.name || ''
      } catch (e) {
        // ignore
      }
    }
  },
  { immediate: true },
)

// 点击上传区域
function handleAreaClick() {
  if (props.disabled || props.readonly || hasFile.value) return
  chooseFile()
}

// 根据 acceptFileTypes 生成 H5 input accept 字符串
function buildH5Accept(acceptTypes) {
  if (!acceptTypes || acceptTypes.includes('all')) return '*/*'
  const accepts = []
  acceptTypes.forEach((type) => {
    if (FILE_TYPE_ACCEPT_MAP[type]) {
      accepts.push(...FILE_TYPE_ACCEPT_MAP[type])
    }
  })
  return accepts.join(',') || 'image/*'
}

// 验证文件类型（参考 web 端）
function validateFileType(fileName, mimeType, acceptTypes) {
  if (!acceptTypes || acceptTypes.includes('all')) return true
  const lowerName = (fileName || '').toLowerCase()
  const lowerMime = (mimeType || '').toLowerCase()
  for (const type of acceptTypes) {
    const accepts = FILE_TYPE_ACCEPT_MAP[type] || []
    for (const accept of accepts) {
      if (accept.startsWith('.')) {
        if (lowerName.endsWith(accept)) return true
      } else if (accept.endsWith('/*')) {
        const prefix = accept.replace('/*', '')
        if (lowerMime.startsWith(prefix)) return true
      } else {
        if (lowerMime === accept) return true
      }
    }
  }
  return false
}

// 选择文件
function chooseFile() {
  const acceptTypes = props.aiOcrConfig?.acceptFileTypes || ['image']
  const hasImage = acceptTypes.includes('image') || acceptTypes.includes('all')
  const hasNonImage = acceptTypes.some((type) => ['pdf', 'text', 'word', 'excel'].includes(type)) || acceptTypes.includes('all')

  // H5：统一用 input[type=file] + accept 属性
  // #ifdef H5
  {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = buildH5Accept(acceptTypes)
    input.onchange = (e) => {
      const file = e.target.files[0]
      if (!file) return
      // 验证文件类型
      if (!validateFileType(file.name, file.type, acceptTypes)) {
        uni.showToast({ title: t('form.aiOcr.invalidFileType'), icon: 'none' })
        return
      }
      // 验证文件大小
      if (props.maxSize && file.size > props.maxSize * 1024 * 1024) {
        uni.showToast({ title: t('form.aiOcr.fileTooLarge', { size: props.maxSize }), icon: 'none' })
        return
      }
      doUploadH5(file)
    }
    input.click()
    return
  }
  // #endif

  // 微信小程序
  // #ifdef MP-WEIXIN
  if (hasImage && !hasNonImage) {
    // 仅图片：直接 chooseImage（支持拍照）
    uni.chooseImage({
      count: 1,
      sizeType: ['original', 'compressed'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        const file = res.tempFiles?.[0]
        if (props.maxSize && file?.size > props.maxSize * 1024 * 1024) {
          uni.showToast({ title: t('form.aiOcr.fileTooLarge', { size: props.maxSize }), icon: 'none' })
          return
        }
        doUpload(res.tempFilePaths[0], file?.type || 'image/jpeg', file?.name || '')
      },
    })
  } else if (hasImage && hasNonImage) {
    // 图片+其他类型： ActionSheet 让用户选择
    uni.showActionSheet({
      itemList: [t('form.aiOcr.chooseImage'), t('form.aiOcr.chooseFile')],
      success: (actionRes) => {
        if (actionRes.tapIndex === 0) {
          uni.chooseImage({
            count: 1,
            sizeType: ['original', 'compressed'],
            sourceType: ['album', 'camera'],
            success: (imgRes) => {
              const file = imgRes.tempFiles?.[0]
              if (props.maxSize && file?.size > props.maxSize * 1024 * 1024) {
                uni.showToast({ title: t('form.aiOcr.fileTooLarge', { size: props.maxSize }), icon: 'none' })
                return
              }
              doUpload(imgRes.tempFilePaths[0], file?.type || 'image/jpeg', file?.name || '')
            },
          })
        } else {
          wx.chooseMessageFile({
            count: 1,
            type: 'file',
            success: (fileRes) => {
              const file = fileRes.tempFiles[0]
              if (!validateFileType(file.name, file.type, acceptTypes)) {
                uni.showToast({ title: t('form.aiOcr.invalidFileType'), icon: 'none' })
                return
              }
              if (props.maxSize && file.size > props.maxSize * 1024 * 1024) {
                uni.showToast({ title: t('form.aiOcr.fileTooLarge', { size: props.maxSize }), icon: 'none' })
                return
              }
              doUpload(file.path, file.type || 'application/octet-stream', file.name || '')
            },
          })
        }
      },
    })
  } else {
    // 仅非图片类型
    wx.chooseMessageFile({
      count: 1,
      type: 'file',
      success: (res) => {
        const file = res.tempFiles[0]
        if (!validateFileType(file.name, file.type, acceptTypes)) {
          uni.showToast({ title: t('form.aiOcr.invalidFileType'), icon: 'none' })
          return
        }
        if (props.maxSize && file.size > props.maxSize * 1024 * 1024) {
          uni.showToast({ title: t('form.aiOcr.fileTooLarge', { size: props.maxSize }), icon: 'none' })
          return
        }
        doUpload(file.path, file.type || 'application/octet-stream', file.name || '')
      },
    })
  }
  // #endif

  // App 端
  // #ifndef H5
  // #ifndef MP-WEIXIN
  if (hasImage && !hasNonImage) {
    uni.chooseImage({
      count: 1,
      sizeType: ['original'],
      sourceType: ['album', 'camera'],
      success: (res) => {
        const file = res.tempFiles?.[0]
        doUpload(res.tempFilePaths[0], file?.type || 'image/jpeg', file?.name || '')
      },
    })
  } else {
    uni.chooseImage({
      count: 1,
      sizeType: ['original'],
      sourceType: ['album'],
      success: (res) => {
        const file = res.tempFiles?.[0]
        doUpload(res.tempFilePaths[0], file?.type || 'image/jpeg', file?.name || '')
      },
    })
  }
  // #endif
  // #endif
}

// 上传文件（小程序/App）
async function doUpload(filePath, mimeType, fileName = '') {
  try {
    isUploading.value = true
    uploadProgress.value = 0

    const res = await uploadFile(filePath, {
      source: 'form',
      onProgress: ({ progress }) => {
        uploadProgress.value = progress
      },
    })

    if (!res?.id) throw new Error(t('form.aiOcr.uploadFailed'))

    currentFileId.value = res.id
    currentFileMimeType.value = mimeType
    currentFileName.value = fileName
    // 获取带临时令牌的访问 URL
    try {
      const urlRes = await getFileUrlWithTokenApi(res.id)
      currentFileUrl.value = urlRes?.url ? `${config.BASE_URL}${urlRes.url}` : ''
    } catch (e) {
      currentFileUrl.value = ''
    }
    isUploading.value = false

    emit('update:modelValue', res.id)
    emit('change', res.id)

    if (props.aiOcrConfig?.enabled) {
      await doRecognize(res.id)
    }
  } catch (e) {
    isUploading.value = false
    uni.showToast({ title: e.message || t('form.aiOcr.uploadFailed'), icon: 'none' })
  }
}

// H5 上传
async function doUploadH5(file) {
  try {
    isUploading.value = true
    uploadProgress.value = 0

    const res = await uploadFileH5(file, {
      source: 'form',
      onProgress: ({ progress }) => {
        uploadProgress.value = progress
      },
    })

    if (!res?.id) throw new Error(t('form.aiOcr.uploadFailed'))

    currentFileId.value = res.id
    currentFileMimeType.value = file.type
    currentFileName.value = file.name || ''
    // 获取带临时令牌的访问 URL
    try {
      const urlRes = await getFileUrlWithTokenApi(res.id)
      currentFileUrl.value = urlRes?.url ? `${config.BASE_URL}${urlRes.url}` : ''
    } catch (e) {
      currentFileUrl.value = ''
    }
    isUploading.value = false

    emit('update:modelValue', res.id)
    emit('change', res.id)

    if (props.aiOcrConfig?.enabled) {
      await doRecognize(res.id)
    }
  } catch (e) {
    isUploading.value = false
    uni.showToast({ title: e.message || t('form.aiOcr.uploadFailed'), icon: 'none' })
  }
}

// AI 识别
async function doRecognize(fileId) {
  if (!props.aiOcrConfig?.enabled) return
  try {
    isRecognizing.value = true

    const requestData = { fileId }
    if (props.aiOcrConfig.outputSchema?.length) {
      requestData.outputSchema = props.aiOcrConfig.outputSchema
    }
    if (props.aiOcrConfig.customPrompt) {
      requestData.prompt = props.aiOcrConfig.customPrompt
    }

    const result = await post('/api/core/file_manager/ocr/recognize', requestData)

    if (!result.success) throw new Error(result.error || t('form.aiOcr.recognizeFailed'))

    ocrResult.value = {
      rawText: result.rawText || '',
      extractedData: result.extractedData,
    }

    emit('ocr-success', ocrResult.value)

    if (result.extractedData) {
      applyFieldMapping(result.extractedData)
    } else {
      uni.showToast({ title: t('form.aiOcr.recognizeSuccess'), icon: 'success' })
    }
  } catch (e) {
    uni.showToast({ title: e.message || t('form.aiOcr.recognizeFailed'), icon: 'none' })
  } finally {
    isRecognizing.value = false
  }
}

// 应用字段映射
function applyFieldMapping(extractedData) {
  if (!props.aiOcrConfig?.fieldMapping?.length) {
    emit('fill-fields', extractedData)
    uni.showToast({ title: t('form.aiOcr.fillSuccess'), icon: 'success' })
    return
  }

  const mappedData = {}
  for (const mapping of props.aiOcrConfig.fieldMapping) {
    const value = extractedData[mapping.source]
    if (value !== undefined) mappedData[mapping.target] = value
  }

  emit('fill-fields', mappedData)
  uni.showToast({ title: t('form.aiOcr.fillSuccess'), icon: 'success' })
}

// 预览文件
function handlePreview() {
  if (!currentFileUrl.value) return

  if (isImageFile.value) {
    uni.previewImage({
      urls: [currentFileUrl.value],
      current: currentFileUrl.value,
    })
    return
  }

  // 非图片文件
  // #ifdef H5
  window.open(currentFileUrl.value, '_blank')
  // #endif

  // #ifndef H5
  uni.showLoading({ title: t('form.aiOcr.loading') })
  uni.downloadFile({
    url: currentFileUrl.value,
    success: (res) => {
      uni.hideLoading()
      if (res.statusCode === 200) {
        uni.openDocument({
          filePath: res.tempFilePath,
          showMenu: true,
          fail: () => {
            uni.showToast({ title: t('form.aiOcr.previewFailed'), icon: 'none' })
          },
        })
      }
    },
    fail: () => {
      uni.hideLoading()
      uni.showToast({ title: t('form.aiOcr.previewFailed'), icon: 'none' })
    },
  })
  // #endif
}

// 删除文件
function handleDelete() {
  currentFileId.value = ''
  currentFileUrl.value = ''
  currentFileMimeType.value = ''
  currentFileName.value = ''
  ocrResult.value = null
  emit('update:modelValue', null)
  emit('change', null)
}

// 重新识别
async function handleReRecognize() {
  if (currentFileId.value) {
    await doRecognize(currentFileId.value)
  }
}
</script>

<style lang="scss" scoped>
.zq-ai-ocr {
  width: 100%;
}

.zq-ai-ocr__upload {
  position: relative;
  width: 100%;
  min-height: 200rpx;
  border: 2rpx dashed var(--color-border);
  border-radius: 20rpx;
  background-color: var(--color-bg-card);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: border-color 0.3s;

  &--has-file {
    border-style: solid;
    min-height: auto;
  }

  &--disabled {
    opacity: 0.6;
  }

  &--loading {
    border-color: var(--color-primary);
  }
}

.zq-ai-ocr__placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40rpx 24rpx;
  gap: 16rpx;
}

.zq-ai-ocr__icon-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 8rpx;
}

.zq-ai-ocr__sparkle {
  position: absolute;
  top: -16rpx;
  right: -20rpx;
}

.zq-ai-ocr__placeholder-text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  text-align: center;
}

.zq-ai-ocr__tags {
  display: flex;
  gap: 12rpx;
  flex-wrap: wrap;
  justify-content: center;
}

.zq-ai-ocr__tag {
  padding: 4rpx 16rpx;
  border-radius: 8rpx;
  font-size: 22rpx;

  &--primary {
    background-color: var(--color-primary-bg);
    color: var(--color-primary);
  }

  &--info {
    background-color: var(--color-bg-page);
    color: var(--color-text-secondary);
  }
}

.zq-ai-ocr__loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48rpx 48rpx;
  gap: 24rpx;
  width: 100%;
  box-sizing: border-box;
}

.zq-ai-ocr__progress {
  width: 100%;
}

.zq-ai-ocr__loading-text {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.zq-ai-ocr__recognizing-icon {
  animation: ai-pulse 1.2s ease-in-out infinite;
}

.zq-ai-ocr__file-preview-hint {
  display: flex;
  align-items: center;
  gap: 6rpx;
  margin-top: 4rpx;
}

.zq-ai-ocr__file-preview-hint-text {
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

@keyframes ai-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.15); }
}

.zq-ai-ocr__preview {
  position: relative;
  width: 100%;
}

.zq-ai-ocr__preview-img {
  width: 100%;
  max-height: 400rpx;
  border-radius: 20rpx 20rpx 0 0;
  padding-top: 12px;
}

.zq-ai-ocr__file-icon {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 48rpx 32rpx 20rpx 32px;
  gap: 16rpx;
}

.zq-ai-ocr__file-icon-wrap {
  width: 96rpx;
  height: 96rpx;
  border-radius: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-primary);

  &--pdf {
    background-color: #e53935;
  }

  &--word {
    background-color: #1565c0;
  }

  &--excel {
    background-color: #2e7d32;
  }

  &--text {
    background-color: #546e7a;
  }

  &--file {
    background-color: var(--color-text-secondary);
  }
}

.zq-ai-ocr__file-name {
  font-size: 26rpx;
  color: var(--color-text-primary);
  max-width: 400rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-ai-ocr__file-ext {
  font-size: 22rpx;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.zq-ai-ocr__ai-badge {
  position: absolute;
  top: 16rpx;
  right: 16rpx;
  display: flex;
  align-items: center;
  gap: 6rpx;
  padding: 6rpx 16rpx;
  background: var(--color-primary);
  border-radius: 12rpx;
}

.zq-ai-ocr__ai-badge-text {
  font-size: 22rpx;
  color: #fff;
  font-weight: 600;
}

.zq-ai-ocr__actions {
  display: flex;
}

.zq-ai-ocr__action-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  padding: 20rpx;
}

.zq-ai-ocr__action-text {
  font-size: 24rpx;
  color: var(--color-primary);

  &--danger {
    color: var(--color-error);
  }
}

// 确认弹窗
.zq-ai-ocr__confirm {
  padding: 40rpx 32rpx;
  background-color: var(--color-bg-card);
}

.zq-ai-ocr__confirm-header {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 32rpx;
}

.zq-ai-ocr__confirm-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.zq-ai-ocr__confirm-success {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 20rpx 24rpx;
  margin-bottom: 24rpx;
  background-color: var(--color-success-light, rgba(82, 196, 26, 0.08));
  border-radius: 12rpx;
}

.zq-ai-ocr__confirm-success-text {
  font-size: 28rpx;
  color: var(--color-success);
  font-weight: 500;
}

.zq-ai-ocr__confirm-body {
  max-height: 600rpx;
  margin-bottom: 32rpx;
}

.zq-ai-ocr__confirm-item {
  display: flex;
  padding: 20rpx 0;
  border-bottom: 1rpx solid var(--color-divider);

  &:last-child {
    border-bottom: none;
  }
}

.zq-ai-ocr__confirm-key {
  width: 200rpx;
  flex-shrink: 0;
  font-size: 26rpx;
  color: var(--color-text-secondary);
  font-weight: 500;
}

.zq-ai-ocr__confirm-value {
  flex: 1;
  font-size: 26rpx;
  color: var(--color-text-primary);
  word-break: break-all;
}

.zq-ai-ocr__confirm-footer {
  display: flex;
  gap: 24rpx;
}

.zq-ai-ocr__confirm-btn {
  flex: 1;
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 44rpx;
  font-size: 30rpx;
  font-weight: 500;

  &--cancel {
    background-color: var(--color-bg-page);
    color: var(--color-text-secondary);
  }

  &--primary {
    background-color: var(--color-primary);
    color: #fff;
  }
}
</style>
