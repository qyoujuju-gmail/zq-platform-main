<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { useWhiteboardStore } from '../store/whiteboard-store';

const store = useWhiteboardStore();

const minimapCanvas = ref<HTMLCanvasElement>();
const containerRef = ref<HTMLElement>();
const MINIMAP_W = 160;
const MINIMAP_H = 100;

let renderTimer: ReturnType<typeof setTimeout> | null = null;
let isDestroyed = false;

function getBgColor(): string {
  const el = containerRef.value;
  if (!el) return '#ffffff';
  return getComputedStyle(el).backgroundColor || '#ffffff';
}

function render() {
  const canvas = store.getCanvas();
  const ctx = minimapCanvas.value?.getContext('2d');
  if (!canvas || !ctx) return;

  ctx.clearRect(0, 0, MINIMAP_W, MINIMAP_H);
  ctx.fillStyle = getBgColor();
  ctx.fillRect(0, 0, MINIMAP_W, MINIMAP_H);

  const objects = canvas.getObjects();
  if (objects.length === 0) return;

  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const obj of objects) {
    const b = obj.getBoundingRect();
    minX = Math.min(minX, b.left);
    minY = Math.min(minY, b.top);
    maxX = Math.max(maxX, b.left + b.width);
    maxY = Math.max(maxY, b.top + b.height);
  }

  const contentW = maxX - minX || 1;
  const contentH = maxY - minY || 1;
  const pad = 10;
  const scale = Math.min(
    (MINIMAP_W - pad * 2) / contentW,
    (MINIMAP_H - pad * 2) / contentH,
  );

  ctx.save();
  ctx.translate(pad, pad);
  ctx.scale(scale, scale);
  ctx.translate(-minX, -minY);

  for (const obj of objects) {
    const b = obj.getBoundingRect();
    ctx.fillStyle = '#94a3b8';
    ctx.globalAlpha = 0.5;
    ctx.fillRect(b.left, b.top, b.width, b.height);
  }

  const vpt = canvas.viewportTransform;
  if (vpt) {
    const zoom = canvas.getZoom();
    const vpLeft = -vpt[4] / zoom;
    const vpTop = -vpt[5] / zoom;
    const vpWidth = canvas.getWidth() / zoom;
    const vpHeight = canvas.getHeight() / zoom;

    ctx.globalAlpha = 1;
    ctx.strokeStyle = '#6366f1';
    ctx.lineWidth = 2 / scale;
    ctx.strokeRect(vpLeft, vpTop, vpWidth, vpHeight);
  }

  ctx.restore();
}

function scheduleRender() {
  if (isDestroyed) return;
  if (renderTimer) clearTimeout(renderTimer);
  renderTimer = setTimeout(() => render(), 100);
}

function onCanvasChanged() {
  scheduleRender();
}

let attachedCanvas: any = null;

function attachCanvasListeners() {
  const canvas = store.getCanvas();
  if (canvas && canvas !== attachedCanvas) {
    attachedCanvas = canvas;
    canvas.on('object:added', onCanvasChanged);
    canvas.on('object:removed', onCanvasChanged);
    canvas.on('object:modified', onCanvasChanged);
    render();
  }
}

watch(() => store.viewport, scheduleRender, { deep: true });
watch(() => store.selectionVersion, scheduleRender);
watch(
  () => store.isCanvasReady,
  (ready) => {
    if (ready) attachCanvasListeners();
  },
  { immediate: true },
);

onMounted(() => {
  attachCanvasListeners();
});

onBeforeUnmount(() => {
  isDestroyed = true;
  if (renderTimer) clearTimeout(renderTimer);
  if (attachedCanvas) {
    attachedCanvas.off('object:added', onCanvasChanged);
    attachedCanvas.off('object:removed', onCanvasChanged);
    attachedCanvas.off('object:modified', onCanvasChanged);
    attachedCanvas = null;
  }
});
</script>

<template>
  <div ref="containerRef" class="wb-minimap">
    <canvas
      ref="minimapCanvas"
      :width="MINIMAP_W"
      :height="MINIMAP_H"
    />
  </div>
</template>

<style scoped>
.wb-minimap {
  position: absolute;
  right: 12px;
  bottom: 52px;
  z-index: 10;
  overflow: hidden;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.wb-minimap canvas {
  display: block;
  background: var(--el-bg-color);
}
</style>
