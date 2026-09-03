<script setup lang="ts">
import type { Component } from 'vue';

import { onBeforeUnmount, ref, watch } from 'vue';

import { storeToRefs } from 'pinia';

import * as fabric from 'fabric';

import {
  ArrowBigRight,
  ArrowBigUp,
  Ban,
  Check,
  ChevronDown,
  Circle,
  Cloud,
  Cylinder,
  Diamond,
  Heart,
  Hexagon,
  MessageCircle,
  MoreHorizontal,
  Octagon,
  Parentheses,
  Pentagon,
  RectangleHorizontal,
  Square,
  Star,
  Triangle,
} from '@vben/icons';
import { $t } from '@vben/locales';
import { ElColorPicker, ElPopover, ElSlider } from 'element-plus';

import {
  FONT_SIZES,
  STROKE_DASH_OPTIONS,
  STROKE_WIDTH_PRESETS,
  TOOLBAR_FILL_COLORS,
} from '../constants';
import { useWhiteboardStore } from '../store/whiteboard-store';
import { ShapeTool } from '../tools/shape-tool';
import { ShapeSubType } from '../types';

const store = useWhiteboardStore();
const { backgroundSolidColor } = storeToRefs(store);

const visible = ref(false);
const posX = ref(0);
const posY = ref(0);
const popPlacement = ref<'top' | 'bottom'>('top');

const localFill = ref('transparent');
const localStroke = ref('#1e1e1e');
const localStrokeWidth = ref(2);
const localStrokeDashKey = ref('solid');
const localFillOpacity = ref(100);
const localFontSize = ref(14);
const localTextColor = ref('#000000');
const localTextBgColor = ref('transparent');
const isTextObject = ref(false);
const hasFill = ref(true);
const hasStroke = ref(true);
const currentShapeType = ref<ShapeSubType | null>(null);
const isMultiSelect = ref(false);
/** 仅文本/连线标签等：无形状填充描边，避免与「文字颜色」重复 */
const isTextOnlySelection = ref(false);
/** 连线标签：背景强制与画布一致，不提供单独背景编辑 */
const isConnectorLabelSelection = ref(false);
const shapePopVisible = ref(false);
const fontSizePopVisible = ref(false);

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

const TEXT_COLORS = [
  '#000000', '#374151', '#8b5cf6', '#3b82f6', '#16a34a', '#ca8a04', '#ea580c', '#dc2626', '#ec4899',
];

const BG_COLORS = [
  'transparent', '#ffffff', '#f5f5f5',
  '#e8dff5', '#dbeafe', '#d1fae5', '#fef3c7', '#fed7aa', '#fce7f3',
  '#000000', '#374151', '#9ca3af',
  '#8b5cf6', '#3b82f6', '#1e40af', '#16a34a', '#ca8a04', '#dc2626',
];

let attachedCanvas: fabric.Canvas | null = null;

function updatePosition() {
  const canvas = store.getCanvas();
  if (!canvas) { visible.value = false; return; }
  const active = canvas.getActiveObject();
  if (!active) { visible.value = false; return; }

  const bound = active.getBoundingRect();
  const el = canvas.lowerCanvasEl ?? canvas.upperCanvasEl;
  const canvasH = el?.clientHeight ?? 800;
  const canvasW = el?.clientWidth ?? 1200;
  const TOOLBAR_H = 44;
  const GAP = 28;

  posX.value = bound.left + bound.width / 2;
  if (posX.value < 200) posX.value = 200;
  if (posX.value > canvasW - 20) posX.value = canvasW - 20;

  const objCenterY = bound.top + bound.height / 2;
  const isUpper = objCenterY < canvasH / 2;

  if (isUpper) {
    posY.value = bound.top + bound.height + GAP;
    popPlacement.value = 'bottom';
    if (posY.value > canvasH - TOOLBAR_H - 10) {
      posY.value = canvasH - TOOLBAR_H - 10;
    }
  } else {
    posY.value = bound.top - GAP - TOOLBAR_H;
    popPlacement.value = 'top';
    if (posY.value < 10) posY.value = 10;
  }

  visible.value = true;
}

