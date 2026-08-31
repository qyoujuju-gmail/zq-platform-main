<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue';

import * as fabric from 'fabric';

import {
  ArrowLeft,
  ArrowRight,
  Check,
  ChevronDown,
  Minus,
  MoreHorizontal,
  RefreshCw,
  Spline,
} from '@vben/icons';
import { $t } from '@vben/locales';
import { ElColorPicker, ElPopover, ElSlider } from 'element-plus';

import { STROKE_WIDTH_PRESETS, TOOLBAR_FILL_COLORS } from '../constants';
import { useWhiteboardStore } from '../store/whiteboard-store';
import type { ConnectorRouteType, EndpointStyle } from '../types';

const store = useWhiteboardStore();

const visible = ref(false);
const posX = ref(0);
const posY = ref(0);
const popPlacement = ref<'bottom' | 'top'>('top');

const connectorPath = shallowRef<fabric.FabricObject | null>(null);
const localStartStyle = ref<EndpointStyle>('none');
const localEndStyle = ref<EndpointStyle>('arrow');
const localRouteType = ref<ConnectorRouteType>('orthogonal');
const localStroke = ref('#1e1e1e');
const localStrokeWidth = ref(2);
const localStrokeDashKey = ref('solid');
const localOpacity = ref(100);

const isDynamic = computed(() => {
  if (!connectorPath.value) return false;
  return !!store.findConnectorLink(connectorPath.value);
});

const START_STYLES: { key: EndpointStyle; label: string }[] = [
  { key: 'none', label: 'whiteboard.connector.endNone' },
  { key: 'arrow', label: 'whiteboard.connector.endArrow' },
];

const END_STYLES: { key: EndpointStyle; label: string }[] = [
  { key: 'none', label: 'whiteboard.connector.endNone' },
  { key: 'arrow', label: 'whiteboard.connector.endArrow' },
];

const ROUTE_TYPES: { key: ConnectorRouteType; label: string }[] = [
  { key: 'orthogonal', label: 'whiteboard.connector.orthogonal' },
  { key: 'straight', label: 'whiteboard.connector.straight' },
];

const DASH_OPTIONS: { key: string; dash: number[] | undefined }[] = [
  { key: 'solid', dash: undefined },
  { key: 'dashed', dash: [8, 4] },
  { key: 'dotted', dash: [2, 2] },
];

let attachedCanvas: fabric.Canvas | null = null;

function matchDashKey(arr: any): string {
  if (!arr || !Array.isArray(arr) || arr.length === 0) return 'solid';
  if (arr[0] >= 6) return 'dashed';
  if (arr[0] <= 3) return 'dotted';
  return 'dashed';
}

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
    if (posY.value > canvasH - TOOLBAR_H - 10) posY.value = canvasH - TOOLBAR_H - 10;
  } else {
    posY.value = bound.top - GAP - TOOLBAR_H;
    popPlacement.value = 'top';
    if (posY.value < 10) posY.value = 10;
  }
}

function syncFromSelection() {
  const canvas = store.getCanvas();
  if (!canvas) return;
  const active = canvas.getActiveObject();
  if (!active || !(active as any).isDynamicConnector) {
    visible.value = false;
    connectorPath.value = null;
    return;
  }

  connectorPath.value = active;
  const link = store.findConnectorLink(active);
  if (link) {
    localStartStyle.value = link.startStyle;
    localEndStyle.value = link.endStyle;
    localRouteType.value = link.routeType;
  }
  localStroke.value = (active.stroke as string) ?? '#1e1e1e';
  localStrokeWidth.value = active.strokeWidth ?? 2;
  localStrokeDashKey.value = matchDashKey(active.strokeDashArray);
  localOpacity.value = Math.round((active.opacity ?? 1) * 100);
  visible.value = true;
}

function onSelectionChange() {
  if (store.isReadonly) { visible.value = false; return; }
  syncFromSelection();
  if (visible.value) updatePosition();
}

