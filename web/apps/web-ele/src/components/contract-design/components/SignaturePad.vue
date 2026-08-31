<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue';

import { Eraser, RotateCcw } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElIcon } from 'element-plus';

const props = withDefaults(
  defineProps<{
    backgroundColor?: string;
    disabled?: boolean;
    height?: number;
    lineColor?: string;
    lineWidth?: number;
    modelValue?: string;
    width?: number;
  }>(),
  {
    width: 400,
    height: 200,
    lineWidth: 2,
    lineColor: '#000000',
    backgroundColor: '#ffffff',
    disabled: false,
    modelValue: '',
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'change', value: string): void;
}>();

const canvasRef = ref<HTMLCanvasElement | null>(null);
const isDrawing = ref(false);
const hasSignature = ref(false);
let ctx: CanvasRenderingContext2D | null = null;
let lastX = 0;
let lastY = 0;

// 初始化画布
const initCanvas = () => {
  if (!canvasRef.value) return;

  ctx = canvasRef.value.getContext('2d');
  if (!ctx) return;

  // 设置画布大小
  canvasRef.value.width = props.width;
  canvasRef.value.height = props.height;

  // 设置背景
  ctx.fillStyle = props.backgroundColor;
  ctx.fillRect(0, 0, props.width, props.height);

  // 设置画笔样式
  ctx.strokeStyle = props.lineColor;
  ctx.lineWidth = props.lineWidth;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // 如果有初始值，加载图片
  if (props.modelValue) {
    loadImage(props.modelValue);
  }
};

// 加载图片
const loadImage = (dataUrl: string) => {
  if (!ctx || !canvasRef.value) return;

  const img = new Image();
  img.addEventListener('load', () => {
    ctx!.fillStyle = props.backgroundColor;
    ctx!.fillRect(0, 0, props.width, props.height);
    ctx!.drawImage(img, 0, 0);
    hasSignature.value = true;
  });
  img.src = dataUrl;
};

// 获取坐标
const getCoordinates = (e: MouseEvent | TouchEvent) => {
  if (!canvasRef.value) return { x: 0, y: 0 };

  const rect = canvasRef.value.getBoundingClientRect();
  const scaleX = canvasRef.value.width / rect.width;
  const scaleY = canvasRef.value.height / rect.height;

  if ('touches' in e) {
    const touch = e.touches[0];
    return {
      x: (touch!.clientX - rect.left) * scaleX,
      y: (touch!.clientY - rect.top) * scaleY,
    };
  }

  return {
    x: (e.clientX - rect.left) * scaleX,
    y: (e.clientY - rect.top) * scaleY,
  };
};

// 开始绘制
const startDrawing = (e: MouseEvent | TouchEvent) => {
  if (props.disabled || !ctx) return;

  e.preventDefault();
  isDrawing.value = true;
  const { x, y } = getCoordinates(e);
  lastX = x;
  lastY = y;

  // 开始新路径
  ctx.beginPath();
  ctx.moveTo(x, y);
};

// 绘制中
const draw = (e: MouseEvent | TouchEvent) => {
  if (!isDrawing.value || props.disabled || !ctx) return;

  e.preventDefault();
  const { x, y } = getCoordinates(e);

  ctx.lineTo(x, y);
  ctx.stroke();

  lastX = x;
  lastY = y;
  hasSignature.value = true;
};

// 结束绘制
const stopDrawing = () => {
  if (!isDrawing.value) return;

  isDrawing.value = false;
  emitValue();
};

// 发送值
const emitValue = () => {
  if (!canvasRef.value) return;

  const dataUrl = canvasRef.value.toDataURL('image/png');
  emit('update:modelValue', dataUrl);
  emit('change', dataUrl);
};

// 清空画布
const clear = () => {
  if (!ctx || !canvasRef.value) return;

  ctx.fillStyle = props.backgroundColor;
  ctx.fillRect(0, 0, props.width, props.height);
  hasSignature.value = false;
  emit('update:modelValue', '');
  emit('change', '');
};

// 撤销（简单实现：清空）
const undo = () => {
  clear();
};

// 获取签名数据
const getSignatureData = () => {
  if (!canvasRef.value || !hasSignature.value) return '';
  return canvasRef.value.toDataURL('image/png');
};

// 检查是否为空
const isEmpty = () => !hasSignature.value;

// 监听 modelValue 变化
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal && canvasRef.value) {
      loadImage(newVal);
    } else if (!newVal) {
      clear();
    }
  },
);

// 暴露方法
defineExpose({
  clear,
  getSignatureData,
  isEmpty,
});

onMounted(() => {
  initCanvas();

  // 添加全局事件监听
  window.addEventListener('mouseup', stopDrawing);
  window.addEventListener('touchend', stopDrawing);
});

onUnmounted(() => {
  window.removeEventListener('mouseup', stopDrawing);
  window.removeEventListener('touchend', stopDrawing);
});
</script>

<template>
  <div class="signature-pad">
    <div
      class="canvas-container"
      :class="{ disabled }"
      :style="{ width: `${width}px`, height: `${height}px` }"
    >
      <canvas
        ref="canvasRef"
        :width="width"
        :height="height"
        @mousedown="startDrawing"
        @mousemove="draw"
        @mouseup="stopDrawing"
        @mouseleave="stopDrawing"
        @touchstart.prevent="startDrawing"
        @touchmove.prevent="draw"
        @touchend.prevent="stopDrawing"
      ></canvas>

      <!-- 提示文字 -->
      <div v-if="!hasSignature && !disabled" class="placeholder">
        {{ $t('contract-design.signHere') }}
      </div>
    </div>

    <!-- 操作按钮 -->
    <div v-if="!disabled" class="actions mt-2 flex justify-end gap-2">
      <ElButton size="small" @click="undo">
        <ElIcon class="mr-1"><RotateCcw /></ElIcon>
        {{ $t('contract-design.undo') }}
      </ElButton>
      <ElButton size="small" @click="clear">
        <ElIcon class="mr-1"><Eraser /></ElIcon>
        {{ $t('contract-design.clear') }}
      </ElButton>
    </div>
  </div>
</template>

<style scoped>
.signature-pad {
  display: inline-block;
}

.canvas-container {
  position: relative;
  overflow: hidden;
  touch-action: none; /* 禁用默认触摸行为，确保签名流畅 */
  cursor: crosshair;
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
}

.canvas-container.disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.canvas-container canvas {
  display: block;
}

.placeholder {
  position: absolute;
  top: 50%;
  left: 50%;
  font-size: 14px;
  color: var(--el-text-color-placeholder);
  pointer-events: none;
  user-select: none;
  transform: translate(-50%, -50%);
}
</style>
