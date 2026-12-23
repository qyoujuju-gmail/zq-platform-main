<template>
  <view class="zq-qrcode" :class="{ 'zq-qrcode--border': border }">
    <!-- 标签 -->
    <view v-if="label" class="zq-qrcode__label">
      <text v-if="required" class="zq-qrcode__required">*</text>
      <text>{{ label }}</text>
    </view>
    
    <!-- 二维码容器 -->
    <view class="zq-qrcode__container" :style="containerStyle">
      <!-- 使用 canvas 绘制二维码 -->
      <canvas
        v-if="qrcodeContent"
        :canvas-id="canvasId"
        :id="canvasId"
        class="zq-qrcode__canvas"
        :style="canvasStyle"
        @longpress="handleLongPress"
      />
      
      <!-- 空状态 -->
      <view v-else class="zq-qrcode__placeholder">
        <zq-icon name="qr-code" :size="48" color="var(--color-text-placeholder)" />
        <text class="zq-qrcode__placeholder-text">{{ placeholderText }}</text>
      </view>
    </view>
    
    <!-- 内容显示 -->
    <view v-if="showContent && qrcodeContent" class="zq-qrcode__content">
      <text class="zq-qrcode__content-text">{{ qrcodeContent }}</text>
    </view>
    
    <!-- 操作按钮 -->
    <view v-if="(enableDownload || enableCopy) && qrcodeContent && !disabled" class="zq-qrcode__actions">
      <view v-if="enableDownload" class="zq-qrcode__action" @click="handleDownload">
        <zq-icon name="download" :size="18" color="var(--color-primary)" />
        <text class="zq-qrcode__action-text">{{ t('qrcode.download') }}</text>
      </view>
      <view v-if="enableCopy" class="zq-qrcode__action" @click="handleCopy">
        <zq-icon name="copy" :size="18" color="var(--color-primary)" />
        <text class="zq-qrcode__action-text">{{ t('qrcode.copy') }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref, watch, onMounted, getCurrentInstance, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import UQRCode from 'uqrcodejs'
import { resolveCodeContent } from '@/utils/code-content.js'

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
  dataSource: {
    type: String,
    default: 'static',
    validator: (v) => ['static', 'field', 'formula'].includes(v)
  },
  boundField: {
    type: String,
    default: ''
  },
  formula: {
    type: String,
    default: ''
  },
  formData: {
    type: Object,
    default: () => ({})
  },
  qrcodeType: {
    type: String,
    default: 'text',
    validator: (v) => ['text', 'url', 'tel', 'sms', 'email', 'vcard', 'wifi'].includes(v)
  },
  size: {
    type: Number,
    default: 200
  },
  errorCorrectionLevel: {
    type: String,
    default: 'M',
    validator: (v) => ['L', 'M', 'Q', 'H'].includes(v)
  },
  foregroundColor: {
    type: String,
    default: '#000000'
  },
  backgroundColor: {
    type: String,
    default: '#FFFFFF'
  },
  margin: {
    type: Number,
    default: 2
  },
  showContent: {
    type: Boolean,
    default: false
  },
  enableDownload: {
    type: Boolean,
    default: false
  },
  enableCopy: {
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
  required: {
    type: Boolean,
    default: false
  },
  border: {
    type: Boolean,
    default: true
  },
  vcardInfo: {
    type: Object,
    default: () => ({})
  },
  wifiInfo: {
    type: Object,
    default: () => ({ ssid: '', encryption: 'WPA', hidden: false })
  }
})

const emit = defineEmits(['update:model-value', 'generated', 'downloaded', 'copied'])

// 生成唯一的 canvas id
const canvasId = ref(`qrcode-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`)

// 计算二维码内容
const qrcodeContent = computed(() =>
  resolveCodeContent({
    dataSource: props.dataSource,
    modelValue: props.modelValue,
    boundField: props.boundField,
    formula: props.formula,
    formData: props.formData,
    contentType: props.qrcodeType,
    vcardInfo: props.vcardInfo,
    wifiInfo: props.wifiInfo,
  }),
)

// 占位提示文本
const placeholderText = computed(() => 
  props.placeholder || t('qrcode.placeholder')
)

// 容器样式
const containerStyle = computed(() => ({
  width: `${props.size}rpx`,
  height: `${props.size}rpx`
}))

// canvas 样式
const canvasStyle = computed(() => ({
  width: `${props.size}rpx`,
  height: `${props.size}rpx`
}))

