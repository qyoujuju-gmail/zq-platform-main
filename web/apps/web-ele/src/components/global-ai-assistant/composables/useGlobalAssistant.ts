import type { ChatMessage } from '#/components/ChatBox';

import { computed, ref, watch } from 'vue';

import {
  getAssistantBootstrapApi,
  type GlobalAssistantBootstrap,
} from '../api';
import { getMockAssistantBootstrap } from '../mock';

/** 默认 / 限制尺寸 */
export const ASSISTANT_DEFAULT_FLOAT_WIDTH = 360;
export const ASSISTANT_DEFAULT_FLOAT_HEIGHT = 680;
export const ASSISTANT_DEFAULT_DOCK_WIDTH = 400;
export const ASSISTANT_MIN_FLOAT_WIDTH = 320;
export const ASSISTANT_MIN_FLOAT_HEIGHT = 360;
export const ASSISTANT_MIN_DOCK_WIDTH = 320;
export const ASSISTANT_MAX_DOCK_WIDTH = 720;
export const ASSISTANT_FAB_SIZE = 68;

/** @deprecated 使用 dockWidth；保留兼容导出 */
export const ASSISTANT_DOCK_WIDTH_PX = ASSISTANT_DEFAULT_DOCK_WIDTH;

/** 模块级状态：跨路由保持开合、吸附与会话 */
const open = ref(false);
const docked = ref(false);
const bootstrap = ref<GlobalAssistantBootstrap | null>(null);
const bootstrapLoaded = ref(false);
const messages = ref<ChatMessage[]>([]);
/** 全屏 agent-chat 等场景禁止打开 */
const pageBlocked = ref(false);

/** 悬浮窗尺寸（left/top 定位；拖动左/上边改宽高） */
const floatWidth = ref(ASSISTANT_DEFAULT_FLOAT_WIDTH);
const floatHeight = ref(ASSISTANT_DEFAULT_FLOAT_HEIGHT);
/** 悬浮窗位置（null = 默认右下角） */
const floatLeft = ref<null | number>(null);
const floatTop = ref<null | number>(null);
/** FAB 位置（null = 默认右下角） */
const fabLeft = ref<null | number>(null);
const fabTop = ref<null | number>(null);
/** 吸附侧栏宽度 */
const dockWidth = ref(ASSISTANT_DEFAULT_DOCK_WIDTH);
const resizing = ref(false);

const FLOAT_EDGE_MARGIN = 8;
const FLOAT_DEFAULT_INSET = 24;
/** FAB 默认距底边，比悬浮窗更高一些，避免贴底遮挡操作区 */
const FAB_DEFAULT_BOTTOM_INSET = 80;
const FAB_DEFAULT_RIGHT_INSET = FLOAT_DEFAULT_INSET;

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

function getViewportSize() {
  if (typeof window === 'undefined') {
    return { width: 1280, height: 800 };
  }
  return {
    width: window.innerWidth,
    height: window.innerHeight,
  };
}

/** 默认右下角位置（等价于原先 right/bottom: 24px） */
function getDefaultFloatPosition(width: number, height: number) {
  const { width: vw, height: vh } = getViewportSize();
  return {
    left: Math.max(FLOAT_EDGE_MARGIN, vw - width - FLOAT_DEFAULT_INSET),
    top: Math.max(FLOAT_EDGE_MARGIN, vh - height - FLOAT_DEFAULT_INSET),
  };
}

function clampFloatPosition(
  left: number,
  top: number,
  width = floatWidth.value,
  height = floatHeight.value,
) {
  const { width: vw, height: vh } = getViewportSize();
  const maxLeft = Math.max(FLOAT_EDGE_MARGIN, vw - width - FLOAT_EDGE_MARGIN);
  const maxTop = Math.max(FLOAT_EDGE_MARGIN, vh - height - FLOAT_EDGE_MARGIN);
  return {
    left: clamp(Math.round(left), FLOAT_EDGE_MARGIN, maxLeft),
    top: clamp(Math.round(top), FLOAT_EDGE_MARGIN, maxTop),
  };
}

