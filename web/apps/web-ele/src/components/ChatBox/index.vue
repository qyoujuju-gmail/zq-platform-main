<script setup lang="ts">
import type { Attachment, ChatMessage, VoiceMessage } from './types';

/**
 * ChatBox 通用聊天组件 - ChatGPT 风格
 *
 * 适配场景：
 * - 工作流对话
 * - 智能体对话
 * - AI 对话
 */
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';

import { ChevronDown, ChevronUp, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import { ElScrollbar } from 'element-plus';

import AiWorkingAnimation from '#/components/ai-loading/AiWorkingAnimation.vue';
import { getFileUrl } from '#/composables/useFileUrl';
import { openFileSmart } from '#/utils/file-preview';

import InputArea from './InputArea.vue';
import MessageBubble from './MessageBubble.vue';
import { parseSuggestedReplies } from './suggestion-utils';

/**
 * 所有使用 ChatBox 的 AI 对话共用：面板宽度 ≤ 该值时助手头像改到消息顶部。
 * 覆盖全局助手、智能体/工作流调试、表单/脚本 AI 侧栏等。
 */
const COMPACT_HIDE_ASSISTANT_AVATAR_WIDTH = 480;

const props = withDefaults(
  defineProps<{
    acceptFileTypes?: string;
    assistantAvatar?: string;
    assistantName?: string;
    disabled?: boolean;
    emptyText?: string;
    /** 允许仅发送附件（无文本） */
    allowAttachmentOnly?: boolean;
    enableAttachment?: boolean;
    enableFeedback?: boolean;
    enableImage?: boolean;
    enableRegenerate?: boolean;
    enableVoice?: boolean;
    loading?: boolean;
    maxAttachmentSize?: number;
    messages: ChatMessage[];
    placeholder?: string;
    showAvatar?: boolean;
    showClearButton?: boolean;
    showReasoningSteps?: boolean;
    streamingContent?: string;
    userAvatar?: string;
    /** 是否显示思考模式开关 */
    enableThinkingToggle?: boolean;
    /** 思考模式开关文案 */
    thinkingModeLabel?: string;
    /** 思考模式开关提示 */
    thinkingModeTip?: string;
    /** 思考模式是否开启 */
    thinkingMode?: boolean;
    /** 输入区模型选择（仅 LLM chat 模型） */
    enableModelSelect?: boolean;
    modelId?: string;
    modelOptions?: Array<{ id: string; name: string }>;
    modelSelectPlaceholder?: string;
    loadingModels?: boolean;
    // 欢迎配置
    welcomeConfig?: {
      description?: string;
      suggestions?: string[];
      title?: string;
    };
  }>(),
  {
    loading: false,
    showAvatar: true,
    placeholder: '输入消息...',
    disabled: false,
    enableAttachment: false,
    allowAttachmentOnly: false,
    enableImage: false,
    enableVoice: false,
    enableFeedback: false,
    enableRegenerate: false,
    showReasoningSteps: false,
    maxAttachmentSize: 10,
    acceptFileTypes: '.pdf,.doc,.docx,.txt,.md,.json,.csv,.xlsx,.ppt,.pptx',
    showClearButton: false,
    emptyText: '开始对话吧',
    enableThinkingToggle: false,
    thinkingModeLabel: '',
    thinkingModeTip: '',
    thinkingMode: false,
    enableModelSelect: false,
    modelId: '',
    modelOptions: () => [],
    modelSelectPlaceholder: '',
    loadingModels: false,
  },
);

const emit = defineEmits<{
  (e: 'send', message: string, attachments?: Attachment[]): void;
  (e: 'stop'): void;
  (e: 'regenerate', messageId: string): void;
  (e: 'feedback', messageId: string, feedback: 'dislike' | 'like'): void;
  (e: 'clear'): void;
  (e: 'upload', file: File): Promise<Attachment>;
  /** 对话流交互提交 */
  (e: 'interaction-submit', messageId: string, value: any): void;
  /** 对话流交互取消 */
  (e: 'interaction-cancel', messageId: string): void;
  /** 添加消息（内部使用，用于语音消息） */
  (e: 'add-message', message: ChatMessage): void;
  /** 更新消息（内部使用，用于语音识别完成） */
  (e: 'update-message', messageId: string, updates: Partial<ChatMessage>): void;
  (e: 'update:thinkingMode', value: boolean): void;
  (e: 'update:modelId', value: string): void;
  /** 点击助手回复中的站内路径链接 */
  (e: 'navigate', path: string, title?: string): void;
}>();

// 滚动容器 - ElScrollbar 实例
const scrollbarRef = ref<InstanceType<typeof ElScrollbar> | null>(null);
const messagesContainerRef = ref<HTMLElement | null>(null);
const rootRef = ref<HTMLElement | null>(null);
const measuredWidth = ref(0);

/** 距底部小于该值视为贴底（ChatGPT / Claude 同类交互） */
const STICK_TO_BOTTOM_THRESHOLD = 80;

const pinnedToBottom = ref(true);
const showJumpToLatest = computed(
  () => props.messages.length > 0 && !pinnedToBottom.value,
);

let programmaticScroll = false;
let scrollRaf = 0;
let boundWrap: HTMLElement | null = null;
let messagesResizeObserver: ResizeObserver | null = null;

function getWrap(): HTMLElement | null {
  return scrollbarRef.value?.wrapRef ?? null;
}

function isNearBottom(el: HTMLElement) {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= STICK_TO_BOTTOM_THRESHOLD;
}

function pinToBottom() {
  pinnedToBottom.value = true;
}

function scrollToBottom(force = false) {
  if (!force && !pinnedToBottom.value) return;
  if (force) pinToBottom();

  if (scrollRaf) cancelAnimationFrame(scrollRaf);
  scrollRaf = requestAnimationFrame(() => {
    scrollRaf = 0;
    nextTick(() => {
      const wrap = getWrap();
      if (!wrap) return;
      programmaticScroll = true;
      wrap.scrollTop = wrap.scrollHeight;
      requestAnimationFrame(() => {
        programmaticScroll = false;
      });
    });
  });
}

function handleWrapScroll() {
  if (programmaticScroll) return;
  const wrap = getWrap();
  if (!wrap) return;
  pinnedToBottom.value = isNearBottom(wrap);
}

function handleWrapWheel(event: WheelEvent) {
  if (event.deltaY < 0) {
    pinnedToBottom.value = false;
  }
}

function bindWrapListeners() {
  const wrap = getWrap();
  if (boundWrap === wrap) return;
  unbindWrapListeners();
  if (!wrap) return;
  boundWrap = wrap;
  wrap.addEventListener('scroll', handleWrapScroll, { passive: true });
  wrap.addEventListener('wheel', handleWrapWheel, { passive: true });
}

function unbindWrapListeners() {
  if (!boundWrap) return;
  boundWrap.removeEventListener('scroll', handleWrapScroll);
  boundWrap.removeEventListener('wheel', handleWrapWheel);
  boundWrap = null;
}

function bindMessagesResizeObserver() {
  messagesResizeObserver?.disconnect();
  messagesResizeObserver = null;
  const el = messagesContainerRef.value;
  if (!el || typeof ResizeObserver === 'undefined') return;
  messagesResizeObserver = new ResizeObserver(() => {
    if (pinnedToBottom.value) {
      scrollToBottom();
    }
  });
  messagesResizeObserver.observe(el);
}

const lastStreamingFingerprint = computed(() => {
  const last = props.messages[props.messages.length - 1];
  if (!last) return '';
  const thoughtLen = (last.reasoning_steps || [])
    .filter((step) => step.type === 'thought')
    .reduce((sum, step) => sum + (step.content?.length || 0), 0);
  const stepsLen = last.reasoning_steps?.length || 0;
  return [
    last.id,
    last.status,
    last.content?.length || 0,
    thoughtLen,
    stepsLen,
    props.streamingContent?.length || 0,
    props.loading ? '1' : '0',
    props.showReasoningSteps ? '1' : '0',
    props.thinkingMode ? '1' : '0',
  ].join(':');
});

const isCompactLayout = computed(
  () =>
    measuredWidth.value > 0 &&
    measuredWidth.value <= COMPACT_HIDE_ASSISTANT_AVATAR_WIDTH,
);

/** 窄屏仍显示助手头像（移到消息顶部）；总开关仍是 showAvatar */
const showAssistantAvatar = computed(() => props.showAvatar);

let resizeObserver: ResizeObserver | null = null;

function syncMeasuredWidth(el: HTMLElement, width?: number) {
  const next =
    typeof width === 'number' && width > 0
      ? width
      : el.getBoundingClientRect().width;
  if (next > 0) {
    measuredWidth.value = next;
  }
}

onMounted(() => {
  const el = rootRef.value;
  if (!el) return;
  syncMeasuredWidth(el);
  if (typeof ResizeObserver === 'undefined') return;
  resizeObserver = new ResizeObserver((entries) => {
    const entry = entries[0];
    const boxWidth = entry?.borderBoxSize?.[0]?.inlineSize;
    const width =
      typeof boxWidth === 'number' ? boxWidth : entry?.contentRect?.width;
    syncMeasuredWidth(el, width);
  });
  resizeObserver.observe(el);
  nextTick(() => {
    bindWrapListeners();
    bindMessagesResizeObserver();
  });
});

onUnmounted(() => {
  if (scrollRaf) cancelAnimationFrame(scrollRaf);
  unbindWrapListeners();
  messagesResizeObserver?.disconnect();
  messagesResizeObserver = null;
  resizeObserver?.disconnect();
  resizeObserver = null;
});

// 用户头像预加载（避免每条消息重复加载）
const userStore = useUserStore();
const currentUser = computed(() => userStore.userInfo);
const cachedUserAvatarUrl = ref<string | undefined>(undefined);

// 预加载用户头像 URL
async function loadUserAvatarUrl() {
  if (currentUser.value?.avatar) {
    cachedUserAvatarUrl.value = await getFileUrl(currentUser.value.avatar);
  }
}

// 监听用户信息变化，重新加载头像
watch(
  () => currentUser.value?.avatar,
  () => {
    loadUserAvatarUrl();
  },
  { immediate: true },
);

watch(
  () => props.messages.length,
  (len, prevLen) => {
    nextTick(() => {
      bindWrapListeners();
      bindMessagesResizeObserver();
    });
    if (len === 0) {
      pinToBottom();
      return;
    }
    if ((prevLen ?? 0) === 0 || len > (prevLen ?? 0)) {
      scrollToBottom(true);
    }
  },
);

watch(lastStreamingFingerprint, () => {
  if (pinnedToBottom.value) {
    scrollToBottom();
  }
});

watch(
  () => props.loading,
  (loading) => {
    if (loading) {
      scrollToBottom(true);
    }
  },
);

// 处理发送
const handleSend = (message: string, attachments?: Attachment[]) => {
  emit('send', message, attachments);
  scrollToBottom(true);
};

function handleJumpToLatest() {
  scrollToBottom(true);
};

// 处理停止
const handleStop = () => {
  emit('stop');
};

// 处理重新生成
const handleRegenerate = (messageId: string) => {
  emit('regenerate', messageId);
};

// 处理反馈
const handleFeedback = (messageId: string, feedback: 'dislike' | 'like') => {
  emit('feedback', messageId, feedback);
};

// 处理清空
const handleClear = () => {
  emit('clear');
};

// 处理复制
const handleCopy = () => {
  // 复制成功提示由 MessageBubble 处理
};

// 附件预览 / 下载（Office 走 OnlyOffice，其它走预览页）
const handleAttachmentPreview = (attachment: Attachment) => {
  const fileId = attachment.file_id || attachment.id;
  if (!fileId) return;
  void openFileSmart(fileId, attachment.name);
};

// 处理语音消息发送（内部处理，添加语音消息到列表）
const handleSendVoice = (voice: VoiceMessage & { voiceId?: string }) => {
  const voiceId = voice.voiceId || `voice-${Date.now()}`;

  // 创建用户语音消息
  const userMsg: ChatMessage = {
    id: voiceId,
    role: 'user',
    content: '', // 语音消息内容为空，通过 voice 字段显示
    timestamp: new Date(),
    voice,
  };

  // 通知父组件添加消息
  emit('add-message', userMsg);
  scrollToBottom(true);
};

// 处理语音识别完成（内部处理，更新消息并触发 send）
const handleVoiceTranscribed = (voiceId: string, text: string) => {
  // 更新语音消息状态
  emit('update-message', voiceId, {
    content: text,
    voice: {
      transcribeStatus: 'completed',
      transcribedText: text,
    } as any,
  });

  // 识别成功后，触发 send 事件（让父组件处理发送逻辑）
  if (text && !text.startsWith('[')) {
    emit('send', text);
  }
};

// 推荐问题展开状态
const suggestionsExpanded = ref(false);
const MAX_VISIBLE_SUGGESTIONS = 6;

// 显示的推荐问题
const visibleSuggestions = computed(() => {
  const suggestions = props.welcomeConfig?.suggestions || [];
  if (
    suggestionsExpanded.value ||
    suggestions.length <= MAX_VISIBLE_SUGGESTIONS
  ) {
    return suggestions;
  }
  return suggestions.slice(0, MAX_VISIBLE_SUGGESTIONS);
});

// 是否有更多推荐问题
const hasMoreSuggestions = computed(() => {
  const suggestions = props.welcomeConfig?.suggestions || [];
  return suggestions.length > MAX_VISIBLE_SUGGESTIONS;
});

// 点击建议问题
const handleSuggestionClick = (suggestion: string) => {
  emit('send', suggestion);
  scrollToBottom(true);
};

/** 最近一条已完成助手消息的下一步建议（输入框上方 chips） */
const followUpSuggestions = computed(() => {
  if (props.loading) return [] as string[];

  const MAX_FOLLOW_UPS = 2;

  const fallback = (props.welcomeConfig?.suggestions || [])
    .map((s) => String(s || '').trim())
    .filter(Boolean)
    .slice(0, MAX_FOLLOW_UPS);

  for (let i = props.messages.length - 1; i >= 0; i -= 1) {
    const msg = props.messages[i];
    if (!msg || msg.role !== 'assistant') continue;
    if (msg.status === 'streaming' || msg.status === 'pending') continue;

    if (msg.suggested_replies?.length) {
      return msg.suggested_replies.slice(0, MAX_FOLLOW_UPS);
    }
    const parsed = parseSuggestedReplies(msg.content || '');
    if (parsed.suggestions.length) {
      return parsed.suggestions.slice(0, MAX_FOLLOW_UPS);
    }
    // 本条没有解析到建议时，用欢迎态上下文建议兜底（保证输入框上方始终有可点项）
    return fallback;
  }

  return [] as string[];
});

// 切换推荐问题展开状态
const toggleSuggestionsExpand = () => {
  suggestionsExpanded.value = !suggestionsExpanded.value;
};

// 暴露方法
defineExpose({
  scrollToBottom: () => scrollToBottom(true),
});
</script>

<template>
  <div
    ref="rootRef"
    class="chatbox"
    :class="{
      'chatbox-empty': messages.length === 0,
      'is-compact': isCompactLayout,
    }"
  >
    <!-- 内容区域（欢迎页或消息列表） -->
    <div v-if="messages.length === 0" class="chatbox-content">
      <div class="chatbox-center">
        <!-- AI 工作动画 -->
        <AiWorkingAnimation
          :title="welcomeConfig?.title || ''"
          :subtitle="welcomeConfig?.description || emptyText || '开始对话吧'"
          :show-progress="false"
          :show-steps="false"
          :show-background="false"
          class="chatbox-welcome-animation"
        >
          <!-- 建议问题 -->
          <div
            v-if="welcomeConfig?.suggestions?.length"
            class="welcome-suggestions"
          >
            <div class="suggestions-grid">
              <button
                v-for="(suggestion, idx) in visibleSuggestions"
                :key="idx"
                class="suggestion-btn"
                @click="handleSuggestionClick(suggestion)"
              >
                <span>{{ suggestion }}</span>
              </button>
            </div>
            <!-- 展开/收起按钮 -->
            <button
              v-if="hasMoreSuggestions"
              class="expand-btn"
              @click="toggleSuggestionsExpand"
            >
              <span>{{
                suggestionsExpanded
                  ? '收起'
                  : `查看更多 (${welcomeConfig.suggestions.length - MAX_VISIBLE_SUGGESTIONS})`
              }}</span>
              <component
                :is="suggestionsExpanded ? ChevronUp : ChevronDown"
                class="size-4"
              />
            </button>
          </div>
        </AiWorkingAnimation>
      </div>
    </div>

    <!-- 有消息时：消息列表 -->
    <template v-else>
      <!-- 消息列表 -->
      <div class="chatbox-messages-wrap">
        <ElScrollbar ref="scrollbarRef" class="chatbox-messages">
          <div ref="messagesContainerRef" class="messages-container">
            <MessageBubble
              v-for="(message, index) in messages"
              :key="message.id"
              :message="message"
              :show-avatar="showAvatar"
              :show-assistant-avatar="showAssistantAvatar"
              :compact="isCompactLayout"
              :user-avatar="userAvatar"
              :cached-user-avatar-url="cachedUserAvatarUrl"
              :current-user="currentUser"
              :assistant-avatar="assistantAvatar"
              :assistant-name="assistantName"
              :enable-feedback="enableFeedback"
              :enable-regenerate="enableRegenerate"
              :show-reasoning-steps="showReasoningSteps"
              :is-last="index === messages.length - 1"
              @regenerate="handleRegenerate"
              @feedback="handleFeedback"
              @copy="handleCopy"
              @preview="handleAttachmentPreview"
              @navigate="(path, title) => emit('navigate', path, title)"
              @interaction-submit="
                (msgId, value) => $emit('interaction-submit', msgId, value)
              "
              @interaction-cancel="(msgId) => $emit('interaction-cancel', msgId)"
            />
          </div>
        </ElScrollbar>
        <button
          v-if="showJumpToLatest"
          type="button"
          class="jump-latest-btn"
          :title="$t('common.scrollToLatest')"
          :aria-label="$t('common.scrollToLatest')"
          @click="handleJumpToLatest"
        >
          <ChevronDown class="size-4" />
          <span>{{ $t('common.scrollToLatest') }}</span>
        </button>
      </div>

      <!-- 清空按钮 -->
      <button
        v-if="showClearButton && messages.length > 0"
        class="clear-btn"
        title="清空对话"
        @click="handleClear"
      >
        <Trash2 class="size-4" />
      </button>
    </template>

    <!-- 输入区域（始终固定在底部） -->
    <div class="input-wrapper-bottom">
      <div
        v-if="followUpSuggestions.length"
        class="follow-up-suggestions"
      >
        <button
          v-for="(suggestion, idx) in followUpSuggestions"
          :key="`${idx}-${suggestion}`"
          type="button"
          class="follow-up-chip"
          :disabled="loading || disabled"
          @click="handleSuggestionClick(suggestion)"
        >
          {{ suggestion }}
        </button>
      </div>
      <InputArea
        :loading="loading"
        :disabled="disabled"
        :placeholder="placeholder"
        :enable-attachment="enableAttachment"
        :enable-image="enableImage"
        :enable-voice="enableVoice"
        :allow-attachment-only="allowAttachmentOnly"
        :max-attachment-size="maxAttachmentSize"
        :accept-file-types="acceptFileTypes"
        :enable-thinking-toggle="enableThinkingToggle"
        :thinking-mode-label="thinkingModeLabel"
        :thinking-mode-tip="thinkingModeTip"
        :thinking-mode="thinkingMode"
        :enable-model-select="enableModelSelect"
        :model-id="modelId"
        :model-options="modelOptions"
        :model-select-placeholder="modelSelectPlaceholder"
        :loading-models="loadingModels"
        @send="handleSend"
        @stop="handleStop"
        @send-voice="handleSendVoice"
        @voice-transcribed="handleVoiceTranscribed"
        @update:thinking-mode="$emit('update:thinkingMode', $event)"
        @update:model-id="$emit('update:modelId', $event)"
      />
    </div>
  </div>
