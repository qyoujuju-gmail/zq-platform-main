<script setup lang="ts">
import type { Component } from 'vue';

import { computed, onBeforeUnmount, ref } from 'vue';

import {
  ArrowBigRight,
  ArrowBigUp,
  ArrowRight,
  Circle,
  Cloud,
  Cylinder,
  Diamond,
  Eraser,
  Hand,
  Heart,
  Hexagon,
  Highlighter,
  Image,
  MessageCircle,
  Minus,
  MousePointer2,
  Octagon,
  Parentheses,
  Pen,
  Pentagon,
  RectangleHorizontal,
  Spline,
  Square,
  Star,
  StickyNote,
  Triangle,
  Type,
} from '@vben/icons';
import { $t } from '@vben/locales';
import { ElDivider, ElTooltip } from 'element-plus';

import { TOOL_CONFIG } from '../constants';
import { useWhiteboardStore } from '../store/whiteboard-store';
import { ConnectorSubType, ShapeSubType, ToolType } from '../types';

const store = useWhiteboardStore();

const showShapeDropdown = ref(false);
const showConnectorDropdown = ref(false);

const CONNECTOR_SUBTYPES = [
  { key: ConnectorSubType.StraightLine, icon: Minus, label: 'whiteboard.connector.straightLine' },
  { key: ConnectorSubType.StraightArrow, icon: ArrowRight, label: 'whiteboard.connector.straightArrow' },
  { key: ConnectorSubType.ElbowConnector, icon: Spline, label: 'whiteboard.connector.elbowConnector' },
];

const currentConnectorIcon = computed(() => {
  const found = CONNECTOR_SUBTYPES.find(ct => ct.key === store.currentConnectorSubType);
  return found?.icon ?? Spline;
});

const ICON_MAP: Record<string, Component> = {
  MousePointer2,
  Hand,
  Pen,
  Highlighter,
  Eraser,
  Square,
  Minus,
  ArrowRight,
  Spline,
  Type,
  StickyNote,
  Image,
  Circle,
  Diamond,
  Triangle,
  Star,
  Hexagon,
  Pentagon,
  Octagon,
  Cylinder,
  ArrowBigRight,
  ArrowBigUp,
  RectangleHorizontal,
  Heart,
  Cloud,
  MessageCircle,
  Parentheses,
};

const SHAPE_ICON_MAP: Record<ShapeSubType, Component> = {
  [ShapeSubType.Rect]: Square,
  [ShapeSubType.RoundedRect]: RectangleHorizontal,
  [ShapeSubType.Circle]: Circle,
  [ShapeSubType.Diamond]: Diamond,
  [ShapeSubType.Triangle]: Triangle,
  [ShapeSubType.Star]: Star,
  [ShapeSubType.Hexagon]: Hexagon,
  [ShapeSubType.Pentagon]: Pentagon,
  [ShapeSubType.Octagon]: Octagon,
  [ShapeSubType.Parallelogram]: Parentheses,
  [ShapeSubType.Cylinder]: Cylinder,
  [ShapeSubType.ArrowRight]: ArrowBigRight,
  [ShapeSubType.ArrowUp]: ArrowBigUp,
  [ShapeSubType.Heart]: Heart,
  [ShapeSubType.Cloud]: Cloud,
  [ShapeSubType.ChatBubble]: MessageCircle,
};

const SHAPE_GRID: ShapeSubType[][] = [
  [ShapeSubType.Rect, ShapeSubType.RoundedRect, ShapeSubType.Circle, ShapeSubType.Diamond, ShapeSubType.Triangle, ShapeSubType.Star],
  [ShapeSubType.Hexagon, ShapeSubType.Pentagon, ShapeSubType.Octagon, ShapeSubType.Parallelogram, ShapeSubType.Cylinder, ShapeSubType.Heart],
  [ShapeSubType.ArrowRight, ShapeSubType.ArrowUp, ShapeSubType.Cloud, ShapeSubType.ChatBubble],
];

