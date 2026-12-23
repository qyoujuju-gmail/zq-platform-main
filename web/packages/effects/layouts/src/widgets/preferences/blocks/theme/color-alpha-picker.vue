<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';

import { convertToHsl, TinyColor } from '@vben/utils';

import { VbenPopover } from '@vben-core/shadcn-ui';

defineOptions({
  name: 'PreferenceColorAlphaPicker',
});

const modelValue = defineModel<string>({ default: '' });

const open = ref(false);
const svRef = ref<HTMLElement | null>(null);
const hueRef = ref<HTMLElement | null>(null);
const alphaRef = ref<HTMLElement | null>(null);
const hexInput = ref('');

const hsv = reactive({
  h: 0,
  s: 100,
  v: 100,
  a: 1,
});

let dragging: null | 'sv' | 'hue' | 'alpha' = null;

const preview = computed(() => currentTinyColor().toRgbString());

const hueColor = computed(() => `hsl(${hsv.h} 100% 50%)`);

const alphaBarBackground = computed(() => {
  const opaque = new TinyColor({
    h: hsv.h,
    s: hsv.s,
    v: hsv.v,
  }).toRgbString();
  return `linear-gradient(to right, transparent, ${opaque})`;
});

const svCursorStyle = computed(() => ({
  left: `${hsv.s}%`,
  top: `${100 - hsv.v}%`,
}));

const hueCursorStyle = computed(() => ({
  left: `${(hsv.h / 360) * 100}%`,
}));

const alphaCursorStyle = computed(() => ({
  left: `${hsv.a * 100}%`,
}));

function currentTinyColor() {
  return new TinyColor({
    h: hsv.h,
    s: hsv.s,
    v: hsv.v,
    a: hsv.a,
  });
}

/** TinyColor 对 `hsl(h s% l% / a)` 可能丢 alpha，这里做兜底解析 */
function parseColor(value?: string) {
  const raw = value || 'hsl(0 0% 100%)';
  const tc = new TinyColor(raw);
  const slashAlpha = raw.match(/\/\s*([\d.]+)\s*\)\s*$/);
  if (slashAlpha && tc.getAlpha() >= 1) {
    tc.setAlpha(clamp(Number(slashAlpha[1]), 0, 1));
  }
  return tc;
}

function syncFromModel(value?: string) {
  const tc = parseColor(value);
  const next = tc.toHsv();
  hsv.h = Math.round(next.h || 0);
  hsv.s = Math.round((next.s || 0) * 100);
  hsv.v = Math.round((next.v || 0) * 100);
  hsv.a = Number((tc.getAlpha() ?? 1).toFixed(2));
  hexInput.value = formatHexInput(tc);
}

function formatHexInput(tc: TinyColor) {
  return tc.getAlpha() < 1 ? tc.toHex8String().toUpperCase() : tc.toHexString().toUpperCase();
}

function emitColor() {
  const tc = currentTinyColor();
  hexInput.value = formatHexInput(tc);
  modelValue.value = convertToHsl(tc.toRgbString());
}

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

function getPanelPercent(el: HTMLElement, clientX: number, clientY: number) {
  const rect = el.getBoundingClientRect();
  const x = clamp((clientX - rect.left) / rect.width, 0, 1);
  const y = clamp((clientY - rect.top) / rect.height, 0, 1);
  return { x, y };
}

function updateSv(clientX: number, clientY: number) {
  if (!svRef.value) return;
  const { x, y } = getPanelPercent(svRef.value, clientX, clientY);
  hsv.s = Math.round(x * 100);
  hsv.v = Math.round((1 - y) * 100);
  emitColor();
}

function updateHue(clientX: number, clientY: number) {
  if (!hueRef.value) return;
  const { x } = getPanelPercent(hueRef.value, clientX, clientY);
  hsv.h = Math.round(x * 360);
  emitColor();
}

function updateAlpha(clientX: number, clientY: number) {
  if (!alphaRef.value) return;
  const { x } = getPanelPercent(alphaRef.value, clientX, clientY);
  hsv.a = Number(x.toFixed(2));
  emitColor();
}

function onPointerMove(e: PointerEvent) {
  if (!dragging) return;
  if (dragging === 'sv') updateSv(e.clientX, e.clientY);
  if (dragging === 'hue') updateHue(e.clientX, e.clientY);
  if (dragging === 'alpha') updateAlpha(e.clientX, e.clientY);
}

function stopDragging() {
  dragging = null;
  window.removeEventListener('pointermove', onPointerMove);
  window.removeEventListener('pointerup', stopDragging);
}

function startDragging(
  type: 'sv' | 'hue' | 'alpha',
  e: PointerEvent,
) {
  e.preventDefault();
  dragging = type;
  if (type === 'sv') updateSv(e.clientX, e.clientY);
  if (type === 'hue') updateHue(e.clientX, e.clientY);
  if (type === 'alpha') updateAlpha(e.clientX, e.clientY);
  window.addEventListener('pointermove', onPointerMove);
  window.addEventListener('pointerup', stopDragging);
}

function handleHexCommit() {
  const raw = hexInput.value.trim();
  if (!raw) {
    hexInput.value = formatHexInput(currentTinyColor());
    return;
  }
  const tc = new TinyColor(raw.startsWith('#') ? raw : `#${raw}`);
  if (!tc.isValid) {
    hexInput.value = formatHexInput(currentTinyColor());
    return;
  }
  const next = tc.toHsv();
  hsv.h = Math.round(next.h || 0);
  hsv.s = Math.round((next.s || 0) * 100);
  hsv.v = Math.round((next.v || 0) * 100);
  hsv.a = Number((next.a ?? 1).toFixed(2));
  emitColor();
}