function detectShapeType(obj: fabric.FabricObject): ShapeSubType | null {
  if ((obj as any).shapeSubType) return (obj as any).shapeSubType;
  if (obj instanceof fabric.Rect) {
    return (obj as any).rx > 0 ? ShapeSubType.RoundedRect : ShapeSubType.Rect;
  }
  if (obj instanceof fabric.Ellipse) return ShapeSubType.Circle;
  if (obj instanceof fabric.Triangle) return ShapeSubType.Triangle;
  if (obj instanceof fabric.Polygon) return ShapeSubType.Diamond;
  return null;
}

function matchDashKey(arr: any): string {
  if (!arr || !Array.isArray(arr) || arr.length === 0) return 'solid';
  if (arr[0] >= 6) return 'dashed';
  if (arr[0] <= 3) return 'dotted';
  return 'dashed';
}

function syncFromSelection() {
  const canvas = store.getCanvas();
  if (!canvas) return;
  const active = canvas.getActiveObject();
  if (!active) return;

  const objects = canvas.getActiveObjects();
  isMultiSelect.value = objects.length > 1;

  const primary = objects[0]!;
  const styleTarget = ShapeTool.getShapeChild(primary);
  localFill.value = (styleTarget.fill as string) ?? 'transparent';
  localStroke.value = (styleTarget.stroke as string) ?? '#1e1e1e';
  localStrokeWidth.value = styleTarget.strokeWidth ?? 2;
  const noStroke = styleTarget.strokeWidth === 0
    || !styleTarget.stroke
    || styleTarget.stroke === 'transparent';
  localStrokeDashKey.value = noStroke ? 'none' : matchDashKey(styleTarget.strokeDashArray);
  const opacityPct = Math.round((primary.opacity ?? 1) * 100);
  localFillOpacity.value = opacityPct;

  const isImage = primary instanceof fabric.FabricImage;
  hasFill.value = !isImage;
  hasStroke.value = !isImage;

  isTextObject.value = primary instanceof fabric.IText || primary instanceof fabric.Textbox;

  if (isTextObject.value) {
    localFontSize.value = (primary as any).fontSize ?? 14;
    localTextColor.value = (primary.fill as string) ?? '#000000';
    isConnectorLabelSelection.value = !!(primary as any).isConnectorLabel;
    if (isConnectorLabelSelection.value) {
      localTextBgColor.value = store.getCanvasSolidBackgroundColor();
    } else {
      const bgc = (primary as any).textBackgroundColor;
      localTextBgColor.value = bgc || 'transparent';
    }
  } else {
    isConnectorLabelSelection.value = false;
  }

  currentShapeType.value = isMultiSelect.value ? null : detectShapeType(primary);
  const allSelectedAreText = objects.every(
    (o) => o instanceof fabric.IText || o instanceof fabric.Textbox,
  );
  isTextOnlySelection.value = Boolean(
    isTextObject.value
      && !currentShapeType.value
      && (!isMultiSelect.value || allSelectedAreText),
  );
}

function onSelectionChange() {
  if (store.isReadonly) {
    visible.value = false;
    return;
  }
  const canvas = store.getCanvas();
  if (!canvas) return;
  const active = canvas.getActiveObject();
  if (active && (active as any).isDynamicConnector) {
    visible.value = false;
    return;
  }
  syncFromSelection();
  updatePosition();
}

function onSelectionClear() {
  visible.value = false;
}

function onObjectTransform() {
  if (visible.value) updatePosition();
}

