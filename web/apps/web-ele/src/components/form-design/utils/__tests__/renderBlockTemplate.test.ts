import { describe, expect, it } from 'vitest';

import {
  extractBlockTemplateDeps,
  extractScriptModelDeps,
  renderBlockTemplate,
} from '../renderBlockTemplate';

describe('renderBlockTemplate', () => {
  it('renders simple model field', () => {
    expect(renderBlockTemplate('{{ model.status }}', { status: '已审核' })).toBe(
      '已审核',
    );
  });

  it('renders fallback with || when value is empty', () => {
    expect(
      renderBlockTemplate("{{ model.status || '草稿' }}", { status: null }),
    ).toBe('草稿');
    expect(
      renderBlockTemplate("{{ model.status || '草稿' }}", { status: '已审核' }),
    ).toBe('已审核');
  });

  it('renders fallback with ?? when value is nullish', () => {
    expect(
      renderBlockTemplate("{{ model.status ?? '草稿' }}", { status: '' }),
    ).toBe('');
    expect(
      renderBlockTemplate("{{ model.status ?? '草稿' }}", { status: null }),
    ).toBe('草稿');
  });

  it('extracts model field deps from template', () => {
    expect(
      extractBlockTemplateDeps(
        "<p>{{ model.status || '草稿' }}</p><p>{{ model.amount }}</p>",
      ),
    ).toEqual(['status', 'amount']);
  });

  it('extracts model field deps from updated script', () => {
    expect(
      extractScriptModelDeps(
        "$setRequired('gender', model.type === 'person');",
      ),
    ).toEqual(['type']);
    expect(
      extractScriptModelDeps("$setValue('a', $getValue('b') || $root.c);"),
    ).toEqual(['c', 'b']);
  });

  it('leaves unsupported expressions unchanged', () => {
    expect(renderBlockTemplate('{{ model.a + model.b }}', { a: 1, b: 2 })).toBe(
      '{{ model.a + model.b }}',
    );
  });
});
