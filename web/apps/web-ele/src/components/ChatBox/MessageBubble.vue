<script setup lang="ts">
import type { Attachment, ChatMessage, KnowledgeCitation, ReasoningStep } from './types';

/**
 * 消息气泡组件 - ChatGPT 风格
 */
import { computed, nextTick, onUnmounted, ref, watch } from 'vue';

import {
  AlertCircle,
  ChevronDown,
  ChevronRight,
  Copy,
  Download,
  FileText,
  Image,
  Loader2,
  RefreshCw,
  ThumbsDown,
  ThumbsUp,
  User,
  Volume2,
} from '@vben/icons';
import { useUserStore } from '@vben/stores';
import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import AssistantMascot from '#/components/global-ai-assistant/AssistantMascot.vue';
import { UserAvatar } from '#/components/user-avatar';
import { downloadFileById } from '#/composables/useFileUrl';

import KnowledgeCitationList from './KnowledgeCitationList.vue';
import {
  buildDisplayCitations,
  extractCitationIndices,
  getDisplayReasoningSteps,
  resolveCitationContext,
} from './citation-utils';
import { renderMarkdownWithCitations } from './markdown';
import { isInternalNavHref, linkifyInternalMenuPaths } from './nav-link-utils';
import { stripSuggestedReplies } from './suggestion-utils';

const props = withDefaults(
  defineProps<{
    assistantAvatar?: string;
    assistantName?: string;
    /** 预加载的用户头像 URL（避免每条消息重复加载） */
    cachedUserAvatarUrl?: string;
    /** 当前用户信息（从父组件传入，避免重复获取） */
    currentUser?: null | {
      avatar?: string;
      realName?: string;
      username?: string;
    };
    enableFeedback?: boolean;
    enableRegenerate?: boolean;
    isLast?: boolean;
    message: ChatMessage;
    showAvatar?: boolean;
    /** 是否显示助手头像 */
    showAssistantAvatar?: boolean;
    /** 窄面板：助手头像放到消息顶部 */
    compact?: boolean;
    showReasoningSteps?: boolean;
    userAvatar?: string;
  }>(),
  {
    showAvatar: true,
    showAssistantAvatar: true,
    compact: false,
    enableFeedback: false,
    enableRegenerate: false,
    showReasoningSteps: true,
    isLast: false,
  },
);

const emit = defineEmits<{
  (e: 'regenerate', messageId: string): void;
  (e: 'feedback', messageId: string, feedback: 'dislike' | 'like'): void;
  (e: 'copy', content: string): void;
  (e: 'preview', attachment: Attachment): void;
  (e: 'download', attachment: Attachment): void;
  (e: 'interaction-submit', messageId: string, value: any): void;
  (e: 'interaction-cancel', messageId: string): void;
  /** 点击助手回复中的站内路径链接 */
  (e: 'navigate', path: string, title?: string): void;
}>();

// 交互输入值
const interactionInputValue = ref('');
const interactionChoiceValue = ref<string | string[]>('');
const downloadingIds = ref<Set<string>>(new Set());

// 多选切换
const toggleMultiChoice = (value: string) => {
  const arr = interactionChoiceValue.value as string[];
  const idx = arr.indexOf(value);
  interactionChoiceValue.value =
    idx === -1 ? [...arr, value] : arr.filter((v) => v !== value);
};

const isUser = computed(() => props.message.role === 'user');
const displayAvatar = computed(() => {
  if (!props.showAvatar) return false;
  if (!isUser.value && !props.showAssistantAvatar) return false;
  return true;
});
const isPending = computed(
  () =>
    props.message.status === 'pending' || props.message.status === 'streaming',
);
const mascotMood = computed(() => (isPending.value ? 'thinking' : 'idle'));
const isFailed = computed(() => props.message.status === 'failed');
const isCompleted = computed(() => props.message.status === 'completed');

// 使用从父组件传入的用户信息（避免重复获取）
// 如果没有传入，则从 store 获取（向后兼容）
const userStore = useUserStore();
const effectiveCurrentUser = computed(
  () => props.currentUser ?? userStore.userInfo,
);

const citationListRef = ref<InstanceType<typeof KnowledgeCitationList> | null>(
  null,
);
const markdownBodyRef = ref<HTMLElement | null>(null);
const highlightedCitationIndex = ref<number | null>(null);

const citationDisplay = computed(() => {
  const context = resolveCitationContext(
    props.message.reasoning_steps,
    props.message.content,
  );
  return buildDisplayCitations(context.allCitations, context.usedIndices);
});

const displayReasoningSteps = computed(() =>
  getDisplayReasoningSteps(props.message.reasoning_steps),
);

const citationContext = computed(() =>
  resolveCitationContext(
    props.message.reasoning_steps,
    props.message.content,
  ),
);

const knowledgeCitations = computed(
  () => citationDisplay.value.citations,
);
const citationIndexRemap = computed(
  () => citationDisplay.value.indexRemap,
);

const maxCitationIndex = computed(() => {
  const { allCitations, usedIndices } = citationContext.value;

  if (Object.keys(citationIndexRemap.value).length > 0) {
    const originalIndices = Object.keys(citationIndexRemap.value).map(Number);
    return Math.max(...originalIndices);
  }

  if (usedIndices?.length) {
    return Math.max(...usedIndices);
  }

  if (props.message.content && allCitations.length > 0) {
    const extracted = extractCitationIndices(
      props.message.content,
      allCitations.length,
    );
    if (extracted.length > 0) {
      return Math.max(...extracted);
    }
  }

  return allCitations.length;
});

// 渲染 Markdown 内容
const renderedContent = computed(() => {
  if (!props.message.content) return '';
  // 用户消息不渲染 Markdown
  if (isUser.value) return props.message.content;
  // 助手消息：剥离建议标记块后再渲染，避免露出 <<<SUGGESTIONS>>>
  const stripped = stripSuggestedReplies(props.message.content);
  if (!stripped) return '';
  // 「菜单名 (/path)」→ Markdown 链接，便于点击打开
  const content = linkifyInternalMenuPaths(stripped);
  return renderMarkdownWithCitations(
    content,
    maxCitationIndex.value,
    citationIndexRemap.value,
  );
});