function attachEvents() {
  const canvas = store.getCanvas();
  if (!canvas || canvas === attachedCanvas) return;
  attachedCanvas = canvas;
  canvas.on('selection:created', onSelectionChange);
  canvas.on('selection:updated', onSelectionChange);
  canvas.on('selection:cleared', onSelectionClear);
  canvas.on('object:moving', onObjectTransform);
  canvas.on('object:scaling', onObjectTransform);
  canvas.on('object:rotating', onObjectTransform);
}

function detachEvents() {
  if (!attachedCanvas) return;
  attachedCanvas.off('selection:created', onSelectionChange);
  attachedCanvas.off('selection:updated', onSelectionChange);
  attachedCanvas.off('selection:cleared', onSelectionClear);
  attachedCanvas.off('object:moving', onObjectTransform);
  attachedCanvas.off('object:scaling', onObjectTransform);
  attachedCanvas.off('object:rotating', onObjectTransform);
  attachedCanvas = null;
}

watch(() => store.isCanvasReady, (ready) => {
  if (ready) attachEvents();
}, { immediate: true });

watch(() => store.viewport, () => {
  if (visible.value) updatePosition();
}, { deep: true });

watch(() => store.selectionVersion, () => {
  if (visible.value) syncFromSelection();
});

watch(backgroundSolidColor, () => {
  if (visible.value && isConnectorLabelSelection.value) {
    localTextBgColor.value = store.getCanvasSolidBackgroundColor();
  }
});

onBeforeUnmount(() => {
  detachEvents();
});

// --- Handlers ---

function handleShapeChange(type: ShapeSubType) {
  store.changeShapeType(type);
  currentShapeType.value = type;
  shapePopVisible.value = false;
}

function handleFillColor(color: string) {
  localFill.value = color;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    ShapeTool.getShapeChild(obj).set('fill', color);
  }
  canvas.requestRenderAll();
}

function handleFillCustomColor(color: string | null) {
  if (color) handleFillColor(color);
}

function handleFillOpacity(val: number | number[]) {
  const v = Array.isArray(val) ? val[0]! : val;
  localFillOpacity.value = v;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    obj.set('opacity', v / 100);
  }
  canvas.requestRenderAll();
}

function handleStrokeDash(key: string, dash: number[] | null) {
  localStrokeDashKey.value = key;
  if (key === 'none') {
    const canvas = store.getCanvas();
    if (!canvas) return;
    for (const obj of canvas.getActiveObjects()) {
      ShapeTool.getShapeChild(obj).set({ stroke: 'transparent', strokeWidth: 0 });
    }
    canvas.requestRenderAll();
  } else {
    store.setStrokeDash(dash);
    if (localStrokeWidth.value === 0) {
      handleStrokeWidth(2);
    }
    const canvas = store.getCanvas();
    if (canvas) {
      for (const obj of canvas.getActiveObjects()) {
        const target = ShapeTool.getShapeChild(obj);
        if (!target.stroke || target.stroke === 'transparent') {
          target.set('stroke', localStroke.value);
        }
      }
      canvas.requestRenderAll();
    }
  }
}

function handleStrokeWidth(w: number) {
  localStrokeWidth.value = w;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    ShapeTool.getShapeChild(obj).set('strokeWidth', w);
  }
  canvas.requestRenderAll();
}

function handleStrokeColor(color: string) {
  localStroke.value = color;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    ShapeTool.getShapeChild(obj).set('stroke', color);
  }
  canvas.requestRenderAll();
}

function handleStrokeCustomColor(color: string | null) {
  if (color) handleStrokeColor(color);
}

function applyFontSizeToTextObject(obj: fabric.FabricObject, size: number) {
  if (!(obj instanceof fabric.IText) && !(obj instanceof fabric.Textbox)) return;
  const textObj = obj as fabric.IText;
  textObj.set('fontSize', size);
  const len = textObj.text?.length ?? 0;
  if (len > 0) {
    textObj.setSelectionStyles({ fontSize: size }, 0, len);
  }
  textObj.initDimensions?.();
  textObj.setCoords();
}

