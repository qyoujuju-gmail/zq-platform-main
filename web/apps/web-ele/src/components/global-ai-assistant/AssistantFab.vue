<script lang="ts" setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';

import { $t } from '@vben/locales';

import { ElTooltip } from 'element-plus';

import AssistantMascot from './AssistantMascot.vue';
import type { AssistantMascotMood } from './AssistantMascot.vue';
import { useAssistantStreaming } from './composables/useAssistantChat';
import { useGlobalAssistant } from './composables/useGlobalAssistant';

defineOptions({ name: 'AssistantFab' });

const emit = defineEmits<{
  click: [];
}>();

const {
  fabLeft,
  fabTop,
  ensureFabPosition,
  setFabPosition,
  getDefaultFabPosition,
} = useGlobalAssistant();
const { streaming } = useAssistantStreaming();

const FAB_LONG_PRESS_MS = 400;
const FAB_DRAG_CANCEL_DISTANCE = 8;

const mascotRef = ref<{ playTap?: () => void } | null>(null);
const dragging = ref(false);
const longPressReady = ref(false);
const hovered = ref(false);

const mood = computed<AssistantMascotMood>(() => {
  if (dragging.value) return 'dragging';
  if (streaming.value) return 'thinking';
  if (hovered.value) return 'hover';
  return 'idle';
});

const fabStyle = computed(() => {
  const pos =
    fabLeft.value !== null && fabTop.value !== null
      ? { left: fabLeft.value, top: fabTop.value }
      : getDefaultFabPosition();
  return {
    left: `${pos.left}px`,
    top: `${pos.top}px`,
  };
});

let longPressTimer: ReturnType<typeof setTimeout> | null = null;
let pointerActive = false;
let suppressClick = false;
let startX = 0;
let startY = 0;
let dragStartLeft = 0;
let dragStartTop = 0;

function clearLongPressTimer() {
  if (longPressTimer) {
    clearTimeout(longPressTimer);
    longPressTimer = null;
  }
}

function cleanupPointerState() {
  pointerActive = false;
  dragging.value = false;
  longPressReady.value = false;
  document.body.style.removeProperty('cursor');
  document.body.style.removeProperty('user-select');
  window.removeEventListener('pointermove', onPointerMove);
  window.removeEventListener('pointerup', onPointerUp);
  window.removeEventListener('pointercancel', onPointerUp);
}

function onPointerMove(event: PointerEvent) {
  if (!pointerActive) return;

  const dx = event.clientX - startX;
  const dy = event.clientY - startY;

  if (!dragging.value) {
    if (Math.hypot(dx, dy) > FAB_DRAG_CANCEL_DISTANCE) {
      clearLongPressTimer();
      suppressClick = true;
    }
    return;
  }

  event.preventDefault();
  suppressClick = true;
  setFabPosition(dragStartLeft + dx, dragStartTop + dy);
}

function onPointerUp() {
  if (!pointerActive) return;

  const shouldOpen = !dragging.value && !suppressClick;
  cleanupPointerState();
  clearLongPressTimer();

  if (shouldOpen) {
    mascotRef.value?.playTap?.();
    // 极短延迟，让挤压动画露一下再打开抽屉（FAB 会被卸载）
    window.setTimeout(() => emit('click'), 70);
  }
}

function onPointerDown(event: PointerEvent) {
  if (event.button !== 0) return;

  event.preventDefault();
  pointerActive = true;
  suppressClick = false;
  dragging.value = false;
  longPressReady.value = false;
  startX = event.clientX;
  startY = event.clientY;

  clearLongPressTimer();
  longPressTimer = setTimeout(() => {
    longPressTimer = null;
    if (!pointerActive) return;

    ensureFabPosition();
    dragging.value = true;
    longPressReady.value = true;
    dragStartLeft = fabLeft.value ?? 0;
    dragStartTop = fabTop.value ?? 0;
    document.body.style.cursor = 'grabbing';
    document.body.style.userSelect = 'none';
  }, FAB_LONG_PRESS_MS);

  window.addEventListener('pointermove', onPointerMove);
  window.addEventListener('pointerup', onPointerUp);
  window.addEventListener('pointercancel', onPointerUp);
}

function handleViewportResize() {
  if (fabLeft.value === null || fabTop.value === null) return;
  ensureFabPosition();
}

onMounted(() => {
  window.addEventListener('resize', handleViewportResize);
});

onUnmounted(() => {
  clearLongPressTimer();
  cleanupPointerState();
  window.removeEventListener('resize', handleViewportResize);
});
</script>