const handleContentClick = (event: MouseEvent) => {
  const target = event.target as HTMLElement | null;

  const codeToggle = target?.closest(
    '[data-action="toggle-code-block"]',
  ) as HTMLButtonElement | null;
  if (codeToggle) {
    event.preventDefault();
    event.stopPropagation();
    const block = codeToggle.closest('.chat-code-block');
    if (!block) return;
    const expanded = !block.classList.contains('is-expanded');
    block.classList.toggle('is-expanded', expanded);
    block.classList.toggle('is-collapsed', !expanded);
    codeToggle.setAttribute('aria-expanded', String(expanded));
    updateCodeBlockToggleLabel(codeToggle, expanded);
    return;
  }

  const anchor = target?.closest('a') as HTMLAnchorElement | null;
  if (anchor) {
    const href = anchor.getAttribute('href') || '';
    if (isInternalNavHref(href)) {
      event.preventDefault();
      event.stopPropagation();
      const title = (anchor.textContent || '').trim() || undefined;
      emit('navigate', href, title);
      return;
    }
  }

  const badge = target?.closest('[data-citation-index]') as HTMLElement | null;
  if (!badge) return;

  event.preventDefault();
  event.stopPropagation();

  const index = Number(badge.dataset.citationIndex);
  if (!Number.isFinite(index) || index < 1) return;

  highlightedCitationIndex.value = index;
  citationListRef.value?.scrollToCitation(index);

  window.setTimeout(() => {
    if (highlightedCitationIndex.value === index) {
      highlightedCitationIndex.value = null;
    }
  }, 1800);
};

function updateCodeBlockToggleLabel(button: HTMLButtonElement, expanded: boolean) {
  const label = expanded
    ? $t('common.codeBlockCollapse')
    : $t('common.codeBlockExpand');
  button.title = label;
  button.setAttribute('aria-label', label);
  button.innerHTML = expanded ? CODE_BLOCK_COLLAPSE_ICON : CODE_BLOCK_EXPAND_ICON;
}

const CODE_BLOCK_EXPAND_ICON =
  '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false"><path fill="currentColor" d="M7.41 8.59 12 13.17l4.59-4.58L18 10l-6 6-6-6 1.41-1.41z"/></svg>';
const CODE_BLOCK_COLLAPSE_ICON =
  '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false"><path fill="currentColor" d="M7.41 15.41 12 10.83l4.59 4.58L18 14l-6-6-6 6 1.41 1.41z"/></svg>';

const codePinnedToBottom = ref(true);
let codeBlockResizeObserver: ResizeObserver | null = null;
let codeBlockProgrammaticScroll = false;

function isCodeNearBottom(el: HTMLElement) {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= 28;
}

function scrollCodeBlocksToBottom(root: HTMLElement | null) {
  if (!root || !codePinnedToBottom.value) return;
  root
    .querySelectorAll('.chat-code-block.is-collapsed .chat-code-block-scroll')
    .forEach((el) => {
      const scrollEl = el as HTMLElement;
      codeBlockProgrammaticScroll = true;
      scrollEl.scrollTop = scrollEl.scrollHeight;
    });
  requestAnimationFrame(() => {
    codeBlockProgrammaticScroll = false;
  });
}

function bindCodeBlockScrollHandlers(root: HTMLElement | null) {
  if (!root) return;
  root.querySelectorAll('.chat-code-block-scroll').forEach((el) => {
    const scrollEl = el as HTMLElement;
    scrollEl.onwheel = (event) => {
      if (event.deltaY < 0) {
        codePinnedToBottom.value = false;
      }
    };
    scrollEl.onscroll = () => {
      if (codeBlockProgrammaticScroll) return;
      codePinnedToBottom.value = isCodeNearBottom(scrollEl);
    };
  });
}

function setupCodeBlockResizeObserver(root: HTMLElement | null) {
  codeBlockResizeObserver?.disconnect();
  codeBlockResizeObserver = null;
  if (!root || !isPending.value) return;

  codeBlockResizeObserver = new ResizeObserver(() => {
    scrollCodeBlocksToBottom(root);
  });
  root.querySelectorAll('.chat-code-block-scroll pre').forEach((el) => {
    codeBlockResizeObserver?.observe(el);
  });
}

function scheduleCodeBlockEnhancement() {
  nextTick(() => {
    enhanceCodeBlocks(markdownBodyRef.value);
    bindCodeBlockScrollHandlers(markdownBodyRef.value);
    setupCodeBlockResizeObserver(markdownBodyRef.value);
    requestAnimationFrame(() => {
      scrollCodeBlocksToBottom(markdownBodyRef.value);
      markdownBodyRef.value
        ?.querySelectorAll('.chat-code-block')
        .forEach((block) => syncCodeBlockToggleVisibility(block));
      requestAnimationFrame(() => {
        scrollCodeBlocksToBottom(markdownBodyRef.value);
      });
    });
  });
}

function syncCodeBlockToggleVisibility(block: Element) {
  const scrollEl = block.querySelector(
    '.chat-code-block-scroll',
  ) as HTMLElement | null;
  const toggle = block.querySelector(
    '.chat-code-toggle',
  ) as HTMLButtonElement | null;
  if (!scrollEl || !toggle) return;

  const expanded = block.classList.contains('is-expanded');
  const overflow = scrollEl.scrollHeight > scrollEl.clientHeight + 2;
  toggle.hidden = !expanded && !overflow;
}

function enhanceCodeBlocks(root: HTMLElement | null) {
  if (!root) return;

  root.querySelectorAll('.chat-code-block').forEach((block) => {
    const toggle = block.querySelector(
      '.chat-code-toggle',
    ) as HTMLButtonElement | null;
    if (!toggle) return;

    const expanded = block.classList.contains('is-expanded');
    updateCodeBlockToggleLabel(toggle, expanded);
    toggle.setAttribute('aria-expanded', String(expanded));
    syncCodeBlockToggleVisibility(block);
  });
}

watch(renderedContent, scheduleCodeBlockEnhancement, { flush: 'post' });

watch(
  () => props.message.content,
  () => {
    if (isPending.value) {
      scheduleCodeBlockEnhancement();
    }
  },
  { flush: 'post' },
);

watch(isPending, (pending) => {
  if (pending) {
    codePinnedToBottom.value = true;
    scheduleCodeBlockEnhancement();
    return;
  }
  codeBlockResizeObserver?.disconnect();
  codeBlockResizeObserver = null;
});

onUnmounted(() => {
  codeBlockResizeObserver?.disconnect();
  codeBlockResizeObserver = null;
});

// 推理步骤展开状态：执行中默认展开，完成后默认折叠
const stepsExpanded = ref(true);
const hasManuallyToggled = ref(false);
const thoughtScrollRef = ref<HTMLElement | null>(null);
const thoughtPinnedToBottom = ref(true);
let thoughtProgrammaticScroll = false;

const hasThoughtStep = computed(() =>
  props.message.reasoning_steps?.some((step) => step.type === 'thought'),
);

const stepsHeaderLabel = computed(() => {
  if (isPending.value) {
    return hasThoughtStep.value
      ? $t('form-manager.ai.formChatThinking')
      : $t('form-manager.ai.formChatExecuting');
  }
  if (hasThoughtStep.value && props.message.reasoning_steps?.length === 1) {
    return $t('form-manager.ai.formChatThoughtProcess');
  }
  return $t('form-manager.ai.formChatReasoningSteps', {
    count: displayReasoningSteps.value.length || 0,
  });
});

