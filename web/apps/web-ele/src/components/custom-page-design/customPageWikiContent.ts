import {
  buildChartLinkageUpdatedScript,
  buildPgWidgetSnippet,
  buildTwoColumnChartLayout,
  getCustomPageChartLayoutCss,
} from './customPageWidgetUtils';

export const CUSTOM_PAGE_WIKI_OVERVIEW_ID = '__page_overview__';
export const CUSTOM_PAGE_WIKI_PG_WIDGET_ID = '__page_pg_widget__';
export const CUSTOM_PAGE_WIKI_PAGE_STATE_ID = '__page_page_state__';
export const CUSTOM_PAGE_WIKI_SCRIPT_API_ID = '__page_script_api__';

export const CUSTOM_PAGE_WIKI_NAV_ITEMS = [
  {
    id: CUSTOM_PAGE_WIKI_OVERVIEW_ID,
    labelKey: 'page-manager.customPage.wiki.overviewNav',
    tagKey: 'page-manager.customPage.wiki.pageTag',
    tagType: 'primary' as const,
  },
  {
    id: CUSTOM_PAGE_WIKI_PG_WIDGET_ID,
    labelKey: 'page-manager.customPage.wiki.pgWidgetNav',
    tagKey: 'page-manager.customPage.wiki.chartTag',
    tagType: 'warning' as const,
  },
  {
    id: CUSTOM_PAGE_WIKI_PAGE_STATE_ID,
    labelKey: 'page-manager.customPage.wiki.pageStateNav',
    tagKey: 'page-manager.customPage.wiki.pageTag',
    tagType: 'primary' as const,
  },
  {
    id: CUSTOM_PAGE_WIKI_SCRIPT_API_ID,
    labelKey: 'page-manager.customPage.wiki.scriptApiNav',
    tagKey: 'page-manager.customPage.wiki.apiTag',
    tagType: 'info' as const,
  },
];

export function isCustomPageWikiId(id: string): boolean {
  return id.startsWith('__page_');
}

export function getCustomPageWikiPgWidgetExample() {
  return `<div class="charts-grid">
  ${buildPgWidgetSnippet('chart_bar')}
  ${buildPgWidgetSnippet('chart_line')}
</div>`;
}

export function getCustomPageWikiTwoColumnExample() {
  return buildTwoColumnChartLayout(['chart_bar', 'chart_line']);
}

export function getCustomPageWikiChartLayoutStyle() {
  return getCustomPageChartLayoutCss();
}

export function getCustomPageWikiChartLinkageScript() {
  return buildChartLinkageUpdatedScript();
}

export function getCustomPageWikiOverviewDocumentExample() {
  const scriptClose = '</' + 'script>';
  return `<template>
<div class="page-layout">
  <header class="page-header">
    <h2>{{ model.title || '工作台' }}</h2>
    <fd-field type="date" field="dateRange" label="日期"></fd-field>
  </header>
  <div class="charts-grid">
    <pg-widget widget-id="chart_bar"></pg-widget>
    <pg-widget widget-id="chart_line"></pg-widget>
  </div>
</div>
</template>

<script mounted>
$container.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action="refresh"]');
  if (!btn) return;
  $refreshWidget('chart_bar');
  $refreshWidget('chart_line');
});
</script>

<script updated>
$refreshWidget('chart_bar');
$refreshWidget('chart_line');
${scriptClose}

<style>
.page-layout { padding: 16px; }
.charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.custom-page-widget-host { min-height: 280px; }
</style>`;
}

export const CUSTOM_PAGE_WIKI_SCRIPT_API_ROWS = [
  {
    name: '$page / model',
    descKey: 'page-manager.customPage.helpPageState',
  },
  {
    name: '$getPageState(key?)',
    descKey: 'page-manager.customPage.wiki.apiGetPageState',
  },
  {
    name: '$setPageState(key, value)',
    descKey: 'page-manager.customPage.wiki.apiSetPageState',
  },
  {
    name: '$refreshWidget(id)',
    descKey: 'page-manager.customPage.helpRefreshWidget',
  },
  {
    name: '$container',
    descKey: 'form-design.customBlock.scriptEditor.varContainerDesc',
  },
  {
    name: '$runDataSource(code, params?)',
    descKey: 'form-design.buttonScript.methodRunDataSource',
  },
  {
    name: '$runWorkflow(id, inputs?)',
    descKey: 'form-design.buttonScript.methodRunWorkflow',
  },
  {
    name: '$request.*',
    descKey: 'form-design.buttonScript.methodRunRequest',
  },
  {
    name: '$printTemplate(options?)',
    descKey: 'print-manager.action.printTemplate',
  },
  {
    name: '$renderIcon / fd-icon',
    descKey: 'page-manager.customPage.wiki.apiIcon',
  },
  {
    name: '$isDark() / $onThemeChange(cb)',
    descKey: 'form-design.customBlock.unifiedEditor.theme.methodTheme',
  },
];
