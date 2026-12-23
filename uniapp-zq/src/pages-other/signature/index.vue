<template>
  <view class="signature-page" :style="themeVars">
    <!-- 导航栏 -->
    <zq-navbar
      :title="t('form.signatureTitle')"
      show-back
    />
    
    <view class="signature-page__content">
      <!-- 提示信息 -->
      <zq-notice-bar
        type="primary"
        :text="t('form.signatureTip')"
        left-icon="info"
        :wrapable="true"
      />
      
      <!-- 签名画布区域 -->
      <view class="signature-page__canvas-area">
        <view 
          ref="canvasContainer"
          class="signature-page__canvas-wrapper"
          :style="canvasStyle"
        >
          <canvas
            canvas-id="signatureCanvas"
            id="signatureCanvas"
            class="signature-page__canvas"
            :style="canvasStyle"
            :disable-scroll="true"
            @touchstart="handleTouchStart"
            @touchmove="handleTouchMove"
            @touchend="handleTouchEnd"
          />
          
          <!-- 占位提示 -->
          <view v-if="!hasSignature" class="signature-page__placeholder">
            <text class="signature-page__placeholder-text">{{ t('form.signHere') }}</text>
          </view>
          
          <!-- 引导线 -->
          <view class="signature-page__guide-line" />
        </view>
      </view>
      
      <!-- 底部工具栏 -->
      <view class="signature-page__toolbar">
        <view class="signature-page__tool-item" @click="handleClear">
          <zq-icon name="eraser" :size="24" color="var(--color-text-secondary)" />
          <text class="signature-page__tool-text">{{ t('form.clearSignature') }}</text>
        </view>
        <view class="signature-page__tool-divider" />
        <view class="signature-page__tool-item" @click="handleUndo">
          <zq-icon name="undo-2" :size="24" color="var(--color-text-secondary)" />
          <text class="signature-page__tool-text">{{ t('form.undo') }}</text>
        </view>
        <view class="signature-page__tool-divider" />
        <view 
          class="signature-page__tool-item signature-page__tool-item--confirm"
          :class="{ 'signature-page__tool-item--disabled': !hasSignature || isUploading }"
          @click="handleConfirm"
        >
          <zq-icon name="check" :size="24" :color="(!hasSignature || isUploading) ? 'var(--color-text-disabled)' : 'var(--color-primary)'" />
          <text class="signature-page__tool-text signature-page__tool-text--confirm">{{ t('common.confirm') }}</text>
        </view>
      </view>
    </view>
    
    <!-- 上传中遮罩 -->
    <view v-if="isUploading" class="signature-page__loading">
      <zq-loading size="large" />
      <text class="signature-page__loading-text">{{ t('form.uploading') }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { uploadFile } from '@/api/file'

const { t } = useI18n()
const { themeVars } = useTheme()

// 配置参数
const config = ref({
  penColor: '#000000',
  penWidth: 3,
  backgroundColor: '#ffffff'
})

// 状态
const hasSignature = ref(false)
const isUploading = ref(false)
const isDrawing = ref(false)
const canvasReady = ref(false)
let ctx = null
let lastX = 0
let lastY = 0
let canvasWidth = 0
let canvasHeight = 0

// 计算画布高度（使用系统信息）
const canvasStyle = computed(() => {
  const systemInfo = uni.getSystemInfoSync()
  // 画布高度 = 屏幕高度 - 导航栏(88rpx) - 状态栏 - 提示区(约100rpx) - 工具栏(约150rpx) - 边距
  const navHeight = 44 + systemInfo.statusBarHeight
  const otherHeight = 200 // 提示区 + 工具栏 + 边距
  const height = systemInfo.windowHeight - navHeight - otherHeight
  return {
    width: '100%',
    height: `${Math.max(height, 300)}px`
  }
})

// 历史记录（用于撤销）
const history = ref([])
const maxHistory = 20

// 页面加载
onLoad((options) => {
  if (options.params) {
    try {
      const params = JSON.parse(decodeURIComponent(options.params))
      config.value = { ...config.value, ...params }
    } catch (e) {
      console.error('Parse params failed:', e)
    }
  }
})

// 初始化画布
function initCanvas() {
  const query = uni.createSelectorQuery()
  query.select('#signatureCanvas').boundingClientRect(rect => {
    if (rect) {
      canvasWidth = rect.width
      canvasHeight = rect.height
      
      ctx = uni.createCanvasContext('signatureCanvas')
      ctx.setStrokeStyle(config.value.penColor)
      ctx.setLineWidth(config.value.penWidth)
      ctx.setLineCap('round')
      ctx.setLineJoin('round')
      
      // 填充背景
      if (config.value.backgroundColor !== 'transparent') {
        ctx.setFillStyle(config.value.backgroundColor)
        ctx.fillRect(0, 0, canvasWidth, canvasHeight)
        ctx.draw()
      }
    }
  }).exec()
}

// 保存当前状态到历史
function saveToHistory() {
  if (history.value.length >= maxHistory) {
    history.value.shift()
  }
  
  return new Promise((resolve) => {
    uni.canvasGetImageData({
      canvasId: 'signatureCanvas',
      x: 0,
      y: 0,
      width: canvasWidth,
      height: canvasHeight,
      success: (res) => {
        history.value.push(res.data)
        resolve()
      },
      fail: () => resolve()
    })
  })
}

// 触摸开始
function handleTouchStart(e) {
  if (!ctx) return
  
  // 保存当前状态
  if (hasSignature.value) {
    saveToHistory()
  }
  
  isDrawing.value = true
  const touch = e.touches[0]
  lastX = touch.x
  lastY = touch.y
  
  // 开始新路径
  ctx.beginPath()
  ctx.moveTo(lastX, lastY)
}

// 触摸移动
function handleTouchMove(e) {
  if (!isDrawing.value || !ctx) return
  
  const touch = e.touches[0]
  const currentX = touch.x
  const currentY = touch.y
  
  ctx.lineTo(currentX, currentY)
  ctx.stroke()
  ctx.draw(true)
  
  // 继续路径
  ctx.beginPath()
  ctx.moveTo(currentX, currentY)
  
  lastX = currentX
  lastY = currentY
  hasSignature.value = true
}

// 触摸结束
function handleTouchEnd() {
  isDrawing.value = false
}

// 清除签名
function handleClear() {
  if (!ctx) return
  
  // 保存当前状态
  if (hasSignature.value) {
    saveToHistory()
  }
  
  ctx.clearRect(0, 0, canvasWidth, canvasHeight)
  
  // 重新填充背景
  if (config.value.backgroundColor !== 'transparent') {
    ctx.setFillStyle(config.value.backgroundColor)
    ctx.fillRect(0, 0, canvasWidth, canvasHeight)
  }
  ctx.draw()
  
  hasSignature.value = false
}

// 撤销
function handleUndo() {
  if (history.value.length === 0) {
    uni.showToast({
      title: t('form.noMoreUndo'),
      icon: 'none'
    })
    return
  }
  
  const lastState = history.value.pop()
  
  uni.canvasPutImageData({
    canvasId: 'signatureCanvas',
    x: 0,
    y: 0,
    width: canvasWidth,
    height: canvasHeight,
    data: lastState,
    success: () => {
      // 检查是否还有签名
      checkHasSignature(lastState)
    }
  })
}

// 检查是否有签名内容
function checkHasSignature(imageData) {
  // 简单检查：如果所有像素都是背景色，则没有签名
  const bgColor = config.value.backgroundColor === 'transparent' ? [0, 0, 0, 0] : hexToRgba(config.value.backgroundColor)
  let hasDiff = false
  
  for (let i = 0; i < imageData.length; i += 4) {
    if (
      Math.abs(imageData[i] - bgColor[0]) > 10 ||
      Math.abs(imageData[i + 1] - bgColor[1]) > 10 ||
      Math.abs(imageData[i + 2] - bgColor[2]) > 10
    ) {
      hasDiff = true
      break
    }
  }
  
  hasSignature.value = hasDiff
}

// 十六进制颜色转 RGBA
function hexToRgba(hex) {
  const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex)
  return result ? [
    parseInt(result[1], 16),
    parseInt(result[2], 16),
    parseInt(result[3], 16),
    255
  ] : [255, 255, 255, 255]
}