function onSelectionClear() {
  visible.value = false;
  connectorPath.value = null;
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

onBeforeUnmount(() => { detachEvents(); });

function updatePath(newPath: fabric.Path | null) {
  if (newPath) {
    connectorPath.value = newPath;
    updatePosition();
  }
}

function handleStartStyle(style: EndpointStyle) {
  if (!connectorPath.value) return;
  localStartStyle.value = style;
  const p = store.updateConnectorProp(connectorPath.value, { startStyle: style });
  updatePath(p);
}

function handleEndStyle(style: EndpointStyle) {
  if (!connectorPath.value) return;
  localEndStyle.value = style;
  const p = store.updateConnectorProp(connectorPath.value, { endStyle: style });
  updatePath(p);
}

function handleSwapDirection() {
  if (!connectorPath.value) return;
  const p = store.swapConnectorDirection(connectorPath.value);
  updatePath(p);
  if (p) {
    const link = store.findConnectorLink(p);
    if (link) {
      localStartStyle.value = link.startStyle;
      localEndStyle.value = link.endStyle;
    }
  }
}

function applyDirectStyle(props: Record<string, any>) {
  if (!connectorPath.value) return;
  connectorPath.value.set(props);
  connectorPath.value.setCoords();
  store.getCanvas()?.requestRenderAll();
}

function handleStrokeColor(color: string) {
  if (!connectorPath.value) return;
  localStroke.value = color;
  const p = store.updateConnectorProp(connectorPath.value, { stroke: color });
  if (p) updatePath(p);
  else applyDirectStyle({ stroke: color });
}

function handleStrokeCustomColor(color: string | null) {
  if (color) handleStrokeColor(color);
}

function handleOpacity(val: number | number[]) {
  const v = Array.isArray(val) ? val[0]! : val;
  localOpacity.value = v;
  if (!connectorPath.value) return;
  const p = store.updateConnectorProp(connectorPath.value, { opacity: v / 100 });
  if (p) updatePath(p);
  else applyDirectStyle({ opacity: v / 100 });
}

function handleRouteType(rt: ConnectorRouteType) {
  if (!connectorPath.value) return;
  localRouteType.value = rt;
  const p = store.updateConnectorProp(connectorPath.value, { routeType: rt });
  updatePath(p);
}

function handleDashStyle(key: string, dash: number[] | undefined) {
  if (!connectorPath.value) return;
  localStrokeDashKey.value = key;
  const p = store.updateConnectorProp(connectorPath.value, { strokeDashArray: dash });
  if (p) updatePath(p);
  else applyDirectStyle({ strokeDashArray: dash });
}

function handleThickness(w: number) {
  if (!connectorPath.value) return;
  localStrokeWidth.value = w;
  const p = store.updateConnectorProp(connectorPath.value, { strokeWidth: w });
  if (p) updatePath(p);
  else applyDirectStyle({ strokeWidth: w });
}

function isColorActive(color: string, current: string): boolean {
  if (color === 'transparent') return current === 'transparent' || !current;
  return current?.toLowerCase() === color.toLowerCase();
}
</script>

<template>
  <div
    v-if="visible"
    class="conn-tb"
    :style="{ left: `${posX}px`, top: `${posY}px` }"
    @mousedown.prevent.stop
    @pointerdown.prevent.stop
  >
    <!-- Start endpoint style (dynamic only) -->
    <template v-if="isDynamic">
      <ElPopover trigger="click" :width="160" :placement="popPlacement" :offset="8" :teleported="true" popper-class="conn-tb-popper">
        <template #reference>
          <button class="conn-tb__btn" :title="$t('whiteboard.connector.startStyle')">
            <Minus v-if="localStartStyle === 'none'" class="conn-tb__icon" />
            <ArrowLeft v-else class="conn-tb__icon" />
            <ChevronDown class="conn-tb__arrow" />
          </button>
        </template>
        <div class="conn-tb__panel conn-tb__endpoint-list">
          <button
            v-for="s in START_STYLES"
            :key="s.key"
            class="conn-tb__endpoint-item"
            :class="{ 'conn-tb__endpoint-item--active': localStartStyle === s.key }"
            @click="handleStartStyle(s.key)"
          >
            <span class="conn-tb__endpoint-icon">
              <Minus v-if="s.key === 'none'" class="conn-tb__ep-svg" />
              <ArrowLeft v-else class="conn-tb__ep-svg" />
            </span>
            <Check v-if="localStartStyle === s.key" class="conn-tb__check" />
          </button>
        </div>
      </ElPopover>

      <!-- Swap direction -->
      <button class="conn-tb__btn" :title="$t('whiteboard.connector.swapDirection')" @click="handleSwapDirection">
        <RefreshCw class="conn-tb__icon" />
      </button>

      <!-- End endpoint style -->
      <ElPopover trigger="click" :width="160" :placement="popPlacement" :offset="8" :teleported="true" popper-class="conn-tb-popper">
        <template #reference>
          <button class="conn-tb__btn" :title="$t('whiteboard.connector.endStyle')">
            <ArrowRight v-if="localEndStyle === 'arrow'" class="conn-tb__icon" />
            <Minus v-else class="conn-tb__icon" />
            <ChevronDown class="conn-tb__arrow" />
          </button>
        </template>
        <div class="conn-tb__panel conn-tb__endpoint-list">
          <button
            v-for="s in END_STYLES"
            :key="s.key"
            class="conn-tb__endpoint-item"
            :class="{ 'conn-tb__endpoint-item--active': localEndStyle === s.key }"
            @click="handleEndStyle(s.key)"
          >
            <span class="conn-tb__endpoint-icon">
              <Minus v-if="s.key === 'none'" class="conn-tb__ep-svg" />
              <ArrowRight v-else class="conn-tb__ep-svg" />
            </span>
            <Check v-if="localEndStyle === s.key" class="conn-tb__check" />
          </button>
        </div>
      </ElPopover>

      <div class="conn-tb__sep" />
    </template>

    <!-- Stroke color -->
    <ElPopover trigger="click" :width="300" :placement="popPlacement" :offset="8" :teleported="true" popper-class="conn-tb-popper">
      <template #reference>
        <button class="conn-tb__btn" :title="$t('whiteboard.property.stroke')">
          <span class="conn-tb__color-swatch" :style="{ background: localStroke }" />
          <ChevronDown class="conn-tb__arrow" />
        </button>
      </template>
      <div class="conn-tb__panel">
        <div class="conn-tb__color-grid">
          <button
            v-for="c in TOOLBAR_FILL_COLORS.filter(cc => cc !== 'transparent')"
            :key="c"
            class="conn-tb__color-btn"
            :class="{ 'conn-tb__color-btn--active': isColorActive(c, localStroke) }"
            @click="handleStrokeColor(c)"
          >
            <span class="conn-tb__color-dot" :style="{ background: c }" />
          </button>
        </div>
        <div class="conn-tb__custom-color">
          <ElColorPicker :model-value="localStroke" size="small" @change="handleStrokeCustomColor" />
        </div>
        <div class="conn-tb__slider-row">
          <span class="conn-tb__slider-label">{{ $t('whiteboard.property.opacity') }}</span>
          <span class="conn-tb__slider-val">{{ localOpacity }}%</span>
        </div>
        <ElSlider
          :model-value="localOpacity"
          :min="0"
          :max="100"
          :step="1"
          class="conn-tb__slider"
          @update:model-value="handleOpacity"
        />
      </div>
    </ElPopover>

    <!-- Line style -->
    <ElPopover trigger="click" :width="260" :placement="popPlacement" :offset="8" :teleported="true" popper-class="conn-tb-popper">
      <template #reference>
        <button class="conn-tb__btn" :title="$t('whiteboard.connector.lineStyle')">
          <Spline class="conn-tb__icon" />
          <ChevronDown class="conn-tb__arrow" />
        </button>
      </template>
      <div class="conn-tb__panel">
        <div class="conn-tb__panel-title">{{ $t('whiteboard.connector.lineStyle') }}</div>

        <!-- Route type (dynamic only) -->
        <div v-if="isDynamic" class="conn-tb__route-row">
          <button
            v-for="rt in ROUTE_TYPES"
            :key="rt.key"
            class="conn-tb__route-btn"
            :class="{ 'conn-tb__route-btn--active': localRouteType === rt.key }"
            :title="$t(rt.label)"
            @click="handleRouteType(rt.key)"
          >
            <svg v-if="rt.key === 'orthogonal'" viewBox="0 0 32 24" class="conn-tb__route-svg">
              <path d="M 4 4 L 16 4 L 16 20 L 28 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <svg v-else viewBox="0 0 32 24" class="conn-tb__route-svg">
              <line x1="4" y1="4" x2="28" y2="20" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
            </svg>
          </button>
        </div>

        <!-- Dash style -->
        <div class="conn-tb__dash-row">
          <button
            v-for="opt in DASH_OPTIONS"
            :key="opt.key"
            class="conn-tb__dash-btn"
            :class="{ 'conn-tb__dash-btn--active': localStrokeDashKey === opt.key }"
            @click="handleDashStyle(opt.key, opt.dash)"
          >
            <span class="conn-tb__dash-line" :class="`conn-tb__dash-line--${opt.key}`" />
          </button>
        </div>

        <!-- Thickness -->
        <div class="conn-tb__width-row">
          <button
            v-for="w in STROKE_WIDTH_PRESETS"
            :key="w"
            class="conn-tb__width-btn"
            :class="{ 'conn-tb__width-btn--active': localStrokeWidth === w }"
            @click="handleThickness(w)"
          >
            <span class="conn-tb__width-dot" :style="{ width: `${w + 4}px`, height: `${w + 4}px` }" />
          </button>
        </div>
      </div>
    </ElPopover>

    <div class="conn-tb__sep" />

    <!-- More -->
    <ElPopover trigger="click" :width="160" :placement="popPlacement" :offset="8" :teleported="true" popper-class="conn-tb-popper">
      <template #reference>
        <button class="conn-tb__btn">
          <MoreHorizontal class="conn-tb__icon" />
        </button>
      </template>
      <div class="conn-tb__panel conn-tb__more-list">
        <button class="conn-tb__more-item" @click="store.copyAsImage()">
          {{ $t('whiteboard.menu.copyAsImage') }}
        </button>
        <div class="conn-tb__more-divider" />
        <button class="conn-tb__more-item conn-tb__more-item--danger" @click="store.deleteSelected()">
          {{ $t('whiteboard.menu.delete') }}
        </button>
      </div>
    </ElPopover>
  </div>
</template>

<style scoped>
.conn-tb {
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

.conn-tb__btn {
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

.conn-tb__btn:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__icon {
  width: 18px;
  height: 18px;
}

.conn-tb__arrow {
  width: 12px;
  height: 12px;
  color: var(--el-text-color-secondary);
}

.conn-tb__sep {
  width: 1px;
  height: 20px;
  margin: 0 2px;
  background: var(--el-border-color-lighter);
}

/* Color swatch */
.conn-tb__color-swatch {
  display: inline-block;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 1px solid var(--el-border-color);
}

/* Panel */
.conn-tb__panel {
  padding: 4px 0;
}

.conn-tb__panel-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 4px 8px 8px;
}

/* Endpoint list */
.conn-tb__endpoint-list {
  padding: 4px 0;
}

.conn-tb__endpoint-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 8px 12px;
  border: none;
  background: transparent;
  cursor: pointer;
  transition: background 0.15s;
}

.conn-tb__endpoint-item:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__endpoint-item--active {
  color: var(--el-color-primary);
}

.conn-tb__endpoint-icon {
  display: flex;
  align-items: center;
}

.conn-tb__ep-svg {
  width: 20px;
  height: 20px;
}

.conn-tb__check {
  width: 14px;
  height: 14px;
  color: var(--el-color-primary);
}

/* Route type row */
.conn-tb__route-row {
  display: flex;
  gap: 4px;
  padding: 4px 8px 8px;
}

.conn-tb__route-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  height: 36px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--el-text-color-primary);
  transition: all 0.15s;
}