</template>

<style scoped>
.chatbox {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
  height: 100%;
  background: var(--el-bg-color);
  border-radius: 8px;
  /* border: 1px solid var(--el-border-color-lighter); */
  overflow: hidden;
  position: relative;
  container-type: inline-size;
  container-name: chatbox-panel;
}

/* 内容区域（欢迎页或消息列表） */
.chatbox-content {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.chatbox-messages-wrap {
  position: relative;
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
}

.chatbox-messages {
  flex: 1;
  padding: 16px;
}

.chatbox-messages :deep(.el-scrollbar__wrap) {
  overflow-x: hidden;
}

.chatbox-messages :deep(.el-scrollbar__view) {
  height: 100%;
}

/* 初始状态居中布局 */
.chatbox-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  width: 100%;
  min-height: 0;
  padding: 20px 16px 8px;
  gap: 16px;
  container-type: inline-size;
  container-name: chatbox-welcome;
  overflow: visible;
}

.chatbox-welcome-animation {
  width: 100%;
  flex: 0 1 auto;
  min-height: 0 !important;
  height: auto !important;
  overflow: visible;
}

/* 输入框包装器 - 底部 */
.input-wrapper-bottom {
  width: 100%;
  max-width: 830px;
  margin: 0 auto;
  padding: 0 16px 16px;
}

