<template>
  <view class="zq-rich-text" :class="{ 'zq-rich-text--border': border }">
    <!-- 标签 -->
    <view v-if="label" class="zq-rich-text__label">
      <text v-if="required" class="zq-rich-text__required">*</text>
      <text>{{ label }}</text>
    </view>

    <!-- 只读模式：显示富文本内容 -->
    <view v-if="readonly || disabled" class="zq-rich-text__readonly">
      <!-- #ifdef H5 -->
      <view v-if="modelValue" class="zq-rich-text__content" v-html="modelValue" />
      <!-- #endif -->
      <!-- #ifndef H5 -->
      <rich-text v-if="modelValue" :nodes="processHtml(modelValue)" class="zq-rich-text__content" />
      <!-- #endif -->
      <text v-else class="zq-rich-text__placeholder">{{ placeholder || t('form.noContent') }}</text>
    </view>

    <!-- 编辑模式 -->
    <view v-else class="zq-rich-text__editor-wrapper">
      <!-- 工具栏 -->
      <scroll-view class="zq-rich-text__toolbar" scroll-x enable-flex>
        <view class="toolbar-inner">
          <view class="toolbar-item" @click="handleFormat('bold')">
            <zq-icon name="bold" :size="18" :color="formats.bold ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-item" @click="handleFormat('italic')">
            <zq-icon name="italic" :size="18" :color="formats.italic ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-divider" />
          <view class="toolbar-item" @click="handleFormat('list', 'ordered')">
            <zq-icon name="list-ordered" :size="18" :color="formats.list === 'ordered' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-item" @click="handleFormat('list', 'bullet')">
            <zq-icon name="list" :size="18" :color="formats.list === 'bullet' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-divider" />
          <view class="toolbar-item" @click="handleFormat('align', 'left')">
            <zq-icon name="align-left" :size="18" :color="formats.align === 'left' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-item" @click="handleFormat('align', 'center')">
            <zq-icon name="align-center" :size="18" :color="formats.align === 'center' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-item" @click="handleFormat('align', 'right')">
            <zq-icon name="align-right" :size="18" :color="formats.align === 'right' ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-divider" />
          <view class="toolbar-item" @click="handleInsertImage">
            <zq-icon name="image" :size="18" color="var(--color-text-secondary)" />
          </view>
          <view class="toolbar-divider" />
          <view class="toolbar-item" @click="handleFormat('underline')">
            <zq-icon name="underline" :size="18" :color="formats.underline ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
          <view class="toolbar-item" @click="handleFormat('strike')">
            <zq-icon name="strikethrough" :size="18" :color="formats.strike ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
          </view>
        </view>
      </scroll-view>

      <!-- 编辑器 -->
      <editor
        :id="editorId"
        class="zq-rich-text__editor"
        :placeholder="placeholder || t('form.enterContent')"
        :read-only="readonly || disabled"
        show-img-size
        show-img-toolbar
        show-img-resize
        @ready="handleEditorReady"
        @input="handleInput"
        @statuschange="handleStatusChange"
      />
    </view>

    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-rich-text__error">
      <text>{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, watch, onMounted, getCurrentInstance } from 'vue'
import { useI18n } from 'vue-i18n'
import { uploadFile } from '@/api/file'
import { getFileUrl } from '@/composables/useFileUrl'

const { t } = useI18n()
const instance = getCurrentInstance()