.conn-tb__route-btn:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__route-btn--active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.conn-tb__route-svg {
  width: 28px;
  height: 20px;
}

/* Dash style */
.conn-tb__dash-row {
  display: flex;
  gap: 4px;
  padding: 4px 8px 8px;
}

.conn-tb__dash-btn {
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

.conn-tb__dash-btn:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__dash-btn--active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.conn-tb__dash-line {
  display: inline-block;
  width: 24px;
  height: 2px;
  background: currentColor;
}

.conn-tb__dash-line--dashed {
  background: none;
  border-top: 2px dashed currentColor;
}

.conn-tb__dash-line--dotted {
  background: none;
  border-top: 2px dotted currentColor;
}

/* Width row */
.conn-tb__width-row {
  display: flex;
  gap: 8px;
  padding: 4px 8px 8px;
}

.conn-tb__width-btn {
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

.conn-tb__width-btn:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__width-btn--active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.conn-tb__width-dot {
  display: inline-block;
  border-radius: 50%;
  background: var(--el-text-color-primary);
}

/* Color grid */
.conn-tb__color-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 4px 8px;
}

.conn-tb__color-btn {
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

.conn-tb__color-btn--active {
  outline: 2px solid var(--el-color-primary);
  outline-offset: 1px;
}

.conn-tb__color-dot {
  display: inline-block;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 1px solid var(--el-border-color-light);
}

.conn-tb__custom-color {
  padding: 8px 8px 4px;
}

/* Slider */
.conn-tb__slider-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 8px 0;
}

.conn-tb__slider-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.conn-tb__slider-val {
  font-size: 12px;
  color: var(--el-text-color-primary);
}

.conn-tb__slider {
  padding: 0 8px;
}

/* More list */
.conn-tb__more-list {
  padding: 4px 0;
}

.conn-tb__more-item {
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

.conn-tb__more-item:hover {
  background: var(--el-fill-color-light);
}

.conn-tb__more-item--danger {
  color: var(--el-color-danger);
}

.conn-tb__more-divider {
  height: 1px;
  margin: 4px 8px;
  background: var(--el-border-color-lighter);
}
</style>

<style>
.conn-tb-popper {
  z-index: 9999 !important;
}
</style>
