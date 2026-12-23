import { ref, watch, unref } from 'vue'
import {
  extractFormulaFields,
  executeFormulaCalculations,
  createFormulaDepsCollector,
} from './useFormulaCalculation'

/**
 * 表单公式自动计算（主表 + 子表）
 * @param {import('vue').Ref|Function|Object} formData
 * @param {import('vue').Ref|Function|Object} formConfig
 */
export function useFormFormula(formData, formConfig) {
  const formulaFields = ref([])

  const getFormData = () => unref(formData)
  const getItems = () => unref(formConfig)?.items

  watch(
    () => getItems(),
    (items) => {
      formulaFields.value =
        items && items.length > 0 ? extractFormulaFields(items) : []
    },
    { immediate: true },
  )

  watch(
    () => {
      if (formulaFields.value.length === 0) return undefined
      const data = getFormData()
      if (!data) return undefined
      const collector = createFormulaDepsCollector(data, formulaFields.value)
      return collector()
    },
    () => {
      const data = getFormData()
      if (data && formulaFields.value.length > 0) {
        executeFormulaCalculations(data, formulaFields.value)
      }
    },
    { immediate: true, deep: true },
  )

  return { formulaFields }
}