const SHAPE_LABELS: Record<ShapeSubType, string> = {
  [ShapeSubType.Rect]: 'whiteboard.shape.rect',
  [ShapeSubType.RoundedRect]: 'whiteboard.shape.roundedRect',
  [ShapeSubType.Circle]: 'whiteboard.shape.circle',
  [ShapeSubType.Diamond]: 'whiteboard.shape.diamond',
  [ShapeSubType.Triangle]: 'whiteboard.shape.triangle',
  [ShapeSubType.Star]: 'whiteboard.shape.star',
  [ShapeSubType.Hexagon]: 'whiteboard.shape.hexagon',
  [ShapeSubType.Pentagon]: 'whiteboard.shape.pentagon',
  [ShapeSubType.Octagon]: 'whiteboard.shape.octagon',
  [ShapeSubType.Parallelogram]: 'whiteboard.shape.parallelogram',
  [ShapeSubType.Cylinder]: 'whiteboard.shape.cylinder',
  [ShapeSubType.ArrowRight]: 'whiteboard.shape.arrowRight',
  [ShapeSubType.ArrowUp]: 'whiteboard.shape.arrowUp',
  [ShapeSubType.Heart]: 'whiteboard.shape.heart',
  [ShapeSubType.Cloud]: 'whiteboard.shape.cloud',
  [ShapeSubType.ChatBubble]: 'whiteboard.shape.chatBubble',
};

const mainTools: ToolType[] = [
  ToolType.Select,
  ToolType.Hand,
  ToolType.Pen,
  ToolType.Highlighter,
  ToolType.Eraser,
  ToolType.Shape,
  ToolType.Connector,
  ToolType.Text,
  ToolType.StickyNote,
  ToolType.Image,
];

const currentShapeIcon = computed(() => {
  return SHAPE_ICON_MAP[store.currentShapeSubType] ?? Square;
});

function handleToolClick(type: ToolType) {
  if (type === ToolType.Shape) {
    showShapeDropdown.value = !showShapeDropdown.value;
    showConnectorDropdown.value = false;
    store.setTool(ToolType.Shape);
    return;
  }
  if (type === ToolType.Connector) {
    showConnectorDropdown.value = !showConnectorDropdown.value;
    showShapeDropdown.value = false;
    store.setTool(ToolType.Connector);
    return;
  }
  showShapeDropdown.value = false;
  showConnectorDropdown.value = false;
  store.setTool(type);
}

function handleConnectorSelect(subType: ConnectorSubType) {
  store.setConnectorSubType(subType);
  showConnectorDropdown.value = false;
}

let wasDragging = false;

function handleShapeSelect(subType: ShapeSubType) {
  if (wasDragging) {
    wasDragging = false;
    return;
  }
  store.setShapeSubType(subType);
  showShapeDropdown.value = false;
  store.placeShapeOnCanvas(subType);
}

function getToolIcon(type: ToolType): Component {
  if (type === ToolType.Shape) {
    return currentShapeIcon.value;
  }
  if (type === ToolType.Connector) {
    return currentConnectorIcon.value;
  }
  const iconName = TOOL_CONFIG[type]?.icon ?? 'Circle';
  return ICON_MAP[iconName] ?? Circle;
}

function getToolLabel(type: ToolType): string {
  const config = TOOL_CONFIG[type];
  if (!config) return '';
  const label = $t(config.label);
  return config.shortcut ? `${label} (${config.shortcut})` : label;
}

// --- Drag to place shape on canvas ---
const DRAG_THRESHOLD = 5;
let dragState: {
  subType: ShapeSubType;
  startX: number;
  startY: number;
  isDragging: boolean;
  previewCreated: boolean;
} | null = null;

function handleShapeMouseDown(e: MouseEvent, subType: ShapeSubType) {
  dragState = {
    subType,
    startX: e.clientX,
    startY: e.clientY,
    isDragging: false,
    previewCreated: false,
  };
  document.addEventListener('mousemove', handleDragMove);
  document.addEventListener('mouseup', handleDragEnd);
}

function handleDragMove(e: MouseEvent) {
  if (!dragState) return;

  const dx = e.clientX - dragState.startX;
  const dy = e.clientY - dragState.startY;

  if (!dragState.isDragging) {
    if (Math.abs(dx) < DRAG_THRESHOLD && Math.abs(dy) < DRAG_THRESHOLD) return;
    dragState.isDragging = true;
  }

  if (store.isPointInCanvas(e.clientX, e.clientY)) {
    if (!dragState.previewCreated) {
      store.startDragPreview(dragState.subType, e.clientX, e.clientY);
      dragState.previewCreated = true;
    } else {
      store.updateDragPreview(e.clientX, e.clientY);
    }
  } else if (dragState.previewCreated) {
    store.cancelDragPreview();
    dragState.previewCreated = false;
  }
}

function handleDragEnd(e: MouseEvent) {
  document.removeEventListener('mousemove', handleDragMove);
  document.removeEventListener('mouseup', handleDragEnd);

  if (!dragState) return;

  if (dragState.isDragging) {
    wasDragging = true;
    if (dragState.previewCreated && store.isPointInCanvas(e.clientX, e.clientY)) {
      store.updateDragPreview(e.clientX, e.clientY);
      store.finalizeDragPreview();
      showShapeDropdown.value = false;
    } else {
      store.cancelDragPreview();
    }
  }

  dragState = null;
}

