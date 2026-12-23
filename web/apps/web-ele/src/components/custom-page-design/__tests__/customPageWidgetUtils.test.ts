import { describe, expect, it } from 'vitest';

import {
  buildPgWidgetSnippet,
  buildTwoColumnChartLayout,
  getCustomPageWidgetMaterialGroups,
  provisionMissingPageWidgets,
  toCustomPageWidgetAiInfo,
} from '../customPageWidgetUtils';

describe('customPageWidgetUtils', () => {
  it('builds pg-widget snippet', () => {
    expect(buildPgWidgetSnippet('abc-123')).toBe(
      '<pg-widget widget-id="abc-123"></pg-widget>',
    );
  });

  it('builds two-column layout with widget ids', () => {
    const html = buildTwoColumnChartLayout(['left-id', 'right-id']);
    expect(html).toContain('widget-id="left-id"');
    expect(html).toContain('widget-id="right-id"');
    expect(html).toContain('page-chart-grid');
  });

  it('excludes filter materials from custom page groups', () => {
    const groups = getCustomPageWidgetMaterialGroups();
    const categories = groups.map((item) => item.category);
    expect(categories).not.toContain('filter');
    expect(categories.every((item) => ['chart', 'widget', 'list'].includes(item))).toBe(
      true,
    );
  });

  it('maps widgets for AI context', () => {
    expect(
      toCustomPageWidgetAiInfo([
        {
          i: 'w1',
          id: 'w1',
          type: 'chart-line',
          x: 0,
          y: 0,
          w: 6,
          h: 8,
          title: 'Sales',
          props: {},
        },
      ]),
    ).toEqual([{ id: 'w1', type: 'chart-line', title: 'Sales' }]);
  });

  it('provisions missing widgets from template ids', () => {
    const template = `<pg-widget widget-id="chart_bar"></pg-widget><pg-widget widget-id="chart_line"></pg-widget>`;
    const { widgets, createdIds } = provisionMissingPageWidgets(template, []);
    expect(createdIds).toEqual(['chart_bar', 'chart_line']);
    expect(widgets.map((item) => item.i)).toEqual(['chart_bar', 'chart_line']);
    expect(widgets[0]?.type).toBe('chart-bar');
    expect(widgets[1]?.type).toBe('chart-line');
  });
});
