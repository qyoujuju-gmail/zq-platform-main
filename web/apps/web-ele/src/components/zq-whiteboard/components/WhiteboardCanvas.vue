<script setup lang="ts">
import { onMounted, ref } from 'vue';

import { useWhiteboardStore } from '../store/whiteboard-store';

const containerRef = ref<HTMLElement>();
const canvasRef = ref<HTMLCanvasElement>();
const store = useWhiteboardStore();

onMounted(() => {
  if (canvasRef.value && containerRef.value) {
    store.initCanvas(canvasRef.value, containerRef.value);
  }
});
</script>

<template>
  <div ref="containerRef" class="wb-canvas-container">
    <canvas ref="canvasRef" />
  </div>
</template>

<style scoped>
.wb-canvas-container {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
}
</style>
