import {
  buildTwoColumnChartLayout,
  getCustomPageChartLayoutCss,
} from './customPageWidgetUtils';

export interface CustomPageChartDemo {
  key: string;
  labelKey: string;
  descKey: string;
  buildDocument: (widgetIds?: string[]) => string;
}

function wrapDocument(templateHtml: string, extraStyle = '') {
  const baseStyle = getCustomPageChartLayoutCss();
  return `<template>
${templateHtml}
</template>

<style>
${baseStyle}
${extraStyle}
</style>
`;
}

export function getCustomPageChartDemos(): CustomPageChartDemo[] {
  return [
    {
      key: 'twoColumnCharts',
      labelKey: 'page-manager.customPage.demoTwoColumnCharts',
      descKey: 'page-manager.customPage.demoTwoColumnChartsDesc',
      buildDocument: (ids) =>
        wrapDocument(
          buildTwoColumnChartLayout([
            ids?.[0] || 'widget_id_1',
            ids?.[1] || 'widget_id_2',
          ]),
        ),
    },
    {
      key: 'singleChart',
      labelKey: 'page-manager.customPage.demoSingleChart',
      descKey: 'page-manager.customPage.demoSingleChartDesc',
      buildDocument: (ids) =>
        wrapDocument(
          `<div class="page-chart-single">${`<pg-widget widget-id="${ids?.[0] || 'widget_id_1'}"></pg-widget>`}</div>`,
          `.page-chart-single { min-height: 360px; }`,
        ),
    },
  ];
}
