import type { DashboardWidget, WidgetMaterial } from '#/components/dashboard-design/store/dashboardDesignStore';

import { getWidgetMaterials } from '#/components/dashboard-design/store/dashboardDesignStore';

/** 自定义页面可嵌入的物料分类（不含 filter，筛选请用 fd-field + $page） */
export const CUSTOM_PAGE_WIDGET_CATEGORIES = ['chart', 'widget', 'list'] as const;

export type CustomPageWidgetCategory = (typeof CUSTOM_PAGE_WIDGET_CATEGORIES)[number];

export interface CustomPageWidgetMaterialGroup {
  category: CustomPageWidgetCategory;
  labelKey: string;
  materials: WidgetMaterial[];
}

export function getCustomPageWidgetMaterialGroups(): CustomPageWidgetMaterialGroup[] {
  const materials = getWidgetMaterials().filter((item) =>
    CUSTOM_PAGE_WIDGET_CATEGORIES.includes(item.category as CustomPageWidgetCategory),
  );
  const groups: CustomPageWidgetMaterialGroup[] = [];
  for (const category of CUSTOM_PAGE_WIDGET_CATEGORIES) {
    const items = materials.filter((item) => item.category === category);
    if (!items.length) continue;
    groups.push({
      category,
      labelKey: `page-manager.customPage.widgetCategory.${category}`,
      materials: items,
    });
  }
  return groups;
}

export function buildPgWidgetSnippet(widgetId: string) {
  return `<pg-widget widget-id="${widgetId}"></pg-widget>`;
}

export function buildTwoColumnChartLayout(widgetIds: [string, string]) {
  const [left, right] = widgetIds;
  return `<div class="page-chart-grid">
  <div class="page-chart-grid__cell">${buildPgWidgetSnippet(left)}</div>
  <div class="page-chart-grid__cell">${buildPgWidgetSnippet(right)}</div>
</div>`;
}

export function getCustomPageChartLayoutCss() {
  return `.page-chart-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  width: 100%;
}
.page-chart-grid__cell {
  min-height: 320px;
}
.custom-page-widget-host {
  min-height: 280px;
  height: 100%;
}
@media (max-width: 768px) {
  .page-chart-grid {
    grid-template-columns: 1fr;
  }
}`;
}

export function buildChartLinkageUpdatedScript() {
  return `// fd-field 或脚本更新 $page 后，刷新绑定同一 globalKey 的 chart
// 组件数据源 paramBindings.globalKey 需与 $page 字段名一致
const widgetIds = ['chart_id_1', 'chart_id_2'];
widgetIds.forEach((id) => $refreshWidget(id));`;
}

export interface CustomPageWidgetAiInfo {
  id: string;
  type: string;
  title?: string;
}

export function toCustomPageWidgetAiInfo(
  widgets: DashboardWidget[],
): CustomPageWidgetAiInfo[] {
  return widgets.map((item) => ({
    id: item.i,
    type: item.type,
    title: item.title,
  }));
}

const PG_WIDGET_ID_PATTERN =
  /<\s*pg-widget\b[^>]*\bwidget-id\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))/gi;

const CHART_TYPE_SUFFIXES = [
  'line',
  'bar',
  'pie',
  'gauge',
  'area',
  'radar',
  'funnel',
  'scatter',
  'ring',
  'heatmap',
  'kline',
  'sankey',
] as const;

export function extractPgWidgetIdsFromTemplate(templateHtml: string): string[] {
  const ids: string[] = [];
  const seen = new Set<string>();
  for (const match of (templateHtml || '').matchAll(PG_WIDGET_ID_PATTERN)) {
    const id = (match[1] || match[2] || match[3])?.trim();
    if (!id || seen.has(id)) continue;
    seen.add(id);
    ids.push(id);
  }
  return ids;
}

export function getMissingPgWidgetIds(
  templateHtml: string,
  widgets: DashboardWidget[],
): string[] {
  const existing = new Set(widgets.map((item) => item.i));
  return extractPgWidgetIdsFromTemplate(templateHtml).filter((id) => !existing.has(id));
}

export function inferWidgetTypeFromId(widgetId: string): string {
  const normalized = widgetId.toLowerCase().replace(/_/g, '-');
  for (const suffix of CHART_TYPE_SUFFIXES) {
    const chartType = `chart-${suffix}`;
    if (normalized === chartType || normalized.endsWith(`-${suffix}`) || normalized.includes(suffix)) {
      const material = getWidgetMaterials().find((item) => item.type === chartType);
      if (material) return chartType;
    }
  }
  return 'chart-bar';
}

export function createPageWidgetWithId(widgetId: string, type?: string): DashboardWidget | null {
  const widgetType = type || inferWidgetTypeFromId(widgetId);
  const material = getWidgetMaterials().find((item) => item.type === widgetType);
  if (!material) return null;
  return {
    id: widgetId,
    i: widgetId,
    type: material.type,
    x: 0,
    y: 0,
    w: material.defaultW,
    h: material.defaultH,
    minW: material.minW,
    minH: material.minH,
    title: widgetId,
    props: JSON.parse(JSON.stringify(material.defaultProps)),
  };
}

export function provisionMissingPageWidgets(
  templateHtml: string,
  widgets: DashboardWidget[],
): { widgets: DashboardWidget[]; createdIds: string[] } {
  const missingIds = getMissingPgWidgetIds(templateHtml, widgets);
  if (!missingIds.length) {
    return { widgets, createdIds: [] };
  }
  const next = [...widgets];
  const createdIds: string[] = [];
  for (const id of missingIds) {
    const widget = createPageWidgetWithId(id);
    if (!widget) continue;
    next.push(widget);
    createdIds.push(id);
  }
  return { widgets: next, createdIds };
}