// 当消息状态变为完成时，自动折叠（除非用户手动展开过）
watch(
  () => props.message.status,
  (newStatus) => {
    if (newStatus === 'pending' || newStatus === 'streaming') {
      thoughtPinnedToBottom.value = true;
    }
    if (newStatus === 'completed' && !hasManuallyToggled.value) {
      stepsExpanded.value = false;
    }
  },
  { immediate: true },
);

function isThoughtNearBottom(el: HTMLElement) {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= 28;
}

function scrollThoughtToBottom() {
  if (!isPending.value || !stepsExpanded.value || !thoughtPinnedToBottom.value) {
    return;
  }
  nextTick(() => {
    const el = thoughtScrollRef.value;
    if (!el) return;
    thoughtProgrammaticScroll = true;
    el.scrollTop = el.scrollHeight;
    requestAnimationFrame(() => {
      thoughtProgrammaticScroll = false;
    });
  });
}

function onThoughtScroll() {
  if (thoughtProgrammaticScroll) return;
  const el = thoughtScrollRef.value;
  if (!el) return;
  thoughtPinnedToBottom.value = isThoughtNearBottom(el);
}

function onThoughtWheel(event: WheelEvent) {
  if (event.deltaY < 0) {
    thoughtPinnedToBottom.value = false;
  }
}

watch(
  () =>
    props.message.reasoning_steps
      ?.filter((step) => step.type === 'thought')
      .map((step) => step.content)
      .join(''),
  () => {
    scrollThoughtToBottom();
  },
);

// 手动切换展开状态
const toggleStepsExpanded = () => {
  hasManuallyToggled.value = true;
  stepsExpanded.value = !stepsExpanded.value;
  if (stepsExpanded.value && isPending.value) {
    thoughtPinnedToBottom.value = true;
    scrollThoughtToBottom();
  }
};

// 复制内容
const handleCopy = async () => {
  try {
    await navigator.clipboard.writeText(props.message.content);
    ElMessage.success('已复制到剪贴板');
    emit('copy', props.message.content);
  } catch (error) {
    console.error('复制失败', error);
    ElMessage.error('复制失败，请重试');
  }
};

/** 工具名中文兜底（locale 未命中时仍默认中文） */
const TOOL_LABEL_FALLBACK_ZH: Record<string, string> = {
  get_current_user: '获取当前用户',
  search_menus: '搜索菜单',
  describe_page: '识别当前页面',
  search_knowledge: '检索知识库',
  get_form_runtime_meta: '读取表单信息',
  propose_list_filters: '生成列表筛选',
  open_form_add: '打开新增表单',
  propose_form_fill: '生成表单预填',
};

const STEP_LABEL_FALLBACK_ZH: Record<string, string> = {
  thought: '思考',
  action: '执行',
  observation: '观察',
  tool_call: '调用工具',
  tool_result: '工具结果',
  running: '执行中',
  completed: '已完成',
};

function translateOrFallback(key: string, fallback: string) {
  const translated = $t(key);
  if (!translated || translated === key) return fallback;
  return translated;
}

function resolveToolDisplayName(raw?: string) {
  const name = String(raw || '').trim();
  if (!name) return '';
  return translateOrFallback(
    `global-ai-assistant.tools.${name}`,
    TOOL_LABEL_FALLBACK_ZH[name] || name,
  );
}

// 获取步骤类型标签
const getStepLabel = (step: ReasoningStep) => {
  // 如果是节点类型，根据 status 显示不同的标签
  if (step.type === 'node_start' || step.type === 'node_complete') {
    if (step.status === 'running') {
      return translateOrFallback(
        'global-ai-assistant.stepLabels.running',
        STEP_LABEL_FALLBACK_ZH.running,
      );
    }
    return translateOrFallback(
      'global-ai-assistant.stepLabels.completed',
      STEP_LABEL_FALLBACK_ZH.completed,
    );
  }

  if (step.type === 'knowledge_retrieval') {
    return $t('ai-platform.agent.citation.retrievalStep');
  }
  if (step.type === 'annotation_reply') {
    return $t('ai-platform.agent.citation.annotationStep');
  }

  return translateOrFallback(
    `global-ai-assistant.stepLabels.${step.type}`,
    STEP_LABEL_FALLBACK_ZH[step.type] || step.type,
  );
};

const getStepDisplayContent = (step: ReasoningStep) => {
  if (
    (step.type === 'knowledge_retrieval' || step.type === 'annotation_reply') &&
    step.results?.length
  ) {
    const count = step.results.length;
    const stepCitedCount = step.citations_used?.length || 0;
    if (isCompleted.value) {
      const isActiveStep =
        citationContext.value.activeStepIndex >= 0 &&
        (props.message.reasoning_steps || []).filter(
          (item) =>
            item.type === 'knowledge_retrieval' ||
            item.type === 'annotation_reply',
        )[citationContext.value.activeStepIndex] === step;
      const citedCount = stepCitedCount
        ? stepCitedCount
        : isActiveStep
          ? knowledgeCitations.value.length
          : 0;
      if (citedCount === 0) {
        return $t('ai-platform.agent.citation.retrievalUnusedSummary', {
          count,
        });
      }
      if (citedCount < count) {
        return $t('ai-platform.agent.citation.retrievalCitedSummary', {
          count,
          cited: citedCount,
        });
      }
    }
    return $t('ai-platform.agent.citation.retrievalSummary', { count });
  }

  // 工具调用/结果：展示本地化工具名，而不是英文 function name
  if (step.type === 'tool_call' || step.type === 'tool_result') {
    const name =
      resolveToolDisplayName(step.tool || step.content) || step.content;
    if (step.status === 'running') {
      return `${name}…`;
    }
    if (
      step.result &&
      typeof step.result === 'object' &&
      (step.result as { ok?: boolean }).ok === false
    ) {
      const err =
        (step.result as { error?: string; message?: string }).message ||
        (step.result as { error?: string }).error ||
        '';
      return err ? `${name}（失败: ${err}）` : `${name}（失败）`;
    }
    return name;
  }

  return step.content;
};

const getNodeStepDisplayName = (step: ReasoningStep) => {
  const content = String(step.content || '').trim();
  if (content && content !== step.node_type) {
    return content;
  }
  const nodeLabel = String(step.node_label || '').trim();
  if (nodeLabel && nodeLabel !== step.node_type) {
    return nodeLabel;
  }
  return content || nodeLabel || step.node_type || '';
};

// 获取步骤类型颜色
const getStepColor = (step: ReasoningStep) => {
  // 如果是节点类型，根据 status 显示不同的颜色
  if (step.type === 'node_start' || step.type === 'node_complete') {
    if (step.status === 'running') {
      return 'text-blue-500';
    }
    return 'text-emerald-500';
  }

  const colors: Record<string, string> = {
    thought: 'text-blue-500',
    action: 'text-orange-500',
    observation: 'text-green-500',
    tool_call: 'text-purple-500',
    tool_result: 'text-teal-500',
    knowledge_retrieval: 'text-cyan-500',
    annotation_reply: 'text-emerald-500',
  };
  return colors[step.type] || 'text-gray-500';
};