function handleFontSize(size: number) {
  localFontSize.value = size;
  fontSizePopVisible.value = false;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    applyFontSizeToTextObject(obj, size);
  }
  canvas.requestRenderAll();
}

function handleTextColor(color: string) {
  localTextColor.value = color;
  const canvas = store.getCanvas();
  if (!canvas) return;
  for (const obj of canvas.getActiveObjects()) {
    if (obj instanceof fabric.IText || obj instanceof fabric.Textbox) {
      obj.set('fill', color);
    }
  }
  canvas.requestRenderAll();
}

function handleBgColor(color: string) {
  const canvas = store.getCanvas();
  if (!canvas) return;
  if (canvas.getActiveObjects().some((o) => (o as any).isConnectorLabel)) {
    store.syncConnectorLabelBackgroundColors();
    localTextBgColor.value = store.getCanvasSolidBackgroundColor();
    canvas.requestRenderAll();
    return;
  }
  localTextBgColor.value = color;
  for (const obj of canvas.getActiveObjects()) {
    if (obj instanceof fabric.IText || obj instanceof fabric.Textbox) {
      (obj as any).textBackgroundColor = color === 'transparent' ? '' : color;
    }
  }
  canvas.requestRenderAll();
}

function handleTextCustomColor(color: string | null) {
  if (color) handleTextColor(color);
}

function handleBgCustomColor(color: string | null) {
  const canvas = store.getCanvas();
  if (canvas?.getActiveObjects().some((o) => (o as any).isConnectorLabel)) {
    store.syncConnectorLabelBackgroundColors();
    localTextBgColor.value = store.getCanvasSolidBackgroundColor();
    canvas.requestRenderAll();
    return;
  }
  if (color === null || color === undefined) return;
  const normalized =
    color === 'rgba(0, 0, 0, 0)' || color === 'rgba(0,0,0,0)' ? 'transparent' : color;
  handleBgColor(normalized);
}

function isColorActive(color: string, current: string): boolean {
  if (color === 'transparent') return current === 'transparent' || !current;
  return current?.toLowerCase() === color.toLowerCase();
}
</script>

