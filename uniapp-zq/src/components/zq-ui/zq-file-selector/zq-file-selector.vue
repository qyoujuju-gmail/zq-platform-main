<template>
  <view class="zq-file-selector" :class="{ 'zq-file-selector--border': border }">
    <view v-if="label" class="zq-file-selector__label">
      <text v-if="required" class="zq-file-selector__required">*</text>
      <text>{{ label }}</text>
    </view>
    <view
      v-if="enableFileTemplate && templateFileId"
      class="zq-file-selector__template"
      @click="handleDownloadTemplate"
    >
      <zq-icon name="download" :size="16" color="var(--color-primary)" />
      <text class="zq-file-selector__template-text">
        {{ templateDownloadText || t('form.downloadTemplate') }}
      </text>
      <text
        v-if="templateFileName"
        class="zq-file-selector__template-name"
      >
        {{ templateFileName }}
      </text>
    </view>
    <view class="zq-file-selector__content">
      <!-- 已选文件列表 -->
      <view v-if="displayFiles.length" class="zq-file-selector__list">
        <view
          v-for="(file, index) in displayFiles"
          :key="file.key"
          class="zq-file-selector__item"
          :class="{ 'zq-file-selector__item--error': file.error }"
        >
          <view class="zq-file-selector__item-icon">
            <zq-icon :name="getFileIcon(file)" :size="20" color="var(--color-primary)" />
          </view>
          <view class="zq-file-selector__item-info">
            <text class="zq-file-selector__item-name">{{ file.name }}</text>
            <view class="zq-file-selector__item-meta">
              <text v-if="file.size" class="zq-file-selector__item-size">{{ formatSize(file.size) }}</text>
              <!-- 上传进度 -->
              <text v-if="file.uploading" class="zq-file-selector__item-progress">{{ file.progress }}%</text>
              <!-- 上传失败 -->
              <text v-if="file.error" class="zq-file-selector__item-error" @click.stop="handleRetry(index)">
                {{ t('form.uploadFailed') }} - {{ t('common.retry') }}
              </text>
            </view>
            <!-- 进度条 -->
            <view v-if="file.uploading" class="zq-file-selector__progress-bar">
              <view class="zq-file-selector__progress-fill" :style="{ width: file.progress + '%' }" />
            </view>
          </view>
          <view
            v-if="!disabled && !readonly && !file.uploading"
            class="zq-file-selector__item-delete"
            @click.stop="handleDelete(index)"
          >
            <zq-icon name="x" :size="16" color="var(--color-text-secondary)" />
          </view>
        </view>
      </view>
      <!-- 添加按钮 -->
      <view
        v-if="canAdd && !disabled && !readonly"
        class="zq-file-selector__add"
        @click="handleChoose"
      >
        <zq-icon name="plus" :size="18" color="var(--color-primary)" />
        <text class="zq-file-selector__add-text">{{ t('form.selectFile') }}</text>
      </view>
    </view>
    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-file-selector__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { uploadFile, uploadFileH5, getFileInfoApi } from '@/api/file'
import { parseListLikeValue } from '@/utils/parse-list-like-value.js'
import {
  acceptListToInputString,
  acceptListToWeixinOptions,
  isFileAcceptedByList,
  normalizeAcceptList,
} from '@/utils/file-accept.js'
import { getFileUrl, getFileDownloadUrl } from '@/composables/useFileUrl.js'
import { getFileExtension } from '@/utils/file.js'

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
  /** 多选上限（兼容设计器 props.limit） */
  maxCount: {
    type: Number,
    default: 9
  },
  limit: {
    type: Number,
    default: 0
  },
  maxSize: {
    type: Number,
    default: 100 // MB
  },
  accept: {
    type: [String, Array],
    default: () => []
  },
  source: {
    type: String,
    default: 'form'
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
  },
  enableFileTemplate: {
    type: Boolean,
    default: false
  },
  templateFileId: {
    type: String,
    default: ''
  },
  templateFileName: {
    type: String,
    default: ''
  },
  templateDownloadText: {
    type: String,
    default: ''
  },
})