/** 默认右下角 FAB 位置（右侧 24px，底边抬高） */
function getDefaultFabPosition() {
  const { width: vw, height: vh } = getViewportSize();
  return {
    left: Math.max(
      FLOAT_EDGE_MARGIN,
      vw - ASSISTANT_FAB_SIZE - FAB_DEFAULT_RIGHT_INSET,
    ),
    top: Math.max(
      FLOAT_EDGE_MARGIN,
      vh - ASSISTANT_FAB_SIZE - FAB_DEFAULT_BOTTOM_INSET,
    ),
  };
}

function clampFabPosition(left: number, top: number) {
  const { width: vw, height: vh } = getViewportSize();
  const maxLeft = Math.max(
    FLOAT_EDGE_MARGIN,
    vw - ASSISTANT_FAB_SIZE - FLOAT_EDGE_MARGIN,
  );
  const maxTop = Math.max(
    FLOAT_EDGE_MARGIN,
    vh - ASSISTANT_FAB_SIZE - FLOAT_EDGE_MARGIN,
  );
  return {
    left: clamp(Math.round(left), FLOAT_EDGE_MARGIN, maxLeft),
    top: clamp(Math.round(top), FLOAT_EDGE_MARGIN, maxTop),
  };
}

function syncDockLayout() {
  if (typeof document === 'undefined') return;

  const active = open.value && docked.value && !pageBlocked.value;
  const root = document.documentElement;
  root.classList.toggle('global-ai-assistant-docked', active);
  root.classList.toggle('global-ai-assistant-resizing', resizing.value);
  root.style.setProperty(
    '--global-ai-assistant-dock-width',
    active ? `${dockWidth.value}px` : '0px',
  );
}

watch([open, docked, pageBlocked, dockWidth, resizing], syncDockLayout, {
  immediate: true,
});

