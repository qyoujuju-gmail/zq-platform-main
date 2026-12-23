<template>
  <view class="signature-pad" :style="themeVars">
    <!-- 签名画布 -->
    <view class="signature-canvas-wrapper">
      <canvas
        canvas-id="signatureCanvas"
        :id="canvasId"
        class="signature-canvas"
        :disable-scroll="true"
        @touchstart="handleTouchStart"
        @touchmove="handleTouchMove"
        @touchend="handleTouchEnd"
      />
      
      <!-- 占位提示 -->
      <view v-if="!hasSignature" class="signature-placeholder">
        <text class="placeholder-icon">✍️</text>
        <text class="placeholder-text">{{ t('signaturePad.drawHere') }}</text>
      </view>
      
      <!-- 引导线 -->
      <view class="signature-guide-line" />
    </view>
    
    <!-- 操作按钮 -->
    <view class="signature-actions">
      <view class="action-row">
        <button
          class="action-button action-button--secondary"
          :disabled="!hasSignature"
          @tap="handleClear"
        >
          <text class="button-text">{{ t('signaturePad.clear') }}</text>
        </button>
        
        <button
          class="action-button action-button--primary"
          :disabled="!hasSignature || isUploading"
          :loading="isUploading"
          @tap="handleConfirm"
        >
          <text class="button-text">{{ isUploading ? t('signaturePad.uploading') : t('signaturePad.confirm') }}</text>
        </button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../../composables/useTheme'

