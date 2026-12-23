import type { ChatMessage, ReasoningStep } from '#/components/ChatBox';

import type { Ref } from 'vue';
import { computed, ref } from 'vue';

import { $t } from '@vben/locales';
import { preferences } from '@vben/preferences';

import { ElMessage } from 'element-plus';

import {
  sendAssistantMessageStream,
  type AssistantStreamEvent,
} from '../api';
import { tryEmitFromToolResult } from './assistantClientActions';
import { useAssistantPageContext } from './useAssistantPageContext';
import { parseSuggestedReplies } from '#/components/ChatBox/suggestion-utils';

let messageSeq = 0;

function nextMessageId(prefix: string) {
  messageSeq += 1;
  return `${prefix}-${Date.now()}-${messageSeq}`;
}

function normalizeReasoningSteps(steps: any[] | undefined): ReasoningStep[] {
  if (!steps?.length) return [];
  return steps.map((step) => {
    const tool = step.tool || step.content || 'tool';
    return {
      type: (step.type === 'tool_result'
        ? 'tool_result'
        : 'tool_call') as ReasoningStep['type'],
      content: step.content || tool,
      tool,
      params: step.params || step.arguments,
      result: step.result,
      status: (step.status as ReasoningStep['status']) || 'completed',
    };
  });
}

function patchAssistantMessage(
  messages: Ref<ChatMessage[]>,
  messageId: string,
  patch: Partial<ChatMessage>,
) {
  const index = messages.value.findIndex((m) => m.id === messageId);
  if (index < 0) return;
  const current = messages.value[index];
  if (!current) return;
  messages.value[index] = { ...current, ...patch };
}

function isMockMode() {
  return (
    import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === 'true' ||
    import.meta.env.VITE_GLOBAL_AI_ASSISTANT_MOCK === true
  );
}

/**
 * 全局助手流式对话（模块级会话状态，跨路由保持）
 */
const conversationId = ref<string | null>(null);
const streaming = ref(false);
let cancelStream: (() => void) | null = null;
let activeAssistantMessageId: string | null = null;
/** 供 Host 卸载等场景直接停流，无需 messages Ref */
let sharedMessagesRef: Ref<ChatMessage[]> | null = null;

/** 供 FAB 等只读流式状态，无需接入完整 chat */
export function useAssistantStreaming() {
  return { streaming };
}

export function stopActiveAssistantStream(options?: { finalize?: boolean }) {
  const finalize = options?.finalize !== false;
  const id = activeAssistantMessageId;
  const messages = sharedMessagesRef;
  cancelStream?.();
  cancelStream = null;
  streaming.value = false;
  if (finalize && id && messages) {
    const last = messages.value.find((m) => m.id === id);
    if (last?.status === 'streaming') {
      const stoppedText = $t('global-ai-assistant.chatStopped');
      patchAssistantMessage(messages, id, {
        status: last.content ? 'completed' : 'failed',
        content: last.content || stoppedText,
        error_message: last.content ? undefined : stoppedText,
      });
    }
  }
  activeAssistantMessageId = null;
}