<template>
  <div
    v-if="visible"
    class="sel-tb"
    :style="{ left: `${posX}px`, top: `${posY}px` }"
    @mousedown.prevent.stop
    @pointerdown.prevent.stop
  >
    <!-- Shape type change -->
    <ElPopover
      v-if="currentShapeType && !isMultiSelect"
      v-model:visible="shapePopVisible"
      trigger="click"
      :width="280"
      :placement="popPlacement"
      :offset="8"
      :teleported="true"
      popper-class="sel-tb-popper"
    >
      <template #reference>
        <button class="sel-tb__btn">
          <component :is="SHAPE_ICON_MAP[currentShapeType]" class="sel-tb__icon" />
          <ChevronDown class="sel-tb__arrow" />
        </button>
      </template>
      <div class="sel-tb__panel">
        <div class="sel-tb__panel-title">{{ $t('whiteboard.toolbar.changeShape') }}</div>
        <div v-for="(row, ri) in SHAPE_GRID" :key="ri" class="sel-tb__shape-row">
          <button
            v-for="st in row"
            :key="st"
            class="sel-tb__shape-btn"
            :class="{ 'sel-tb__shape-btn--active': st === currentShapeType }"
            @click="handleShapeChange(st)"
          >
            <component :is="SHAPE_ICON_MAP[st]" class="sel-tb__shape-icon" />
          </button>
        </div>
      </div>
    </ElPopover>

    <!-- Fill color（形状/图片等；纯文本对象用下方「文字」面板，避免与文字颜色重复） -->
    <ElPopover v-if="hasFill && !isTextOnlySelection" trigger="click" :width="300" :placement="popPlacement" :offset="8" :teleported="true" popper-class="sel-tb-popper">
      <template #reference>
        <button class="sel-tb__btn">
          <span class="sel-tb__color-swatch" :style="{ background: localFill === 'transparent' ? 'repeating-conic-gradient(#e5e7eb 0% 25%, transparent 0% 50%) 50% / 8px 8px' : localFill }" />
          <ChevronDown class="sel-tb__arrow" />
        </button>
      </template>
      <div class="sel-tb__panel">
        <div class="sel-tb__color-grid">
          <button
            v-for="c in TOOLBAR_FILL_COLORS"
            :key="c"
            class="sel-tb__color-btn"
            :class="{ 'sel-tb__color-btn--active': isColorActive(c, localFill) }"
            @click="handleFillColor(c)"
          >
            <span
              v-if="c === 'transparent'"
              class="sel-tb__color-dot sel-tb__color-dot--transparent"
            />
            <span v-else class="sel-tb__color-dot" :style="{ background: c }" />
          </button>
        </div>
        <div class="sel-tb__custom-color">
          <ElColorPicker :model-value="localFill" size="small" @change="handleFillCustomColor" />
        </div>
        <div class="sel-tb__slider-row">
          <span class="sel-tb__slider-label">{{ $t('whiteboard.property.opacity') }}</span>
          <span class="sel-tb__slider-val">{{ localFillOpacity }}%</span>
        </div>
        <ElSlider
          :model-value="localFillOpacity"
          :min="0"
          :max="100"
          :step="1"
          class="sel-tb__slider"
          @update:model-value="handleFillOpacity"
        />
      </div>
    </ElPopover>

    <!-- Stroke（纯文本对象不显示：文本无矢量描边编辑入口，避免与文字样式重复） -->
    <ElPopover v-if="hasStroke && !isTextOnlySelection" trigger="click" :width="300" :placement="popPlacement" :offset="8" :teleported="true" popper-class="sel-tb-popper">
      <template #reference>
        <button class="sel-tb__btn">
          <span class="sel-tb__stroke-swatch">
            <span class="sel-tb__stroke-ring" :style="{ borderColor: localStrokeDashKey === 'none' ? '#d1d5db' : localStroke }" />
          </span>
          <ChevronDown class="sel-tb__arrow" />
        </button>
      </template>
      <div class="sel-tb__panel">
        <div class="sel-tb__panel-title">{{ $t('whiteboard.toolbar.borderStyle') }}</div>
        <!-- Dash style -->
        <div class="sel-tb__dash-row">
          <button
            v-for="opt in STROKE_DASH_OPTIONS"
            :key="opt.key"
            class="sel-tb__dash-btn"
            :class="{ 'sel-tb__dash-btn--active': localStrokeDashKey === opt.key }"
            @click="handleStrokeDash(opt.key, opt.dash)"
          >
            <Ban v-if="opt.key === 'none'" class="sel-tb__dash-icon" />
            <span v-else class="sel-tb__dash-line" :class="`sel-tb__dash-line--${opt.key}`" />
          </button>
        </div>
        <!-- Stroke width -->
        <div class="sel-tb__width-row">
          <button
            v-for="w in STROKE_WIDTH_PRESETS"
            :key="w"
            class="sel-tb__width-btn"
            :class="{ 'sel-tb__width-btn--active': localStrokeWidth === w }"
            @click="handleStrokeWidth(w)"
          >
            <span class="sel-tb__width-dot" :style="{ width: `${w + 4}px`, height: `${w + 4}px` }" />
          </button>
        </div>
        <!-- Stroke color -->
        <div class="sel-tb__color-grid">
          <button
            v-for="c in TOOLBAR_FILL_COLORS.filter(cc => cc !== 'transparent')"
            :key="c"
            class="sel-tb__color-btn"
            :class="{ 'sel-tb__color-btn--active': isColorActive(c, localStroke) }"
            @click="handleStrokeColor(c)"
          >
            <span class="sel-tb__color-dot" :style="{ background: c }" />
          </button>
        </div>
        <div class="sel-tb__custom-color">
          <ElColorPicker :model-value="localStroke" size="small" @change="handleStrokeCustomColor" />
        </div>
      </div>
    </ElPopover>

    <template v-if="isTextObject">
      <!-- Text color -->
      <ElPopover trigger="click" :width="300" :placement="popPlacement" :offset="8" :teleported="true" popper-class="sel-tb-popper">
        <template #reference>
          <button class="sel-tb__btn sel-tb__btn--text-color">
            <span class="sel-tb__text-a" :style="{ color: localTextColor }">A</span>
            <ChevronDown class="sel-tb__arrow" />
          </button>
        </template>
        <div class="sel-tb__panel">
          <div class="sel-tb__panel-title">{{ $t('whiteboard.toolbar.textStyle') }}</div>
          <div class="sel-tb__panel-title sel-tb__panel-title--sub">{{ $t('whiteboard.toolbar.textColor') }}</div>
          <div class="sel-tb__text-color-row">
            <button
              v-for="c in TEXT_COLORS"
              :key="c"
              class="sel-tb__text-color-btn"
              :class="{ 'sel-tb__text-color-btn--active': isColorActive(c, localTextColor) }"
              @click="handleTextColor(c)"
            >
              <span class="sel-tb__text-a-swatch" :style="{ color: c }">A</span>
            </button>
          </div>
          <div class="sel-tb__custom-color">
            <ElColorPicker
              :model-value="localTextColor"
              size="small"
              show-alpha
              @change="handleTextCustomColor"
            />
          </div>
          <template v-if="!isConnectorLabelSelection">
            <div class="sel-tb__panel-title sel-tb__panel-title--sub">{{ $t('whiteboard.toolbar.bgColor') }}</div>
            <div class="sel-tb__color-grid">
              <button
                v-for="c in BG_COLORS"
                :key="c"
                class="sel-tb__color-btn"
                :class="{ 'sel-tb__color-btn--active': isColorActive(c, localTextBgColor) }"
                @click="handleBgColor(c)"
              >
                <span
                  v-if="c === 'transparent'"
                  class="sel-tb__color-dot sel-tb__color-dot--transparent"
                />
                <span v-else class="sel-tb__color-dot" :style="{ background: c }" />
              </button>
            </div>
            <div class="sel-tb__custom-color">
              <ElColorPicker
                :model-value="localTextBgColor === 'transparent' ? 'rgba(0, 0, 0, 0)' : localTextBgColor"
                size="small"
                show-alpha
                @change="handleBgCustomColor"
              />
            </div>
          </template>
          <template v-if="isTextOnlySelection">
            <div class="sel-tb__slider-row sel-tb__slider-row--text-opacity">
              <span class="sel-tb__slider-label">{{ $t('whiteboard.property.opacity') }}</span>
              <span class="sel-tb__slider-val">{{ localFillOpacity }}%</span>
            </div>
            <ElSlider
              :model-value="localFillOpacity"
              :min="0"
              :max="100"
              :step="1"
              class="sel-tb__slider"
              @update:model-value="handleFillOpacity"
            />
          </template>
        </div>
      </ElPopover>

      <!-- Font size -->
      <ElPopover v-model:visible="fontSizePopVisible" trigger="click" :width="100" :placement="popPlacement" :offset="8" :teleported="true" popper-class="sel-tb-popper">
        <template #reference>
          <button class="sel-tb__btn sel-tb__btn--font-size">
            <span class="sel-tb__font-val">{{ localFontSize }}</span>
            <ChevronDown class="sel-tb__arrow" />
          </button>
        </template>
        <div class="sel-tb__panel sel-tb__font-list">
          <button
            v-for="s in FONT_SIZES"
            :key="s"
            class="sel-tb__font-item"
            :class="{ 'sel-tb__font-item--active': s === localFontSize }"
            @click="handleFontSize(s)"
          >
            <span>{{ s }}</span>
            <Check v-if="s === localFontSize" class="sel-tb__font-check" />
          </button>
        </div>
      </ElPopover>
    </template>

    <div class="sel-tb__sep" />

    <!-- More -->
    <ElPopover trigger="click" :width="160" :placement="popPlacement" :offset="8" :teleported="true" popper-class="sel-tb-popper">
      <template #reference>
        <button class="sel-tb__btn">
          <MoreHorizontal class="sel-tb__icon" />
        </button>
      </template>
      <div class="sel-tb__panel sel-tb__more-list">
        <button class="sel-tb__more-item" @click="store.copyAsImage()">
          {{ $t('whiteboard.menu.copyAsImage') }}
        </button>
        <div class="sel-tb__more-divider" />
        <button class="sel-tb__more-item" @click="store.flipSelected('horizontal')">
          {{ $t('whiteboard.menu.flipH') }}
        </button>
        <button class="sel-tb__more-item" @click="store.flipSelected('vertical')">
          {{ $t('whiteboard.menu.flipV') }}
        </button>
        <button class="sel-tb__more-item" @click="store.rotateSelected(90)">
          {{ $t('whiteboard.menu.rotateCW') }}
        </button>
        <button class="sel-tb__more-item" @click="store.rotateSelected(-90)">
          {{ $t('whiteboard.menu.rotateCCW') }}
        </button>
        <div class="sel-tb__more-divider" />
        <template v-if="isMultiSelect">
          <button class="sel-tb__more-item" @click="store.groupSelected()">
            {{ $t('whiteboard.menu.group') }}
          </button>
        </template>
        <button class="sel-tb__more-item sel-tb__more-item--danger" @click="store.deleteSelected()">
          {{ $t('whiteboard.menu.delete') }}
        </button>
      </div>
    </ElPopover>
  </div>