// 格式化文件大小
const formatFileSize = (bytes?: number) => {
  if (!bytes) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

// 获取附件图标
const getAttachmentIcon = (type: Attachment['type']) => {
  switch (type) {
    case 'audio': {
      return Volume2;
    }
    case 'image': {
      return Image;
    }
    default: {
      return FileText;
    }
  }
};

const isWordAttachment = (att: Attachment) => {
  const name = (att.name || '').toLowerCase();
  return name.endsWith('.docx') || name.endsWith('.doc');
};

const getAttachmentId = (att: Attachment) =>
  String(att.file_id || att.id || '').trim();

const isDownloading = (att: Attachment) => {
  const id = getAttachmentId(att);
  return Boolean(id && downloadingIds.value.has(id));
};

const handleDownloadAttachment = async (att: Attachment, event: Event) => {
  event.stopPropagation();
  const fileId = getAttachmentId(att);
  if (!fileId || isDownloading(att)) return;

  downloadingIds.value = new Set(downloadingIds.value).add(fileId);
  try {
    await downloadFileById(fileId, att.name || 'download');
    emit('download', att);
  } catch (error) {
    console.error('Attachment download failed:', error);
    ElMessage.error($t('file-manager.downloadFailed'));
  } finally {
    const next = new Set(downloadingIds.value);
    next.delete(fileId);
    downloadingIds.value = next;
  }
};

// 语音播放状态
const isPlaying = ref(false);
let audioElement: HTMLAudioElement | null = null;

// 播放/暂停语音
const toggleVoicePlay = () => {
  if (!props.message.voice?.audioUrl) return;

  if (!audioElement) {
    audioElement = new Audio(props.message.voice.audioUrl);
    audioElement.addEventListener('ended', () => {
      isPlaying.value = false;
    });
  }

  if (isPlaying.value) {
    audioElement.pause();
    isPlaying.value = false;
  } else {
    audioElement.play();
    isPlaying.value = true;
  }
};

// 格式化语音时长
const formatVoiceDuration = (seconds: number) => {
  if (seconds < 60) return `${seconds}"`;
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}'${secs}"`;
};
</script>

