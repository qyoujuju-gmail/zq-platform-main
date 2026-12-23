/**
 * 数据大屏设计器 - 数据获取工具
 */

import { requestClient } from '#/api/request';

// 数据源类型
export type DataSourceType = 'api' | 'dataSource' | 'static';

// 字段映射配置
export interface FieldMapping {
  source: string; // API 返回的字段路径，支持 a.b.c 格式
  target: string; // 组件 option 中的字段名
}

// 参数绑定配置
export interface ParamBinding {
  paramName: string;
  globalKey: string;
}

// 数据源配置
export interface DataSourceConfig {
  type: DataSourceType;
  // 通用数据源配置
  dataSourceCode?: string; // 数据源编码
  // API 配置
  apiUrl?: string;
  apiMethod?: 'GET' | 'POST';
  apiHeaders?: Record<string, string>;
  apiParams?: Record<string, any>;
  apiBody?: Record<string, any>;
  // 数据处理
  dataPath?: string; // 响应数据路径，如 data.list
  fieldMappings?: FieldMapping[]; // 字段映射
  paramBindings?: ParamBinding[]; // 参数绑定
  // 刷新配置
  refreshInterval?: number; // 刷新间隔（秒），0 表示不刷新
  refreshEnabled?: boolean; // 是否启用自动刷新
}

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
  targetOption: Record<string, any>,
): Record<string, any> {
  if (!mappings || mappings.length === 0) {
    // 数组数据（如 data-table）直接挂到 data 键，避免被展开成 {0:row0,...} 的索引对象（本地补丁：§12）
    if (Array.isArray(data)) return { ...targetOption, data };
    return { ...targetOption, ...data };
  }

  const result = { ...targetOption };

  for (const mapping of mappings) {
    const value = getValueByPath(data, mapping.source);
    if (value !== undefined) {
      setValueByPath(result, mapping.target, value);
    }
  }

  if (Array.isArray(data)) result.data = data;
  return result;
}

/** 动态数据字段：绑定数据源后应完全覆盖静态默认值 */
const CHART_DYNAMIC_DATA_KEYS = new Set([
  'barData',
  'content',
  'data',
  'dataset',
  'dimensions',
  'flylineData',
  'header',
  'indicator',
  'indicators',
  'items',
  'lineData',
  'links',
  'markerData',
  'max',
  'maxValue',
  'min',
  'nodes',
  'seriesData',
  'source',
  'title',
  'value',
  'xAxisData',
  'yAxisData',
]);

export function isChartDataObject(data: unknown): data is Record<string, any> {
  return (
    !!data &&
    typeof data === 'object' &&
    !Array.isArray(data) &&
    ('xAxisData' in data ||
      'seriesData' in data ||
      'yAxisData' in data ||
      'indicator' in data ||
      'indicators' in data ||
      'header' in data ||
      'dataset' in data ||
      'data' in data ||
      ('value' in data && ('max' in data || 'name' in data)))
  );
}

/** 饼图类后端 seriesData 需映射到组件 data/dataset 字段 */
const SERIES_DATA_TO_DATA_WIDGETS = new Set([
  'CapsuleChart',
  'FunnelChart',
  'TreemapChart',
]);

/** 仪表盘组件类型 → 大屏组件 key 映射（复用同一套数据规范化逻辑） */
const DASHBOARD_WIDGET_ALIASES: Record<string, string> = {
  'chart-area': 'LineAreaGradient',
  'chart-bar': 'BarChart',
  'chart-funnel': 'FunnelChart',
  'chart-gauge': 'GaugeChart',
  'chart-heatmap': 'HeatmapChart',
  'chart-line': 'LineChart',
  'chart-pie': 'PieChart',
  'chart-radar': 'RadarChart',
  'chart-ring': 'RingChart',
  'chart-sankey': 'SankeyChart',
  'chart-scatter': 'ScatterChart',
};

export function resolveWidgetKey(widgetKey: string): string {
  return DASHBOARD_WIDGET_ALIASES[widgetKey] || widgetKey;
}

