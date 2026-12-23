import { describe, expect, it } from 'vitest';

import {
  composeCustomBlockScriptDocument,
  extractScriptDocumentFromAiOutput,
  isValidCustomBlockScriptDocument,
  parseCustomBlockScriptDocument,
} from '../customBlockScriptDocument';

describe('customBlockScriptDocument', () => {
  it('composes and parses structured document', () => {
    const doc = composeCustomBlockScriptDocument({
      templateHtml: '<div>{{ model.a }}</div>',
      mountedScript: 'console.log(1)',
      updatedScript: 'console.log(2)',
      unmountedScript: 'console.log(3)',
    });

    expect(parseCustomBlockScriptDocument(doc)).toEqual({
      templateHtml: '<div>{{ model.a }}</div>',
      styleCss: '',
      mountedScript: 'console.log(1)',
      updatedScript: 'console.log(2)',
      unmountedScript: 'console.log(3)',
    });
  });

  it('parses style block into styleCss', () => {
    const doc = `<template><div class="box">x</div></template>
<script mounted>init()</script>
<style>
.box { color: red; }
</style>`;

    expect(parseCustomBlockScriptDocument(doc)).toEqual({
      templateHtml: '<div class="box">x</div>',
      styleCss: '.box { color: red; }',
      mountedScript: 'init()',
      updatedScript: '',
      unmountedScript: '',
    });
  });

  it('round-trips style block', () => {
    const doc = composeCustomBlockScriptDocument({
      templateHtml: '<div class="box"/>',
      styleCss: '.box { padding: 8px; }',
      mountedScript: 'init()',
    });

    expect(parseCustomBlockScriptDocument(doc).styleCss).toBe(
      '.box { padding: 8px; }',
    );
    expect(doc).toContain('<style>');
  });

  it('supports script slot attribute alias', () => {
    const doc = `<template><p>hi</p></template>
<script slot="updated">doUpdate()</script>`;

    expect(parseCustomBlockScriptDocument(doc).updatedScript).toBe('doUpdate()');
  });

  it('treats plain html as template when no sections', () => {
    const doc = '<div class="box">plain</div>';
    expect(parseCustomBlockScriptDocument(doc).templateHtml).toBe(doc);
    expect(parseCustomBlockScriptDocument(doc).mountedScript).toBe('');
  });

  it('omits empty sections when composing', () => {
    const doc = composeCustomBlockScriptDocument({
      templateHtml: '<div/>',
      mountedScript: 'init()',
    });

    expect(doc).not.toContain('updated');
    expect(doc).not.toContain('unmounted');
  });

  it('validates script document structure', () => {
    expect(
      isValidCustomBlockScriptDocument('<template><div/></template>'),
    ).toBe(true);
    expect(
      isValidCustomBlockScriptDocument('<script mounted>init()</script>'),
    ).toBe(false);
    expect(
      isValidCustomBlockScriptDocument(
        '<template></template><script mounted>init()</script>',
      ),
    ).toBe(false);
    expect(isValidCustomBlockScriptDocument('plain text only')).toBe(false);
  });

  it('rejects plain explanation text without template', () => {
    const explanation =
      'upload 不是表单设计器支持的组件类型。建议改用 input 字段。';
    expect(extractScriptDocumentFromAiOutput(explanation)).toBe('');
    expect(
      extractScriptDocumentFromAiOutput(`\`\`\`html\n${explanation}\n\`\`\``),
    ).toBe('');
  });

  it('extracts script document from AI output variants', () => {
    const doc = '<template><p>hi</p></template>';
    expect(
      extractScriptDocumentFromAiOutput(
        JSON.stringify({ script_document: doc }),
      ),
    ).toBe(doc);
    expect(
      extractScriptDocumentFromAiOutput(`\`\`\`html\n${doc}\n\`\`\``),
    ).toBe(doc);
    expect(extractScriptDocumentFromAiOutput(doc)).toBe(doc);
    expect(
      extractScriptDocumentFromAiOutput(`\`\`\`html\n${doc}`),
    ).toBe(doc);
  });
});