<template>
  <div
    class="chat-message group"
    :class="{
      'is-user': isUser,
      'no-avatar': !displayAvatar,
      'is-compact': compact && !isUser,
    }"
  >
    <!-- 窄面板：助手头像 + 名称在消息顶部同一行 -->
    <div
      v-if="!isUser && compact && displayAvatar"
      class="chat-assistant-header"
    >
      <div
        class="chat-avatar"
        :class="{ 'is-mascot': !assistantAvatar }"
      >
        <img
          v-if="assistantAvatar"
          :src="assistantAvatar"
          alt="assistant"
        />
        <AssistantMascot
          v-else
          :mood="mascotMood"
          :animated="isLast"
        />
      </div>
      <div v-if="assistantName" class="chat-name">{{ assistantName }}</div>
    </div>

    <!-- 宽面板 / 用户：头像在气泡侧面 -->
    <div
      v-else-if="displayAvatar"
      class="chat-avatar"
      :class="{ 'is-mascot': !isUser && !assistantAvatar }"
    >
      <!-- 用户头像：优先使用预加载的头像 URL -->
      <img
        v-if="isUser && cachedUserAvatarUrl"
        :src="cachedUserAvatarUrl"
        alt="user"
        class="size-9 rounded-full object-cover"
      />
      <!-- 用户头像：使用 UserAvatar 组件（向后兼容，无预加载时） -->
      <UserAvatar
        v-else-if="isUser && effectiveCurrentUser"
        :name="effectiveCurrentUser.realName || effectiveCurrentUser.username"
        :avatar="effectiveCurrentUser.avatar"
        :size="36"
        :font-size="14"
        :shadow="false"
        :show-popover="false"
      />
      <!-- 用户头像加载中或未登录时显示默认图标 -->
      <div
        v-else-if="isUser"
        class="flex size-9 items-center justify-center rounded-full bg-[var(--el-color-primary)]"
      >
        <User class="size-5 text-white" />
      </div>
      <!-- 助手头像：自定义图或悬浮吉祥物 -->
      <img
        v-else-if="!isUser && assistantAvatar"
        :src="assistantAvatar"
        alt="assistant"
      />
      <AssistantMascot
        v-else
        :mood="mascotMood"
        :animated="isLast"
      />
    </div>

    <!-- 消息内容区 -->
    <div class="chat-content">
      <!-- 宽面板：名称在气泡上方；窄面板已放到顶部 header -->
      <div
        v-if="!isUser && assistantName && displayAvatar && !compact"
        class="chat-name"
      >
        {{ assistantName }}
      </div>

      <!-- 消息气泡 -->
      <div class="chat-bubble" :class="{ 'is-error': isFailed }">
        <!-- 执行步骤（执行中展开显示，完成后折叠） -->
        <div v-if="displayReasoningSteps.length" class="bubble-steps">
          <div class="bubble-steps-header" @click="toggleStepsExpanded">
            <component
              :is="stepsExpanded ? ChevronDown : ChevronRight"
              class="size-3"
            />
            <span
              v-if="isPending"
              class="steps-status running"
            >
              {{ stepsHeaderLabel }}
            </span>
            <span v-else class="steps-status">{{ stepsHeaderLabel }}</span>
          </div>
          <div v-if="stepsExpanded" class="bubble-steps-list">
            <div
              v-for="(step, idx) in displayReasoningSteps"
              :key="idx"
              class="bubble-step"
              :class="{
                'is-thought': step.type === 'thought',
                'is-last':
                  idx === displayReasoningSteps.length - 1 && isPending,
              }"
            >
              <span
                v-if="step.type !== 'thought'"
                class="step-indicator"
                :class="getStepColor(step)"
              >
                {{ getStepLabel(step) }}
              </span>
              <div
                v-if="step.type === 'thought'"
                :ref="
                  idx === displayReasoningSteps.length - 1
                    ? (el) => {
                        thoughtScrollRef = el as HTMLElement | null;
                      }
                    : undefined
                "
                class="thought-content"
                @scroll="onThoughtScroll"
                @wheel="onThoughtWheel"
              >
                {{ step.content }}
              </div>
              <span v-else class="step-text">{{
                step.type === 'node_start' || step.type === 'node_complete'
                  ? getNodeStepDisplayName(step)
                  : getStepDisplayContent(step)
              }}</span>
            </div>
          </div>
        </div>

        <!-- 加载中（pending/streaming 且尚无内容/推理步骤时显示） -->
        <div
          v-if="isPending && !message.content && !message.voice && !message.reasoning_steps?.length"
          class="chat-loading"
        >
          <span class="loading-dot"></span>
          <span class="loading-dot"></span>
          <span class="loading-dot"></span>
        </div>

        <!-- 正常内容（有内容时显示，包括流式输出中） -->
        <template v-else>
          <!-- 语音消息 -->
          <div
            v-if="message.voice"
            class="voice-message"
            @click="toggleVoicePlay"
          >
            <div class="voice-waves">
              <span
                v-for="i in 8"
                :key="i"
                class="wave-bar"
                :class="{ playing: isPlaying }"
              ></span>
            </div>
            <!-- <span class="voice-duration">{{ formatVoiceDuration(message.voice.duration) }}</span> -->
          </div>

          <!-- 语音识别状态 -->
          <div v-if="message.voice" class="voice-transcribe-status">
            <template v-if="message.voice.transcribeStatus === 'transcribing'">
              <Loader2 class="size-3 animate-spin" />
              <span>正在识别...</span>
            </template>
            <template v-else-if="message.voice.transcribedText">
              <span class="transcribed-text">{{
                message.voice.transcribedText
              }}</span>
            </template>
          </div>

          <!-- 附件预览 -->
          <div v-if="message.attachments?.length" class="chat-attachments">
            <div
              v-for="att in message.attachments"
              :key="att.file_id || att.id || att.name"
              class="attachment-item"
              @click="$emit('preview', att)"
            >
              <div
                v-if="att.type === 'image' && (att.thumbnail || att.url)"
                class="attachment-image-wrap"
              >
                <img
                  :src="att.thumbnail || att.url"
                  class="attachment-image"
                />
                <button
                  v-if="getAttachmentId(att)"
                  type="button"
                  class="attachment-download-btn is-overlay"
                  :title="$t('file-manager.download')"
                  :disabled="isDownloading(att)"
                  @click="handleDownloadAttachment(att, $event)"
                >
                  <Loader2
                    v-if="isDownloading(att)"
                    class="size-3.5 animate-spin"
                  />
                  <Download v-else class="size-3.5" />
                </button>
              </div>
              <div v-else class="attachment-file">
                <component :is="getAttachmentIcon(att.type)" class="size-5 shrink-0" />
                <div class="file-info">
                  <div class="file-name">{{ att.name }}</div>
                  <div v-if="att.size && att.size > 0" class="file-size">
                    {{ formatFileSize(att.size) }}
                  </div>
                  <div
                    v-else-if="isWordAttachment(att)"
                    class="file-size"
                  >
                    {{
                      $t(
                        'ai-platform.workflow.panels.word_generate.chatAttachmentAction',
                      )
                    }}
                  </div>
                </div>
                <button
                  v-if="getAttachmentId(att)"
                  type="button"
                  class="attachment-download-btn"
                  :title="$t('file-manager.download')"
                  :disabled="isDownloading(att)"
                  @click="handleDownloadAttachment(att, $event)"
                >
                  <Loader2
                    v-if="isDownloading(att)"
                    class="size-3.5 animate-spin"
                  />
                  <Download v-else class="size-3.5" />
                </button>
              </div>
            </div>
          </div>

          <!-- 文本内容（语音消息不显示重复的文本） -->
          <div v-if="isUser && !message.voice" class="chat-text">
            {{ message.content }}
          </div>
          <div
            v-else-if="!isUser"
            ref="markdownBodyRef"
            class="chat-text markdown-body"
            v-html="renderedContent"
            @click="handleContentClick"
          ></div>

          <KnowledgeCitationList
            v-if="!isUser && isCompleted && knowledgeCitations.length"
            ref="citationListRef"
            :citations="knowledgeCitations"
            :highlighted-index="highlightedCitationIndex"
            :message-scope-id="message.id"
          />

          <!-- 错误信息 -->
          <div v-if="isFailed" class="chat-error">
            <AlertCircle class="size-4" />
            <span>{{ message.error_message || '发送失败' }}</span>
          </div>

          <!-- 对话流交互区域 -->
          <div v-if="message.interaction" class="chat-interaction">
            <!-- 问答输入 -->
            <template
              v-if="
                message.interaction.type === 'question' &&
                message.interaction.render_input
              "
            >
              <input
                v-model="interactionInputValue"
                :type="
                  message.interaction.input_type === 'number'
                    ? 'number'
                    : 'text'
                "
                :placeholder="message.interaction.placeholder || '请输入...'"
                class="interaction-input"
                @keyup.enter="
                  $emit('interaction-submit', message.id, interactionInputValue)
                "
              />
              <div class="interaction-buttons">
                <button
                  class="interaction-btn primary"
                  @click="
                    $emit(
                      'interaction-submit',
                      message.id,
                      interactionInputValue,
                    )
                  "
                >
                  提交
                </button>
              </div>
            </template>

            <!-- 选项选择 -->
            <template v-else-if="message.interaction.type === 'choice'">
              <div class="interaction-options">
                <button
                  v-for="opt in message.interaction.options"
                  :key="opt.value"
                  class="option-btn"
                  :class="{
                    selected: message.interaction.multiple
                      ? (interactionChoiceValue as string[]).includes(opt.value)
                      : interactionChoiceValue === opt.value,
                  }"
                  @click="
                    message.interaction?.multiple
                      ? toggleMultiChoice(opt.value)
                      : (interactionChoiceValue = opt.value)
                  "
                >
                  {{ opt.label }}
                </button>
              </div>
              <div class="interaction-buttons">
                <button
                  class="interaction-btn primary"
                  @click="
                    $emit(
                      'interaction-submit',
                      message.id,
                      interactionChoiceValue,
                    )
                  "
                >
                  确定
                </button>
              </div>
            </template>

            <!-- 确认操作 -->
            <template v-else-if="message.interaction.type === 'confirm'">
              <div class="interaction-buttons confirm-buttons">
                <button
                  class="interaction-btn"
                  @click="$emit('interaction-cancel', message.id)"
                >
                  {{ message.interaction.cancel_text || '取消' }}
                </button>
                <button
                  class="interaction-btn primary"
                  @click="$emit('interaction-submit', message.id, true)"
                >
                  {{ message.interaction.confirm_text || '确认' }}
                </button>
              </div>
            </template>
          </div>
        </template>
      </div>

      <!-- 消息操作栏 -->
      <div
        v-if="
          !isUser &&
          (isCompleted || message.status === 'streaming') &&
          message.content
        "
        class="chat-actions"
      >
        <div class="action-info">
          <span v-if="message.elapsed_time">{{ message.elapsed_time }}ms</span>
          <span v-if="message.tokens_used">{{ message.tokens_used }} tokens</span>
        </div>
        <div class="action-buttons">
          <button class="action-btn" title="复制" @click="handleCopy">
            <Copy class="size-4" />
          </button>
          <button
            v-if="enableRegenerate && isLast"
            class="action-btn"
            title="重新生成"
            @click="$emit('regenerate', message.id)"
          >
            <RefreshCw class="size-4" />
          </button>
          <template v-if="enableFeedback">
            <button
              class="action-btn"
              :class="{ active: message.feedback === 'like' }"
              title="有帮助"
              @click="$emit('feedback', message.id, 'like')"
            >
              <ThumbsUp class="size-4" />
            </button>
            <button
              class="action-btn is-dislike"
              :class="{ active: message.feedback === 'dislike' }"
              title="没帮助"
              @click="$emit('feedback', message.id, 'dislike')"
            >
              <ThumbsDown class="size-4" />
            </button>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-message {
  display: flex;
  gap: 12px;
  padding: 16px 0;
}

