import { request } from './request.js'
import {
  areDataSourceFieldDepsReady,
  areFormDataFilterDepsReady,
  buildFormDataFilterParams,
} from '../composables/useReverseAutoFill.js'

function transformOptions(data, config) {
  const labelField = config.labelField || 'label'
  const valueField = config.valueField || 'value'
  const descField = config.descField || ''

  return (data || []).map((item) => ({
    label: item[labelField] ?? '',
    value: item[valueField] ?? '',
    desc: descField ? (item[descField] ?? '') : '',
    _raw: item,
  }))
}

function buildDataSourceParams(config, dataModel) {
  const params = {}
  if (!config.dataSourceParams?.length) return params

  for (const paramConfig of config.dataSourceParams) {
    let value
    switch (paramConfig.valueSource) {
      case 'fixed':
        if (
          paramConfig.fixedValue !== undefined &&
          paramConfig.fixedValue !== ''
        ) {
          value = paramConfig.fixedValue
        } else if (paramConfig.default !== undefined) {
          value = paramConfig.default
        }
        break
      case 'field':
        if (paramConfig.sourceField) {
          value = dataModel[paramConfig.sourceField]
        }
        break
      default:
        break
    }
    if (value !== undefined && value !== '') {
      params[paramConfig.name] = value
    } else if (paramConfig.required && paramConfig.default !== undefined) {
      params[paramConfig.name] = paramConfig.default
    }
  }
  return params
}

/** 为子表「按选项自动行」等场景加载列选项 */
export async function loadSelectColumnOptions(col, dataModel) {
  const ds = col.dataSource
  if (!ds || ds.type === 'static') {
    return (col.options || []).map((opt) => ({
      ...opt,
      _raw: opt._raw ?? opt,
    }))
  }

  if (ds.type === 'dict' && ds.dictCode) {
    const response = await request({
      url: `/api/core/dict_item/by/dict_code/${ds.dictCode}`,
      method: 'GET',
    })
    return (response || []).map((item) => ({
      label: item.label,
      value: item.value,
      _raw: item,
    }))
  }

  if (
    ds.type === 'formData' &&
    ds.formCode &&
    ds.formLabelField &&
    ds.formValueField
  ) {
    if (
      ds.formFilters?.length &&
      !areFormDataFilterDepsReady(ds.formFilters, dataModel)
    ) {
      return []
    }
    const pageSize = ds.formPageSize || 500
    const params = {
      page: 1,
      pageSize,
      ...buildFormDataFilterParams(ds.formFilters || [], dataModel),
    }
    const response = await request({
      url: `/api/online_dev/form-data/${ds.formCode}/list`,
      method: 'GET',
      data: params,
    })
    const items = response?.items || []
    return items
      .map((item) => ({
        label: item[ds.formLabelField] ?? '',
        value: item[ds.formValueField] ?? '',
        desc: ds.formDescField ? (item[ds.formDescField] ?? '') : '',
        _raw: item,
      }))
      .filter(
        (opt) =>
          opt.value !== '' && opt.value !== null && opt.value !== undefined,
      )
  }

  if (ds.type === 'dataSource' && ds.dataSourceCode) {
    if (
      ds.dataSourceParams?.some(
        (p) => p.valueSource === 'field' && p.sourceField,
      ) &&
      !areDataSourceFieldDepsReady(ds, dataModel)
    ) {
      return []
    }
    const params = buildDataSourceParams(ds, dataModel)
    const response = await request({
      url: `/api/core/data-source/execute/${ds.dataSourceCode}`,
      method: 'GET',
      data: params,
    })
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || response?.items || []
    return transformOptions(data, ds)
  }

  if (ds.type === 'api' && ds.apiUrl) {
    const response = await request({
      url: ds.apiUrl,
      method: ds.apiMethod === 'POST' ? 'POST' : 'GET',
      data: ds.apiParams || {},
    })
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || []
    return transformOptions(data, ds)
  }

  return col.options || []
}

/** 构建驱动列选项/过滤依赖签名 */
export function getSelectColumnOptionsDepSignature(col, dataModel) {
  const ds = col.dataSource
  if (!ds) return 'static'

  if (ds.type === 'formData' && ds.formFilters?.length) {
    return ds.formFilters
      .map((f) => `${f.sourceField}:${dataModel[f.sourceField] ?? ''}`)
      .join('|')
  }

  if (ds.type === 'dataSource' && ds.dataSourceParams?.length) {
    return ds.dataSourceParams
      .filter((p) => p.valueSource === 'field' && p.sourceField)
      .map((p) => `${p.sourceField}:${dataModel[p.sourceField] ?? ''}`)
      .join('|')
  }

  if (ds.type === 'dependent' && ds.dependField) {
    return String(dataModel[ds.dependField] ?? '')
  }

  return `${ds.type}-${ds.dictCode || ds.formCode || ds.dataSourceCode || ds.apiUrl || ''}`
}