const emit = defineEmits(['update:modelValue', 'change'])

const downloadingTemplate = ref(false)

// 内部文件列表（包含上传中的文件）
const internalFiles = ref([])

// 已上传完成的文件ID列表
const uploadedIds = computed(() => {
  return internalFiles.value
    .filter(f => f.fileId && !f.uploading && !f.error)
    .map(f => f.fileId)
})

// 显示的文件列表
const displayFiles = computed(() => internalFiles.value)

const normalizedAccept = computed(() => normalizeAcceptList(props.accept))

const acceptInputString = computed(() =>
  acceptListToInputString(normalizedAccept.value),
)

const effectiveMaxCount = computed(() => {
  if (!props.multiple) return 1
  const configured = props.limit || props.maxCount || 9
  return Math.max(1, configured)
})

// 是否可以继续添加
const canAdd = computed(() => {
  const totalCount = internalFiles.value.length
  if (!props.multiple) return totalCount === 0
  return totalCount < effectiveMaxCount.value
})

function getRemainingCount() {
  if (!props.multiple) return internalFiles.value.length ? 0 : 1
  return Math.max(0, effectiveMaxCount.value - internalFiles.value.length)
}

function validateSelectedFile(file) {
  if (
    !isFileAcceptedByList(normalizedAccept.value, {
      name: file.name,
      mime_type: file.type || file.mime_type,
    })
  ) {
    const extPart = file.name?.split('.').pop()
    uni.showToast({
      title: t('form.unsupportedFileType', {
        type: extPart ? `.${extPart.toLowerCase()}` : t('form.unknownFile'),
      }),
      icon: 'none',
    })
    return false
  }
  return true
}

// 初始化/同步 modelValue
async function syncFromModelValue() {
  const ids = parseListLikeValue(props.modelValue)
  
  // 保留正在上传的文件
  const uploadingFiles = internalFiles.value.filter(f => f.uploading)
  
  // 为已有的文件ID创建文件对象
  const existingFiles = []
  for (const fileId of ids) {
    // 检查是否已存在
    const existing = internalFiles.value.find(f => f.fileId === fileId)
    if (existing) {
      existingFiles.push(existing)
    } else {
      // 新的文件ID，获取文件信息
      try {
        const fileInfo = await getFileInfoApi(fileId)
        existingFiles.push({
          key: fileId,
          fileId,
          name: fileInfo?.original_name || fileInfo?.name || fileId,
          size: fileInfo?.size || 0,
          uploading: false,
          progress: 100,
          error: false
        })
      } catch (e) {
        // 获取文件信息失败，使用ID作为名称
        existingFiles.push({
          key: fileId,
          fileId,
          name: fileId,
          size: 0,
          uploading: false,
          progress: 100,
          error: false
        })
      }
    }
  }
  
  internalFiles.value = [...existingFiles, ...uploadingFiles]
}

// 获取文件图标
function getFileIcon(file) {
  const name = file.name || ''
  const ext = name.split('.').pop()?.toLowerCase() || ''
  
  const iconMap = {
    pdf: 'file-text',
    doc: 'file-text',
    docx: 'file-text',
    xls: 'file-spreadsheet',
    xlsx: 'file-spreadsheet',
    ppt: 'file-presentation',
    pptx: 'file-presentation',
    zip: 'file-archive',
    rar: 'file-archive',
    '7z': 'file-archive',
    jpg: 'image',
    jpeg: 'image',
    png: 'image',
    gif: 'image',
    mp4: 'video',
    mp3: 'music',
    txt: 'file-text'
  }
  
  return iconMap[ext] || 'file'
}

