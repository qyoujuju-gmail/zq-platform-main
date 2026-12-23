/**
 * 表单生命周期钩子（移植自 Web form-lifecycle-hooks.ts）
 */
import { executeDataSourceApi } from '../api/data-source'
import { getWorkflowDetailApi, runWorkflowApi } from '../api/ai-platform'
import {
  replaceLifecycleVariables,
  supportsFullFormScript,
  warnScriptSkipped,
} from './platform-script'
import {
  createScriptHelpers,
  runUserScript,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
} from './form-script-runtime'
import { ts, tForm } from './script-i18n'

const WORKFLOW_TYPES = ['data_process', 'automation']

const BLOCKING_EVENTS = new Set(['beforeLoad', 'beforeSubmit'])

function isBlockingEvent(event) {
  return BLOCKING_EVENTS.has(event)
}

function buildDataSourceParams(params, formData) {
  const result = {}
  for (const p of params || []) {
    if (p.valueSource === 'fixed') {
      result[p.name] = p.fixedValue ?? p.default ?? ''
    } else if (p.valueSource === 'field' && p.sourceField) {
      result[p.name] = formData[p.sourceField] ?? ''
    }
  }
  return result
}

function buildWorkflowInputs(hook, context) {
  const inputs = { form_code: context.formCode }
  const dataId = context.savedId || context.editId
  if (dataId) {
    inputs.form_data_id = dataId
  }
  for (const mapping of hook.actionConfig?.workflowInputs || []) {
    if (mapping.valueSource === 'field' && mapping.sourceField) {
      inputs[mapping.name] = context.formData[mapping.sourceField] ?? ''
    } else {
      inputs[mapping.name] = mapping.fixedValue ?? mapping.default ?? ''
    }
  }
  return inputs
}

function appendLoadScriptArgs(hook, context, argNames, argValues) {
  if (hook.event === 'beforeLoad' || hook.event === 'afterLoadSuccess') {
    argNames.push('$editId', '$query')
    argValues.push(context.editId, context.routeQuery || {})
  }
  if (hook.event === 'afterLoadSuccess') {
    argNames.push('$savedId')
    argValues.push(context.savedId || context.editId)
  }
  if (hook.event === 'afterLoadFail' || hook.event === 'afterSubmitFail') {
    argNames.push('$error')
    argValues.push(context.error)
  }
  if (hook.event === 'afterSubmitSuccess') {
    argNames.push('$savedId', '$response')
    argValues.push(context.savedId, context.response)
  }
}

function buildLifecycleScriptArgs(hook, context, mode, extra = {}) {
  const rootData = context.formData
  const helpers = createScriptHelpers(rootData)
  const argNames = [
    'model',
    '$root',
    '$mode',
    '$event',
    '$setValue',
    '$setValues',
    '$getValue',
    '$getSubTable',
    '$setSubTable',
    '$addRow',
    '$removeRow',
    '$updateRow',
    '$clearSubTable',
    'ElMessage',
    'ElMessageBox',
  ]
  const argValues = [
    rootData,
    rootData,
    mode,
    hook.event,
    helpers.$setValue,
    helpers.$setValues,
    helpers.$getValue,
    helpers.$getSubTable,
    helpers.$setSubTable,
    helpers.$addRow,
    helpers.$removeRow,
    helpers.$updateRow,
    helpers.$clearSubTable,
    scriptRuntimeElMessage,
    scriptRuntimeElMessageBox,
  ]

  if (extra.$result !== undefined) {
    argNames.splice(2, 0, '$result')
    argValues.splice(2, 0, extra.$result)
  }

  appendLoadScriptArgs(hook, context, argNames, argValues)
  return { argNames, argValues }
}

async function executeScriptHook(hook, context, mode) {
  const script = hook.actionConfig?.script
  if (!script?.trim()) return

  if (!supportsFullFormScript()) {
    warnScriptSkipped(`lifecycle.${hook.event}.script`)
    return
  }

  const { argNames, argValues } = buildLifecycleScriptArgs(hook, context, mode)
  return runUserScript(script, argNames, argValues)
}

async function executeDataSourceHook(hook, context, mode) {
  const dsCode = hook.actionConfig?.dataSourceCode
  if (!dsCode) return

  const params = buildDataSourceParams(
    hook.actionConfig?.dataSourceParams,
    context.formData,
  )
  const response = await executeDataSourceApi(dsCode, params)

  const callbackScript = hook.actionConfig?.callbackScript
  if (!callbackScript?.trim()) return response

  if (!supportsFullFormScript()) {
    warnScriptSkipped(`lifecycle.${hook.event}.callbackScript`)
    return response
  }

  const { argNames, argValues } = buildLifecycleScriptArgs(hook, context, mode, {
    $result: response,
  })
  const callbackResult = await runUserScript(callbackScript, argNames, argValues)
  if (isBlockingEvent(hook.event) && callbackResult === false) {
    return false
  }
  return response
}