export function useAssistantChat(messages: Ref<ChatMessage[]>) {
  sharedMessagesRef = messages;
  const { collectPageContext } = useAssistantPageContext();

  const streamingContent = computed(() => {
    if (!streaming.value || !activeAssistantMessageId) return '';
    const msg = messages.value.find((m) => m.id === activeAssistantMessageId);
    return msg?.status === 'streaming' ? msg.content || '' : '';
  });

  function stopStream(options?: { finalize?: boolean }) {
    stopActiveAssistantStream(options);
  }

  function resetConversation() {
    stopStream({ finalize: false });
    conversationId.value = null;
    messages.value = [];
  }

  function setConversationId(id: string | null) {
    conversationId.value = id;
  }

  async function loadMessagesInto(
    items: Array<{
      id: string;
      role: string;
      content: string;
      status?: string;
      reasoning_steps?: any[];
      sys_create_datetime?: string | null;
    }>,
  ) {
    stopStream({ finalize: false });
    messages.value = items
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .map((m) => {
        const parsed =
          m.role === 'assistant'
            ? parseSuggestedReplies(m.content || '')
            : { cleanContent: m.content || '', suggestions: [] as string[] };
        return {
          id: m.id,
          role: m.role as 'assistant' | 'user',
          content: parsed.cleanContent,
          status: (m.status as ChatMessage['status']) || 'completed',
          reasoning_steps: normalizeReasoningSteps(m.reasoning_steps),
          suggested_replies: parsed.suggestions,
          timestamp: m.sys_create_datetime
            ? new Date(m.sys_create_datetime)
            : undefined,
        };
      });
  }

  function sendMockReply(userText: string, assistantId: string) {
    const reply = $t('global-ai-assistant.mockReply', { message: userText });
    let i = 0;
    const timer = window.setInterval(() => {
      if (activeAssistantMessageId !== assistantId) {
        window.clearInterval(timer);
        return;
      }
      i += 8;
      const chunk = reply.slice(0, i);
      patchAssistantMessage(messages, assistantId, {
        content: chunk,
        status: i >= reply.length ? 'completed' : 'streaming',
      });
      if (i >= reply.length) {
        window.clearInterval(timer);
        streaming.value = false;
        cancelStream = null;
        activeAssistantMessageId = null;
      }
    }, 30);
    cancelStream = () => {
      window.clearInterval(timer);
    };
  }

  function sendMessage(text: string) {
    const content = text.trim();
    if (!content || streaming.value) return;

    messages.value = [
      ...messages.value,
      {
        id: nextMessageId('user'),
        role: 'user',
        content,
        status: 'completed',
        timestamp: new Date(),
      },
    ];

    const assistantId = nextMessageId('assistant');
    activeAssistantMessageId = assistantId;
    messages.value = [
      ...messages.value,
      {
        id: assistantId,
        role: 'assistant',
        content: '',
        status: 'streaming',
        timestamp: new Date(),
        reasoning_steps: [],
      },
    ];
    streaming.value = true;

    if (isMockMode()) {
      sendMockReply(content, assistantId);
      return;
    }

    const pageContext = collectPageContext();
    const locale = preferences.app?.locale || 'zh-CN';
    const failText = $t('global-ai-assistant.chatFailed');

    cancelStream = sendAssistantMessageStream(
      {
        message: content,
        conversation_id: conversationId.value || undefined,
        page_context: pageContext,
        locale,
      },
      (event: AssistantStreamEvent) => {
        if (activeAssistantMessageId !== assistantId) return;

        if (event.conversation_id) {
          conversationId.value = event.conversation_id;
        }

        const last = messages.value.find((m) => m.id === assistantId);
        if (!last || last.role !== 'assistant') return;

        switch (event.type) {
          case 'message_start': {
            patchAssistantMessage(messages, assistantId, { status: 'streaming' });
            break;
          }
          case 'delta': {
            const nextRaw = `${last.content || ''}${event.content || ''}`;
            const parsed = parseSuggestedReplies(nextRaw);
            patchAssistantMessage(messages, assistantId, {
              // 流式阶段保留原文以便块闭合；展示层会再 strip
              content: nextRaw,
              suggested_replies: parsed.suggestions,
              status: 'streaming',
            });
            break;
          }
          case 'tool_start': {
            const steps = [...(last.reasoning_steps || [])];
            const isFirstToolInTurn = !steps.some(
              (s) => s.type === 'tool_call' && s.status === 'running',
            );
            steps.push({
              type: 'tool_call',
              content: event.tool || event.content || 'tool',
              tool: event.tool || event.content,
              params: event.arguments,
              status: 'running',
            });
            patchAssistantMessage(messages, assistantId, {
              reasoning_steps: steps,
              // 工具轮前若已推送过中间文本，清空以免与最终回答拼接
              ...(isFirstToolInTurn && last.content
                ? { content: '' }
                : {}),
            });
            break;
          }
          case 'tool_result': {
            const steps = [...(last.reasoning_steps || [])];
            const idx = [...steps]
              .reverse()
              .findIndex(
                (s) =>
                  s.type === 'tool_call' &&
                  s.status === 'running' &&
                  (s.tool === event.tool || s.content === event.tool),
              );
            const realIdx = idx >= 0 ? steps.length - 1 - idx : -1;
            if (realIdx >= 0) {
              steps[realIdx] = {
                ...steps[realIdx]!,
                status: 'completed',
                result: event.result,
                type: 'tool_result',
              };
            } else {
              steps.push({
                type: 'tool_result',
                content: event.tool || event.content || 'tool',
                tool: event.tool,
                result: event.result,
                status: 'completed',
              });
            }
            patchAssistantMessage(messages, assistantId, {
              reasoning_steps: steps,
            });
            const handled = tryEmitFromToolResult(event.result);
            if (
              handled === 0 &&
              event.result &&
              typeof event.result === 'object' &&
              ((event.result as any).client_action === 'apply_list_filters' ||
                (event.result as any).client_action === 'open_form_add' ||
                (event.result as any).client_action === 'navigate')
            ) {
              const actionType = (event.result as any).client_action;
              ElMessage.warning(
                actionType === 'open_form_add'
                  ? $t('global-ai-assistant.openAddNotClaimed')
                  : actionType === 'navigate'
                    ? $t('global-ai-assistant.navigateNotClaimed')
                    : $t('global-ai-assistant.filterNotClaimed'),
              );
            }
            break;
          }
          case 'message_end': {
            const incoming = normalizeReasoningSteps(event.reasoning_steps);
            const raw = event.content || last.content || '';
            const parsed = parseSuggestedReplies(raw);
            patchAssistantMessage(messages, assistantId, {
              content: parsed.cleanContent,
              suggested_replies: parsed.suggestions,
              reasoning_steps: incoming.length
                ? incoming
                : last.reasoning_steps || [],
              tokens_used: event.tokens_used,
              elapsed_time: event.elapsed_time,
              status: 'completed',
            });
            break;
          }
          case 'error': {
            const err =
              event.content || event.error || last.content || failText;
            patchAssistantMessage(messages, assistantId, {
              content: err,
              status: 'failed',
              error_message: err,
            });
            streaming.value = false;
            cancelStream = null;
            activeAssistantMessageId = null;
            break;
          }
          default:
            break;
        }
      },
      (error) => {
        if (activeAssistantMessageId !== assistantId) return;
        const last = messages.value.find((m) => m.id === assistantId);
        patchAssistantMessage(messages, assistantId, {
          status: 'failed',
          error_message: error.message,
          content: last?.content || error.message || failText,
        });
        streaming.value = false;
        cancelStream = null;
        activeAssistantMessageId = null;
      },
      () => {
        if (activeAssistantMessageId !== assistantId) return;
        const last = messages.value.find((m) => m.id === assistantId);
        if (last?.status === 'streaming') {
          const parsed = parseSuggestedReplies(last.content || '');
          patchAssistantMessage(messages, assistantId, {
            content: parsed.cleanContent,
            suggested_replies: parsed.suggestions,
            status: 'completed',
          });
        }
        streaming.value = false;
        cancelStream = null;
        activeAssistantMessageId = null;
      },
    );
  }

  return {
    conversationId,
    streaming,
    streamingContent,
    sendMessage,
    stopStream,
    resetConversation,
    setConversationId,
    loadMessagesInto,
  };
}
