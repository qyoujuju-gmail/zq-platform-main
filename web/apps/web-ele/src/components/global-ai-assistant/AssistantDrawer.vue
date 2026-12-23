<script lang="ts" setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';

import { AppWindow, History, PanelRight, Plus, Sparkles, X } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElEmpty, ElMessage, ElTag } from 'element-plus';

import { ChatBox } from '#/components/ChatBox';
import { ZqDialog } from '#/components/zq-dialog';

import type { GlobalAssistantAgentSummary } from './api';
import {
  listAssistantConversationsApi,
  listAssistantMessagesApi,
  type AssistantConversationItem,
} from './api';
import { useAssistantChat } from './composables/useAssistantChat';
import { emitAssistantClientAction } from './composables/assistantClientActions';
import { useAssistantPageContext } from './composables/useAssistantPageContext';
import { useFormRuntimeContext } from './composables/useFormRuntimeContext';
import { useGlobalAssistant } from './composables/useGlobalAssistant';

defineOptions({ name: 'AssistantDrawer' });

const props = defineProps<{
  modelValue: boolean;
  agent: GlobalAssistantAgentSummary | null;
  /** 全屏 agent-chat 时禁止打开 */
  disabled?: boolean;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
}>();

const {
  messages,
  docked,
  floatWidth,
  floatHeight,
  floatLeft,
  floatTop,
  dockWidth,
  closeDrawer,
  toggleDocked,
  ensureFloatPosition,
  setFloatPosition,
  resizeFloatFromNW,
  setDockWidth,
  setResizing,
  getDefaultFloatPosition,
} = useGlobalAssistant();

type ResizeAxis = 'n' | 'w' | 'nw';

const panelStyle = computed(() => {
  if (docked.value) {
    return { width: `${dockWidth.value}px` };
  }
  const pos =
    floatLeft.value !== null && floatTop.value !== null
      ? { left: floatLeft.value, top: floatTop.value }
      : getDefaultFloatPosition(floatWidth.value, floatHeight.value);
  return {
    left: `${pos.left}px`,
    top: `${pos.top}px`,
    width: `${floatWidth.value}px`,
    height: `${floatHeight.value}px`,
    maxWidth: 'calc(100vw - 16px)',
    maxHeight: 'calc(100vh - 16px)',
  };
});

let resizeAxis: ResizeAxis | null = null;
let resizeStartX = 0;
let resizeStartY = 0;
let resizeStartW = 0;
let resizeStartH = 0;
let resizeAnchorRight = 0;
let resizeAnchorBottom = 0;

let dragging = false;
let dragStartX = 0;
let dragStartY = 0;
let dragStartLeft = 0;
let dragStartTop = 0;

function cleanupPointerListeners(
  move: (event: PointerEvent) => void,
  up: () => void,
) {
  window.removeEventListener('pointermove', move);
  window.removeEventListener('pointerup', up);
  window.removeEventListener('pointercancel', up);
  document.body.style.removeProperty('cursor');
  document.body.style.removeProperty('user-select');
}

function onResizePointerMove(event: PointerEvent) {
  if (!resizeAxis) return;

  const dx = event.clientX - resizeStartX;
  const dy = event.clientY - resizeStartY;

  if (docked.value) {
    // 吸附：仅左侧拉宽（向左拖 = 变宽）
    setDockWidth(resizeStartW - dx);
    return;
  }

  // 悬浮：左/上边缘改尺寸，右/下边缘保持不动
  const nextW =
    resizeAxis === 'w' || resizeAxis === 'nw'
      ? resizeStartW - dx
      : resizeStartW;
  const nextH =
    resizeAxis === 'n' || resizeAxis === 'nw'
      ? resizeStartH - dy
      : resizeStartH;
  resizeFloatFromNW(nextW, nextH, resizeAnchorRight, resizeAnchorBottom);
}

function onResizePointerUp() {
  if (!resizeAxis) return;
  resizeAxis = null;
  setResizing(false);
  cleanupPointerListeners(onResizePointerMove, onResizePointerUp);
}