/** 按组件类型规范化图表数据结构 */
export function normalizeChartDataForWidget(
  widgetKey: string,
  data: Record<string, any>,
): Record<string, any> {
  const key = resolveWidgetKey(widgetKey);
  const normalized = { ...data };

  // 轴向图表数据源统一返回 xAxisData，横向柱图使用 yAxisData
  if (key === 'BarChartH') {
    if (
      (!normalized.yAxisData || normalized.yAxisData.length === 0) &&
      Array.isArray(normalized.xAxisData) &&
      normalized.xAxisData.length > 0
    ) {
      normalized.yAxisData = normalized.xAxisData;
    }
  } else if (
    key === 'BarChart' ||
    key === 'LineChart' ||
    key === 'LineGradient' ||
    key === 'LineAreaGradient' ||
    key === 'LineAreaDouble' ||
    key === 'BarLineChart'
  ) {
    if (
      (!normalized.xAxisData || normalized.xAxisData.length === 0) &&
      Array.isArray(normalized.yAxisData) &&
      normalized.yAxisData.length > 0
    ) {
      normalized.xAxisData = normalized.yAxisData;
    }
  }

  // 柱线混合图：seriesData 拆分 barData / lineData（始终覆盖，避免残留静态折线）
  if (key === 'BarLineChart' && Array.isArray(normalized.seriesData)) {
    if (normalized.seriesData.length > 0) {
      normalized.barData = [normalized.seriesData[0]];
      normalized.lineData = normalized.seriesData.slice(1);
    } else {
      normalized.barData = [];
      normalized.lineData = [];
    }
  }

  // 热力图：seriesData → data
  if (
    key === 'HeatmapChart' &&
    (!normalized.data || normalized.data.length === 0) &&
    Array.isArray(normalized.seriesData)
  ) {
    normalized.data = normalized.seriesData;
  }

  // 饼图类：seriesData → data
  if (
    SERIES_DATA_TO_DATA_WIDGETS.has(key) &&
    (!normalized.data || normalized.data.length === 0) &&
    Array.isArray(normalized.seriesData) &&
    normalized.seriesData.length > 0
  ) {
    normalized.data = normalized.seriesData;
  }

  // 排行榜：seriesData → dataset
  if (
    key === 'RankingList' &&
    (!normalized.dataset || normalized.dataset.length === 0) &&
    Array.isArray(normalized.seriesData) &&
    normalized.seriesData.length > 0
  ) {
    normalized.dataset = normalized.seriesData;
  }

  // 环形图：仪表盘格式 value / max → maxValue
  if (key === 'RingChart') {
    if (
      normalized.value === undefined &&
      normalized.seriesData?.[0]?.value !== undefined
    ) {
      normalized.value = normalized.seriesData[0].value;
    }
    if (
      (normalized.maxValue === undefined || normalized.maxValue === null) &&
      normalized.max !== undefined
    ) {
      normalized.maxValue = normalized.max;
    }
  }

  if (key === 'RadarChart' && !normalized.indicators && normalized.indicator) {
    normalized.indicators = normalized.indicator;
  }

  // 仪表盘环形进度：gauge 单值格式 → seriesData 数组
  if (
    widgetKey === 'chart-ring' &&
    (!normalized.seriesData || normalized.seriesData.length === 0) &&
    normalized.value !== undefined
  ) {
    normalized.seriesData = [
      {
        name: normalized.name || '进度',
        value: normalized.value,
        max: normalized.max ?? normalized.maxValue ?? 100,
      },
    ];
  }

  // 仪表盘热力图：同步 data 字段供大屏组件，seriesData 供仪表盘组件
  if (
    widgetKey === 'chart-heatmap' &&
    Array.isArray(normalized.seriesData) &&
    normalized.seriesData.length > 0 &&
    (!normalized.data || normalized.data.length === 0)
  ) {
    normalized.data = normalized.seriesData;
  }

  return normalized;
}

/** 将动态图表数据合并到静态 option，数据字段完全覆盖默认值 */
export function mergeDynamicChartOption(
  staticOption: Record<string, any>,
  dynamicData: Record<string, any>,
  widgetKey: string,
): Record<string, any> {
  const normalized = normalizeChartDataForWidget(widgetKey, dynamicData);
  const result = { ...staticOption };

  for (const [key, value] of Object.entries(normalized)) {
    if (CHART_DYNAMIC_DATA_KEYS.has(key)) {
      result[key] = value;
    }
  }

  return result;
}

