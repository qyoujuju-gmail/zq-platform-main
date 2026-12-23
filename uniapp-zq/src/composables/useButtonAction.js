import { ref } from 'vue'
import { getWorkflowDetailApi, runWorkflowApi } from '../api/ai-platform'
import { executeDataSourceApi } from '../api/data-source'
import {
  createFieldControlHelpers,
  createScriptHelpers,
  createSafeProxy,
  resolveScriptResult,
  runUserScript,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '../utils/form-script-runtime'
import { supportsFullFormScript } from '../utils/platform-script'
import { ts, tForm } from '../utils/script-i18n'

const WORKFLOW_TYPES = ['data_process', 'automation']

function buildDataSourceParams(paramDefs, rootData) {
  const params = {}
  for (const p of paramDefs || []) {
    if (p.valueSource === 'fixed') {
      params[p.name] = p.fixedValue ?? p.default ?? ''
    } else if (p.valueSource === 'field' && p.sourceField) {
      params[p.name] = rootData[p.sourceField] ?? ''
    }
  }
  return params
}

async function runWorkflowById(workflowId, inputs = {}) {
  const workflow = await getWorkflowDetailApi(workflowId)
  if (
    workflow.status !== 'published' ||
    !WORKFLOW_TYPES.includes(workflow.workflow_type)
  ) {
    throw new Error(ts('workflowNotAllowed'))
  }
  return runWorkflowApi(workflowId, inputs)
}

export function evaluateWorkflowInputScript(script, rootData, model) {
  if (!script?.trim() || !supportsFullFormScript()) return ''

  try {
    const safeModel = createSafeProxy(model)
    const safeRoot = createSafeProxy(rootData)
    const helpers = createScriptHelpers(rootData)
    let scriptBody = script.trim()
    const hasReturn =
      scriptBody.includes('return ') || scriptBody.includes('return;')
    const hasStatement = /\b(if|for|while|switch|try|const|let|var)\b/.test(
      scriptBody,
    )
    if (!hasReturn && !hasStatement) {
      scriptBody = `return (${scriptBody})`
    }
    const fn = new Function(
      'model',
      '$root',
      '$getValue',
      'ElMessage',
      scriptBody,
    )
    return fn(safeModel, safeRoot, helpers.$getValue, scriptRuntimeElMessage)
  } catch (error) {
    console.warn('Workflow input script error:', error)
    return ''
  }
}

async function executeButtonScript(script, context, options = {}) {
  const model = context.model
  const rootData = context.rootModel || context.model
  const helpers = createScriptHelpers(rootData)
  const fieldCtrl = createFieldControlHelpers(rootData)

  const $runDataSource = async (code, params = {}) => {
    try {
      return await executeDataSourceApi(code, params)
    } catch (error) {
      scriptRuntimeElMessage.error(error?.message || ts('dataSourceFailed'))
      throw error
    }
  }

  const $runWorkflow = async (workflowId, inputs = {}) => {
    let notified = false
    try {
      const run = await runWorkflowById(workflowId, inputs)
      if (run.status === 'failed') {
        const msg = run.error_message || ts('workflowFailed')
        scriptRuntimeElMessage.error(msg)
        notified = true
        throw new Error(msg)
      }
      return run
    } catch (error) {
      if (!notified) {
        scriptRuntimeElMessage.error(error?.message || ts('workflowFailed'))
      }
      throw error
    }
  }

  const argNames = [
    'model',
    '$root',
    '$result',
    '$setValue',
    '$setValues',
    '$getValue',
    '$getSubTable',
    '$setSubTable',
    '$addRow',
    '$removeRow',
    '$updateRow',
    '$clearSubTable',
    '$show',
    '$hide',
    '$disable',
    '$enable',
    '$runDataSource',
    '$runWorkflow',
    'ElMessage',
    'ElMessageBox',
  ]

  const argValues = [
    model,
    rootData,
    options.$result,
    helpers.$setValue,
    helpers.$setValues,
    helpers.$getValue,
    helpers.$getSubTable,
    helpers.$setSubTable,
    helpers.$addRow,
    helpers.$removeRow,
    helpers.$updateRow,
    helpers.$clearSubTable,
    fieldCtrl.$show,
    fieldCtrl.$hide,
    fieldCtrl.$disable,
    fieldCtrl.$enable,
    $runDataSource,
    $runWorkflow,
    scriptRuntimeElMessage,
    scriptRuntimeElMessageBox,
  ]

  if (!supportsFullFormScript()) return

  const fn = new Function(...argNames, wrapScriptBodyAsAsync(script))
  await resolveScriptResult(fn(...argValues))
}

async function executeButtonDataSource(item, context) {
  const rootData = context.rootModel || context.model
  const dsCode = item.props.actionDataSourceCode
  const dsParams = item.props.actionDataSourceParams || []
  const params = buildDataSourceParams(dsParams, rootData)

  try {
    const $result = await executeDataSourceApi(dsCode, params)
    if (item.props.actionScript) {
      await executeButtonScript(item.props.actionScript, context, { $result })
    }
  } catch (error) {
    console.warn(`Button data source error for ${item.field}:`, error)
    scriptRuntimeElMessage.error(error?.message || ts('dataSourceFailed'))
  }
}

async function executeButtonWorkflow(item, context) {
  const workflowId = item.props?.actionWorkflowId
  if (!workflowId) {
    scriptRuntimeElMessage.warning(ts('workflowNotSelected'))
    return
  }

  const rootData = context.rootModel || context.model
  const inputs = {}
  const mappings = item.props?.actionWorkflowInputs || []

  for (const mapping of mappings) {
    if (mapping.valueSource === 'field' && mapping.sourceField) {
      inputs[mapping.name] = rootData[mapping.sourceField] ?? ''
    } else if (mapping.valueSource === 'script' && mapping.scriptValue) {
      inputs[mapping.name] = evaluateWorkflowInputScript(
        mapping.scriptValue,
        rootData,
        context.model,
      )
    } else {
      inputs[mapping.name] = mapping.fixedValue ?? mapping.default ?? ''
    }
  }

  try {
    context.setWorkflowLoading?.(true)
    const run = await runWorkflowById(workflowId, inputs)
    if (run.status === 'failed') {
      scriptRuntimeElMessage.error(run.error_message || ts('workflowFailed'))
      return
    }
    scriptRuntimeElMessage.success(ts('workflowSuccess'))
  } catch (error) {
    scriptRuntimeElMessage.error(error?.message || ts('workflowFailed'))
  } finally {
    context.setWorkflowLoading?.(false)
  }
}

function handleGenerateDocument(item, context) {
  const formCode = context.formCode
  const editId = context.editId
  if (!formCode) {
    scriptRuntimeElMessage.warning(ts('missingFormCode'))
    return
  }
  if (!editId) {
    scriptRuntimeElMessage.warning(ts('saveBeforeGenerateDocument'))
    return
  }

  const templateIds = item.props?.actionTemplateIds
  let url = `/pages-form/documents?formCode=${encodeURIComponent(formCode)}&formDataId=${encodeURIComponent(editId)}`
  if (Array.isArray(templateIds) && templateIds.length > 0) {
    url += `&templateIds=${encodeURIComponent(templateIds.join(','))}`
  }
  const autoRefresh = item.props?.actionAutoRefresh !== false
  url += `&autoRefresh=${autoRefresh ? '1' : '0'}`
  uni.navigateTo({ url })
}

function openActionUrl(url, openInNewTab = true) {
  if (!url) return
  // #ifdef H5
  window.open(url, openInNewTab ? '_blank' : '_self')
  // #endif
  // #ifndef H5
  if (url.startsWith('http://') || url.startsWith('https://')) {
    uni.setClipboardData({
      data: url,
      success: () => {
        uni.showToast({ title: tForm('linkCopied'), icon: 'none' })
      },
    })
  } else {
    uni.navigateTo({ url })
  }
  // #endif
}

/** 将下拉菜单项包装为按钮项结构 */
export function wrapMenuItemAsButton(menuItem) {
  return {
    field: menuItem.id,
    label: menuItem.label,
    props: {
      actionType: menuItem.actionType,
      actionScript: menuItem.actionScript,
      actionUrl: menuItem.actionUrl,
      actionDataSourceCode: menuItem.actionDataSourceCode,
      actionDataSourceParams: menuItem.actionDataSourceParams,
      actionWorkflowId: menuItem.actionWorkflowId,
      actionWorkflowInputs: menuItem.actionWorkflowInputs,
      actionTemplateIds: menuItem.actionTemplateIds,
      actionAutoRefresh: menuItem.actionAutoRefresh,
    },
  }
}

/** 执行按钮或下拉菜单项动作 */
export async function executeButtonAction(item, context) {
  if (!supportsFullFormScript()) {
    uni.showToast({
      title: ts('scriptNotSupportedOnMp'),
      icon: 'none',
    })
    return
  }

  const actionType = item.props?.actionType

  if (actionType === 'url' && item.props?.actionUrl) {
    openActionUrl(item.props.actionUrl, item.props.openInNewTab !== false)
  } else if (actionType === 'script' && item.props?.actionScript) {
    try {
      await executeButtonScript(item.props.actionScript, context)
    } catch (error) {
      console.warn(`Button script error for ${item.field}:`, error)
    }
  } else if (actionType === 'dataSource' && item.props?.actionDataSourceCode) {
    await executeButtonDataSource(item, context)
  } else if (actionType === 'generateDocument') {
    handleGenerateDocument(item, context)
  } else if (actionType === 'workflow') {
    await executeButtonWorkflow(item, context)
  }
}

export function useButtonWorkflowLoading() {
  const buttonWorkflowLoading = ref(false)
  const dropdownWorkflowLoadingIds = ref(new Set())

  function setWorkflowLoading(loading, menuItemId) {
    if (menuItemId) {
      const next = new Set(dropdownWorkflowLoadingIds.value)
      if (loading) next.add(menuItemId)
      else next.delete(menuItemId)
      dropdownWorkflowLoadingIds.value = next
      return
    }
    buttonWorkflowLoading.value = loading
  }

  function isDropdownMenuItemLoading(menuItemId) {
    return dropdownWorkflowLoadingIds.value.has(menuItemId)
  }

  return {
    buttonWorkflowLoading,
    isDropdownMenuItemLoading,
    setWorkflowLoading,
  }
}