function startResize(axis: ResizeAxis, event: PointerEvent) {
  if (event.button !== 0) return;
  event.preventDefault();
  event.stopPropagation();

  if (!docked.value) {
    ensureFloatPosition();
  }

  resizeAxis = axis;
  resizeStartX = event.clientX;
  resizeStartY = event.clientY;
  resizeStartW = docked.value ? dockWidth.value : floatWidth.value;
  resizeStartH = floatHeight.value;
  resizeAnchorRight = (floatLeft.value ?? 0) + floatWidth.value;
  resizeAnchorBottom = (floatTop.value ?? 0) + floatHeight.value;
  setResizing(true);

  const cursor =
    axis === 'nw' ? 'nwse-resize' : axis === 'n' ? 'ns-resize' : 'ew-resize';
  document.body.style.cursor = cursor;
  document.body.style.userSelect = 'none';

  window.addEventListener('pointermove', onResizePointerMove);
  window.addEventListener('pointerup', onResizePointerUp);
  window.addEventListener('pointercancel', onResizePointerUp);
}

function onDragPointerMove(event: PointerEvent) {
  if (!dragging) return;
  setFloatPosition(
    dragStartLeft + (event.clientX - dragStartX),
    dragStartTop + (event.clientY - dragStartY),
  );
}

function onDragPointerUp() {
  if (!dragging) return;
  dragging = false;
  cleanupPointerListeners(onDragPointerMove, onDragPointerUp);
}

function startHeaderDrag(event: PointerEvent) {
  if (docked.value || event.button !== 0) return;

  const target = event.target as HTMLElement | null;
  if (target?.closest('button, .el-button, a, input, textarea')) {
    return;
  }

  event.preventDefault();
  ensureFloatPosition();
  dragging = true;
  dragStartX = event.clientX;
  dragStartY = event.clientY;
  dragStartLeft = floatLeft.value ?? 0;
  dragStartTop = floatTop.value ?? 0;

  document.body.style.cursor = 'grabbing';
  document.body.style.userSelect = 'none';
  window.addEventListener('pointermove', onDragPointerMove);
  window.addEventListener('pointerup', onDragPointerUp);
  window.addEventListener('pointercancel', onDragPointerUp);
}

function handleViewportResize() {
  if (docked.value) return;
  if (floatLeft.value === null || floatTop.value === null) return;
  ensureFloatPosition();
}

onMounted(() => {
  window.addEventListener('resize', handleViewportResize);
});

onUnmounted(() => {
  onResizePointerUp();
  onDragPointerUp();
  window.removeEventListener('resize', handleViewportResize);
});
const {
  conversationId,
  streaming,
  streamingContent,
  sendMessage,
  stopStream,
  resetConversation,
  setConversationId,
  loadMessagesInto,
} = useAssistantChat(messages);

const visible = computed(() => props.modelValue && !props.disabled);

watch(
  () => props.disabled,
  (disabled) => {
    if (disabled && props.modelValue) {
      closeDrawer();
    }
  },
);

const assistantName = computed(
  () => props.agent?.name || $t('global-ai-assistant.title'),
);

const { collectPageContext } = useAssistantPageContext();
const { context: formRuntimeContext } = useFormRuntimeContext();

const welcomeConfig = computed(() => {
  const page = collectPageContext();
  const runtime = formRuntimeContext.value;
  const isFormRuntime =
    page.page_type === 'online_form_runtime' ||
    !!runtime ||
    !!page.form_code;
  const mode = runtime?.mode || page.mode;
  const viewType = runtime?.view_type || page.view_type;

  let suggestions: string[];
  if (!isFormRuntime) {
    suggestions = [
      $t('global-ai-assistant.suggestionHelp'),
      $t('global-ai-assistant.suggestionNavigate'),
      $t('global-ai-assistant.suggestionPage'),
    ];
  } else if (mode === 'add' || mode === 'edit') {
    suggestions = [
      $t('global-ai-assistant.suggestionFormWhat'),
      $t('global-ai-assistant.suggestionFormFields'),
      $t('global-ai-assistant.suggestionFormFill'),
    ];
  } else if (viewType === 'list' || mode === 'list') {
    suggestions = [
      $t('global-ai-assistant.suggestionFormWhat'),
      $t('global-ai-assistant.suggestionFormPermissions'),
      $t('global-ai-assistant.suggestionFormFilter'),
    ];
  } else {
    // 看板/甘特等或查看模式：导览，不暗示筛选/预填
    suggestions = [
      $t('global-ai-assistant.suggestionFormWhat'),
      $t('global-ai-assistant.suggestionFormPermissions'),
      $t('global-ai-assistant.suggestionFormFields'),
    ];
  }

  return {
    title: assistantName.value,
    description: $t('global-ai-assistant.welcomeDescription'),
    suggestions,
  };
});

const dockToggleLabel = computed(() =>
  docked.value
    ? $t('global-ai-assistant.undock')
    : $t('global-ai-assistant.dock'),
);

