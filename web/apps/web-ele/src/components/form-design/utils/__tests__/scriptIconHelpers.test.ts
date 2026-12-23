import { describe, expect, it, vi } from 'vitest';

import {
  normalizeScriptIconName,
  renderScriptIconHtml,
} from '../scriptIconHelpers';

vi.mock('@iconify/vue', () => ({
  loadIcon: vi.fn(async (icon: string) => {
    if (icon === 'lucide:check') {
      return { body: '<path d="M0 0"/>', width: 24, height: 24 };
    }
    return null;
  }),
}));

describe('scriptIconHelpers', () => {
  it('normalizes icon names with lucide prefix', () => {
    expect(normalizeScriptIconName('user')).toBe('lucide:user');
    expect(normalizeScriptIconName('lucide:bar-chart-2')).toBe(
      'lucide:bar-chart-2',
    );
    expect(normalizeScriptIconName('ep:edit')).toBe('ep:edit');
  });

  it('renders icon svg html', async () => {
    const html = await renderScriptIconHtml('check', {
      size: 20,
      className: 'mr-1',
      color: '#67c23a',
    });
    expect(html).toContain('<svg');
    expect(html).toContain('width="20"');
    expect(html).toContain('class="mr-1"');
    expect(html).toContain('#67c23a');
  });

  it('sanitizes unsafe icon color values', async () => {
    const html = await renderScriptIconHtml('check', {
      color: 'red";alert(1);"',
    });
    expect(html).toContain('color:currentColor');
    expect(html).not.toContain('alert');
  });
});