</template>

<style scoped>
.sel-tb {
  position: absolute;
  z-index: 15;
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 6px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 2px 12px rgb(0 0 0 / 8%), 0 0 1px rgb(0 0 0 / 8%);
  transform: translateX(-50%);
  pointer-events: auto;
}

.sel-tb__btn {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 6px;
  border: none;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--el-text-color-primary);
  transition: background 0.15s;
}

.sel-tb__btn:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__icon {
  width: 18px;
  height: 18px;
}

.sel-tb__arrow {
  width: 12px;
  height: 12px;
  color: var(--el-text-color-secondary);
}

.sel-tb__sep {
  width: 1px;
  height: 20px;
  margin: 0 2px;
  background: var(--el-border-color-lighter);
}

/* Color swatch */
.sel-tb__color-swatch {
  display: inline-block;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 1px solid var(--el-border-color);
}

/* Stroke swatch */
.sel-tb__stroke-swatch {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
}

.sel-tb__stroke-ring {
  display: inline-block;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2.5px solid;
}

/* Panel */
.sel-tb__panel {
  padding: 4px 0;
}

.sel-tb__panel-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 4px 8px 8px;
}

.sel-tb__panel-title--sub {
  padding-top: 8px;
  padding-bottom: 4px;
}

.sel-tb__slider-row--text-opacity {
  margin-top: 8px;
}