const historyVisible = ref(false);
const historyLoading = ref(false);
const historyItems = ref<AssistantConversationItem[]>([]);
let historySelectSeq = 0;

function handleClose() {
  emit('update:modelValue', false);
}

/** 点击回复中的菜单/路径链接 → 复用 open_page 的 navigate 动作 */
function handleNavigate(path: string, title?: string) {
  const href = (path || '').trim();
  if (!href.startsWith('/') || href.startsWith('//')) return;
  const handled = emitAssistantClientAction({
    client_action: 'navigate',
    path: href,
    title: title || undefined,
    summary: title ? `打开「${title}」` : undefined,
  });
  if (handled === 0) {
    ElMessage.warning($t('global-ai-assistant.navigateNotClaimed'));
  }
}

function handleToggleDock() {
  toggleDocked();
}

function handleSend(text: string) {
  sendMessage(text);
}

function handleStop() {
  stopStream({ finalize: true });
}

function handleNewConversation() {
  resetConversation();
  ElMessage.success($t('global-ai-assistant.newChatDone'));
}

async function handleHistoryClick() {
  historyVisible.value = true;
  historyLoading.value = true;
  try {
    if (
      import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === 'true' ||
      import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === true
    ) {
      historyItems.value = [];
    } else {
      historyItems.value = await listAssistantConversationsApi(30);
    }
  } catch {
    historyItems.value = [];
    ElMessage.error($t('global-ai-assistant.historyLoadError'));
  } finally {
    historyLoading.value = false;
  }
}

async function handleSelectHistory(item: AssistantConversationItem) {
  const seq = ++historySelectSeq;
  stopStream({ finalize: false });
  try {
    const rows = await listAssistantMessagesApi(item.id);
    if (seq !== historySelectSeq) return;
    setConversationId(item.id);
    await loadMessagesInto(rows);
    historyVisible.value = false;
  } catch {
    if (seq !== historySelectSeq) return;
    ElMessage.error($t('global-ai-assistant.historyLoadError'));
  }
}

function handleClear() {
  resetConversation();
}

function formatHistoryTime(value?: string | null) {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}
</script>

<template>
  <Transition :name="docked ? 'global-ai-assistant-dock' : 'global-ai-assistant-float'">
    <div
      v-if="visible"
      class="global-ai-assistant-panel"
      :class="{ 'is-docked': docked, 'is-floating': !docked }"
      :style="panelStyle"
      role="dialog"
      aria-modal="false"
      :aria-label="assistantName"
      :data-agent-id="agent?.id || undefined"
    >
      <!-- 拖动手柄：悬浮可改宽高；吸附仅改宽度 -->
      <div
        class="global-ai-assistant-panel__resize global-ai-assistant-panel__resize--w"
        role="separator"
        :aria-label="$t('global-ai-assistant.resizeWidth')"
        @pointerdown="startResize('w', $event)"
      />
      <template v-if="!docked">
        <div
          class="global-ai-assistant-panel__resize global-ai-assistant-panel__resize--n"
          role="separator"
          :aria-label="$t('global-ai-assistant.resizeHeight')"
          @pointerdown="startResize('n', $event)"
        />
        <div
          class="global-ai-assistant-panel__resize global-ai-assistant-panel__resize--nw"
          role="separator"
          :aria-label="$t('global-ai-assistant.resizeBoth')"
          @pointerdown="startResize('nw', $event)"
        />
      </template>

      <header
        class="global-ai-assistant-panel__header"
        :class="{ 'is-draggable': !docked }"
        @pointerdown="startHeaderDrag"
      >
        <div class="global-ai-assistant-panel__title">
          <Sparkles class="global-ai-assistant-panel__title-icon" />
          <span class="global-ai-assistant-panel__title-text">{{
            assistantName
          }}</span>
          <ElTag v-if="streaming" size="small" type="info" effect="plain">
            {{ $t('global-ai-assistant.streaming') }}
          </ElTag>
        </div>
        <div class="global-ai-assistant-panel__actions" @pointerdown.stop>
          <ElButton
            text
            size="small"
            :aria-label="$t('global-ai-assistant.history')"
            :title="$t('global-ai-assistant.history')"
            @click="handleHistoryClick"
          >
            <History class="size-4" />
          </ElButton>
          <ElButton
            text
            size="small"
            :aria-label="$t('global-ai-assistant.newChat')"
            :title="$t('global-ai-assistant.newChat')"
            @click="handleNewConversation"
          >
            <Plus class="size-4" />
          </ElButton>
          <ElButton
            text
            size="small"
            :aria-label="dockToggleLabel"
            :title="dockToggleLabel"
            @click="handleToggleDock"
          >
            <AppWindow v-if="docked" class="size-4" />
            <PanelRight v-else class="size-4" />
          </ElButton>
          <ElButton
            text
            size="small"
            :aria-label="$t('common.close')"
            :title="$t('common.close')"
            @click="handleClose"
          >
            <X class="size-4" />
          </ElButton>
        </div>
      </header>

      <div class="global-ai-assistant-panel__body">
        <ChatBox
          class="global-ai-assistant-panel__chat"
          :messages="messages"
          :loading="streaming"
          :streaming-content="streamingContent"
          :assistant-name="assistantName"
          :welcome-config="welcomeConfig"
          :placeholder="$t('global-ai-assistant.inputPlaceholder')"
          :empty-text="$t('global-ai-assistant.emptyText')"
          :show-clear-button="messages.length > 0"
          :show-reasoning-steps="true"
          :enable-attachment="false"
          :enable-image="false"
          :enable-voice="false"
          @send="handleSend"
          @stop="handleStop"
          @clear="handleClear"
          @navigate="handleNavigate"
        />
      </div>
    </div>
  </Transition>

  <ZqDialog
    v-model="historyVisible"
    :title="$t('global-ai-assistant.history')"
    width="420px"
    :show-footer="false"
    :loading="historyLoading"
    append-to-body
    :z-index="3200"
  >
    <div class="global-ai-assistant-history">
      <ElEmpty
        v-if="!historyLoading && historyItems.length === 0"
        :description="$t('global-ai-assistant.historyEmpty')"
      />
      <button
        v-for="item in historyItems"
        :key="item.id"
        type="button"
        class="global-ai-assistant-history__item"
        :class="{ 'is-active': item.id === conversationId }"
        @click="handleSelectHistory(item)"
      >
        <div class="global-ai-assistant-history__title">
          {{ item.title || $t('global-ai-assistant.untitledChat') }}
        </div>
        <div class="global-ai-assistant-history__meta">
          {{
            $t('global-ai-assistant.historyMeta', {
              count: item.message_count || 0,
              time: formatHistoryTime(item.sys_update_datetime),
            })
          }}
        </div>
      </button>
    </div>
  </ZqDialog>
