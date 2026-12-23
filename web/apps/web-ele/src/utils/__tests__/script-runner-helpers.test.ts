// @vitest-environment happy-dom
import { describe, expect, it } from 'vitest';

import { normalizeScriptRequestUrl } from '../script-request';

describe('normalizeScriptRequestUrl', () => {
  it('accepts platform relative api paths', () => {
    expect(normalizeScriptRequestUrl('/api/online_dev/form-data/order/list')).toBe(
      '/api/online_dev/form-data/order/list',
    );
  });

  it('rejects empty url', () => {
    expect(() => normalizeScriptRequestUrl('')).toThrow();
  });

  it('rejects external http urls', () => {
    expect(() =>
      normalizeScriptRequestUrl('https://example.com/api/test'),
    ).toThrow();
  });

  it('rejects non-api relative paths', () => {
    expect(() => normalizeScriptRequestUrl('/public/data')).toThrow();
  });

  it('trims surrounding whitespace', () => {
    expect(normalizeScriptRequestUrl('  /api/core/test  ')).toBe('/api/core/test');
  });
});
