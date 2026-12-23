import type { ChatMessage } from '#/components/ChatBox/index';

/** 取流式阶段已累积的思考内容 */
export function getStreamedThoughtContent(
  messages: ChatMessage[],
  messageId: string,
): string {
  const message = messages.find((item) => item.id === messageId);
  return (
    message?.reasoning_steps
      ?.find((step) => step.type === 'thought')
      ?.content?.trim() || ''
  );
}

/** 优先使用完整 reasoning，其次保留流式累积内容 */
export function resolveReasoningStepsContent(
  streamed: string,
  reasoning?: string,
): string {
  const fullReasoning = reasoning?.trim() || '';
  if (fullReasoning && fullReasoning.length >= streamed.length) {
    return fullReasoning;
  }
  return streamed || fullReasoning;
}

/** 气泡正文用短摘要；若与完整推理相同则不再重复展示 */
export function resolveSummaryThought(
  thought?: string,
  reasoning?: string,
): string {
  const summary = thought?.trim() || '';
  const full = reasoning?.trim() || '';
  if (!summary) {
    return '';
  }
  if (full && summary === full) {
    return '';
  }
  return summary;
}