<template>
  <ElTooltip
    :content="$t('global-ai-assistant.fabTooltip')"
    placement="left"
    :show-after="300"
    :disabled="dragging || longPressReady"
  >
    <button
      type="button"
      class="global-ai-assistant-fab"
      :class="{
        'is-dragging': dragging,
        'is-thinking': mood === 'thinking',
        'is-hover': mood === 'hover',
      }"
      :style="fabStyle"
      :aria-label="$t('global-ai-assistant.fabTooltip')"
      @pointerdown="onPointerDown"
      @pointerenter="hovered = true"
      @pointerleave="hovered = false"
    >
      <span class="global-ai-assistant-fab__aura" aria-hidden="true" />
      <span class="global-ai-assistant-fab__ring" aria-hidden="true" />
      <AssistantMascot
        ref="mascotRef"
        class="global-ai-assistant-fab__mascot"
        :mood="mood"
      />
    </button>
  </ElTooltip>
</template>

<style scoped>
.global-ai-assistant-fab {
  position: fixed;
  z-index: calc(var(--popup-z-index, 3000) + 100);
  display: flex;
  align-items: center;
  justify-content: center;
  width: 68px;
  height: 68px;
  padding: 0;
  cursor: pointer;
  touch-action: none;
  user-select: none;
  background: transparent;
  border: none;
  border-radius: 50%;
  transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1);
}

.global-ai-assistant-fab__aura {
  position: absolute;
  inset: 8px;
  pointer-events: none;
  background:
    radial-gradient(
      circle at 50% 42%,
      color-mix(in srgb, var(--el-color-primary) 28%, transparent),
      color-mix(in srgb, var(--el-color-primary) 8%, transparent) 62%,
      transparent 72%
    );
  border-radius: 50%;
  filter: blur(0.2px);
  opacity: 0.95;
  transition:
    opacity 0.25s ease,
    transform 0.25s ease;
}

.global-ai-assistant-fab__ring {
  position: absolute;
  inset: 4px;
  pointer-events: none;
  border: 1.5px solid color-mix(in srgb, var(--el-color-primary) 26%, transparent);
  border-radius: 50%;
  opacity: 0;
  transform: scale(0.92);
  transition:
    opacity 0.25s ease,
    transform 0.25s ease,
    border-color 0.25s ease;
}

.global-ai-assistant-fab:hover:not(.is-dragging) .global-ai-assistant-fab__aura,
.global-ai-assistant-fab.is-hover:not(.is-dragging) .global-ai-assistant-fab__aura {
  opacity: 1;
  transform: scale(1.06);
}

.global-ai-assistant-fab.is-thinking .global-ai-assistant-fab__aura {
  opacity: 1;
  animation: assistant-fab-aura 1.7s ease-in-out infinite;
}

.global-ai-assistant-fab.is-thinking .global-ai-assistant-fab__ring {
  border-color: color-mix(in srgb, var(--el-color-primary) 50%, transparent);
  opacity: 0.7;
  transform: scale(1);
  animation: assistant-fab-ring 1.7s ease-in-out infinite;
}

.global-ai-assistant-fab:active:not(.is-dragging) {
  transform: scale(0.95);
}

.global-ai-assistant-fab.is-dragging {
  cursor: grabbing;
  transform: scale(1.06);
}

.global-ai-assistant-fab.is-dragging .global-ai-assistant-fab__aura {
  opacity: 0.7;
  transform: scale(1.1);
}

.global-ai-assistant-fab:focus-visible {
  outline: 2px solid var(--el-color-primary-light-3);
  outline-offset: 4px;
}

.global-ai-assistant-fab__mascot {
  position: relative;
  z-index: 1;
  width: 58px;
  height: 58px;
  filter: drop-shadow(0 8px 14px rgb(15 23 42 / 22%));
}

@keyframes assistant-fab-aura {
  0%,
  100% {
    transform: scale(1);
    opacity: 0.9;
  }

  50% {
    transform: scale(1.1);
    opacity: 1;
  }
}

@keyframes assistant-fab-ring {
  0%,
  100% {
    transform: scale(1);
    opacity: 0.55;
  }

  50% {
    transform: scale(1.08);
    opacity: 0.9;
  }
}

@media (prefers-reduced-motion: reduce) {
  .global-ai-assistant-fab.is-thinking .global-ai-assistant-fab__aura,
  .global-ai-assistant-fab.is-thinking .global-ai-assistant-fab__ring {
    animation: none;
  }
}
</style>
