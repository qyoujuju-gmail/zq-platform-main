import { watch, unref } from 'vue'
import {
  createFieldControlHelpers,
  createDataSourceWorkflowScriptHelpers,
  createSafeProxy,
  normalizeCustomScriptBody,
  runUserScript,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
} from '../utils/form-script-runtime'
import { supportsFullFormScript } from '../utils/platform-script'

/**
 * 字段自定义 JS（对标 Web PreviewItem.executeCustomScript）
 */
export function useFieldCustomScript(options) {
  const {
    item,
    formData,
    rootFormData,
    subTableRows,
    effectiveOptions,
    onUpdateValue,
  } = options

  let scriptRunning = false

  async function executeCustomScript() {
    if (scriptRunning) return

    const currentItem = unref(item)
    const currentFormData = unref(formData)
    const itemProps = currentItem?.props

    if (!itemProps?.enableCustomScript || !itemProps?.customScript) return
    if (!supportsFullFormScript()) return

    try {
      scriptRunning = true
      const rootData = unref(rootFormData) || currentFormData
      const safeModel = createSafeProxy(currentFormData)
      const safeRoot = createSafeProxy(rootData)
      const fieldCtrl = createFieldControlHelpers(rootData)
      const { $runDataSource, $runWorkflow } =
        createDataSourceWorkflowScriptHelpers({
          model: currentFormData,
          rootModel: rootData,
        })

      const scriptBody = normalizeCustomScriptBody(itemProps.customScript)
      const result = await runUserScript(
        scriptBody,
        [
          'model',
          'field',
          'value',
          '$options',
          '$root',
          '$rows',
          '$show',
          '$hide',
          '$disable',
          '$enable',
          '$runDataSource',
          '$runWorkflow',
          'ElMessage',
          'ElMessageBox',
        ],
        [
          safeModel,
          currentItem.field,
          currentFormData[currentItem.field] ?? '',
          unref(effectiveOptions) || [],
          safeRoot,
          unref(subTableRows) || [],
          fieldCtrl.$show,
          fieldCtrl.$hide,
          fieldCtrl.$disable,
          fieldCtrl.$enable,
          $runDataSource,
          $runWorkflow,
          scriptRuntimeElMessage,
          scriptRuntimeElMessageBox,
        ],
      )

      if (result !== undefined && currentItem.field) {
        const oldValue = currentFormData[currentItem.field]
        if (JSON.stringify(oldValue) !== JSON.stringify(result)) {
          if (onUpdateValue) {
            onUpdateValue(result)
          } else {
            currentFormData[currentItem.field] = result
          }
        }
      }
    } catch (e) {
      console.warn(`Custom script error for field ${unref(item)?.field}:`, e)
    } finally {
      scriptRunning = false
    }
  }

  watch(
    () => {
      const currentItem = unref(item)
      const itemProps = currentItem?.props
      const currentFormData = unref(formData)

      if (!itemProps?.enableCustomScript || !itemProps?.customScript) {
        return undefined
      }

      if (itemProps.scriptTrigger === 'deps' && itemProps.scriptDeps?.length) {
        return itemProps.scriptDeps.map((dep) => {
          if (dep.startsWith('$root.')) {
            const rootData = unref(rootFormData) || currentFormData
            return rootData[dep.slice(6)]
          }
          return currentFormData[dep]
        })
      }

      return currentFormData
    },
    () => {
      executeCustomScript()
    },
    { immediate: true, deep: true },
  )

  return { executeCustomScript }
}