function executeRedirectHook(hook, context) {
  const savedId = context.savedId || context.editId
  const url = replaceLifecycleVariables(
    hook.actionConfig?.url || '',
    context.formData,
    savedId,
  )
  if (!url) return

  if (hook.actionConfig?.openInNewTab) {
    // #ifdef H5
    window.open(url, '_blank')
    // #endif
    // #ifndef H5
    uni.setClipboardData({
      data: url,
      success: () => {
        uni.showToast({ title: tForm('linkCopied'), icon: 'none' })
      },
    })
    // #endif
    return
  }

  if (url.startsWith('http://') || url.startsWith('https://')) {
    // #ifdef H5
    window.location.href = url
    // #endif
    // #ifndef H5
    uni.setClipboardData({
      data: url,
      success: () => {
        uni.showToast({ title: tForm('linkCopied'), icon: 'none' })
      },
    })
    // #endif
  } else {
    uni.navigateTo({ url })
  }
}

function executeMessageHook(hook, context) {
  const savedId = context.savedId || context.editId
  const message = replaceLifecycleVariables(
    hook.actionConfig?.message || '',
    context.formData,
    savedId,
  )
  if (!message) return

  const messageType = hook.actionConfig?.messageType || 'success'
  const icon = messageType === 'success' ? 'success' : messageType === 'error' ? 'error' : 'none'
  uni.showToast({ title: message, icon })
}

async function executeWorkflowHook(hook, context) {
  const workflowId = hook.actionConfig?.workflowId
  if (!workflowId) return

  const run = async () => {
    const workflow = await getWorkflowDetailApi(workflowId)
    if (
      workflow.status !== 'published' ||
      !WORKFLOW_TYPES.includes(workflow.workflow_type)
    ) {
      throw new Error(ts('workflowNotAllowed'))
    }
    const inputs = buildWorkflowInputs(hook, context)
    const result = await runWorkflowApi(workflowId, inputs)
    if (result.status === 'failed') {
      throw new Error(result.error_message || ts('workflowFailed'))
    }
    return result
  }

  if (hook.actionConfig?.async) {
    run().catch((error) => {
      console.warn('[FormLifecycleHook] async workflow failed:', error)
    })
    return
  }

  await run()
}

async function executeSingleHook(hook, context, mode) {
  switch (hook.actionType) {
    case 'script': {
      const result = await executeScriptHook(hook, context, mode)
      if (isBlockingEvent(hook.event) && result === false) {
        return { blocked: true }
      }
      break
    }
    case 'dataSource': {
      const result = await executeDataSourceHook(hook, context, mode)
      if (isBlockingEvent(hook.event) && result === false) {
        return { blocked: true }
      }
      break
    }
    case 'redirect': {
      executeRedirectHook(hook, context)
      if (hook.event === 'beforeLoad') {
        return { blocked: true }
      }
      break
    }
    case 'message': {
      executeMessageHook(hook, context)
      break
    }
    case 'workflow': {
      await executeWorkflowHook(hook, context)
      break
    }
    default:
      break
  }
  return { blocked: false }
}

function getActiveHooks(hooks, event, mode) {
  return (hooks || [])
    .filter(
      (hook) =>
        hook.enabled &&
        hook.event === event &&
        Array.isArray(hook.modes) &&
        hook.modes.includes(mode),
    )
    .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0))
}

function getBlockErrorMessage(event) {
  if (event === 'beforeLoad') return ts('loadBlocked')
  return ts('submitBlocked')
}

export async function executeFormLifecycleHooks(hooks, event, mode, context) {
  const activeHooks = getActiveHooks(hooks, event, mode)

  for (const hook of activeHooks) {
    try {
      const result = await executeSingleHook(hook, context, mode)
      if (result.blocked) {
        return { blocked: true }
      }
    } catch (error) {
      console.warn(`[FormLifecycleHook] ${hook.id} failed:`, error)
      if (isBlockingEvent(hook.event) && hook.blockOnError) {
        scriptRuntimeElMessage.error(
          error instanceof Error ? error.message : getBlockErrorMessage(hook.event),
        )
        return { blocked: true }
      }
    }
  }

  return { blocked: false }
}

export async function runFormLoadPipeline(opts) {
  const {
    hooks,
    mode,
    formCode,
    formData,
    editId,
    routeQuery,
    initForm,
    applyDefaults,
    fetchDetail,
    onBlocked,
  } = opts

  const baseContext = { formCode, formData, editId, routeQuery }

  const beforeResult = await executeFormLifecycleHooks(
    hooks,
    'beforeLoad',
    mode,
    baseContext,
  )
  if (beforeResult.blocked) {
    onBlocked?.()
    return { loaded: false }
  }

  initForm?.()
  applyDefaults?.()

  if (fetchDetail) {
    try {
      await fetchDetail()
    } catch (error) {
      await executeFormLifecycleHooks(hooks, 'afterLoadFail', mode, {
        ...baseContext,
        error,
      })
      throw error
    }
  }

  await executeFormLifecycleHooks(hooks, 'afterLoadSuccess', mode, {
    ...baseContext,
    savedId: editId,
  })

  return { loaded: true }
}