watch(
  () => modelValue.value,
  (value) => {
    if (dragging) return;
    const current = convertToHsl(currentTinyColor().toRgbString());
    if (value && value !== current) {
      syncFromModel(value);
    }
  },
  { immediate: true },
);

watch(open, (value) => {
  if (value) {
    syncFromModel(modelValue.value);
  }
});
</script>

<template>
  <VbenPopover
    v-model:open="open"
    content-class="w-[260px] p-3"
    :content-props="{ side: 'bottom', align: 'start', sideOffset: 6 }"
  >
    <template #trigger>
      <button
        type="button"
        class="color-swatch relative size-8 shrink-0 cursor-pointer overflow-hidden rounded-md border border-border"
      >
        <span
          :style="{ backgroundColor: preview }"
          class="absolute inset-0"
        ></span>
      </button>
    </template>

    <div class="flex flex-col gap-3" @mousedown.stop @pointerdown.stop>
      <!-- SV 面板 -->
      <div
        ref="svRef"
        class="sv-panel relative h-[160px] w-full cursor-crosshair overflow-hidden rounded-md"
        :style="{ backgroundColor: hueColor }"
        @pointerdown="startDragging('sv', $event)"
      >
        <div class="sv-white absolute inset-0"></div>
        <div class="sv-black absolute inset-0"></div>
        <div
          class="sv-cursor absolute size-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white shadow"
          :style="svCursorStyle"
        ></div>
      </div>

      <!-- 色相 + 透明度 + 预览 -->
      <div class="flex items-center gap-3">
        <div
          class="color-swatch relative size-8 shrink-0 overflow-hidden rounded-md border border-border"
        >
          <span
            :style="{ backgroundColor: preview }"
            class="absolute inset-0"
          ></span>
        </div>
        <div class="flex min-w-0 flex-1 flex-col gap-2.5">
          <div
            ref="hueRef"
            class="hue-bar relative h-3 w-full cursor-pointer rounded-full"
            @pointerdown="startDragging('hue', $event)"
          >
            <div
              class="bar-cursor absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white shadow"
              :style="hueCursorStyle"
            ></div>
          </div>
          <div
            ref="alphaRef"
            class="alpha-bar relative h-3 w-full cursor-pointer rounded-full"
            @pointerdown="startDragging('alpha', $event)"
          >
            <div
              class="alpha-bar-fill absolute inset-0 rounded-full"
              :style="{ backgroundImage: alphaBarBackground }"
            ></div>
            <div
              class="bar-cursor absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white shadow"
              :style="alphaCursorStyle"
            ></div>
          </div>
        </div>
      </div>

      <!-- HEX 输入 -->
      <div class="flex items-center gap-2">
        <span class="text-muted-foreground w-9 shrink-0 text-xs">HEX</span>
        <input
          v-model="hexInput"
          class="border-border bg-background text-foreground h-8 min-w-0 flex-1 rounded-md border px-2 font-mono text-xs outline-none focus:border-primary"
          spellcheck="false"
          @keydown.enter.prevent="handleHexCommit"
          @blur="handleHexCommit"
        />
        <span class="text-muted-foreground w-10 shrink-0 text-right text-xs tabular-nums">
          {{ Math.round(hsv.a * 100) }}%
        </span>
      </div>
    </div>
  </VbenPopover>
</template>

<style scoped>
.color-swatch {
  background-color: hsl(var(--background));
  background-image:
    linear-gradient(
      45deg,
      hsl(var(--border)) 25%,
      transparent 25%,
      transparent 75%,
      hsl(var(--border)) 75%
    ),
    linear-gradient(
      45deg,
      hsl(var(--border)) 25%,
      transparent 25%,
      transparent 75%,
      hsl(var(--border)) 75%
    );
  background-position:
    0 0,
    4px 4px;
  background-size: 8px 8px;
}

.sv-white {
  background: linear-gradient(to right, #fff, transparent);
}

.sv-black {
  background: linear-gradient(to top, #000, transparent);
}

.sv-cursor {
  box-shadow:
    0 0 0 1px rgb(0 0 0 / 20%),
    0 1px 2px rgb(0 0 0 / 30%);
}

.hue-bar {
  background: linear-gradient(
    to right,
    #f00 0%,
    #ff0 17%,
    #0f0 33%,
    #0ff 50%,
    #00f 67%,
    #f0f 83%,
    #f00 100%
  );
}

.alpha-bar {
  background-color: hsl(var(--background));
  background-image:
    linear-gradient(
      45deg,
      hsl(var(--border)) 25%,
      transparent 25%,
      transparent 75%,
      hsl(var(--border)) 75%
    ),
    linear-gradient(
      45deg,
      hsl(var(--border)) 25%,
      transparent 25%,
      transparent 75%,
      hsl(var(--border)) 75%
    );
  background-position:
    0 0,
    3px 3px;
  background-size: 6px 6px;
}

.bar-cursor {
  background: transparent;
  box-shadow:
    0 0 0 1px rgb(0 0 0 / 20%),
    0 1px 2px rgb(0 0 0 / 30%);
  transition:
    transform 0.15s ease,
    box-shadow 0.15s ease;
}

.hue-bar:hover .bar-cursor,
.alpha-bar:hover .bar-cursor {
  transform: translate(-50%, -50%) scale(1.12);
  box-shadow:
    0 0 0 1px rgb(0 0 0 / 20%),
    0 0 0 3px hsl(var(--primary) / 25%),
    0 1px 2px rgb(0 0 0 / 30%);
}
</style>