.chat-message.is-user {
  flex-direction: row-reverse;
}

.chat-message.no-avatar {
  gap: 0;
}

.chat-message.no-avatar .chat-content {
  max-width: 100%;
}

.chat-avatar {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-secondary);
  overflow: hidden;
}

.chat-avatar.is-mascot {
  width: 40px;
  height: 40px;
  background: transparent;
  overflow: visible;
  color: inherit;
}

.chat-avatar.is-mascot :deep(.assistant-mascot) {
  width: 40px;
  height: 40px;
  filter: drop-shadow(0 4px 8px rgb(15 23 42 / 18%));
}

.chat-message.is-user .chat-avatar {
  background: var(--el-color-primary);
  color: #fff;
}

.chat-avatar img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.chat-content {
  flex: 1;
  min-width: 0;
  max-width: 80%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.chat-message.is-user .chat-content {
  align-items: flex-end;
}

.chat-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  margin-bottom: 2px;
}

.chat-assistant-header {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.chat-assistant-header .chat-name {
  margin-bottom: 0;
}

.chat-message.is-compact {
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
}

.chat-message.is-compact .chat-avatar {
  width: 28px;
  height: 28px;
}

.chat-message.is-compact .chat-avatar.is-mascot {
  width: 32px;
  height: 32px;
}

.chat-message.is-compact .chat-avatar.is-mascot :deep(.assistant-mascot) {
  width: 32px;
  height: 32px;
}

.chat-message.is-compact .chat-content {
  max-width: 100%;
  width: 100%;
}

/* 推理步骤 */
.chat-reasoning {
  width: 100%;
  margin-bottom: 8px;
  border-radius: 12px;
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-lighter);
  overflow: hidden;
}

.reasoning-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  transition: background 0.2s;
}

.reasoning-header:hover {
  background: var(--el-fill-color-light);
}

.reasoning-steps {
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 12px;
}

.reasoning-step {
  padding: 8px 0 8px 12px;
  border-left: 2px solid var(--el-border-color);
}

.reasoning-step + .reasoning-step {
  margin-top: 8px;
}

.step-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-type {
  font-size: 12px;
  font-weight: 500;
}

.step-tool {
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.step-content {
  margin-top: 4px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  white-space: pre-wrap;
  line-height: 1.5;
}

.step-params {
  margin-top: 6px;
  padding: 8px;
  border-radius: 6px;
  background: var(--el-fill-color);
  font-size: 12px;
  overflow-x: auto;
}

/* 消息气泡 */
.chat-bubble {
  padding: 12px 16px;
  border-radius: 18px;
  background: var(--el-fill-color-light);
  color: var(--el-text-color-primary);
  word-break: break-word;
}

.chat-message.is-user .chat-bubble {
  background: var(--el-color-primary);
  color: #fff;
  border-bottom-right-radius: 4px;
}

.chat-message:not(.is-user) .chat-bubble {
  border-bottom-left-radius: 4px;
}

.chat-bubble.is-error {
  border: 1px solid var(--el-color-danger-light-5);
}

/* 加载动画 */
.chat-loading {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
}

.loading-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--el-text-color-placeholder);
  animation: loading-bounce 1.4s infinite ease-in-out both;
}

.loading-dot:nth-child(1) {
  animation-delay: -0.32s;
}
.loading-dot:nth-child(2) {
  animation-delay: -0.16s;
}

@keyframes loading-bounce {
  0%,
  80%,
  100% {
    transform: scale(0.6);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* 附件 */
.chat-attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.attachment-item {
  cursor: pointer;
  border-radius: 8px;
  overflow: hidden;
}

.attachment-image-wrap {
  position: relative;
  display: inline-block;
  max-width: 200px;
}

.attachment-image {
  display: block;
  max-width: 200px;
  max-height: 150px;
  object-fit: cover;
  border-radius: 8px;
}

.attachment-download-btn.is-overlay {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 28px;
  height: 28px;
  color: #fff;
  background: rgba(0, 0, 0, 0.45);
}

.attachment-download-btn.is-overlay:hover:not(:disabled) {
  color: #fff;
  background: rgba(0, 0, 0, 0.65);
}

.attachment-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px 8px 12px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  transition: background-color 0.15s ease;
}

.attachment-file:hover {
  background: var(--el-fill-color);
}

.attachment-download-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 28px;
  height: 28px;
  margin-left: 2px;
  border: none;
  border-radius: 6px;
  color: var(--el-text-color-secondary);
  background: transparent;
  cursor: pointer;
  transition:
    background-color 0.15s ease,
    color 0.15s ease;
}

.attachment-download-btn:hover:not(:disabled) {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.attachment-download-btn:disabled {
  cursor: wait;
  opacity: 0.7;
}

.chat-message.is-user .attachment-file {
  background: rgba(255, 255, 255, 0.15);
  border-color: transparent;
}

.chat-message.is-user .attachment-download-btn {
  color: rgba(255, 255, 255, 0.85);
}

.chat-message.is-user .attachment-download-btn:hover:not(:disabled) {
  color: #fff;
  background: rgba(255, 255, 255, 0.18);
}

.file-info {
  min-width: 0;
}

.file-name {
  font-size: 13px;
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  font-size: 11px;
  opacity: 0.7;
}

/* 文本内容 */
.chat-text {
  font-size: var(--chat-text-font-size, 14px);
  line-height: var(--chat-text-line-height, 1.6);
  white-space: pre-wrap;
}

/* Markdown 样式 */
.chat-text.markdown-body {
  white-space: normal;
}

.chat-text.markdown-body :deep(p) {
  margin: 0 0 0.75em;
}

.chat-text.markdown-body :deep(p:last-child) {
  margin-bottom: 0;
}

.chat-text.markdown-body :deep(h1),
.chat-text.markdown-body :deep(h2),
.chat-text.markdown-body :deep(h3),
.chat-text.markdown-body :deep(h4),
.chat-text.markdown-body :deep(h5),
.chat-text.markdown-body :deep(h6) {
  margin: 1em 0 0.5em;
  font-weight: 600;
  line-height: 1.4;
}

.chat-text.markdown-body :deep(h1) {
  font-size: 1.5em;
}
.chat-text.markdown-body :deep(h2) {
  font-size: 1.3em;
}
.chat-text.markdown-body :deep(h3) {
  font-size: 1.15em;
}
.chat-text.markdown-body :deep(h4) {
  font-size: 1em;
}

.chat-text.markdown-body :deep(h1:first-child),
.chat-text.markdown-body :deep(h2:first-child),
.chat-text.markdown-body :deep(h3:first-child) {
  margin-top: 0;
}

.chat-text.markdown-body :deep(ul),
.chat-text.markdown-body :deep(ol) {
  margin: 0.5em 0;
  padding-left: 1.5em;
}

.chat-text.markdown-body :deep(li) {
  margin: 0.25em 0;
}

.chat-text.markdown-body :deep(code) {
  padding: 0.15em 0.4em;
  border-radius: 4px;
  background: var(--el-fill-color);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.9em;
}

.chat-text.markdown-body :deep(pre) {
  margin: 0;
  padding: 12px 16px;
  border-radius: 0;
  background: transparent;
  overflow: visible;
}

.chat-text.markdown-body :deep(.chat-code-block) {
  margin: 0.75em 0;
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-dark);
  overflow: hidden;
}