function buildChartOptionFromData(
  extractedData: Record<string, any>,
  dataSource: DataSourceConfig,
  defaultOption: Record<string, any>,
  widgetKey?: string,
): Record<string, any> {
  const normalized = widgetKey
    ? normalizeChartDataForWidget(widgetKey, extractedData)
    : extractedData;

  if (dataSource.fieldMappings && dataSource.fieldMappings.length > 0) {
    return applyFieldMappings(extractedData, dataSource.fieldMappings, {
      ...defaultOption,
      ...normalized,
    });
  }

  return widgetKey
    ? normalized
    : { ...defaultOption, ...normalized };
}

/**
 * 数据获取工具
 */

// 同一数据源 + 同一参数的并发请求合并：多个卡片共用一份汇总数据时只发一次请求
const inflightDataSourceRequests = new Map<string, Promise<any>>();

function requestDataSourceOnce(
  code: string,
  params?: Record<string, any>,
): Promise<any> {
  const key = `${code}?${JSON.stringify(params || {})}`;
  const hit = inflightDataSourceRequests.get(key);
  if (hit) return hit;

  const req = requestClient
    .get(`/api/core/data-source/execute/${code}`, {
      params: params && Object.keys(params).length > 0 ? params : undefined,
    })
    .finally(() => {
      // 请求结束后短暂保留，避免同一批挂载里后到的组件又发一次
      setTimeout(() => inflightDataSourceRequests.delete(key), 50);
    });

  inflightDataSourceRequests.set(key, req);
  return req;
}

export async function fetchWidgetData(
  dataSource: DataSourceConfig | undefined,
  defaultOption: Record<string, any>,
  params?: Record<string, any>,
  widgetKey?: string,
): Promise<{ data: any; option: Record<string, any> }> {
  if (!dataSource || dataSource.type === 'static') {
    return { data: null, option: defaultOption };
  }

  // 通用数据源类型
  if (dataSource.type === 'dataSource' && dataSource.dataSourceCode) {
    try {
      const response = await requestDataSourceOnce(
        dataSource.dataSourceCode,
        params,
      );

      // 后端返回格式是 {data: ...}，需要提取 data 字段
      const rawData = response?.data ?? response;

      // 数据源返回的数据可能是数组或对象
      const extractedData = dataSource.dataPath
        ? getValueByPath(rawData, dataSource.dataPath)
        : rawData;

      if (isChartDataObject(extractedData)) {
        return {
          data: extractedData,
          option: buildChartOptionFromData(
            extractedData,
            dataSource,
            defaultOption,
            widgetKey,
          ),
        };
      }

      // 普通数据，应用字段映射
      const mappedOption = applyFieldMappings(
        extractedData,
        dataSource.fieldMappings,
        defaultOption,
      );

      return { data: extractedData, option: mappedOption };
    } catch (error) {
      console.error('Failed to fetch data source:', error);
      return { data: null, option: defaultOption };
    }
  }

  // API 类型
  if (dataSource.type === 'api' && dataSource.apiUrl) {
    try {
      const method = dataSource.apiMethod || 'GET';
      const params = dataSource.apiParams || {};
      const body = dataSource.apiBody || {};
      const headers = dataSource.apiHeaders || {};

      let response: any;

      response = await (method === 'GET'
        ? requestClient.get(dataSource.apiUrl, {
            params,
            headers,
          })
        : requestClient.post(dataSource.apiUrl, body, {
            params,
            headers,
          }));

      // 根据 dataPath 提取数据
      const extractedData = dataSource.dataPath
        ? getValueByPath(response, dataSource.dataPath)
        : response;

      if (isChartDataObject(extractedData)) {
        return {
          data: extractedData,
          option: buildChartOptionFromData(
            extractedData,
            dataSource,
            defaultOption,
            widgetKey,
          ),
        };
      }

      // 应用字段映射
      const mappedOption = applyFieldMappings(
        extractedData,
        dataSource.fieldMappings,
        defaultOption,
      );

      return { data: extractedData, option: mappedOption };
    } catch (error) {
      console.error('Failed to fetch widget data:', error);
      return { data: null, option: defaultOption };
    }
  }

  return { data: null, option: defaultOption };
}

