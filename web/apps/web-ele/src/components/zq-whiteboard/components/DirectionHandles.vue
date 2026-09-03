<script setup lang="ts">
import type { Component } from 'vue';

import { onBeforeUnmount, ref, shallowRef, watch } from 'vue';

import * as fabric from 'fabric';

import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Circle,
  Diamond,
  Hexagon,
  RectangleHorizontal,
  Square,
  Triangle,
} from '@vben/icons';

import { useWhiteboardStore } from '../store/whiteboard-store';
import { ShapeSubType, ToolType } from '../types';

type Direction = 'top' | 'right' | 'bottom' | 'left';

const SHAPE_ICON_MAP: Partial<Record<ShapeSubType, Component>> = {
  [ShapeSubType.Rect]: Square,
  [ShapeSubType.RoundedRect]: RectangleHorizontal,
  [ShapeSubType.Circle]: Circle,
  [ShapeSubType.Diamond]: Diamond,
  [ShapeSubType.Triangle]: Triangle,
  [ShapeSubType.Hexagon]: Hexagon,
};

const DIR_ICON_MAP: Record<Direction, Component> = {
  top: ChevronUp,
  right: ChevronRight,
  bottom: ChevronDown,
  left: ChevronLeft,
};

const QUICK_SHAPES: ShapeSubType[] = [
  ShapeSubType.Rect,
  ShapeSubType.RoundedRect,
  ShapeSubType.Circle,
  ShapeSubType.Diamond,
  ShapeSubType.Triangle,
  ShapeSubType.Hexagon,
];

const store = useWhiteboardStore();
const visible = ref(false);
const hoveredObj = shallowRef<fabric.FabricObject | null>(null);

const handles = ref<Record<Direction, { x: number; y: number }>>({
  top: { x: 0, y: 0 },
  right: { x: 0, y: 0 },
  bottom: { x: 0, y: 0 },
  left: { x: 0, y: 0 },
});

const activePanel = ref<Direction | null>(null);
const panelPos = ref({ x: 0, y: 0 });

const HANDLE_OFFSET = 30;

let attachedCanvas: fabric.Canvas | null = null;
let hideTimer: ReturnType<typeof setTimeout> | null = null;

function clearHideTimer() {
  if (hideTimer) {
    clearTimeout(hideTimer);
    hideTimer = null;
  }
}

function scheduleHide(delay = 200) {
  clearHideTimer();
  hideTimer = setTimeout(() => {
    visible.value = false;
    hoveredObj.value = null;
    activePanel.value = null;
  }, delay);
}

function updateHandlePositions(obj: fabric.FabricObject) {
  const bound = obj.getBoundingRect();
  const cx = bound.left + bound.width / 2;
  const cy = bound.top + bound.height / 2;

  handles.value = {
    top: { x: cx, y: bound.top - HANDLE_OFFSET },
    bottom: { x: cx, y: bound.top + bound.height + HANDLE_OFFSET },
    left: { x: bound.left - HANDLE_OFFSET, y: cy },
    right: { x: bound.left + bound.width + HANDLE_OFFSET, y: cy },
  };
}

function shouldShowHandles(obj: fabric.FabricObject): boolean {
  if ((obj as any).isConnector) return false;
  if ((obj as any).isDynamicConnector) return false;
  if ((obj as any).isConnectorLabel) return false;
  if (obj instanceof fabric.ActiveSelection) return false;
  if (obj instanceof fabric.IText || obj instanceof fabric.Textbox) return false;
  return true;
}

function isTextEditing(): boolean {
  const canvas = store.getCanvas();
  if (!canvas) return false;
  const active = canvas.getActiveObject();
  return active instanceof fabric.Textbox && (active as any).isEditing;
}

function onObjectMouseOver(e: any) {
  if (store.currentTool !== ToolType.Select) return;
  if (isTextEditing()) return;
  const target = e.target;
  if (!target || !shouldShowHandles(target)) return;

  clearHideTimer();
  hoveredObj.value = target;
  updateHandlePositions(target);
  visible.value = true;
}

function onObjectMouseOut() {
  scheduleHide(400);
}

function onObjectMoving(e: any) {
  if (e.target === hoveredObj.value) {
    visible.value = false;
    activePanel.value = null;
  }
}

function onViewportChanged() {
  visible.value = false;
  hoveredObj.value = null;
  activePanel.value = null;
}

function onCanvasEvents() {
  const canvas = store.getCanvas();
  if (!canvas || canvas === attachedCanvas) return;

  if (attachedCanvas) {
    attachedCanvas.off('mouse:over', onObjectMouseOver);
    attachedCanvas.off('mouse:out', onObjectMouseOut);
    attachedCanvas.off('object:moving', onObjectMoving);
    attachedCanvas.off('mouse:down', onCanvasMouseDown);
    attachedCanvas.off('object:scaling', onViewportChanged);
    attachedCanvas.off('object:rotating', onViewportChanged);
  }

  attachedCanvas = canvas;
  canvas.on('mouse:over', onObjectMouseOver);
  canvas.on('mouse:out', onObjectMouseOut);
  canvas.on('object:moving', onObjectMoving);
  canvas.on('mouse:down', onCanvasMouseDown);
  canvas.on('object:scaling', onViewportChanged);
  canvas.on('object:rotating', onViewportChanged);
}

function onCanvasMouseDown() {
  visible.value = false;
  hoveredObj.value = null;
  activePanel.value = null;
}