// 生成二维码
async function generateQRCode() {
  const content = qrcodeContent.value
  if (!content) {
    return
  }
  
  await nextTick()
  
  try {
    // 计算实际像素大小（rpx 转 px）
    const systemInfo = uni.getSystemInfoSync()
    const pixelRatio = systemInfo.pixelRatio || 2
    const screenWidth = systemInfo.screenWidth || 375
    const pxSize = Math.floor((props.size / 750) * screenWidth)
    
    const qr = new UQRCode()
    qr.data = content
    qr.size = pxSize
    qr.margin = props.margin
    qr.errorCorrectLevel = UQRCode.errorCorrectLevel[props.errorCorrectionLevel] || UQRCode.errorCorrectLevel.M
    qr.foregroundColor = props.foregroundColor
    qr.backgroundColor = props.backgroundColor
    
    qr.make()
    
    // 获取 canvas 上下文
    const ctx = uni.createCanvasContext(canvasId.value, instance.proxy)
    
    // 绘制二维码
    qr.canvasContext = ctx
    qr.drawCanvas()
    
    ctx.draw(true, () => {
      emit('generated', content)
    })
  } catch (error) {
    console.error('Generate QRCode failed:', error)
  }
}

// 长按保存图片
function handleLongPress() {
  if (!qrcodeContent.value || props.disabled) return
  
  // #ifdef MP-WEIXIN
  uni.showActionSheet({
    itemList: [t('qrcode.saveToAlbum')],
    success: (res) => {
      if (res.tapIndex === 0) {
        saveToAlbum()
      }
    }
  })
  // #endif
  
  // #ifdef H5
  handleDownload()
  // #endif
}

// 保存到相册
async function saveToAlbum() {
  if (!qrcodeContent.value) return
  
  try {
    // 将 canvas 转为临时文件
    const res = await new Promise((resolve, reject) => {
      uni.canvasToTempFilePath({
        canvasId: canvasId.value,
        success: resolve,
        fail: reject
      }, instance.proxy)
    })
    
    await uni.saveImageToPhotosAlbum({
      filePath: res.tempFilePath
    })
    
    uni.showToast({
      title: t('qrcode.saveSuccess'),
      icon: 'success'
    })
    
    emit('downloaded')
  } catch (error) {
    console.error('Save to album failed:', error)
    uni.showToast({
      title: t('qrcode.saveFailed'),
      icon: 'none'
    })
  }
}

// 下载二维码
function handleDownload() {
  // #ifdef H5
  if (!qrcodeContent.value) return
  
  uni.canvasToTempFilePath({
    canvasId: canvasId.value,
    success: (res) => {
      const link = document.createElement('a')
      link.download = 'qrcode.png'
      link.href = res.tempFilePath
      link.click()
      
      emit('downloaded')
      uni.showToast({
        title: t('qrcode.downloadSuccess'),
        icon: 'success'
      })
    },
    fail: (err) => {
      console.error('Download failed:', err)
    }
  }, instance.proxy)
  // #endif
  
  // #ifdef MP-WEIXIN
  saveToAlbum()
  // #endif
}

// 复制内容
async function handleCopy() {
  const content = qrcodeContent.value
  if (!content) return
  
  try {
    await uni.setClipboardData({
      data: content
    })
    
    emit('copied')
    uni.showToast({
      title: t('qrcode.copySuccess'),
      icon: 'success'
    })
  } catch (error) {
    console.error('Copy failed:', error)
    uni.showToast({
      title: t('qrcode.copyFailed'),
      icon: 'none'
    })
  }
}

// 监听内容变化
watch(
  () => [qrcodeContent.value, props.size, props.foregroundColor, props.backgroundColor, props.errorCorrectionLevel, props.margin],
  () => {
    generateQRCode()
  },
  { immediate: false }
)

onMounted(() => {
  // 延迟执行以确保 canvas 已挂载
  setTimeout(() => {
    generateQRCode()
  }, 100)
})
</script>

<style lang="scss" scoped>
.zq-qrcode {
  width: 100%;
  
  &--border {
    padding: 24rpx;
    background-color: var(--color-bg-card);
    border-bottom: 1rpx solid var(--color-border);
  }
  
  &__label {
    display: flex;
    align-items: center;
    justify-content: left;
    margin-bottom: 16rpx;
    font-size: 28rpx;
    color: var(--color-text-primary);
  }
  
  &__required {
    color: var(--color-error);
    margin-right: 4rpx;
  }
  
  &__container {
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 0 auto;
    background-color: #fff;
    border: 1rpx solid var(--color-border);
    border-radius: 16rpx;
    overflow: hidden;
  }
  
  &__image {
    width: 100%;
    height: 100%;
  }
  
  &__canvas {
    width: 100%;
    height: 100%;
  }
  
  &__placeholder {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 16rpx;
  }
  
  &__placeholder-text {
    font-size: 24rpx;
    color: var(--color-text-placeholder);
    text-align: center;
  }
  
  &__content {
    margin-top: 16rpx;
    padding: 0 8rpx;
    text-align: center;
  }
  
  &__content-text {
    font-size: 24rpx;
    color: var(--color-text-secondary);
    word-break: break-all;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  
  &__actions {
    display: flex;
    justify-content: center;
    gap: 48rpx;
    margin-top: 24rpx;
  }
  
  &__action {
    display: flex;
    align-items: center;
    gap: 8rpx;
    padding: 12rpx 24rpx;
    
    &:active {
      opacity: 0.7;
    }
  }
  
  &__action-text {
    font-size: 26rpx;
    color: var(--color-primary);
  }
}
</style>