/**
 * 创建自动刷新定时器
 */
export function createRefreshTimer(
  dataSource: DataSourceConfig | undefined,
  callback: () => void,
): (() => void) | null {
  if (
    !dataSource?.refreshEnabled ||
    !dataSource.refreshInterval ||
    dataSource.refreshInterval <= 0
  ) {
    return null;
  }

  const timer = setInterval(callback, dataSource.refreshInterval * 1000);

  return () => clearInterval(timer);
}

/**
 * 获取组件支持的字段映射目标
 */
export function getWidgetFieldTargets(
  widgetKey: string,
): { key: string; label: string }[] {
  const commonFields = [{ key: 'title', label: '标题' }];

  const fieldMap: Record<string, { key: string; label: string }[]> = {
    // 图表类
    BarChart: [
      ...commonFields,
      { key: 'xAxisData', label: 'X轴数据' },
      { key: 'seriesData', label: '系列数据' },
    ],
    LineChart: [
      ...commonFields,
      { key: 'xAxisData', label: 'X轴数据' },
      { key: 'seriesData', label: '系列数据' },
    ],
    BarChartH: [
      ...commonFields,
      { key: 'yAxisData', label: 'Y轴数据' },
      { key: 'seriesData', label: '系列数据' },
    ],
    BarLineChart: [
      ...commonFields,
      { key: 'xAxisData', label: 'X轴数据' },
      { key: 'barData', label: '柱状图数据' },
      { key: 'lineData', label: '折线图数据' },
    ],
    PieChart: [...commonFields, { key: 'seriesData', label: '系列数据' }],
    RingChart: [
      ...commonFields,
      { key: 'value', label: '当前值' },
      { key: 'maxValue', label: '最大值' },
    ],
    GaugeChart: [
      ...commonFields,
      { key: 'value', label: '当前值' },
      { key: 'min', label: '最小值' },
      { key: 'max', label: '最大值' },
    ],
    RadarChart: [
      ...commonFields,
      { key: 'indicators', label: '指标' },
      { key: 'seriesData', label: '系列数据' },
    ],
    FunnelChart: [...commonFields, { key: 'data', label: '数据' }],
    CapsuleChart: [...commonFields, { key: 'data', label: '数据' }],
    LiquidChart: [...commonFields, { key: 'value', label: '当前值' }],
    HeatmapChart: [
      ...commonFields,
      { key: 'xAxisData', label: 'X轴数据' },
      { key: 'yAxisData', label: 'Y轴数据' },
      { key: 'data', label: '热力数据' },
    ],
    ScatterChart: [...commonFields, { key: 'seriesData', label: '系列数据' }],
    TreemapChart: [...commonFields, { key: 'data', label: '数据' }],
    GraphChart: [
      ...commonFields,
      { key: 'nodes', label: '节点' },
      { key: 'links', label: '连接' },
    ],
    SankeyChart: [
      ...commonFields,
      { key: 'nodes', label: '节点' },
      { key: 'links', label: '连接' },
    ],
    MapChart: [
      ...commonFields,
      { key: 'data', label: '区域数据' },
      { key: 'markerData', label: '标记点' },
      { key: 'flylineData', label: '飞线数据' },
    ],
    // 列表类
    ScrollTable: [
      ...commonFields,
      { key: 'header', label: '表头' },
      { key: 'dataset', label: '数据集' },
    ],
    RankingList: [...commonFields, { key: 'dataset', label: '数据集' }],
    // 信息类
    TextCommon: [{ key: 'dataset', label: '文本内容' }],
    TextGradient: [{ key: 'dataset', label: '文本内容' }],
    TextBarrage: [{ key: 'dataset', label: '弹幕内容' }],
    ScrollText: [{ key: 'content', label: '滚动内容' }],
  };

  return fieldMap[widgetKey] || commonFields;
}