// 确认签名
async function handleConfirm() {
  if (!hasSignature.value) {
    uni.showToast({
      title: t('form.pleaseSign'),
      icon: 'none'
    })
    return
  }
  
  try {
    isUploading.value = true
    
    // 将画布转为临时文件
    const tempFilePath = await new Promise((resolve, reject) => {
      uni.canvasToTempFilePath({
        canvasId: 'signatureCanvas',
        fileType: 'png',
        quality: 1,
        success: (res) => resolve(res.tempFilePath),
        fail: reject
      })
    })
    
    // 上传文件
    const result = await uploadFile(tempFilePath, { source: 'form' })
    
    if (result?.id) {
      // 通过事件总线传递结果
      uni.$emit('signatureComplete', result.id)
      
      uni.showToast({
        title: t('form.signSuccess'),
        icon: 'success'
      })
      
      setTimeout(() => {
        uni.navigateBack()
      }, 500)
    }
  } catch (error) {
    console.error('Upload signature failed:', error)
    uni.showToast({
      title: t('form.uploadFailed'),
      icon: 'none'
    })
  } finally {
    isUploading.value = false
  }
}

onMounted(() => {
  setTimeout(() => {
    initCanvas()
  }, 300)
})

onUnmounted(() => {
  // 如果没有完成签名，发送空结果
  uni.$emit('signatureComplete', null)
})
</script>

<style lang="scss" scoped>
.signature-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-page);
}

.signature-page__content {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 24rpx;
  gap: 24rpx;
}

.signature-page__canvas-area {
  display: flex;
  flex-direction: column;
}

.signature-page__canvas-wrapper {
  position: relative;
  background-color: #fff;
  border-radius: 40rpx;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.signature-page__canvas {
  display: block;
}

.signature-page__placeholder {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  pointer-events: none;
}

.signature-page__placeholder-text {
  font-size: 32rpx;
  color: var(--color-text-placeholder);
  opacity: 0.5;
}

.signature-page__guide-line {
  position: absolute;
  bottom: 30%;
  left: 10%;
  right: 10%;
  height: 2rpx;
  background: linear-gradient(90deg, transparent, var(--color-border), transparent);
  pointer-events: none;
}

.signature-page__toolbar {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 24rpx;
  padding: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
}

.signature-page__tool-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  padding: 16rpx 48rpx;
  
  &:active {
    opacity: 0.7;
  }
  
  &--disabled {
    opacity: 0.5;
    pointer-events: none;
  }
}

.signature-page__tool-text {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  
  &--confirm {
    color: var(--color-primary);
  }
}

.signature-page__tool-divider {
  width: 2rpx;
  height: 60rpx;
  background-color: var(--color-border);
  margin: 0 24rpx;
}

.signature-page__loading {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 24rpx;
  background-color: rgba(255, 255, 255, 0.9);
  z-index: 999;
}

.signature-page__loading-text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}
</style>