// 格式化文件大小
function formatSize(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

// 选择文件
function handleChoose() {
  if (props.disabled || props.readonly) return

  const remainCount = getRemainingCount()
  if (remainCount <= 0) {
    if (props.multiple) {
      uni.showToast({
        title: t('form.maxFileCount', { count: effectiveMaxCount.value }),
        icon: 'none',
      })
    }
    return
  }

  const weixinOptions = acceptListToWeixinOptions(normalizedAccept.value)

  // #ifdef MP-WEIXIN
  wx.chooseMessageFile({
    count: remainCount,
    type: weixinOptions.type,
    extension: weixinOptions.extension,
    success: (res) => {
      handleFilesSelected(res.tempFiles.slice(0, remainCount))
    },
  })
  // #endif

  // #ifdef H5
  const input = document.createElement('input')
  input.type = 'file'
  input.multiple = props.multiple && remainCount > 1
  if (acceptInputString.value) {
    input.accept = acceptInputString.value
  }
  input.onchange = (e) => {
    const files = Array.from(e.target.files).slice(0, remainCount)
    handleFilesSelected(
      files.map((f) => ({
        path: URL.createObjectURL(f),
        name: f.name,
        size: f.size,
        type: f.type,
        file: f,
      })),
    )
  }
  input.click()
  // #endif

  // #ifdef APP-PLUS
  uni.chooseFile({
    count: remainCount,
    extension: weixinOptions.extension,
    success: (res) => {
      handleFilesSelected((res.tempFiles || []).slice(0, remainCount))
    },
  })
  // #endif
}

// 处理选中的文件
function handleFilesSelected(tempFiles) {
  const maxBytes = props.maxSize * 1024 * 1024
  const validFiles = tempFiles.filter((file) => {
    if (file.size > maxBytes) {
      uni.showToast({
        title: t('form.fileTooLarge', { size: props.maxSize }),
        icon: 'none',
      })
      return false
    }
    return validateSelectedFile(file)
  })
  
  if (validFiles.length === 0) return
  
  // 立即添加到列表并显示
  for (const file of validFiles) {
    const tempKey = `temp_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
    internalFiles.value.push({
      key: tempKey,
      fileId: null,
      name: file.name || t('form.unknownFile'),
      size: file.size || 0,
      tempPath: file.path,
      tempFile: file.file, // H5 File 对象
      uploading: true,
      progress: 0,
      error: false
    })
    
    // 开始上传
    uploadSingleFile(tempKey, file)
  }
}

// 上传单个文件
async function uploadSingleFile(tempKey, file) {
  const fileIndex = internalFiles.value.findIndex(f => f.key === tempKey)
  if (fileIndex === -1) return
  
  try {
    let result
    
    // #ifdef H5
    if (file.file) {
      result = await uploadFileH5(file.file, {
        source: props.source,
        onProgress: (progressInfo) => {
          const idx = internalFiles.value.findIndex(f => f.key === tempKey)
          if (idx !== -1) {
            internalFiles.value[idx].progress = progressInfo.progress
          }
        }
      })
    }
    // #endif
    
    // #ifndef H5
    if (!result) {
      result = await uploadFile(file.path, {
        source: props.source,
        onProgress: (progressInfo) => {
          const idx = internalFiles.value.findIndex(f => f.key === tempKey)
          if (idx !== -1) {
            internalFiles.value[idx].progress = progressInfo.progress
          }
        }
      })
    }
    // #endif
    
    if (result?.id) {
      const idx = internalFiles.value.findIndex(f => f.key === tempKey)
      if (idx !== -1) {
        internalFiles.value[idx] = {
          ...internalFiles.value[idx],
          key: result.id,
          fileId: result.id,
          name: result.original_name || result.name || internalFiles.value[idx].name,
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
    console.error('上传文件失败:', e)
    const idx = internalFiles.value.findIndex(f => f.key === tempKey)
    if (idx !== -1) {
      internalFiles.value[idx].uploading = false
      internalFiles.value[idx].error = true
    }
  }
}

// 重试上传
function handleRetry(index) {
  const file = internalFiles.value[index]
  if (!file || (!file.tempPath && !file.tempFile)) return
  
  file.uploading = true
  file.progress = 0
  file.error = false
  
  uploadSingleFile(file.key, {
    path: file.tempPath,
    file: file.tempFile,
    name: file.name,
    size: file.size
  })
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

// 删除文件
function handleDelete(index) {
  internalFiles.value.splice(index, 1)
  emitValue()
}

async function handleDownloadTemplate() {
  if (!props.templateFileId || downloadingTemplate.value) return

  downloadingTemplate.value = true
  try {
    const downloadUrl = await getFileDownloadUrl(props.templateFileId)
    if (!downloadUrl) {
      throw new Error('empty url')
    }

    const fileName = props.templateFileName || 'template'
    const ext = getFileExtension(fileName)

    // #ifdef H5
    const response = await fetch(downloadUrl)
    if (!response.ok) {
      throw new Error(`download failed: ${response.status}`)
    }
    const blob = await response.blob()
    const objectUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = objectUrl
    link.download = fileName
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(objectUrl)
    uni.showToast({ title: t('form.downloadTemplateSuccess'), icon: 'success' })
    // #endif

    // #ifndef H5
    await new Promise((resolve, reject) => {
      uni.showLoading({ title: t('common.loading'), mask: true })
      uni.downloadFile({
        url: downloadUrl,
        success: (res) => {
          if (res.statusCode !== 200) {
            reject(new Error(`download failed: ${res.statusCode}`))
            return
          }
          uni.openDocument({
            filePath: res.tempFilePath,
            fileType: ext || undefined,
            showMenu: true,
            success: resolve,
            fail: reject,
          })
        },
        fail: reject,
        complete: () => uni.hideLoading(),
      })
    })
    // #endif
  } catch (e) {
    console.error('下载模板失败:', e)
    uni.showToast({ title: t('form.downloadTemplateFailed'), icon: 'none' })
  } finally {
    downloadingTemplate.value = false
  }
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
.zq-file-selector {
  background-color: var(--color-bg-card);
  padding: 24rpx 32rpx;
  position: relative;
}

.zq-file-selector--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-file-selector__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-file-selector__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.zq-file-selector__template {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8rpx;
  margin-bottom: 16rpx;
  padding: 16rpx 20rpx;
  background-color: var(--color-primary-light);
  border-radius: 8rpx;
}

.zq-file-selector__template-text {
  font-size: 26rpx;
  color: var(--color-primary);
}

.zq-file-selector__template-name {
  flex: 1;
  min-width: 0;
  font-size: 22rpx;
  color: var(--color-text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-file-selector__content {
  width: 100%;
}

.zq-file-selector__list {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
  margin-bottom: 16rpx;
}

.zq-file-selector__item {
  display: flex;
  align-items: center;
  padding: 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 8rpx;
}

.zq-file-selector__item-icon {
  flex-shrink: 0;
  width: 48rpx;
  height: 48rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-primary-light);
  border-radius: 8rpx;
  margin-right: 16rpx;
}

.zq-file-selector__item-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.zq-file-selector__item-name {
  font-size: 26rpx;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-file-selector__item-size {
  font-size: 22rpx;
  color: var(--color-text-secondary);
  margin-top: 4rpx;
}

.zq-file-selector__item-delete {
  flex-shrink: 0;
  width: 48rpx;
  height: 48rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.zq-file-selector__add {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx;
  background-color: var(--color-bg-page);
  border: 2rpx dashed var(--color-border);
  border-radius: 8rpx;
}

.zq-file-selector__add-text {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-primary);
}

.zq-file-selector__error {
  margin-top: 8rpx;
  font-size: 24rpx;
  color: var(--color-error);
}

.zq-file-selector__item--error {
  border: 1rpx solid var(--color-error);
}

.zq-file-selector__item-meta {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 4rpx;
}

.zq-file-selector__item-progress {
  font-size: 22rpx;
  color: var(--color-primary);
}

.zq-file-selector__item-error {
  font-size: 22rpx;
  color: var(--color-error);
}

.zq-file-selector__progress-bar {
  margin-top: 8rpx;
  height: 6rpx;
  background-color: var(--color-border);
  border-radius: 3rpx;
  overflow: hidden;
}

.zq-file-selector__progress-fill {
  height: 100%;
  background-color: var(--color-primary);
  transition: width 0.2s ease;
}
</style>
