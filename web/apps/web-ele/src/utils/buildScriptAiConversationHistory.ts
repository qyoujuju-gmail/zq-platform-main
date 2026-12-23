import type { ChatMessage } from '#/components/ChatBox/types';

export type ScriptAiHistoryMessage = Pick<
  ChatMessage,
  'role' | 'content' | 'status' | 'modelContent'
>;

/** 剥离 Markdown 代码围栏，提取其中代码（用于 apply） */
export function stripMarkdownCodeFences(raw: string): string {
  const text = raw.trim();
  if (!text) return '';

  const closed = text.match(/^```[\w-]*\s*\n([\s\S]*?)```\s*$/i);
  if (closed?.[1]?.trim()) {
    return closed[1].trim();
  }

  const opened = text.match(/^```[\w-]*\s*\n([\s\S]*)$/i);
  if (opened?.[1]) {
    return opened[1].replace(/\n```\s*$/, '').trim();
  }

  const inline = text.match(/```[\w-]*\s*\n([\s\S]*?)```/i);
  if (inline?.[1]?.trim()) {
    return inline[1].trim();
  }

  return text;
}

/** 从展示文本中移除代码围栏块，仅保留说明文字（用于 history fallback） */
export function removeMarkdownCodeFencesFromDisplay(raw: string): string {
  let text = raw.trim();
  if (!text) return '';
  text = text.replace(/```[\w-]*\s*\n[\s\S]*?```/gi, '').trim();
  text = text.replace(/```[\w-]*\s*\n[\s\S]*$/i, '').trim();
  return text;
}

export function sanitizeSpeechChannel(raw: string, maxChars = 400): string {
  let text = removeMarkdownCodeFencesFromDisplay(raw);
  // Diff / code preview blocks are usually appended after speech; drop from first marker
  const codeBlockAt = text.search(
    /<div\b[^>]*\bchat-(?:script-diff|code-block)\b/i,
  );
  if (codeBlockAt >= 0) {
    text = text.slice(0, codeBlockAt).trim();
  }
  text = text.replace(/<(template|style|script)\b[\s\S]*?<\/\1>/gi, '').trim();
  text = text.replace(
    /<\/?(?:template|style|script|fd-field|div|span|p|h[1-6]|ul|li)\b[^>]*>/gi,
    '',
  ).trim();
  if (/<template>|<script/i.test(text)) return '';
  if (maxChars && text.length > maxChars) {
    return `${text.slice(0, maxChars).trimEnd()}…`;
  }
  return text;
}

/** 从聊天气泡展示文本还原为模型 history（兼容旧消息无 modelContent） */
export function sanitizeAssistantDisplayForHistory(display: string): string {
  let text = sanitizeSpeechChannel(display);
  text = text
    .replace(/\n\n(已自动写入编辑器|已自動寫入編輯器|Auto-applied to editor\.?|Automatically applied to editor\.?)\s*$/i, '')
    .trim();
  return text;
}

export function buildAssistantModelContent(options: {
  thought: string;
  intent?: 'chat' | 'code';
  hadScriptOutput?: boolean;
  scriptApplied?: boolean;
  appliedNote?: string;
  failedNote?: string;
}): string {
  if (options.intent === 'code' && options.hadScriptOutput) {
    if (options.scriptApplied && options.appliedNote) {
      return options.appliedNote;
    }
    if (!options.scriptApplied && options.failedNote) {
      return options.failedNote;
    }
  }

  return sanitizeSpeechChannel(options.thought.trim());
}

/** 构建发给后端的对话历史：不含 Markdown 代码块，代码以 current_script 为准 */
export function buildScriptAiConversationHistory(
  messages: ScriptAiHistoryMessage[],
): Array<{ role: 'assistant' | 'user'; content: string }> {
  const result: Array<{ role: 'assistant' | 'user'; content: string }> = [];

  for (const message of messages) {
    if (message.role !== 'user' && message.role !== 'assistant') {
      continue;
    }
    if (
      message.status === 'streaming' ||
      message.status === 'pending' ||
      message.status === 'failed'
    ) {
      continue;
    }

    if (message.role === 'assistant') {
      const content = (
        message.modelContent ??
        sanitizeAssistantDisplayForHistory(message.content || '')
      ).trim();
      if (!content) continue;
      result.push({ role: 'assistant', content });
      continue;
    }

    const content = message.content?.trim();
    if (!content) continue;
    result.push({ role: 'user', content });
  }

  return result;
}