const props = defineProps({
  modelValue: {
    type: String,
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
  required: {
    type: Boolean,
    default: false
  },
  disabled: {
    type: Boolean,
    default: false
  },
  readonly: {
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

// 编辑器实例
const editorId = `editor_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`
const editorCtx = ref(null)
const formats = ref({
  bold: false,
  italic: false,
  underline: false,
  strike: false,
  list: ''
})

// 编辑器就绪
function handleEditorReady() {
  // #ifdef MP-WEIXIN
  uni.createSelectorQuery()
    .in(instance.proxy)
    .select(`#${editorId}`)
    .context((res) => {
      if (!res || !res.context) return
      editorCtx.value = res.context
      // 设置初始内容
      if (props.modelValue) {
        editorCtx.value.setContents({
          html: props.modelValue
        })
      }
    })
    .exec()
  // #endif
  
  // #ifdef H5 || APP-PLUS
  const pages = getCurrentPages()
  const page = pages[pages.length - 1]
  if (page) {
    uni.createSelectorQuery()
      .in(page)
      .select(`#${editorId}`)
      .context((res) => {
        if (res && res.context) {
          editorCtx.value = res.context
          // 设置初始内容
          if (props.modelValue) {
            editorCtx.value.setContents({
              html: props.modelValue
            })
          }
        }
      })
      .exec()
  }
  // #endif
}

// 输入事件
function handleInput(e) {
  const html = e.detail.html || ''
  emit('update:modelValue', html)
  emit('change', html)
}

// 格式状态变化
function handleStatusChange(e) {
  formats.value = e.detail || {}
}

// 格式化操作
function handleFormat(name, value) {
  if (!editorCtx.value) return
  editorCtx.value.format(name, value)
}

// 插入图片
function handleInsertImage() {
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: ['album', 'camera'],
    success: async (res) => {
      const tempFilePath = res.tempFilePaths[0]
      
      uni.showLoading({ title: t('common.uploading') })
      
      try {
        const uploadRes = await uploadFile(tempFilePath, { source: 'form' })
        if (uploadRes && uploadRes.id) {
          // 使用文件ID获取完整的访问URL
          const imageUrl = await getFileUrl(uploadRes.id)
          if (editorCtx.value && imageUrl) {
            editorCtx.value.insertImage({
              src: imageUrl,
              alt: 'image'
            })
          }
        }
      } catch (e) {
        console.error('上传图片失败:', e)
        uni.showToast({ title: t('common.uploadFailed'), icon: 'none' })
      } finally {
        uni.hideLoading()
      }
    }
  })
}

// 处理 HTML 字符串（用于非 H5 平台的 rich-text 组件）
function processHtml(html) {
  if (!html) return ''
  // rich-text 组件支持 HTML 字符串或节点数组
  // 直接返回 HTML 字符串，让组件自己解析
  return html
}

// 监听值变化
watch(() => props.modelValue, (val) => {
  if (editorCtx.value) {
    editorCtx.value.getContents({
      success: (res) => {
        if (res.html !== val) {
          editorCtx.value.setContents({
            html: val || ''
          })
        }
      }
    })
  }
})
</script>

<style lang="scss" scoped>
.zq-rich-text {
  width: 100%;
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
  box-sizing: border-box;
}

.zq-rich-text--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-rich-text__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-rich-text__required {
  color: var(--color-error);
  margin-right: 4rpx;
}

.zq-rich-text__readonly {
  padding: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 12rpx;
  min-height: 200rpx;
}

.zq-rich-text__content {
  font-size: 28rpx;
  line-height: 1.6;
  color: var(--color-text-primary);
}

.zq-rich-text__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

.zq-rich-text__editor-wrapper {
  width: 100%;
  border: 1rpx solid var(--color-border);
  border-radius: 12rpx;
  overflow: hidden;
  background-color: var(--color-bg-card);
  box-sizing: border-box;
}

.zq-rich-text__toolbar {
  width: 100%;
  white-space: nowrap;
  border-bottom: 1rpx solid var(--color-divider);
  background-color: var(--color-bg-page);
}

.toolbar-inner {
  display: inline-flex;
  align-items: center;
  padding: 16rpx 24rpx;
  gap: 8rpx;
}

.toolbar-item {
  width: 56rpx;
  height: 56rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8rpx;
  
  &:active {
    background-color: var(--color-bg-card);
  }
}

.toolbar-divider {
  width: 1rpx;
  height: 32rpx;
  background-color: var(--color-divider);
  margin: 0 8rpx;
}

.zq-rich-text__editor {
  min-height: 300rpx;
  padding: 24rpx;
  font-size: 28rpx;
  line-height: 1.6;
}

.zq-rich-text__error {
  margin-top: 8rpx;
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
