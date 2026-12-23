<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

const props = withDefaults(
  defineProps<{
    leftCollapsed?: boolean;
    rightCollapsed?: boolean;
    leftWidth?: number;
    rightWidth?: number;
    minPanelWidth?: number;
    maxPanelWidth?: number;
  }>(),
  {
    leftCollapsed: false,
    rightCollapsed: false,
    leftWidth: 320,
    rightWidth: 360,
    minPanelWidth: 240,
    maxPanelWidth: 560,
  },
);

const emit = defineEmits<{
  'update:leftCollapsed': [value: boolean];
  'update:rightCollapsed': [value: boolean];
  'update:leftWidth': [value: number];
  'update:rightWidth': [value: number];
  resize: [];
}>();

const MIN_PANEL_WIDTH = () => props.minPanelWidth;
const MAX_PANEL_WIDTH = () => props.maxPanelWidth;

const centerRef = ref<HTMLElement | null>(null);
const isDragging = ref(false);
let resizeObserver: ResizeObserver | null = null;

type DragSide = 'left' | 'right';
let activeDrag: DragSide | null = null;
let dragStartX = 0;
let dragStartWidth = 0;

function clampWidth(width: number) {
  return Math.min(MAX_PANEL_WIDTH(), Math.max(MIN_PANEL_WIDTH(), width));
}

function notifyResize() {
  emit('resize');
}

function onMouseMove(event: MouseEvent) {
  if (!activeDrag) return;
  const deltaX = event.clientX - dragStartX;

  if (activeDrag === 'left') {
    emit('update:leftWidth', clampWidth(dragStartWidth + deltaX));
  } else {
    emit('update:rightWidth', clampWidth(dragStartWidth - deltaX));
  }
  notifyResize();
}

function stopDrag() {
  activeDrag = null;
  isDragging.value = false;
  document.removeEventListener('mousemove', onMouseMove);
  document.removeEventListener('mouseup', stopDrag);
  document.body.style.cursor = '';
  document.body.style.removeProperty('user-select');
}

function startDrag(side: DragSide, event: MouseEvent) {
  if (side === 'left' && props.leftCollapsed) return;
  if (side === 'right' && props.rightCollapsed) return;

  event.preventDefault();
  activeDrag = side;
  isDragging.value = true;
  dragStartX = event.clientX;
  dragStartWidth = side === 'left' ? props.leftWidth : props.rightWidth;

  document.addEventListener('mousemove', onMouseMove);
  document.addEventListener('mouseup', stopDrag);
  document.body.style.cursor = 'col-resize';
  document.body.style.userSelect = 'none';
}

onMounted(() => {
  if (typeof ResizeObserver !== 'undefined' && centerRef.value) {
    resizeObserver = new ResizeObserver(() => {
      notifyResize();
    });
    resizeObserver.observe(centerRef.value);
  }
});

onBeforeUnmount(() => {
  stopDrag();
  resizeObserver?.disconnect();
  resizeObserver = null;
});

watch(
  () => [props.leftCollapsed, props.rightCollapsed, props.leftWidth, props.rightWidth],
  () => {
    requestAnimationFrame(() => {
      notifyResize();
    });
  },
);
</script>

<template>
  <div class="flex h-full min-h-0 w-full overflow-hidden">
    <div
      class="h-full flex-shrink-0 overflow-hidden"
      :class="isDragging ? '' : 'transition-[width] duration-300 ease-in-out'"
      :style="{ width: leftCollapsed ? '0px' : `${leftWidth}px` }"
    >
      <div
        class="bg-background flex h-full flex-col overflow-hidden rounded-lg"
        :style="{ width: `${leftWidth}px` }"
      >
        <slot name="left" />
      </div>
    </div>

    <div
      v-if="!leftCollapsed"
      class="script-editor-resize-handle"
      role="separator"
      aria-orientation="vertical"
      :title="$t('form-design.customBlock.unifiedEditor.resizePanel')"
      @mousedown="startDrag('left', $event)"
    />

    <div
      ref="centerRef"
      class="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden"
    >
      <slot name="center" />
    </div>

    <div
      v-if="!rightCollapsed"
      class="script-editor-resize-handle"
      role="separator"
      aria-orientation="vertical"
      :title="$t('form-design.customBlock.unifiedEditor.resizePanel')"
      @mousedown="startDrag('right', $event)"
    />

    <div
      class="h-full flex-shrink-0 overflow-hidden"
      :class="isDragging ? '' : 'transition-[width] duration-300 ease-in-out'"
      :style="{ width: rightCollapsed ? '0px' : `${rightWidth}px` }"
    >
      <div
        class="bg-background flex h-full flex-col overflow-hidden rounded-lg"
        :style="{ width: `${rightWidth}px` }"
      >
        <slot name="right" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.script-editor-resize-handle {
  position: relative;
  z-index: 2;
  flex-shrink: 0;
  width: 6px;
  margin: 0 -1px;
  cursor: col-resize;
  touch-action: none;
}

.script-editor-resize-handle::after {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 2px;
  content: '';
  background-color: transparent;
  border-radius: 1px;
  transform: translateX(-50%);
  transition: background-color 0.15s ease;
}

.script-editor-resize-handle:hover::after,
.script-editor-resize-handle:active::after {
  background-color: var(--el-color-primary-light-5);
}
</style>