</template>

<style>
/*
 * 吸附模式：助手占视口最右侧全高；
 * #app（整个 layout：顶栏+侧栏+内容）整体收窄到左侧。
 * transform 使 layout 内 fixed 元素相对 #app 定位，避免顶栏仍按视口 100% 盖住助手。
 */
html.global-ai-assistant-docked {
  overflow-x: hidden;
}

html.global-ai-assistant-docked #app {
  box-sizing: border-box;
  width: calc(100vw - var(--global-ai-assistant-dock-width, 0px));
  max-width: calc(100vw - var(--global-ai-assistant-dock-width, 0px));
  min-height: 100vh;
  min-height: 100dvh;
  transition:
    width 0.2s ease,
    max-width 0.2s ease;
  transform: translate3d(0, 0, 0);
}

html.global-ai-assistant-resizing #app {
  transition: none;
}

.global-ai-assistant-panel {
  position: fixed;
  /* 高于 ElDrawer/Dialog（~2000 / --popup-z-index:3000），低于文件预览等更高层 */
  z-index: calc(var(--popup-z-index, 3000) + 100);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
}

/* 悬浮窗模式（left/top/宽高由 inline style 控制） */
.global-ai-assistant-panel.is-floating {
  border-radius: 16px;
  box-shadow:
    0 12px 40px rgb(0 0 0 / 14%),
    0 2px 8px rgb(0 0 0 / 6%);
}

/* 吸附：贴齐视口右侧，与整个 layout 并排（非整页遮罩 drawer） */
.global-ai-assistant-panel.is-docked {
  top: 0;
  right: 0;
  bottom: 0;
  height: 100vh;
  height: 100dvh;
  border-radius: 0;
  border-top: none;
  border-right: none;
  border-bottom: none;
  box-shadow: -4px 0 24px rgb(0 0 0 / 8%);
}

.global-ai-assistant-panel__resize {
  position: absolute;
  z-index: 2;
  touch-action: none;
}

.global-ai-assistant-panel__resize--w {
  top: 0;
  left: 0;
  width: 6px;
  height: 100%;
  cursor: ew-resize;
}

.global-ai-assistant-panel__resize--n {
  top: 0;
  left: 0;
  width: 100%;
  height: 6px;
  cursor: ns-resize;
}