const props = defineProps({
  // 画布宽度（rpx）
  width: {
    type: Number,
    default: 690
  },
  // 画布高度（rpx）
  height: {
    type: Number,
    default: 400
  },
  // 画笔颜色
  penColor: {
    type: String,
    default: '#000000'
  },
  // 画笔粗细
  penWidth: {
    type: Number,
    default: 3
  },
  // 背景颜色
  backgroundColor: {
    type: String,
    default: '#ffffff'
  },
  // 是否禁用
  disabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['confirm', 'clear'])

const { t } = useI18n()
const { themeVars } = useTheme()

// 生成唯一的 canvas ID
const canvasId = `signature-canvas-${Date.now()}`

// 状态
const hasSignature = ref(false)
const isUploading = ref(false)
const ctx = ref(null)
const canvasWidth = ref(0)
const canvasHeight = ref(0)

// 绘制状态
let isDrawing = false
let lastX = 0
let lastY = 0

// 初始化画布
onMounted(() => {
  setTimeout(() => {
    initCanvas()
  }, 100)
})

// 初始化画布
function initCanvas() {
  // 获取系统信息
  const systemInfo = uni.getSystemInfoSync()
  const pixelRatio = systemInfo.pixelRatio || 1
  
  // 将 rpx 转换为 px
  canvasWidth.value = uni.upx2px(props.width)
  canvasHeight.value = uni.upx2px(props.height)
  
  // 创建 canvas 上下文
  // #ifdef MP-WEIXIN || MP-ALIPAY || MP-BAIDU || MP-TOUTIAO || MP-QQ
  ctx.value = uni.createCanvasContext(canvasId)
  // #endif
  
  // #ifdef H5 || APP-PLUS
  ctx.value = uni.createCanvasContext(canvasId)
  // #endif
  
  if (!ctx.value) {
    console.error('Failed to create canvas context')
    return
  }
  
  // 设置画布样式
  ctx.value.setStrokeStyle(props.penColor)
  ctx.value.setLineWidth(props.penWidth)
  ctx.value.setLineCap('round')
  ctx.value.setLineJoin('round')
  
  // 绘制白色背景
  ctx.value.setFillStyle(props.backgroundColor)
  ctx.value.fillRect(0, 0, canvasWidth.value, canvasHeight.value)
  ctx.value.draw()
}

// 触摸开始
function handleTouchStart(e) {
  if (props.disabled || !ctx.value) return
  
  const touch = e.touches[0]
  const rect = getCanvasRect()
  
  lastX = touch.x - rect.left
  lastY = touch.y - rect.top
  isDrawing = true
}

// 触摸移动
function handleTouchMove(e) {
  if (!isDrawing || props.disabled || !ctx.value) return
  
  const touch = e.touches[0]
  const rect = getCanvasRect()
  
  const x = touch.x - rect.left
  const y = touch.y - rect.top
  
  // 绘制线条
  ctx.value.beginPath()
  ctx.value.moveTo(lastX, lastY)
  ctx.value.lineTo(x, y)
  ctx.value.stroke()
  ctx.value.draw(true)
  
  lastX = x
  lastY = y
  hasSignature.value = true
}

// 触摸结束
function handleTouchEnd() {
  isDrawing = false
}

// 获取画布位置
function getCanvasRect() {
  // 默认返回值
  return {
    left: 0,
    top: 0,
    width: canvasWidth.value,
    height: canvasHeight.value
  }
}

// 清除签名
function handleClear() {
  if (!ctx.value) return
  
  ctx.value.setFillStyle(props.backgroundColor)
  ctx.value.fillRect(0, 0, canvasWidth.value, canvasHeight.value)
  ctx.value.draw()
  
  hasSignature.value = false
  emit('clear')
}

// 确认签名
async function handleConfirm() {
  if (!hasSignature.value || isUploading.value) return
  
  try {
    isUploading.value = true
    
    // 导出图片
    const tempFilePath = await new Promise((resolve, reject) => {
      uni.canvasToTempFilePath({
        canvasId: canvasId,
        fileType: 'png',
        quality: 1,
        success: (res) => resolve(res.tempFilePath),
        fail: reject
      })
    })
    
    emit('confirm', {
      tempFilePath,
      width: canvasWidth.value,
      height: canvasHeight.value
    })
  } catch (error) {
    console.error('Export signature failed:', error)
    uni.showToast({
      title: t('signaturePad.exportFailed'),
      icon: 'none'
    })
  } finally {
    isUploading.value = false
  }
}

// 清理
onBeforeUnmount(() => {
  ctx.value = null
})
</script>

<style lang="scss" scoped>
.signature-pad {
  display: flex;
  flex-direction: column;
  width: 100%;
}

.signature-canvas-wrapper {
  position: relative;
  width: 690rpx;
  height: 400rpx;
  background-color: #ffffff;
  border-radius: 16rpx;
  overflow: hidden;
  box-shadow: 0 4rpx 20rpx rgba(0, 0, 0, 0.08);
}

.signature-canvas {
  width: 100%;
  height: 100%;
  touch-action: none;
}

.signature-placeholder {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: none;
  opacity: 0.4;
}

.placeholder-icon {
  font-size: 80rpx;
  margin-bottom: 16rpx;
}

.placeholder-text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.signature-guide-line {
  position: absolute;
  bottom: 35%;
  left: 15%;
  right: 15%;
  height: 2rpx;
  background: repeating-linear-gradient(
    90deg,
    var(--color-border) 0,
    var(--color-border) 16rpx,
    transparent 16rpx,
    transparent 32rpx
  );
  pointer-events: none;
  opacity: 0.3;
}

.signature-actions {
  margin-top: 24rpx;
}

.action-row {
  display: flex;
  gap: 24rpx;
}

.action-button {
  flex: 1;
  height: 88rpx;
  border-radius: 16rpx;
  border: none;
  font-size: 32rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s;
}

.action-button::after {
  border: none;
}

.action-button--secondary {
  background-color: var(--color-bg-card);
  color: var(--color-text-primary);
  border: 2rpx solid var(--color-border);
}

.action-button--secondary[disabled] {
  opacity: 0.4;
}

.action-button--primary {
  background: linear-gradient(135deg, var(--color-primary) 0%, var(--color-primary-light) 100%);
  color: #ffffff;
  box-shadow: 0 8rpx 24rpx rgba(64, 158, 255, 0.3);
}

.action-button--primary[disabled] {
  opacity: 0.5;
  box-shadow: none;
}

.button-text {
  font-size: 32rpx;
  font-weight: 600;
}
</style>
