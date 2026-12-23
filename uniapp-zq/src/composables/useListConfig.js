import { computed } from 'vue'
import { supportsFullFormScript } from '../utils/platform-script'
import { safeEvalRowCondition } from './useFormulaCalculation'
import { executeButtonAction } from './useButtonAction'

/**
 * 解析卡片字段配置（兼容 string 与 { field } 对象）
 */
export function resolveCardFieldKey(cardField) {
  if (!cardField) return ''
  if (typeof cardField === 'string') return cardField
  return cardField.field || ''
}

/**
 * 列表设计中的行显示条件
 */
export function evaluateRowCondition(condition, row) {
  if (!condition || !row) return true
  if (supportsFullFormScript()) {
    try {
      const fn = new Function('row', `return (${condition})`)
      return !!fn(row)
    } catch {
      return true
    }
  }
  return safeEvalRowCondition(condition, row)
}

/**
 * 替换 URL / 文案中的 {field} 变量
 */
export function replaceRowVariables(template, row = {}) {
  if (!template || typeof template !== 'string') return template
  return template.replace(/\{(\w+)\}/g, (match, key) => {
    const val = row[key]
    return val === undefined || val === null ? match : String(val)
  })
}

/**
 * 列表按钮配置（list_config.buttons + 接口权限）
 */
export function useListButtons(listConfig, permissions) {
  const effectiveButtons = computed(() => {
    const cfg = listConfig.value?.buttons || {}
    const perm = permissions.value || {}
    return {
      showAdd: (cfg.showAdd ?? false) && !!perm.add,
      showEdit: (cfg.showEdit ?? false) && !!perm.edit,
      showDelete: (cfg.showDelete ?? false) && !!perm.delete,
      showView: (cfg.showView ?? false) && !!perm.view,
      showExport: (cfg.showExport ?? false) && !!perm.export,
      showImport: (cfg.showImport ?? false) && !!perm.import,
    }
  })

  const rowCustomButtons = computed(() => {
    const buttons = listConfig.value?.customButtons || []
    return buttons
      .filter((btn) => btn.position === 'row')
      .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0))
  })

  const toolbarCustomButtons = computed(() => {
    const buttons = listConfig.value?.customButtons || []
    return buttons
      .filter(
        (btn) =>
          btn.position === 'toolbar' && btn.actionType !== 'generate_document',
      )
      .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0))
  })

  const subTableButtons = computed(() => {
    const buttons = listConfig.value?.subTableButtons || []
    return [...buttons].sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0))
  })

  const showConfirmButton = computed(() => {
    return listConfig.value?.showConfirmButton !== false
  })

  const afterSaveAction = computed(() => {
    return listConfig.value?.afterSaveAction || 'close'
  })

  function isRowButtonVisible(btn, row) {
    if (btn.disabled) return false
    if (btn.disabledCondition && !evaluateRowCondition(btn.disabledCondition, row)) {
      return false
    }
    return evaluateRowCondition(btn.showCondition, row)
  }

  function getVisibleRowCustomButtons(row) {
    return rowCustomButtons.value.filter((btn) => isRowButtonVisible(btn, row))
  }

  function getVisibleSubTableButtons(row) {
    return subTableButtons.value.filter((btn) => isRowButtonVisible(btn, row))
  }

  return {
    effectiveButtons,
    rowCustomButtons,
    toolbarCustomButtons,
    subTableButtons,
    showConfirmButton,
    afterSaveAction,
    isRowButtonVisible,
    getVisibleRowCustomButtons,
    getVisibleSubTableButtons,
  }
}

/**
 * 打开表单数据「生成单据」页面
 */
export function openGenerateDocumentPage(button, row, { t, formCode } = {}) {
  if (!formCode || !row?.id) {
    uni.showToast({
      title: t?.('form.generateDocumentParamsInvalid') || '参数不完整，无法生成单据',
      icon: 'none',
    })
    return
  }

  const templateIds = button.actionConfig?.templateIds
  let url = `/pages-form/documents?formCode=${encodeURIComponent(formCode)}&formDataId=${encodeURIComponent(row.id)}`
  if (Array.isArray(templateIds) && templateIds.length > 0) {
    url += `&templateIds=${encodeURIComponent(templateIds.join(','))}`
  }
  const autoRefresh = button.actionConfig?.autoRefresh !== false
  url += `&autoRefresh=${autoRefresh ? '1' : '0'}`
  uni.navigateTo({ url })
}

/**
 * 执行列表自定义按钮（移动端支持 link、生成单据）
 */
export async function executeListCustomButton(button, row, { t, onReload, formCode } = {}) {
  const actionType = button.actionType
  const config = button.actionConfig || {}

  switch (actionType) {
    case 'generate_document': {
      openGenerateDocumentPage(button, row, { t, formCode })
      break
    }
    case 'link': {
      const url = replaceRowVariables(config.url || '', row)
      if (!url) return
      // #ifdef H5
      window.open(url, config.openInNewTab !== false ? '_blank' : '_self')
      // #endif
      // #ifndef H5
      if (url.startsWith('http://') || url.startsWith('https://')) {
        uni.setClipboardData({
          data: url,
          success: () => {
            uni.showToast({ title: t?.('form.linkCopied') || '链接已复制', icon: 'none' })
          },
        })
      } else {
        uni.navigateTo({ url })
      }
      // #endif
      break
    }
    case 'script':
    case 'data_source':
    case 'workflow': {
      if (!supportsFullFormScript()) {
        uni.showToast({
          title: t?.('form.script.buttonActionNotSupported') || t?.('form.actionNotSupportedOnMobile') || '该操作请在电脑端使用',
          icon: 'none',
        })
        break
      }
      const actionItem = {
        field: button.id || button.buttonText,
        label: button.buttonText,
        props: {
          actionType:
            actionType === 'data_source'
              ? 'dataSource'
              : actionType === 'workflow'
                ? 'workflow'
                : 'script',
          actionScript: config.script,
          actionDataSourceCode: config.dataSourceCode,
          actionDataSourceParams: config.dataSourceParams,
          actionWorkflowId: config.workflowId,
          actionWorkflowInputs: config.workflowInputs,
          actionUrl: config.url,
        },
      }
      await executeButtonAction(actionItem, {
        model: row,
        rootModel: row,
        formCode,
      })
      if (onReload) onReload()
      break
    }
    default:
      uni.showToast({
        title: t?.('form.actionNotSupportedOnMobile') || '该操作请在电脑端使用',
        icon: 'none',
      })
  }
}

/**
 * 打开子表关联列表
 */
export function openSubTableList(button, row, { t } = {}) {
  const subFormCode = button.subFormCode
  const foreignKey = button.foreignKeyField
  if (!subFormCode || !foreignKey || !row?.id) {
    uni.showToast({ title: t?.('form.subTableConfigInvalid') || '子表配置不完整', icon: 'none' })
    return
  }
  const title = encodeURIComponent(button.buttonText || '')
  uni.navigateTo({
    url: `/pages-form/data?code=${subFormCode}&filterField=${foreignKey}&filterValue=${row.id}&filterTitle=${title}`,
  })
}