.follow-up-suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-height: 88px;
  margin: 0 0 10px;
  overflow-x: auto;
  overflow-y: hidden;
  padding-bottom: 2px;
  scrollbar-width: thin;
}

.follow-up-chip {
  flex: 0 1 auto;
  max-width: 100%;
  padding: 6px 12px;
  color: var(--el-text-color-primary);
  font-size: 12px;
  line-height: 1.35;
  text-align: left;
  white-space: nowrap;
  text-overflow: ellipsis;
  overflow: hidden;
  cursor: pointer;
  background: var(--el-fill-color-blank);
  border: 1px solid var(--el-border-color);
  border-radius: 999px;
  transition:
    color 0.15s ease,
    border-color 0.15s ease,
    background-color 0.15s ease,
    box-shadow 0.15s ease;
}

.follow-up-chip:hover:not(:disabled) {
  color: var(--el-color-primary);
  background: color-mix(in srgb, var(--el-color-primary) 8%, transparent);
  border-color: color-mix(in srgb, var(--el-color-primary) 45%, transparent);
  box-shadow: 0 1px 4px rgb(15 23 42 / 6%);
}

.follow-up-chip:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

/* 欢迎页 */
.chatbox-welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.welcome-icon {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
}

.welcome-title {
  font-size: 20px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin: 0 0 8px;
}

