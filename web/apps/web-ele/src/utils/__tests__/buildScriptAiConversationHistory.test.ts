import { describe, expect, it } from 'vitest';

import {
  buildAssistantModelContent,
  buildScriptAiConversationHistory,
  sanitizeAssistantDisplayForHistory,
  stripMarkdownCodeFences,
} from '../buildScriptAiConversationHistory';

describe('buildScriptAiConversationHistory', () => {
  it('strips markdown fences from assistant display fallback', () => {
    const display = `说明文字

\`\`\`html
<template><div>hi</div></template>
\`\`\`

已自动写入编辑器`;

    expect(sanitizeAssistantDisplayForHistory(display)).toBe('说明文字');
  });

  it('uses modelContent instead of display content', () => {
    const history = buildScriptAiConversationHistory([
      { role: 'user', content: '生成卡片', status: 'completed' },
      {
        role: 'assistant',
        content: '```html\n<template></template>\n```',
        modelContent: '脚本已写入编辑器。',
        status: 'completed',
      },
    ]);

    expect(history).toEqual([
      { role: 'user', content: '生成卡片' },
      { role: 'assistant', content: '脚本已写入编辑器。' },
    ]);
  });

  it('skips streaming and failed messages', () => {
    const history = buildScriptAiConversationHistory([
      { role: 'user', content: '你好', status: 'completed' },
      { role: 'assistant', content: '...', status: 'streaming' },
      { role: 'assistant', content: '失败', status: 'failed' },
    ]);

    expect(history).toEqual([{ role: 'user', content: '你好' }]);
  });

  it('buildAssistantModelContent keeps status only for code turns', () => {
    expect(
      buildAssistantModelContent({
        thought: '已按需求调整布局。',
        intent: 'code',
        hadScriptOutput: true,
        scriptApplied: true,
        appliedNote: '脚本已写入编辑器。',
      }),
    ).toBe('脚本已写入编辑器。');
  });

  it('stripMarkdownCodeFences handles opening fence without close', () => {
    expect(
      stripMarkdownCodeFences('```html\n<template><div>x</div></template>'),
    ).toBe('<template><div>x</div></template>');
  });

  it('strips rendered diff blocks from assistant display fallback', () => {
    const display = `已去掉上边框。
<div class="chat-code-block chat-script-diff is-collapsed" data-collapsible="true">
<div class="chat-diff-body"><div class="chat-diff-line is-del">old</div></div>
</div>`;

    expect(sanitizeAssistantDisplayForHistory(display)).toBe('已去掉上边框。');
  });
});
