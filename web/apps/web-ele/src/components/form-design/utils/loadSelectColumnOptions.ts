import type { DataSourceConfig } from '../store/formDesignStore';
import type { DefaultFilterContext } from '#/views/online-dev/form-render/utils/default-filter-helpers';

import { requestClient } from '#/api/request';
import {
  areDataSourceFieldDepsReady,
  areFormDataSourceFilterDepsReady,
  buildFormDataSourceFilterParams,
  getFormDataSourceFilterDepSignature,
  hasFormDataSourceFilters,
} from '#/utils/form-data-filters';
import {
  formatFormDataRecordLabel,
  hasFormDataLabelFields,
} from './displayLabelFields';

function transformOptions(data: any[], config: DataSourceConfig): any[] {
  const labelField = config.labelField || 'label';
  const valueField = config.valueField || 'value';
  const descField = config.descField || '';

  return (data || []).map((item) => ({
    label: item[labelField] ?? '',
    value: item[valueField] ?? '',
    desc: descField ? (item[descField] ?? '') : '',
    _raw: item,
  }));
}

function buildDataSourceParams(
  config: DataSourceConfig,
  dataModel: Record<string, any>,
): Record<string, any> {
  const params: Record<string, any> = {};
  if (!config.dataSourceParams?.length) return params;

  for (const paramConfig of config.dataSourceParams) {
    let value: any;
    switch (paramConfig.valueSource) {
      case 'fixed': {
        if (
          paramConfig.fixedValue !== undefined &&
          paramConfig.fixedValue !== ''
        ) {
          value = paramConfig.fixedValue;
        } else if (paramConfig.default !== undefined) {
          value = paramConfig.default;
        }
        break;
      }
      case 'field': {
        if (paramConfig.sourceField) {
          value = dataModel[paramConfig.sourceField];
        }
        break;
      }
      default: {
        break;
      }
    }
    if (value !== undefined && value !== '') {
      params[paramConfig.name] = value;
    } else if (paramConfig.required && paramConfig.default !== undefined) {
      params[paramConfig.name] = paramConfig.default;
    }
  }
  return params;
}

/** 为子表「按选项自动行」等场景加载列选项 */
export async function loadSelectColumnOptions(
  col: {
    dataSource?: DataSourceConfig;
    options?: any[];
    type?: string;
  },
  dataModel: Record<string, any>,
  filterContext: DefaultFilterContext = {},
): Promise<any[]> {
  const ds = col.dataSource;
  if (!ds || ds.type === 'static') {
    return (col.options || []).map((opt) => ({
      ...opt,
      _raw: opt._raw ?? opt,
    }));
  }

  if (ds.type === 'dict' && ds.dictCode) {
    const response = await requestClient.get(
      `/api/core/dict_item/by/dict_code/${ds.dictCode}`,
    );
    return (response || []).map((item: any) => ({
      label: item.label,
      value: item.value,
      _raw: item,
    }));
  }

  if (
    ds.type === 'formData' &&
    ds.formCode &&
    hasFormDataLabelFields(ds) &&
    ds.formValueField
  ) {
    if (
      hasFormDataSourceFilters(ds) &&
      !areFormDataSourceFilterDepsReady(ds, dataModel)
    ) {
      return [];
    }
    const pageSize = ds.formPageSize || 500;
    const params: Record<string, any> = {
      page: 1,
      pageSize,
      ...buildFormDataSourceFilterParams(ds, dataModel, filterContext),
    };
    const response = await requestClient.get(
      `/api/online_dev/form-data/${ds.formCode}/list`,
      { params },
    );
    const items = response?.items || [];
    return items
      .map((item: any) => ({
        label: formatFormDataRecordLabel(item, ds, ''),
        value: item[ds.formValueField!] ?? '',
        desc: ds.formDescField ? (item[ds.formDescField] ?? '') : '',
        _raw: item,
      }))
      .filter(
        (opt: any) =>
          opt.value !== '' && opt.value !== null && opt.value !== undefined,
      );
  }

  if (ds.type === 'dataSource' && ds.dataSourceCode) {
    if (
      ds.dataSourceParams?.some(
        (p) => p.valueSource === 'field' && p.sourceField,
      ) &&
      !areDataSourceFieldDepsReady(ds, dataModel)
    ) {
      return [];
    }
    const params = buildDataSourceParams(ds, dataModel);
    const response = await requestClient.get(
      `/api/core/data-source/execute/${ds.dataSourceCode}`,
      { params },
    );
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || response?.items || [];
    return transformOptions(data, ds);
  }

  if (ds.type === 'api' && ds.apiUrl) {
    const response = await (ds.apiMethod === 'POST'
      ? requestClient.post(ds.apiUrl, ds.apiParams || {})
      : requestClient.get(ds.apiUrl, { params: ds.apiParams || {} }));
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || [];
    return transformOptions(data, ds);
  }

  return col.options || [];
}

/** 构建驱动列选项/过滤依赖签名 */
export function getSelectColumnOptionsDepSignature(
  col: { dataSource?: DataSourceConfig },
  dataModel: Record<string, any>,
): string {
  const ds = col.dataSource;
  if (!ds) return 'static';

  if (ds.type === 'formData' && hasFormDataSourceFilters(ds)) {
    return getFormDataSourceFilterDepSignature(ds, dataModel);
  }

  if (ds.type === 'dataSource' && ds.dataSourceParams?.length) {
    return ds.dataSourceParams
      .filter((p) => p.valueSource === 'field' && p.sourceField)
      .map((p) => `${p.sourceField}:${dataModel[p.sourceField!] ?? ''}`)
      .join('|');
  }

  if (ds.type === 'dependent' && ds.dependField) {
    return String(dataModel[ds.dependField] ?? '');
  }

  return `${ds.type}-${ds.dictCode || ds.formCode || ds.dataSourceCode || ds.apiUrl || ''}`;
}
