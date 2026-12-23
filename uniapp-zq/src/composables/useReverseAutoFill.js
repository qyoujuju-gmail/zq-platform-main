import { ref, watch, unref, computed } from 'vue'
import { getFormDataListApi } from '@/api/form'

/** 构建表单数据过滤查询参数 */
export function buildFormDataFilterParams(filters, modelValue) {
  const params = {}
  if (!filters?.length || !modelValue) return params

  for (const filter of filters) {
    if (!filter.sourceField || !filter.targetField) continue
    const sourceValue = modelValue[filter.sourceField]

    if (filter.filterType === 'null') {
      params[`${filter.targetField}__null`] = 'true'
      continue
    }
    if (filter.filterType === 'not_null') {
      params[`${filter.targetField}__not_null`] = 'true'
      continue
    }

    if (sourceValue === undefined || sourceValue === null || sourceValue === '') {
      continue
    }

    switch (filter.filterType) {
      case 'eq':
        params[filter.targetField] = sourceValue
        break
      case 'ne':
        params[`${filter.targetField}__ne`] = sourceValue
        break
      case 'gt':
        params[`${filter.targetField}__gt`] = sourceValue
        break
      case 'gte':
        params[`${filter.targetField}__gte`] = sourceValue
        break
      case 'lt':
        params[`${filter.targetField}__lt`] = sourceValue
        break
      case 'lte':
        params[`${filter.targetField}__lte`] = sourceValue
        break
      case 'like':
        params[`${filter.targetField}__like`] = sourceValue
        break
      case 'in': {
        const values = Array.isArray(sourceValue)
          ? sourceValue.join(',')
          : sourceValue
        params[`filter_${filter.targetField}`] = values
        break
      }
      default:
        break
    }
  }

  return params
}

/** 合并主表与子表行数据 */
export function mergeOptionsDataModel(rootModel, rowModel) {
  return { ...(rootModel || {}), ...(rowModel || {}) }
}

/** 表单数据过滤：除 null/not_null 外，源字段均须有值 */
export function areFormDataFilterDepsReady(filters, modelValue) {
  if (!filters?.length) return true

  for (const filter of filters) {
    if (!filter.sourceField || !filter.targetField) continue
    if (filter.filterType === 'null' || filter.filterType === 'not_null') continue

    const sourceValue = modelValue?.[filter.sourceField]
    if (sourceValue === undefined || sourceValue === null || sourceValue === '') {
      return false
    }
  }

  return true
}

export function getFormDataFilterDepSignature(filters, modelValue) {
  return filters
    .map((f) => `${f.sourceField}:${modelValue?.[f.sourceField] ?? ''}`)
    .join('|')
}

/** 数据源 field 参数：所有绑定字段均须有值 */
export function areDataSourceFieldDepsReady(config, modelValue) {
  const fieldParams =
    config.dataSourceParams?.filter(
      (p) => p.valueSource === 'field' && p.sourceField,
    ) ?? []

  if (!fieldParams.length) return true

  return fieldParams.every((p) => {
    const val = modelValue?.[p.sourceField]
    return val !== undefined && val !== null && val !== ''
  })
}

export function getDataSourceFieldDepSignature(config, modelValue) {
  return (
    config.dataSourceParams
      ?.filter((p) => p.valueSource === 'field' && p.sourceField)
      .map((p) => `${p.sourceField}:${modelValue?.[p.sourceField] ?? ''}`)
      .join('|') ?? ''
  )
}

/** 分页拉取全部关联记录 */
export async function fetchAllFormDataPages(formCode, filterParams, pageSize = 500) {
  const allItems = []
  let page = 1
  let total = Number.POSITIVE_INFINITY

  while (allItems.length < total) {
    const res = await getFormDataListApi(formCode, {
      ...filterParams,
      page,
      pageSize,
    })
    const items = res?.items || []
    total = res?.total ?? items.length
    allItems.push(...items)
    if (items.length < pageSize) break
    page += 1
  }

  return allItems
}

/** 字段是否启用关联自动填充 */
export function hasReverseAutoFillEnabled(item) {
  if (!item) return false
  if (item.type === 'form-selector') {
    return !!item.formSelectorConfig?.reverseAutoFill?.enabled
  }
  if (item.type === 'select' && item.dataSource?.type === 'formData') {
    return !!item.dataSource.reverseAutoFill?.enabled
  }
  return false
}

function getReverseAutoFillFromItem(item) {
  if (item.type === 'form-selector') {
    const cfg = item.formSelectorConfig?.reverseAutoFill
    if (!cfg?.enabled || !cfg.sourceField || !cfg.targetField) return null
    return {
      field: item.field,
      sourceField: cfg.sourceField,
      targetField: cfg.targetField,
      filterType: cfg.filterType || 'eq',
      pageSize: cfg.pageSize ?? 500,
      clearWhenEmpty: cfg.clearWhenEmpty !== false,
      formCode: item.formSelectorConfig?.formCode,
      valueField: item.formSelectorConfig?.valueField || 'id',
      kind: 'form-selector',
      multiple: !!item.props?.multiple,
    }
  }

  if (item.type === 'select' && item.dataSource?.type === 'formData') {
    const cfg = item.dataSource.reverseAutoFill
    if (!cfg?.enabled || !cfg.sourceField || !cfg.targetField) return null
    return {
      field: item.field,
      sourceField: cfg.sourceField,
      targetField: cfg.targetField,
      filterType: cfg.filterType || 'eq',
      pageSize: cfg.pageSize ?? 500,
      clearWhenEmpty: cfg.clearWhenEmpty !== false,
      formCode: item.dataSource.formCode,
      valueField: item.dataSource.formValueField || 'id',
      kind: 'select',
      multiple: !!item.props?.multiple,
    }
  }

  return null
}