/* Shape grid */
.sel-tb__shape-row {
  display: flex;
  gap: 4px;
  padding: 2px 8px;
}

.sel-tb__shape-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: none;
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--el-text-color-primary);
  transition: background 0.15s;
}

.sel-tb__shape-btn:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__shape-btn--active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.sel-tb__shape-icon {
  width: 22px;
  height: 22px;
}

/* Color grid */
.sel-tb__color-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 4px 8px;
}

.sel-tb__color-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 50%;
  background: transparent;
  cursor: pointer;
  padding: 0;
}

.sel-tb__color-btn--active {
  outline: 2px solid var(--el-color-primary);
  outline-offset: 1px;
}

.sel-tb__color-dot {
  display: inline-block;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1px solid var(--el-border-color-light);
}

.sel-tb__color-dot--transparent {
  background: repeating-conic-gradient(#e5e7eb 0% 25%, transparent 0% 50%) 50% / 6px 6px;
  position: relative;
}

.sel-tb__color-dot--transparent::after {
  content: '';
  position: absolute;
  top: 50%;
  left: -1px;
  right: -1px;
  height: 1.5px;
  background: #ef4444;
  transform: rotate(-45deg);
}

.sel-tb__custom-color {
  padding: 8px 8px 4px;
}

/* Slider */
.sel-tb__slider-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 8px 0;
}

