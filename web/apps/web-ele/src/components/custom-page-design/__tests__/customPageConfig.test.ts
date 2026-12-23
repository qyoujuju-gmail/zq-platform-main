import { describe, expect, it } from 'vitest';

import {
  normalizeCustomPageConfig,
  validateCustomPageConfig,
} from '../customPageConfig';

describe('customPageConfig', () => {
  it('validates pg-widget references', () => {
    const config = normalizeCustomPageConfig({
      templateHtml: '<pg-widget widget-id="chart_1"></pg-widget>',
      widgets: [],
    });
    const errors = validateCustomPageConfig(config);
    expect(errors.some((item) => item.includes('chart_1'))).toBe(true);
  });

  it('accepts matching widget id', () => {
    const config = normalizeCustomPageConfig({
      templateHtml: '<pg-widget widget-id="chart_1"></pg-widget>',
      widgets: [{ i: 'chart_1', id: 'chart_1', type: 'chart-line', x: 0, y: 0, w: 6, h: 8, props: {} }],
    });
    expect(validateCustomPageConfig(config)).toEqual([]);
  });

  it('validates nested pg-widget references in layout', () => {
    const config = normalizeCustomPageConfig({
      templateHtml: `<div class="page-chart-grid">
  <div><pg-widget widget-id="left"></pg-widget></div>
  <div><pg-widget widget-id="right"></pg-widget></div>
</div>`,
      widgets: [{ i: 'left', id: 'left', type: 'chart-line', x: 0, y: 0, w: 6, h: 8, props: {} }],
    });
    const errors = validateCustomPageConfig(config);
    expect(errors.some((item) => item.includes('right'))).toBe(true);
  });

  it('rejects empty widget id', () => {
    const config = normalizeCustomPageConfig({
      widgets: [{ i: '', id: '', type: 'chart-line', x: 0, y: 0, w: 6, h: 8, props: {} }],
    });
    expect(validateCustomPageConfig(config).some((item) => item.includes('不能为空'))).toBe(true);
  });
});
