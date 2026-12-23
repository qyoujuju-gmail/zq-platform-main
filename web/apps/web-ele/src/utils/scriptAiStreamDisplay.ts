export type ScriptAiStreamLanguage =
  | 'html'
  | 'javascript'
  | 'json'
  | 'python'
  | 'sql';

export function buildScriptAiStreamDisplayContent(
  thought: string,
  code: string,
  language: ScriptAiStreamLanguage,
): string {
  const parts: string[] = [];
  const trimmedThought = thought.trim();
  const trimmedCode = code.trim();
  if (trimmedThought) {
    parts.push(trimmedThought);
  }
  if (trimmedCode) {
    parts.push(`\`\`\`${language}\n${trimmedCode}\n\`\`\``);
  }
  return parts.join('\n\n');
}

export function formatScriptAiStreamContent(
  raw: string,
  language: ScriptAiStreamLanguage = 'json',
): string {
  const text = raw.trim();
  if (!text) return '';
  if (text.includes('```')) return text;
  return `\`\`\`${language}\n${text}\n\`\`\``;
}

/** 从流式展示文本中提取代码块（支持未闭合 fence） */
export function extractCodeBlockFromStreamContent(content: string): string {
  const trimmed = content.trim();
  if (!trimmed.includes('```')) return '';

  const match = trimmed.match(/```([\w-]*)\n([\s\S]*?)(?:\n```|$)/);
  if (!match) return '';

  const lang = match[1] || '';
  const code = match[2] || '';
  if (!code.trim()) return '';

  const hasClosingFence = /\n```\s*$/.test(trimmed);
  if (hasClosingFence) {
    return `\`\`\`${lang}\n${code.trim()}\n\`\`\``;
  }
  return `\`\`\`${lang}\n${code}`;
}

/** 从流式展示文本中提取围栏内纯代码 */
export function extractScriptCodeFromStreamContent(content: string): string {
  const fenced = extractCodeBlockFromStreamContent(content);
  if (!fenced) return '';
  const match = fenced.match(/```[\w-]*\s*\n([\s\S]*?)```$/);
  return match?.[1]?.trim() || '';
}
