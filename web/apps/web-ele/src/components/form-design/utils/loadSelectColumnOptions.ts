import type { DataSourceConfig } from '../store/formDesignStore';

import { requestClient } from '#/api/request';
import {
  areDataSourceFieldDepsReady,
  areFormDataFilterDepsReady,
  buildFormDataFilterParams,
} from '#/utils/form-data-filters';

/**
 * 按 `value` 对**同一级**选项去重，保留首次出现的顺序与原对象。
 *
 * 为什么按 value 而不是 label：Element Plus 是按 value 匹配选中项的，相同 value 在语义上
 * 就是同一个选项；而「显示名相同、value 不同」是两个不同的选项，不能合并。
 *
 * ⚠️ 只能对**同级数组**调用。树形 / 级联的同一个 value 可能合法地出现在不同父节点下，
 * 不能把整棵树拉平去重 —— 在递归内部或每层构建处调用即可。
 */
export function dedupeOptionsByValue<T extends { value: any }>(
  options: T[],
): T[] {
  if (!options?.length) return options ?? [];

  const seen = new Set<any>();
  const result: T[] = [];
  for (const option of options) {
    if (seen.has(option.value)) continue;
    seen.add(option.value);
    result.push(option);
  }
  return result;
}

function transformOptions(data: any[], config: DataSourceConfig): any[] {
  const labelField = config.labelField || 'label';
  const valueField = config.valueField || 'value';
  const descField = config.descField || '';

  return dedupeOptionsByValue(
    (data || []).map((item) => ({
      label: item[labelField] ?? '',
      value: item[valueField] ?? '',
      desc: descField ? (item[descField] ?? '') : '',
      _raw: item,
    })),
  );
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

  if (ds.type === 'formData' && ds.formCode && ds.formLabelField && ds.formValueField) {
    if (
      ds.formFilters?.length &&
      !areFormDataFilterDepsReady(ds.formFilters, dataModel)
    ) {
      return [];
    }
    const pageSize = ds.formPageSize || 500;
    const params: Record<string, any> = {
      page: 1,
      pageSize,
      ...buildFormDataFilterParams(ds.formFilters || [], dataModel),
    };
    const response = await requestClient.get(
      `/api/online_dev/form-data/${ds.formCode}/list`,
      { params },
    );
    const items = response?.items || [];
    return dedupeOptionsByValue(
      items
        .map((item: any) => ({
          label: item[ds.formLabelField!] ?? '',
          value: item[ds.formValueField!] ?? '',
          desc: ds.formDescField ? (item[ds.formDescField] ?? '') : '',
          _raw: item,
        }))
        .filter(
          (opt: any) =>
            opt.value !== '' && opt.value !== null && opt.value !== undefined,
        ),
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

  if (ds.type === 'formData' && ds.formFilters?.length) {
    return ds.formFilters
      .map((f) => `${f.sourceField}:${dataModel[f.sourceField] ?? ''}`)
      .join('|');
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