.chat-text.markdown-body :deep(.chat-code-block-toolbar) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 10px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color);
}

.chat-text.markdown-body :deep(.chat-code-lang) {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  text-transform: lowercase;
  color: var(--el-text-color-secondary);
}

.chat-text.markdown-body :deep(.chat-diff-stats) {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: auto;
  margin-left: 8px;
  font-size: 11px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  line-height: 1;
}

.chat-text.markdown-body :deep(.chat-diff-stats .is-del) {
  color: #c0392b;
}

.chat-text.markdown-body :deep(.chat-diff-stats .is-add) {
  color: #1a7f37;
}

.chat-text.markdown-body :deep(.chat-diff-title) {
  padding: 6px 10px 0;
  font-size: 12px;
  font-weight: 600;
  color: var(--el-text-color-secondary);
}

.chat-text.markdown-body :deep(.chat-diff-body) {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 12px;
  line-height: 1.55;
}

.chat-text.markdown-body :deep(.chat-diff-line) {
  display: flex;
  align-items: stretch;
  min-height: 1.55em;
  color: var(--el-text-color-primary);
}

.chat-text.markdown-body :deep(.chat-diff-gutter) {
  flex-shrink: 0;
  width: 40px;
  padding: 0 8px;
  color: var(--el-text-color-placeholder);
  text-align: right;
  user-select: none;
  font-variant-numeric: tabular-nums;
  background: var(--el-fill-color);
  border-right: 1px solid var(--el-border-color-lighter);
}

.chat-text.markdown-body :deep(.chat-diff-sign) {
  flex-shrink: 0;
  width: 16px;
  padding: 0 2px;
  color: var(--el-text-color-secondary);
  text-align: center;
  user-select: none;
}

.chat-text.markdown-body :deep(.chat-diff-code) {
  flex: 1;
  min-width: 0;
  padding: 0 10px 0 6px;
  white-space: pre;
  overflow: hidden;
}

.chat-text.markdown-body :deep(.chat-diff-line.is-del) {
  background: rgba(248, 81, 73, 0.12);
}

.chat-text.markdown-body :deep(.chat-diff-line.is-add) {
  background: rgba(46, 160, 67, 0.12);
}

.chat-text.markdown-body :deep(.chat-diff-line.is-del .chat-diff-gutter),
.chat-text.markdown-body :deep(.chat-diff-line.is-del .chat-diff-sign) {
  color: #c0392b;
  background: rgba(248, 81, 73, 0.08);
}

.chat-text.markdown-body :deep(.chat-diff-line.is-add .chat-diff-gutter),
.chat-text.markdown-body :deep(.chat-diff-line.is-add .chat-diff-sign) {
  color: #1a7f37;
  background: rgba(46, 160, 67, 0.08);
}

.chat-text.markdown-body :deep(.hljs-comment),
.chat-text.markdown-body :deep(.hljs-quote) {
  color: var(--el-text-color-placeholder);
  font-style: italic;
}

.chat-text.markdown-body :deep(.hljs-keyword),
.chat-text.markdown-body :deep(.hljs-selector-tag),
.chat-text.markdown-body :deep(.hljs-type) {
  color: var(--el-color-primary);
}

.chat-text.markdown-body :deep(.hljs-string),
.chat-text.markdown-body :deep(.hljs-template-variable) {
  color: #22863a;
}

.chat-text.markdown-body :deep(.hljs-number),
.chat-text.markdown-body :deep(.hljs-literal),
.chat-text.markdown-body :deep(.hljs-variable),
.chat-text.markdown-body :deep(.hljs-template-tag),
.chat-text.markdown-body :deep(.hljs-attr) {
  color: #005cc5;
}

.chat-text.markdown-body :deep(.hljs-title),
.chat-text.markdown-body :deep(.hljs-section),
.chat-text.markdown-body :deep(.hljs-attribute),
.chat-text.markdown-body :deep(.hljs-name),
.chat-text.markdown-body :deep(.hljs-selector-id),
.chat-text.markdown-body :deep(.hljs-selector-class) {
  color: #6f42c1;
}

.chat-text.markdown-body :deep(.hljs-built_in),
.chat-text.markdown-body :deep(.hljs-builtin-name) {
  color: #e36209;
}

.chat-text.markdown-body :deep(.chat-code-toggle) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  transition:
    color 0.15s ease,
    background-color 0.15s ease;
}

.chat-text.markdown-body :deep(.chat-code-toggle svg) {
  display: block;
  width: 16px;
  height: 16px;
}

.chat-text.markdown-body :deep(.chat-code-toggle:hover) {
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}

.chat-text.markdown-body :deep(.chat-code-toggle[hidden]) {
  display: none;
}

.chat-text.markdown-body :deep(.chat-code-block-scroll) {
  overflow-x: auto;
  overflow-y: auto;
  scrollbar-width: thin;
}

.chat-text.markdown-body :deep(.chat-code-block.is-collapsed .chat-code-block-scroll) {
  max-height: min(320px, 42vh);
}

.chat-text.markdown-body :deep(.chat-code-block-scroll::-webkit-scrollbar) {
  width: 6px;
  height: 6px;
}

.chat-text.markdown-body :deep(.chat-code-block-scroll::-webkit-scrollbar-thumb) {
  border-radius: 3px;
  background: var(--el-border-color);
}

.chat-text.markdown-body :deep(.chat-code-block pre code) {
  padding: 0;
  background: transparent;
  font-size: 13px;
  line-height: 1.5;
  white-space: pre;
  word-break: normal;
}

.chat-text.markdown-body :deep(blockquote) {
  margin: 0.75em 0;
  padding: 0.5em 1em;
  border-left: 3px solid var(--el-color-primary);
  background: var(--el-fill-color-lighter);
  color: var(--el-text-color-secondary);
}

.chat-text.markdown-body :deep(blockquote p) {
  margin: 0;
}

.chat-text.markdown-body :deep(a) {
  color: var(--el-color-primary);
  text-decoration: none;
  cursor: pointer;
  font-weight: 500;
}

