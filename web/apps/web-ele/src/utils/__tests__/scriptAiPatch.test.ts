import { describe, expect, it } from 'vitest';

import {
  applySearchReplaceEdits,
  computeDiffStats,
  parseEditsFromLlm,
  resolveMergedContent,
  shouldPreferPatchMode,
} from '../scriptAiPatch';

describe('scriptAiPatch', () => {
  it('shouldPreferPatchMode respects empty current', () => {
    expect(shouldPreferPatchMode('', 'modify x')).toBe(false);
  });

  it('shouldPreferPatchMode rejects rewrite requests', () => {
    expect(shouldPreferPatchMode('code', '请从零重写')).toBe(false);
  });

  it('applySearchReplaceEdits applies single edit', () => {
    const result = applySearchReplaceEdits('const a = 1;', [
      { search: 'const a = 1;', replace: 'const a = 2;' },
    ]);
    expect(result.ok).toBe(true);
    expect(result.merged).toBe('const a = 2;');
  });

  it('applySearchReplaceEdits fails when search not unique', () => {
    const result = applySearchReplaceEdits('foo\nfoo', [
      { search: 'foo', replace: 'bar' },
    ]);
    expect(result.ok).toBe(false);
  });

  it('computeDiffStats counts changes', () => {
    const stats = computeDiffStats('a\nb', 'a\nc');
    expect(stats.lines_added).toBeGreaterThan(0);
    expect(stats.lines_removed).toBeGreaterThan(0);
  });

  it('parseEditsFromLlm skips empty search', () => {
    expect(parseEditsFromLlm([{ search: '', replace: 'x' }])).toEqual([]);
  });

  it('resolveMergedContent infers patch from edits', () => {
    const resolved = resolveMergedContent({
      currentScript: 'x',
      llmResult: {
        edits: [{ search: 'x', replace: 'y' }],
      },
      fullContent: '',
    });
    expect(resolved.output_mode).toBe('patch');
    expect(resolved.merged).toBe('y');
  });
});