export function useGlobalAssistant() {
  const enabled = computed(() => bootstrap.value?.enabled === true);
  const agent = computed(() => bootstrap.value?.agent ?? null);
  const canOpen = computed(() => enabled.value && !pageBlocked.value);
  const disabledReason = computed(() => bootstrap.value?.reason || '');

  async function loadBootstrap() {
    const useMock =
      import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === 'true' ||
      import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === true;

    if (useMock) {
      bootstrap.value = getMockAssistantBootstrap();
      bootstrapLoaded.value = true;
      return bootstrap.value;
    }

    try {
      bootstrap.value = await getAssistantBootstrapApi();
    } catch (error) {
      console.warn('[global-ai-assistant] bootstrap failed', error);
      bootstrap.value = {
        enabled: false,
        reason: 'bootstrap_error',
        agent: null,
      };
    } finally {
      bootstrapLoaded.value = true;
    }
    return bootstrap.value;
  }

  function setPageBlocked(blocked: boolean) {
    pageBlocked.value = blocked;
    if (blocked) {
      open.value = false;
    }
  }

  function openDrawer() {
    if (!canOpen.value) return;
    open.value = true;
  }

  function closeDrawer() {
    open.value = false;
  }

  function toggleDrawer() {
    if (!canOpen.value) {
      open.value = false;
      return;
    }
    open.value = !open.value;
  }

  function setDocked(value: boolean) {
    docked.value = value;
  }

  function toggleDocked() {
    docked.value = !docked.value;
  }

  function ensureFloatPosition() {
    if (floatLeft.value !== null && floatTop.value !== null) {
      const next = clampFloatPosition(
        floatLeft.value,
        floatTop.value,
        floatWidth.value,
        floatHeight.value,
      );
      floatLeft.value = next.left;
      floatTop.value = next.top;
      return;
    }
    const pos = getDefaultFloatPosition(floatWidth.value, floatHeight.value);
    floatLeft.value = pos.left;
    floatTop.value = pos.top;
  }

  function setFloatSize(width: number, height: number) {
    const { width: vw, height: vh } = getViewportSize();
    floatWidth.value = clamp(
      Math.round(width),
      ASSISTANT_MIN_FLOAT_WIDTH,
      Math.max(ASSISTANT_MIN_FLOAT_WIDTH, vw - FLOAT_EDGE_MARGIN * 2),
    );
    floatHeight.value = clamp(
      Math.round(height),
      ASSISTANT_MIN_FLOAT_HEIGHT,
      Math.max(ASSISTANT_MIN_FLOAT_HEIGHT, vh - FLOAT_EDGE_MARGIN * 2),
    );
    if (floatLeft.value !== null && floatTop.value !== null) {
      const next = clampFloatPosition(
        floatLeft.value,
        floatTop.value,
        floatWidth.value,
        floatHeight.value,
      );
      floatLeft.value = next.left;
      floatTop.value = next.top;
    }
  }

  function setFloatPosition(left: number, top: number) {
    const next = clampFloatPosition(left, top);
    floatLeft.value = next.left;
    floatTop.value = next.top;
  }

  /**
   * 从左侧/上侧改尺寸，保持右/下边缘不动（与拖动手柄位置一致）。
   */
  function resizeFloatFromNW(nextWidth: number, nextHeight: number, anchorRight: number, anchorBottom: number) {
    const { width: vw, height: vh } = getViewportSize();
    const w = clamp(
      Math.round(nextWidth),
      ASSISTANT_MIN_FLOAT_WIDTH,
      Math.max(ASSISTANT_MIN_FLOAT_WIDTH, vw - FLOAT_EDGE_MARGIN * 2),
    );
    const h = clamp(
      Math.round(nextHeight),
      ASSISTANT_MIN_FLOAT_HEIGHT,
      Math.max(ASSISTANT_MIN_FLOAT_HEIGHT, vh - FLOAT_EDGE_MARGIN * 2),
    );
    floatWidth.value = w;
    floatHeight.value = h;
    const next = clampFloatPosition(anchorRight - w, anchorBottom - h, w, h);
    floatLeft.value = next.left;
    floatTop.value = next.top;
  }

  function ensureFabPosition() {
    if (fabLeft.value !== null && fabTop.value !== null) {
      const next = clampFabPosition(fabLeft.value, fabTop.value);
      fabLeft.value = next.left;
      fabTop.value = next.top;
      return;
    }
    const pos = getDefaultFabPosition();
    fabLeft.value = pos.left;
    fabTop.value = pos.top;
  }

  function setFabPosition(left: number, top: number) {
    const next = clampFabPosition(left, top);
    fabLeft.value = next.left;
    fabTop.value = next.top;
  }

  function setDockWidth(width: number) {
    const { width: vw } = getViewportSize();
    dockWidth.value = clamp(
      Math.round(width),
      ASSISTANT_MIN_DOCK_WIDTH,
      Math.min(ASSISTANT_MAX_DOCK_WIDTH, Math.max(ASSISTANT_MIN_DOCK_WIDTH, vw - 240)),
    );
  }

  function setResizing(value: boolean) {
    resizing.value = value;
  }

  function clearMessages() {
    messages.value = [];
  }

  return {
    open,
    docked,
    enabled,
    agent,
    bootstrapLoaded,
    messages,
    pageBlocked,
    canOpen,
    disabledReason,
    floatWidth,
    floatHeight,
    floatLeft,
    floatTop,
    fabLeft,
    fabTop,
    dockWidth,
    resizing,
    loadBootstrap,
    setPageBlocked,
    openDrawer,
    closeDrawer,
    toggleDrawer,
    setDocked,
    toggleDocked,
    ensureFloatPosition,
    setFloatSize,
    setFloatPosition,
    resizeFloatFromNW,
    ensureFabPosition,
    setFabPosition,
    setDockWidth,
    setResizing,
    clearMessages,
    getDefaultFloatPosition,
    getDefaultFabPosition,
  };
}
