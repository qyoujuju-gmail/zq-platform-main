<script setup lang="ts">
import type { WhiteboardData, WhiteboardProps } from './types';

import { nextTick, onBeforeUnmount, watch } from 'vue';

import { useWhiteboardStore } from './store/whiteboard-store';

import ConnectorToolbar from './components/ConnectorToolbar.vue';
import ContextMenu from './components/ContextMenu.vue';
import DirectionHandles from './components/DirectionHandles.vue';
import Minimap from './components/Minimap.vue';
import SelectionToolbar from './components/SelectionToolbar.vue';
import WhiteboardCanvas from './components/WhiteboardCanvas.vue';
import WhiteboardHeader from './components/WhiteboardHeader.vue';
import UndoRedoControls from './components/UndoRedoControls.vue';
import WhiteboardToolbar from './components/WhiteboardToolbar.vue';
import ZoomControls from './components/ZoomControls.vue';

const props = withDefaults(defineProps<WhiteboardProps>(), {
  modelValue: undefined,
  readonly: false,
  width: '100%',
  height: '100%',
});

const emit = defineEmits<{
  'update:modelValue': [data: WhiteboardData];
  change: [data: WhiteboardData];
  save: [data: WhiteboardData];
}>();

const store = useWhiteboardStore();
let initialDataLoaded = false;

watch(
  [() => store.isCanvasReady, () => props.modelValue],
  async ([ready, data]) => {
    if (ready && !initialDataLoaded && data) {
      initialDataLoaded = true;
      await nextTick();
      await store.loadFromJSON(data);
    }
  },
  { immediate: true },
);

watch(
  () => props.readonly,
  (val) => {
    store.isReadonly = val;
    const canvas = store.getCanvas();
    if (canvas) {
      canvas.selection = !val;
      canvas.forEachObject((obj) => {
        obj.selectable = !val;
        obj.evented = !val;
      });
      canvas.requestRenderAll();
    }
  },
  { immediate: true },
);

function handleSave() {
  const data = store.toJSON();
  emit('update:modelValue', data);
  emit('change', data);
  emit('save', data);
}

function handleExport(format: string) {
  switch (format) {
    case 'png':
      store.exportPNG();
      break;
    case 'svg':
      store.exportSVG();
      break;
    case 'json':
      store.exportJSON();
      break;
  }
}

function getJSON(): WhiteboardData {
  return store.toJSON();
}

function getThumbnail(): string {
  return store.getThumbnail();
}

onBeforeUnmount(() => {
  store.destroy();
});

defineExpose({
  getJSON,
  getThumbnail,
  save: handleSave,
});
</script>

<template>
  <div
    class="zq-whiteboard"
    :style="{
      width: typeof width === 'number' ? `${width}px` : width,
      height: typeof height === 'number' ? `${height}px` : height,
    }"
  >
    <WhiteboardCanvas />

    <template v-if="!readonly">
      <WhiteboardHeader @save="handleSave" @export="handleExport" />
      <WhiteboardToolbar />
      <SelectionToolbar />
      <ConnectorToolbar />
      <DirectionHandles />
      <ContextMenu />
    </template>

    <Minimap />

    <div class="zq-whiteboard__bottom-left">
      <UndoRedoControls v-if="!readonly" />
      <ZoomControls />
    </div>
  </div>
</template>

<style scoped>
.zq-whiteboard {
  position: relative;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}

.zq-whiteboard__bottom-left {
  position: absolute;
  bottom: 12px;
  left: 12px;
  z-index: 10;
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>