function handleArrowEnter(dir: Direction) {
  clearHideTimer();
  activePanel.value = dir;

  const h = handles.value[dir];
  const PANEL_W = 200;
  const PANEL_H = 100;

  switch (dir) {
    case 'top':
      panelPos.value = { x: h.x - PANEL_W / 2, y: h.y - PANEL_H - 12 };
      break;
    case 'bottom':
      panelPos.value = { x: h.x - PANEL_W / 2, y: h.y + 12 };
      break;
    case 'left':
      panelPos.value = { x: h.x - PANEL_W - 12, y: h.y - PANEL_H / 2 };
      break;
    case 'right':
      panelPos.value = { x: h.x + 12, y: h.y - PANEL_H / 2 };
      break;
  }
}

function handleArrowLeave() {
  scheduleHide(300);
}

function handlePanelEnter() {
  clearHideTimer();
}

function handlePanelLeave() {
  scheduleHide(200);
}

function handleShapeSelect(dir: Direction, subType: ShapeSubType) {
  if (!hoveredObj.value) return;
  store.addConnectedShape(hoveredObj.value, dir, subType);
  activePanel.value = null;
  visible.value = false;
  hoveredObj.value = null;
}

function handleArrowClick(dir: Direction) {
  if (!hoveredObj.value) return;
  const sourceSubType = (hoveredObj.value as any).shapeSubType || ShapeSubType.Rect;
  store.addConnectedShape(hoveredObj.value, dir, sourceSubType);
  activePanel.value = null;
  visible.value = false;
  hoveredObj.value = null;
}

watch(() => store.isCanvasReady, (ready) => {
  if (ready) onCanvasEvents();
}, { immediate: true });

watch(() => store.currentTool, (tool) => {
  if (tool !== ToolType.Select) {
    visible.value = false;
    activePanel.value = null;
  }
});

watch(() => store.viewport, () => {
  if (visible.value) {
    visible.value = false;
    hoveredObj.value = null;
    activePanel.value = null;
  }
}, { deep: true });

onBeforeUnmount(() => {
  clearHideTimer();
  if (attachedCanvas) {
    attachedCanvas.off('mouse:over', onObjectMouseOver);
    attachedCanvas.off('mouse:out', onObjectMouseOut);
    attachedCanvas.off('object:moving', onObjectMoving);
    attachedCanvas.off('mouse:down', onCanvasMouseDown);
    attachedCanvas.off('object:scaling', onViewportChanged);
    attachedCanvas.off('object:rotating', onViewportChanged);
  }
});
</script>

<template>
  <div v-if="visible" class="dir-handles" @mouseenter="clearHideTimer" @mouseleave="handleArrowLeave">
    <button
      v-for="dir in (['top', 'right', 'bottom', 'left'] as Direction[])"
      :key="dir"
      class="dir-handles__arrow"
      :class="`dir-handles__arrow--${dir}`"
      :style="{ left: `${handles[dir].x}px`, top: `${handles[dir].y}px` }"
      @mouseenter="handleArrowEnter(dir)"
      @mouseleave="handleArrowLeave"
      @click.stop="handleArrowClick(dir)"
      @mousedown.prevent.stop
      @pointerdown.prevent.stop
    >
      <component :is="DIR_ICON_MAP[dir]" class="dir-handles__arrow-icon" />
    </button>

    <div
      v-if="activePanel"
      class="dir-handles__panel"
      :style="{ left: `${panelPos.x}px`, top: `${panelPos.y}px` }"
      @mouseenter="handlePanelEnter"
      @mouseleave="handlePanelLeave"
      @mousedown.prevent.stop
      @pointerdown.prevent.stop
    >
      <div class="dir-handles__panel-grid">
        <button
          v-for="st in QUICK_SHAPES"
          :key="st"
          class="dir-handles__shape-btn"
          @click.stop="handleShapeSelect(activePanel!, st)"
        >
          <component :is="SHAPE_ICON_MAP[st]" class="dir-handles__shape-icon" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dir-handles {
  position: absolute;
  inset: 0;
  z-index: 12;
  pointer-events: none;
}

.dir-handles__arrow {
  position: absolute;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  background: var(--el-bg-color);
  border: 1.5px solid #4a90d9;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  cursor: pointer;
  pointer-events: auto;
  opacity: 0.65;
  transition: all 0.15s ease;
  box-shadow: 0 1px 4px rgb(0 0 0 / 10%);
}

.dir-handles__arrow:hover {
  opacity: 1;
  background: #4a90d9;
  border-color: #4a90d9;
  transform: translate(-50%, -50%) scale(1.15);
}

.dir-handles__arrow:hover .dir-handles__arrow-icon {
  color: #fff;
}

.dir-handles__arrow-icon {
  width: 14px;
  height: 14px;
  color: #4a90d9;
  transition: color 0.15s;
}

.dir-handles__panel {
  position: absolute;
  z-index: 16;
  padding: 8px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgb(0 0 0 / 12%), 0 0 1px rgb(0 0 0 / 8%);
  pointer-events: auto;
}

.dir-handles__panel-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 4px;
}

.dir-handles__shape-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 36px;
  padding: 0;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.12s;
}

.dir-handles__shape-btn:hover {
  background: var(--el-fill-color-light);
  border-color: var(--el-border-color);
}

.dir-handles__shape-icon {
  width: 20px;
  height: 20px;
  color: var(--el-text-color-primary);
}
</style>