onBeforeUnmount(() => {
  document.removeEventListener('mousemove', handleDragMove);
  document.removeEventListener('mouseup', handleDragEnd);
  store.cancelDragPreview();
  dragState = null;
});
</script>

<template>
  <div class="wb-toolbar">
    <div class="wb-toolbar__tools">
      <template v-for="tool in mainTools" :key="tool">
        <ElTooltip
          :content="getToolLabel(tool)"
          placement="right"
          :show-after="300"
        >
          <button
            class="wb-toolbar__btn"
            :class="{ 'wb-toolbar__btn--active': store.currentTool === tool }"
            @click="handleToolClick(tool)"
          >
            <component
              :is="getToolIcon(tool)"
              class="wb-toolbar__icon"
            />
          </button>
        </ElTooltip>

        <template v-if="tool === ToolType.Hand || tool === ToolType.Eraser || tool === ToolType.Connector">
          <ElDivider class="wb-toolbar__divider" />
        </template>
      </template>
    </div>

    <Transition name="wb-slide">
      <div
        v-if="showShapeDropdown"
        class="wb-shape-panel"
        @click.stop
      >
        <div
          v-for="(row, rowIdx) in SHAPE_GRID"
          :key="rowIdx"
          class="wb-shape-panel__row"
        >
          <ElTooltip
            v-for="subType in row"
            :key="subType"
            :content="$t(SHAPE_LABELS[subType])"
            placement="top"
            :show-after="400"
          >
            <button
              class="wb-shape-panel__item"
              :class="{
                'wb-shape-panel__item--active':
                  store.currentShapeSubType === subType,
              }"
              @mousedown.prevent="handleShapeMouseDown($event, subType)"
              @click="handleShapeSelect(subType)"
            >
              <component :is="SHAPE_ICON_MAP[subType]" class="wb-shape-panel__icon" />
            </button>
          </ElTooltip>
        </div>
      </div>
    </Transition>

    <Transition name="wb-slide">
      <div
        v-if="showConnectorDropdown"
        class="wb-connector-panel"
        @click.stop
      >
        <ElTooltip
          v-for="ct in CONNECTOR_SUBTYPES"
          :key="ct.key"
          :content="$t(ct.label)"
          placement="right"
          :show-after="400"
        >
          <button
            class="wb-connector-panel__item"
            :class="{ 'wb-connector-panel__item--active': store.currentConnectorSubType === ct.key }"
            @click="handleConnectorSelect(ct.key)"
          >
            <component :is="ct.icon" class="wb-connector-panel__icon" />
          </button>
        </ElTooltip>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.wb-toolbar {
  position: absolute;
  top: 50%;
  left: 12px;
  z-index: 10;
  display: flex;
  gap: 4px;
  align-items: flex-start;
  transform: translateY(-50%);
}

.wb-toolbar__tools {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.wb-toolbar__btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 8px;
  transition: all 0.15s;
}

.wb-toolbar__btn:hover {
  background: var(--el-fill-color-light);
}

.wb-toolbar__btn--active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.wb-toolbar__icon {
  width: 20px;
  height: 20px;
}

.wb-toolbar__divider {
  margin: 2px 6px;
}

/* Shape grid panel - Feishu style */
.wb-shape-panel {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 8px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.wb-shape-panel__row {
  display: flex;
  gap: 2px;
}

.wb-shape-panel__item {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  padding: 0;
  color: var(--el-text-color-regular);
  cursor: grab;
  background: transparent;
  border: none;
  border-radius: 6px;
  transition: all 0.15s;
}

.wb-shape-panel__item:active {
  cursor: grabbing;
}

.wb-shape-panel__item:hover {
  background: var(--el-fill-color-light);
}

.wb-shape-panel__item--active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.wb-shape-panel__icon {
  width: 22px;
  height: 22px;
}

/* Connector panel */
.wb-connector-panel {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 6px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.wb-connector-panel__item {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: transparent;
  border: none;
  border-radius: 6px;
  transition: all 0.15s;
}

.wb-connector-panel__item:hover {
  background: var(--el-fill-color-light);
}

.wb-connector-panel__item--active {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.wb-connector-panel__icon {
  width: 20px;
  height: 20px;
}

.wb-slide-enter-active,
.wb-slide-leave-active {
  transition: all 0.2s ease;
}

.wb-slide-enter-from,
.wb-slide-leave-to {
  opacity: 0;
  transform: translateX(-8px);
}
</style>