.global-ai-assistant-panel__resize--nw {
  top: 0;
  left: 0;
  width: 14px;
  height: 14px;
  cursor: nwse-resize;
}

.global-ai-assistant-panel__header {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  height: 56px;
  padding: 0 12px 0 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-bg-color);
}

.global-ai-assistant-panel__header.is-draggable {
  cursor: grab;
  touch-action: none;
  user-select: none;
}

.global-ai-assistant-panel__header.is-draggable:active {
  cursor: grabbing;
}

.global-ai-assistant-panel__title {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 8px;
}

.global-ai-assistant-panel__title-icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  color: var(--el-color-primary);
}

.global-ai-assistant-panel__title-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.global-ai-assistant-panel__actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 0;
  cursor: default;
}

.global-ai-assistant-panel__actions .el-button {
  width: 28px;
  height: 28px;
  min-height: 28px;
  margin: 0 !important;
  padding: 0 !important;
}

.global-ai-assistant-panel__actions .el-button + .el-button {
  margin-left: 0 !important;
}

.global-ai-assistant-panel__body {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  background: var(--el-bg-color-page);
}

.global-ai-assistant-panel__chat {
  flex: 1;
  height: 100%;
  min-height: 0;
}

.global-ai-assistant-panel__chat .chatbox {
  border-radius: 0;
  background: transparent;
  font-size: 12px;
  --chat-text-font-size: 12px;
  --chat-text-line-height: 1.55;
}

/* 助手窄面板：整体略缩小，避免气泡/输入显得偏大 */
.global-ai-assistant-panel__chat .chat-text {
  font-size: var(--chat-text-font-size, 12px);
  line-height: var(--chat-text-line-height, 1.55);
}

.global-ai-assistant-panel__chat :deep(.chat-text.markdown-body h1) {
  font-size: 1.22em;
}

.global-ai-assistant-panel__chat :deep(.chat-text.markdown-body h2) {
  font-size: 1.12em;
}

.global-ai-assistant-panel__chat :deep(.chat-text.markdown-body h3) {
  font-size: 1.06em;
}

.global-ai-assistant-panel__chat :deep(.chat-name) {
  font-size: 11px;
}

.global-ai-assistant-panel__chat :deep(.bubble-meta),
.global-ai-assistant-panel__chat :deep(.steps-header),
.global-ai-assistant-panel__chat :deep(.bubble-steps-header),
.global-ai-assistant-panel__chat :deep(.step-text),
.global-ai-assistant-panel__chat :deep(.step-indicator) {
  font-size: 10px;
}

.global-ai-assistant-panel__chat :deep(.follow-up-chip) {
  font-size: 11px;
  padding: 4px 9px;
}

.global-ai-assistant-panel__chat :deep(.input-textarea),
.global-ai-assistant-panel__chat :deep(.el-textarea__inner) {
  font-size: 12px !important;
}

.global-ai-assistant-panel__chat :deep(.suggestion-btn) {
  font-size: 11px;
}

.global-ai-assistant-panel__chat :deep(.chatbox-messages) {
  padding: 12px;
}

.global-ai-assistant-history {
  min-height: 120px;
  max-height: 360px;
  overflow: auto;
}

.global-ai-assistant-history__item {
  display: block;
  width: 100%;
  padding: 10px 12px;
  margin-bottom: 6px;
  text-align: left;
  cursor: pointer;
  background: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
}

.global-ai-assistant-history__item:hover,
.global-ai-assistant-history__item.is-active {
  border-color: var(--el-color-primary-light-5);
  background: var(--el-color-primary-light-9);
}

.global-ai-assistant-history__title {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.global-ai-assistant-history__meta {
  margin-top: 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

/* 悬浮：自右下角浮出 */
.global-ai-assistant-float-enter-active,
.global-ai-assistant-float-leave-active {
  transform-origin: bottom right;
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}

.global-ai-assistant-float-enter-from,
.global-ai-assistant-float-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.96);
}

/* 侧栏：自右侧滑入 */
.global-ai-assistant-dock-enter-active,
.global-ai-assistant-dock-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.2s ease;
}

.global-ai-assistant-dock-enter-from,
.global-ai-assistant-dock-leave-to {
  opacity: 0;
  transform: translateX(100%);
}

@media (max-width: 480px) {
  .global-ai-assistant-panel.is-floating {
    border-radius: 12px;
  }

  .global-ai-assistant-panel__resize {
    display: none;
  }
}
</style>