/** 从表单配置提取关联自动填充目标 */
export function extractReverseAutoFillTargets(items, result = []) {
  if (!items || !Array.isArray(items)) return result

  for (const item of items) {
    const target = getReverseAutoFillFromItem(item)
    if (target?.field && target.formCode) {
      result.push(target)
    }

    if (item.type === 'grid' && item.columns) {
      for (const col of item.columns) {
        extractReverseAutoFillTargets(col.children || [], result)
      }
    }
    if ((item.type === 'tabs' || item.type === 'collapse' || item.type === 'steps') && item.items) {
      for (const panel of item.items) {
        extractReverseAutoFillTargets(panel.children || [], result)
      }
    }
    if (item.children && item.type !== 'sub-table') {
      extractReverseAutoFillTargets(item.children, result)
    }
  }

  return result
}

function hasExistingTargetValue(formData, field) {
  const existing = formData[field]
  return (
    existing !== undefined &&
    existing !== null &&
    existing !== '' &&
    !(Array.isArray(existing) && existing.length === 0)
  )
}

/**
 * 在 form-render 中挂载关联自动填充监听
 * @param {object} options
 * @param {import('vue').ComputedRef|import('vue').Ref} options.formConfig
 * @param {import('vue').ComputedRef|import('vue').Ref|Function} options.formData
 * @param {Function} options.onApply - (updates) => void
 * @param {Function} [options.onAfterFill] - (sourceField) => void 值关联等后续处理
 * @param {Function} [options.t] - i18n
 */
export function setupReverseAutoFill({ formConfig, formData, onApply, onAfterFill, t }) {
  const targets = ref([])
  const sourcePrevValues = ref({})
  let fillSeq = 0

  watch(
    () => unref(formConfig)?.items,
    (items) => {
      targets.value = extractReverseAutoFillTargets(items || [])
      sourcePrevValues.value = {}
    },
    { immediate: true, deep: true },
  )

  const sourceFields = computed(() => {
    const set = new Set()
    for (const target of targets.value) {
      if (target.sourceField) set.add(target.sourceField)
    }
    return [...set]
  })

  watch(
    () => {
      const data = typeof formData === 'function' ? formData() : unref(formData)
      if (!data || sourceFields.value.length === 0) return undefined
      return sourceFields.value
        .map((field) => `${field}:${JSON.stringify(data[field] ?? '')}`)
        .join('|')
    },
    async () => {
      const data = typeof formData === 'function' ? formData() : unref(formData)
      if (!data || targets.value.length === 0) return

      const seq = ++fillSeq
      const updates = {}
      const filledTargetFields = []

      for (const sourceField of sourceFields.value) {
        const newVal = data[sourceField]
        const oldVal = sourcePrevValues.value[sourceField]
        const relatedTargets = targets.value.filter(
          (target) => target.sourceField === sourceField,
        )

        if (newVal === oldVal) continue

        for (const target of relatedTargets) {
          if (
            oldVal === undefined &&
            newVal !== undefined &&
            hasExistingTargetValue(data, target.field)
          ) {
            continue
          }

          if (!newVal || newVal === '') {
            if (target.clearWhenEmpty) {
              updates[target.field] = target.multiple ? [] : null
              updates[`${target.field}_selectedItem`] = undefined
              updates[`${target.field}_selectedItems`] = []
              filledTargetFields.push(target.field)
            }
            continue
          }

          if (!target.formCode) continue

          try {
            const filterParams = buildFormDataFilterParams(
              [
                {
                  sourceField: target.sourceField,
                  targetField: target.targetField,
                  filterType: target.filterType,
                },
              ],
              data,
            )
            const allItems = await fetchAllFormDataPages(
              target.formCode,
              filterParams,
              target.pageSize,
            )

            if (seq !== fillSeq) return

            if (allItems.length === 0) {
              updates[target.field] = target.multiple ? [] : null
              updates[`${target.field}_selectedItem`] = undefined
              updates[`${target.field}_selectedItems`] = []
              filledTargetFields.push(target.field)
              if (t) {
                uni.showToast({
                  title: t('form.reverseAutoFillNoData'),
                  icon: 'none',
                })
              }
              continue
            }

            const values = allItems.map((row) => row[target.valueField])
            updates[target.field] = target.multiple ? values : values[0]
            updates[`${target.field}_selectedItems`] = allItems
            updates[`${target.field}_selectedItem`] = allItems[0]
            filledTargetFields.push(target.field)
          } catch (error) {
            console.warn('Reverse auto fill error:', error)
            if (t) {
              uni.showToast({
                title: t('form.reverseAutoFillFailed'),
                icon: 'none',
              })
            }
          }
        }

        sourcePrevValues.value[sourceField] = newVal
      }

      if (Object.keys(updates).length > 0) {
        onApply(updates, filledTargetFields)
      }
    },
    { flush: 'post' },
  )

  return { targets, sourceFields }
}
