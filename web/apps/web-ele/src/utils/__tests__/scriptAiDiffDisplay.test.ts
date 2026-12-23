import { describe, expect, it } from 'vitest';

import { findSnippetStartLine } from '../scriptAiDiffDisplay';
import { buildScriptAiDocumentAssistantContent } from '../scriptAiDiffDisplay';

describe('buildScriptAiDocumentAssistantContent', () => {
  it('renders replacement diff with editor line numbers', () => {
    const previous = [
      '<template><div></div></template>',
      '<style>',
      '.form-actions {',
      '  display: flex;',
      '  border-top: 1px solid red;',
      '}',
      '</style>',
    ].join('\n');
    const next = [
      '<template><div></div></template>',
      '<style>',
      '.form-actions {',
      '  display: flex;',
      '}',
      '</style>',
    ].join('\n');

    const content = buildScriptAiDocumentAssistantContent({
      thought: '已去掉上边框。',
      editMode: 'replace',
      previousScript: previous,
      newScript: next,
      replacements: [
        {
          old_string: '.form-actions {\n  display: flex;\n  border-top: 1px solid red;\n}',
          new_string: '.form-actions {\n  display: flex;\n}',
        },
      ],
      suffix: '已自动写入编辑器',
    });

    expect(content).toContain('已去掉上边框。');
    expect(content).toContain('chat-diff-gutter');
    expect(content).toContain('>3<');
    expect(content).toContain('is-del');
    expect(content).toContain('is-add');
    expect(content).not.toContain('```diff');
  });

  it('skips diff when validator rejects new script', () => {
    const content = buildScriptAiDocumentAssistantContent({
      thought: 'upload 不是支持的组件类型。',
      editMode: 'write',
      previousScript: '<template><div/></template>',
      newScript: 'upload 不是支持的组件类型。',
      suffix: '',
      isValidCode: () => false,
    });

    expect(content).toBe('upload 不是支持的组件类型。');
    expect(content).not.toContain('chat-diff-gutter');
  });

  it('uses requested language for empty-editor write preview', () => {
    const content = buildScriptAiDocumentAssistantContent({
      thought: '已生成 SQL。',
      editMode: 'write',
      previousScript: '',
      newScript: 'SELECT 1',
      language: 'sql',
    });
    expect(content).toContain('```sql');
    expect(content).toContain('SELECT 1');
  });

  it('finds snippet start line in the editor document', () => {
    const source = 'a\nb\n.form-actions {\n  gap: 8px;\n}\n';
    expect(findSnippetStartLine(source, '.form-actions {\n  gap: 8px;\n}')).toBe(3);
  });
});
