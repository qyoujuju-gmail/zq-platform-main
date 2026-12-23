import type {
  DataSourceConfig,
  FieldMapping,
} from '../store/dashboardDesignStore';

import { $t } from '@vben/locales';

import {
  createRefreshTimer as createScreenRefreshTimer,
  fetchWidgetData as fetchScreenWidgetData,
} from './screenDataFetcher';

export {
  isChartDataObject,
  mergeDynamicChartOption,
  normalizeChartDataForWidget,
  resolveWidgetKey,
} from './screenDataFetcher';

/**
 * 根据路径获取对象中的值
 * @param obj 对象
 * @param path 路径，如 'data.list' 或 'data.items[0].name'
 */
export function getValueByPath(obj: any, path: string): any {
  if (!obj || !path) return obj;

  const keys = path.replaceAll(/\[(\d+)\]/g, '.$1').split('.');
  let result = obj;

  for (const key of keys) {
    if (result === null || result === undefined) return undefined;
    result = result[key];
  }

  return result;
}

/**
 * 根据路径设置对象中的值
 */
export function setValueByPath(obj: any, path: string, value: any): void {
  if (!obj || !path) return;

  const keys = path.split('.');
  let current = obj;

  for (let i = 0; i < keys.length - 1; i++) {
    const key = keys[i]!;
    if (current[key] === undefined) {
      current[key] = {};
    }
    current = current[key];
  }

  current[keys[keys.length - 1]!] = value;
}

/**
 * 应用字段映射
 */
export function applyFieldMappings(
  data: any,
  mappings: FieldMapping[] | undefined,
  targetProps: Record<string, any>,
): Record<string, any> {
  if (!mappings || mappings.length === 0) {
    return { ...targetProps, ...data };
  }

  const result = { ...targetProps };

  for (const mapping of mappings) {
    const value = getValueByPath(data, mapping.source);
    if (value !== undefined) {
      setValueByPath(result, mapping.target, value);
    }
  }

  return result;
}

/**
 * 数据获取工具（委托大屏实现，统一图表数据合并行为）
 */
export async function fetchWidgetData(
  dataSource: DataSourceConfig | undefined,
  defaultProps: Record<string, any>,
  params?: Record<string, any>,
  widgetType?: string,
): Promise<{ data: any; props: Record<string, any> }> {
  const result = await fetchScreenWidgetData(
    dataSource,
    defaultProps,
    params,
    widgetType,
  );
  return { data: result.data, props: result.option };
}

/**
 * 创建自动刷新定时器
 */
export function createRefreshTimer(
  dataSource: DataSourceConfig | undefined,
  callback: () => void,
): (() => void) | null {
  return createScreenRefreshTimer(dataSource, callback);
}

// 以下保留仪表盘专用的字段映射工具（供 AttributePanel 等使用）
export function getWidgetFieldTargets(
  widgetType: string,
): { key: string; label: string }[] {
  const commonFields = [
    { key: 'title', label: $t('dashboard-design.attribute.fieldLabels.title') },
  ];

  const fieldMap: Record<string, { key: string; label: string }[]> = {
    'stat-card': [
      ...commonFields,
      {
        key: 'value',
        label: $t('dashboard-design.attribute.fieldLabels.value'),
      },
      {
        key: 'trend',
        label: $t('dashboard-design.attribute.fieldLabels.trend'),
      },
      {
        key: 'trendLabel',
        label: $t('dashboard-design.attribute.fieldLabels.trendLabel'),
      },
      {
        key: 'prefix',
        label: $t('dashboard-design.attribute.fieldLabels.prefix'),
      },
      {
        key: 'suffix',
        label: $t('dashboard-design.attribute.fieldLabels.suffix'),
      },
    ],
    'progress-card': [
      ...commonFields,
      {
        key: 'percentage',
        label: $t('dashboard-design.attribute.fieldLabels.percentage'),
      },
    ],
    'chart-line': [
      ...commonFields,
      {
        key: 'xAxisData',
        label: $t('dashboard-design.attribute.fieldLabels.xAxisData'),
      },
      {
        key: 'seriesData',
        label: $t('dashboard-design.attribute.fieldLabels.seriesData'),
      },
    ],
    'chart-bar': [
      ...commonFields,
      {
        key: 'xAxisData',
        label: $t('dashboard-design.attribute.fieldLabels.xAxisData'),
      },
      {
        key: 'seriesData',
        label: $t('dashboard-design.attribute.fieldLabels.seriesData'),
      },
    ],
    'chart-pie': [
      ...commonFields,
      {
        key: 'seriesData',
        label: $t('dashboard-design.attribute.fieldLabels.seriesData'),
      },
    ],
    'chart-gauge': [
      ...commonFields,
      {
        key: 'value',
        label: $t('dashboard-design.attribute.fieldLabels.currentValue'),
      },
      { key: 'min', label: $t('dashboard-design.attribute.fieldLabels.min') },
      { key: 'max', label: $t('dashboard-design.attribute.fieldLabels.max') },
    ],
    'todo-list': [
      ...commonFields,
      {
        key: 'items',
        label: $t('dashboard-design.attribute.fieldLabels.listData'),
      },
    ],
    'notice-list': [
      ...commonFields,
      {
        key: 'items',
        label: $t('dashboard-design.attribute.fieldLabels.listData'),
      },
    ],
    'ranking-list': [
      ...commonFields,
      {
        key: 'items',
        label: $t('dashboard-design.attribute.fieldLabels.listData'),
      },
    ],
    'quick-links': [
      ...commonFields,
      {
        key: 'links',
        label: $t('dashboard-design.attribute.fieldLabels.linkData'),
      },
    ],
    'data-table': [
      ...commonFields,
      {
        key: 'data',
        label: '数据(数组)',
      },
    ],
    'pivot-table': [
      ...commonFields,
      {
        key: 'data',
        label: '数据(数组)',
      },
    ],
  };

  return fieldMap[widgetType] || commonFields;
}