.welcome-desc {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  margin: 0;
  max-width: 400px;
}

.welcome-suggestions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  width: 100%;
  max-width: 800px;
}

.suggestions-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  width: 100%;
}

.suggestion-btn {
  padding: 8px 10px;
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: center;
  line-height: 1.4;
  min-height: 44px;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.suggestion-btn span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  word-break: break-all;
}

.suggestion-btn:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.expand-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  border: none;
  border-radius: 16px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.expand-btn:hover {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
}

/* 消息容器 */
.messages-container {
  max-width: 800px;
  margin: 0 auto;
}

.jump-latest-btn {
  position: absolute;
  left: 50%;
  bottom: 12px;
  z-index: 4;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 12px;
  color: var(--el-text-color-primary);
  font-size: 12px;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color);
  border-radius: 999px;
  box-shadow: 0 4px 14px rgb(15 23 42 / 12%);
  transform: translateX(-50%);
}

.jump-latest-btn:hover {
  color: var(--el-color-primary);
  border-color: color-mix(in srgb, var(--el-color-primary) 45%, transparent);
  background: color-mix(in srgb, var(--el-color-primary) 8%, var(--el-bg-color));
}

/* 清空按钮 */
.clear-btn {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 32px;
  height: 32px;
  border: none;
  border-radius: 8px;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  opacity: 0.6;
}

.clear-btn:hover {
  opacity: 1;
  background: var(--el-fill-color-dark);
  color: var(--el-text-color-primary);
}
</style>

<style>
/* 不使用 scoped：要命中子组件 MessageBubble。所有走 ChatBox 的 AI 对话共用。 */
@container chatbox-panel (max-width: 480px) {
  .chatbox .chat-message:not(.is-user) {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }

  .chatbox .chat-message:not(.is-user) .chat-assistant-header {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
  }

  .chatbox .chat-message:not(.is-user) .chat-avatar {
    width: 28px;
    height: 28px;
  }

  .chatbox .chat-message:not(.is-user) .chat-avatar.is-mascot {
    width: 32px;
    height: 32px;
  }

  .chatbox .chat-message:not(.is-user) .chat-content {
    max-width: 100%;
    width: 100%;
  }
}
</style>