.sel-tb__slider-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.sel-tb__slider-val {
  font-size: 12px;
  color: var(--el-text-color-primary);
}

.sel-tb__slider {
  padding: 0 8px;
}

/* Dash style row */
.sel-tb__dash-row {
  display: flex;
  gap: 4px;
  padding: 4px 8px 8px;
}

.sel-tb__dash-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  height: 32px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--el-text-color-primary);
  transition: all 0.15s;
}

.sel-tb__dash-btn:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__dash-btn--active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.sel-tb__dash-icon {
  width: 16px;
  height: 16px;
}

.sel-tb__dash-line {
  display: inline-block;
  width: 24px;
  height: 2px;
  background: currentColor;
}

.sel-tb__dash-line--dashed {
  background: none;
  border-top: 2px dashed currentColor;
}

.sel-tb__dash-line--dotted {
  background: none;
  border-top: 2px dotted currentColor;
}

/* Width row */
.sel-tb__width-row {
  display: flex;
  gap: 8px;
  padding: 4px 8px 12px;
}

.sel-tb__width-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 28px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  transition: all 0.15s;
}

.sel-tb__width-btn:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__width-btn--active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.sel-tb__width-dot {
  display: inline-block;
  border-radius: 50%;
  background: var(--el-text-color-primary);
}

/* Text color */
.sel-tb__btn--text-color {
  padding: 4px 4px 4px 6px;
}

.sel-tb__text-a {
  font-weight: 700;
  font-size: 16px;
  line-height: 1;
  border-bottom: 3px solid currentColor;
  padding-bottom: 1px;
}

.sel-tb__text-color-row {
  display: flex;
  gap: 4px;
  padding: 4px 8px;
  flex-wrap: wrap;
}

.sel-tb__text-color-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: 1px solid transparent;
  border-radius: 4px;
  background: transparent;
  cursor: pointer;
  transition: all 0.15s;
}

.sel-tb__text-color-btn:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__text-color-btn--active {
  border-color: var(--el-color-primary);
}

.sel-tb__text-a-swatch {
  font-weight: 700;
  font-size: 16px;
}

/* Font size */
.sel-tb__btn--font-size {
  min-width: 40px;
  justify-content: center;
}

.sel-tb__font-val {
  font-size: 13px;
  font-weight: 500;
}

.sel-tb__font-list {
  padding: 4px 0;
}

.sel-tb__font-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 6px 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  font-size: 14px;
  color: var(--el-text-color-primary);
  transition: background 0.15s;
}

.sel-tb__font-item:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__font-item--active {
  color: var(--el-color-primary);
}

.sel-tb__font-check {
  width: 14px;
  height: 14px;
  color: var(--el-color-primary);
}

/* More list */
.sel-tb__more-list {
  padding: 4px 0;
}

.sel-tb__more-item {
  display: block;
  width: 100%;
  padding: 8px 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
  font-size: 13px;
  color: var(--el-text-color-primary);
  transition: background 0.15s;
}

.sel-tb__more-item:hover {
  background: var(--el-fill-color-light);
}

.sel-tb__more-item--danger {
  color: var(--el-color-danger);
}

.sel-tb__more-divider {
  height: 1px;
  margin: 4px 8px;
  background: var(--el-border-color-lighter);
}
</style>

<style>
.sel-tb-popper {
  z-index: 9999 !important;
}
</style>
