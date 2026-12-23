import type { Ref } from 'vue';

import type { ChatMessage } from '#/components/ChatBox/index';
import type { ReasoningStep } from '#/components/ChatBox/types';

import {
  buildScriptAiStreamDisplayContent,
  extractCodeBlockFromStreamContent,
  type ScriptAiStreamLanguage,
} from '#/utils/scriptAiStreamDisplay';

export function resolveScriptAiStreamMessageContent(
  streamContent: string,
  thinkingMode: boolean,
): string {
  if (!thinkingMode) {
    return streamContent;
  }
  // 思考模式：主消息优先只展示代码；replace/chat 无围栏时仍展示说明，避免气泡空白
  const codeOnly = extractCodeBlockFromStreamContent(streamContent);
  return codeOnly || streamContent;
}

export function buildScriptAiFinalMessageContent(options: {
  thought: string;
  code: string;
  language: ScriptAiStreamLanguage;
  suffix?: string;
}): string {
  const parts: string[] = [];
  const thought = options.thought.trim();
  if (thought) {
    parts.push(thought);
  }
  const codeBlock = buildScriptAiStreamDisplayContent('', options.code, options.language);
  if (codeBlock) {
    parts.push(codeBlock);
  }
  if (options.suffix?.trim()) {
    parts.push(options.suffix.trim());
  }
  return parts.join('\n\n');
}

export function createScriptAiStreamHandlers(options: {
  assistantId: string;
  thinkingMode: Ref<boolean>;
  buildThoughtSteps: (
    content: string,
    status: 'completed' | 'running',
  ) => ReasoningStep[];
  updateAssistantMessage: (messageId: string, patch: Partial<ChatMessage>) => void;
}) {
  const { assistantId, thinkingMode, buildThoughtSteps, updateAssistantMessage } = options;

  function onThought(thoughtContent: string) {
    if (thinkingMode.value) {
      updateAssistantMessage(assistantId, {
        reasoning_steps: buildThoughtSteps(thoughtContent, 'running'),
        status: 'streaming',
      });
      return;
    }
    // 非思考模式：正文由 onContent 统一输出（说明 + 代码块），忽略 thought 事件避免覆盖代码
  }

  function onContent(streamContent: string) {
    const content = resolveScriptAiStreamMessageContent(
      streamContent,
      thinkingMode.value,
    );
    if (!content) return;
    updateAssistantMessage(assistantId, {
      content,
      status: 'streaming',
    });
  }

  return { onThought, onContent };
}
