/**
 * 表单用户脚本运行时（H5/App）
 */
import { executeDataSourceApi } from '../api/data-source'
import { getWorkflowDetailApi, runWorkflowApi } from '../api/ai-platform'
import { supportsFullFormScript } from './platform-script'
import { FIELD_STATES_KEY, getFieldStates } from './platform-script'
import { ts } from './script-i18n'

export function wrapScriptBodyAsAsync(scriptBody) {
  return `return (async () => {\n${scriptBody}\n})();`
}

export async function resolveScriptResult(result) {
  if (
    result !== null &&
    result !== undefined &&
    typeof result?.then === 'function'
  ) {
    return result
  }
  return result
}

export function createSafeProxy(obj) {
  if (!obj || typeof obj !== 'object') return obj
  return new Proxy(obj, {
    get(target, prop) {
      if (typeof prop === 'symbol') return target[prop]
      const val = target[prop]
      if (val === null) return ''
      return val
    },
  })
}

const toastIconMap = {
  success: 'success',
  error: 'error',
  warning: 'none',
  info: 'none',
}

export const scriptRuntimeElMessage = {
  success(message) {
    uni.showToast({ title: String(message), icon: 'success' })
  },
  warning(message) {
    uni.showToast({ title: String(message), icon: 'none' })
  },
  error(message) {
    uni.showToast({ title: String(message), icon: 'error' })
  },
  info(message) {
    uni.showToast({ title: String(message), icon: 'none' })
  },
}

function showModalAsync(options) {
  return new Promise((resolve, reject) => {
    uni.showModal({
      ...options,
      success(res) {
        if (res.confirm) resolve(res)
        else reject(new Error('cancel'))
      },
      fail(err) {
        reject(err)
      },
    })
  })
}

export const scriptRuntimeElMessageBox = {
  async confirm(message, title = '提示', options = {}) {
    await showModalAsync({
      title: title || '提示',
      content: String(message),
      showCancel: true,
      confirmText: options.confirmButtonText || '确定',
      cancelText: options.cancelButtonText || '取消',
    })
  },
  async alert(message, title = '提示', options = {}) {
    await showModalAsync({
      title: title || '提示',
      content: String(message),
      showCancel: false,
      confirmText: options.confirmButtonText || '确定',
    })
  },
}

export function createScriptHelpers(rootData) {
  const $setValue = (field, value) => {
    if (field.includes('.')) {
      const [table, subField] = field.split('.')
      if (Array.isArray(rootData[table])) {
        rootData[table].forEach((row) => {
          row[subField] = value
        })
      }
    } else {
      rootData[field] = value
    }
  }

  const $setValues = (obj) => {
    for (const [field, value] of Object.entries(obj || {})) {
      $setValue(field, value)
    }
  }

  const $getValue = (field) => {
    if (field.includes('.')) {
      const [table, subField] = field.split('.')
      if (Array.isArray(rootData[table])) {
        return rootData[table].map((row) => row[subField])
      }
      return undefined
    }
    return rootData[field]
  }

  const $getSubTable = (field) => rootData[field] || []

  const $setSubTable = (field, rows) => {
    rootData[field] = rows
  }

  const $addRow = (field, row) => {
    if (!Array.isArray(rootData[field])) {
      rootData[field] = []
    }
    rootData[field].push({ _id: `${Date.now()}_${Math.random()}`, ...row })
  }

  const $removeRow = (field, index) => {
    if (Array.isArray(rootData[field])) {
      rootData[field].splice(index, 1)
    }
  }

  const $updateRow = (field, index, data) => {
    if (Array.isArray(rootData[field]) && rootData[field][index]) {
      Object.assign(rootData[field][index], data)
    }
  }

  const $clearSubTable = (field) => {
    rootData[field] = []
  }

  return {
    $setValue,
    $setValues,
    $getValue,
    $getSubTable,
    $setSubTable,
    $addRow,
    $removeRow,
    $updateRow,
    $clearSubTable,
  }
}

export function createFieldControlHelpers(root) {
  const states = getFieldStates(root)

  const $show = (field) => {
    if (!states[field]) states[field] = {}
    states[field].hidden = false
  }
  const $hide = (field) => {
    if (!states[field]) states[field] = {}
    states[field].hidden = true
  }
  const $disable = (field) => {
    if (!states[field]) states[field] = {}
    states[field].disabled = true
  }
  const $enable = (field) => {
    if (!states[field]) states[field] = {}
    states[field].disabled = false
  }

  return { $show, $hide, $disable, $enable }
}

export function createButtonScriptHelpers(rootData) {
  return createScriptHelpers(rootData)
}

async function runWorkflowById(workflowId, inputs = {}) {
  const workflow = await getWorkflowDetailApi(workflowId)
  if (
    workflow.status !== 'published' ||
    !['data_process', 'automation'].includes(workflow.workflow_type)
  ) {
    throw new Error(ts('workflowNotAllowed'))
  }
  return runWorkflowApi(workflowId, inputs)
}

export function createDataSourceWorkflowScriptHelpers(context) {
  const rootData = context.rootModel || context.model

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

  return { $runDataSource, $runWorkflow, rootData }
}

/**
 * 执行用户脚本（仅 H5/App）
 */
export async function runUserScript(script, argNames, argValues) {
  if (!supportsFullFormScript() || !script?.trim()) return undefined
  const fn = new Function(...argNames, wrapScriptBodyAsAsync(script))
  return resolveScriptResult(fn(...argValues))
}

export function normalizeCustomScriptBody(scriptBody) {
  let body = scriptBody.trim()
  const hasReturn = body.includes('return ') || body.includes('return;')
  const hasStatement = /\b(if|for|while|switch|try|const|let|var)\b/.test(body)
  if (!hasReturn && !hasStatement) {
    body = `return (${body})`
  }
  return body
}

export { FIELD_STATES_KEY }