.chat-text.markdown-body :deep(a:hover) {
  text-decoration: underline;
}

.chat-text.markdown-body :deep(table) {
  width: 100%;
  margin: 0.75em 0;
  border-collapse: collapse;
  font-size: 13px;
}

.chat-text.markdown-body :deep(th),
.chat-text.markdown-body :deep(td) {
  padding: 8px 12px;
  border: 1px solid var(--el-border-color);
  text-align: left;
}

.chat-text.markdown-body :deep(th) {
  background: var(--el-fill-color-light);
  font-weight: 600;
}

.chat-text.markdown-body :deep(tr:nth-child(even)) {
  background: var(--el-fill-color-lighter);
}

.chat-text.markdown-body :deep(hr) {
  margin: 1em 0;
  border: none;
  border-top: 1px solid var(--el-border-color);
}

.chat-text.markdown-body :deep(img) {
  max-width: 100%;
  border-radius: 8px;
}

.chat-text.markdown-body :deep(strong) {
  font-weight: 600;
}

.chat-text.markdown-body :deep(em) {
  font-style: italic;
}

.chat-text.markdown-body :deep(.citation-badge) {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 16px;
  height: 16px;
  margin: 0 2px;
  padding: 0 4px;
  font-size: 10px;
  font-weight: 600;
  line-height: 1;
  color: hsl(var(--primary));
  cursor: pointer;
  background: hsl(var(--primary) / 0.12);
  border-radius: 999px;
  vertical-align: super;
}

.chat-text.markdown-body :deep(.citation-badge.citation-invalid) {
  color: hsl(var(--muted-foreground));
  cursor: default;
  background: hsl(var(--muted));
}

/* 错误信息 */
.chat-error {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  font-size: 13px;
  color: var(--el-color-danger);
}

/* 操作栏 */
.chat-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 4px;
  padding: 0 4px;
}

.action-info {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

.action-buttons {
  display: flex;
  gap: 2px;
  opacity: 0;
  transition: opacity 0.2s;
}

.chat-message:hover .action-buttons {
  opacity: 1;
}

.action-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  transition: all 0.2s;
}

.action-btn:hover {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
}

.action-btn.active {
  color: var(--el-color-primary);
}

.action-btn.active.is-dislike {
  color: var(--el-color-danger);
}

/* 语音消息 */
.voice-message {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  cursor: pointer;
  min-width: 120px;
}

.voice-play-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.1);
  flex-shrink: 0;
}

.chat-message.is-user .voice-play-btn {
  background: rgba(255, 255, 255, 0.2);
}

.voice-waves {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 3px;
  flex: 1;
}

.wave-bar {
  width: 3px;
  border-radius: 2px;
  background: currentColor;
  opacity: 0.5;
}

.wave-bar:nth-child(1) {
  height: 10px;
}
.wave-bar:nth-child(2) {
  height: 16px;
}
.wave-bar:nth-child(3) {
  height: 12px;
}
.wave-bar:nth-child(4) {
  height: 18px;
}
.wave-bar:nth-child(5) {
  height: 10px;
}
.wave-bar:nth-child(6) {
  height: 16px;
}
.wave-bar:nth-child(7) {
  height: 12px;
}
.wave-bar:nth-child(8) {
  height: 18px;
}

.wave-bar.playing {
  animation: wave-animation 0.5s ease-in-out infinite alternate;
}

.wave-bar.playing:nth-child(1) {
  animation-delay: 0s;
}
.wave-bar.playing:nth-child(2) {
  animation-delay: 0.1s;
}
.wave-bar.playing:nth-child(3) {
  animation-delay: 0.2s;
}
.wave-bar.playing:nth-child(4) {
  animation-delay: 0.3s;
}
.wave-bar.playing:nth-child(5) {
  animation-delay: 0.4s;
}
.wave-bar.playing:nth-child(6) {
  animation-delay: 0.5s;
}
.wave-bar.playing:nth-child(7) {
  animation-delay: 0.6s;
}
.wave-bar.playing:nth-child(8) {
  animation-delay: 0.7s;
}

@keyframes wave-animation {
  0% {
    transform: scaleY(0.5);
    opacity: 0.4;
  }
  100% {
    transform: scaleY(1.2);
    opacity: 1;
  }
}

.voice-duration {
  font-size: 12px;
  opacity: 0.8;
  flex-shrink: 0;
}

/* 语音识别状态 */
.voice-transcribe-status {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px solid rgba(0, 0, 0, 0.1);
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.chat-message.is-user .voice-transcribe-status {
  border-top-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.8);
}

.transcribed-text {
  font-size: 13px;
}

/* 对话流交互区域 */
.chat-interaction {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
}

.interaction-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  font-size: 14px;
  outline: none;
  transition: border-color 0.2s;
  background: var(--el-bg-color);
  color: var(--el-text-color-primary);
}

.interaction-input:focus {
  border-color: var(--el-color-primary);
}

.interaction-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.option-btn {
  padding: 8px 16px;
  border: 1px solid var(--el-border-color);
  border-radius: 20px;
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}

.option-btn:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.option-btn.selected {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.interaction-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
}

.interaction-buttons.confirm-buttons {
  justify-content: center;
}

.interaction-btn {
  padding: 8px 20px;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.interaction-btn:hover {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
}

.interaction-btn.primary {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary);
  color: #fff;
}

.interaction-btn.primary:hover {
  background: var(--el-color-primary-dark-2);
  border-color: var(--el-color-primary-dark-2);
}

/* 气泡内的执行步骤 */
.bubble-steps {
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px dashed var(--el-border-color-lighter);
}

.bubble-steps-header {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  user-select: none;
}

.bubble-steps-header:hover {
  color: var(--el-text-color-primary);
}

.steps-status {
  font-weight: 500;
}

.steps-status.running {
  color: var(--el-color-primary);
}

.bubble-steps-list {
  margin-top: 4px;
  padding-left: 4px;
}

.bubble-step {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 3px 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.bubble-step.is-thought {
  flex-direction: column;
  align-items: stretch;
  gap: 0;
  padding: 0;
}

.bubble-step.is-last:not(.is-thought) {
  color: var(--el-text-color-primary);
  font-weight: 500;
}

.step-indicator {
  flex-shrink: 0;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 500;
  background: var(--el-fill-color-light);
}

.thought-content {
  width: 100%;
  max-height: min(320px, 42vh);
  overflow-x: hidden;
  overflow-y: auto;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--el-border-color-lighter);
  background: var(--el-fill-color-blank);
  font-size: 12px;
  line-height: 1.65;
  color: var(--el-text-color-regular);
  white-space: pre-wrap;
  word-break: break-word;
  scrollbar-width: thin;
}

.thought-content::-webkit-scrollbar {
  width: 6px;
}

.thought-content::-webkit-scrollbar-thumb {
  border-radius: 3px;
  background: var(--el-border-color);
}

.step-text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
