import type {
  DataSourceParamConfig,
  FormLifecycleActionConfig,
  FormLifecycleActionType,
} from '#/components/form-design/store/formDesignStore';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { getWorkflowDetailApi, runWorkflowApi } from '#/api/ai-platform/ai-platform';
import { requestClient } from '#/api/request';
import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '#/components/form-design/utils/scriptRuntimeHelpers';

const WORKFLOW_TYPES = ['data_process', 'automation'] as const;

export interface ActionHookScriptContext {
  argNames: string[];
  argValues: any[];
  wrapAsync?: boolean;
}

export interface ActionHookExecutorOptions {
  actionType: FormLifecycleActionType;
  actionConfig: FormLifecycleActionConfig;
  /** 变量替换用的数据对象 */
  variableData: Record<string, any>;
  /** 可选 id 用于 {id} 替换 */
  variableId?: string;
  /** 脚本执行上下文 */
  scriptContext: ActionHookScriptContext;
  /** 数据源回调脚本执行上下文（默认同 scriptContext） */
  callbackScriptContext?: ActionHookScriptContext;
  /** 工作流输入映射 */
  workflowInputs?: Array<{
    name: string;
    label?: string;
    type?: string;
    required?: boolean;
    default?: any;
    valueSource: 'field' | 'fixed';
    fixedValue?: any;
    sourceField?: string;
  }>;
  /** 工作流固定输入 */
  workflowFixedInputs?: Record<string, any>;
  /** redirect 是否阻塞后续动作 */
  redirectBlocks?: boolean;
  /** 阻塞事件下 script/dataSource 返回 false 时阻塞 */
  isBlocking?: boolean;
}

export function replaceActionVariables(
  template: string,
  data: Record<string, any>,
  id?: string,
): string {
  if (!template) return '';
  let result = template.replaceAll(/\{id\}/g, id ? String(id) : '{id}');
  result = result.replaceAll(/\{(\w+)\}/g, (match, key) => {
    if (key === 'id') {
      return id === undefined ? match : String(id);
    }
    return data[key] === undefined ? match : String(data[key]);
  });
  return result;
}

export function buildActionDataSourceParams(
  params: DataSourceParamConfig[] | undefined,
  data: Record<string, any>,
): Record<string, any> {
  const result: Record<string, any> = {};
  for (const p of params || []) {
    if (p.valueSource === 'fixed') {
      result[p.name] = p.fixedValue ?? p.default ?? '';
    } else if (p.valueSource === 'field' && p.sourceField) {
      result[p.name] = data[p.sourceField] ?? '';
    }
  }
  return result;
}

function buildWorkflowInputsFromMappings(
  mappings: ActionHookExecutorOptions['workflowInputs'],
  data: Record<string, any>,
  fixedInputs?: Record<string, any>,
): Record<string, any> {
  const inputs: Record<string, any> = { ...(fixedInputs || {}) };
  for (const mapping of mappings || []) {
    if (mapping.valueSource === 'field' && mapping.sourceField) {
      inputs[mapping.name] = data[mapping.sourceField] ?? '';
    } else {
      inputs[mapping.name] = mapping.fixedValue ?? mapping.default ?? '';
    }
  }
  return inputs;
}

async function executeScriptAction(
  script: string | undefined,
  context: ActionHookScriptContext,
): Promise<boolean | void> {
  if (!script?.trim()) return;
  const fn = new Function(
    ...context.argNames,
    wrapScriptBodyAsAsync(script),
  );
  return resolveScriptResult(fn(...context.argValues));
}

async function executeDataSourceAction(
  actionConfig: FormLifecycleActionConfig,
  variableData: Record<string, any>,
  scriptContext: ActionHookScriptContext,
  callbackScriptContext: ActionHookScriptContext,
  isBlocking: boolean,
): Promise<any> {
  const dsCode = actionConfig.dataSourceCode;
  if (!dsCode) return;

  const params = buildActionDataSourceParams(
    actionConfig.dataSourceParams,
    variableData,
  );
  let response: any;
  try {
    response = await requestClient.get(
      `/api/core/data-source/execute/${dsCode}`,
      { params, skipErrorMessage: true },
    );
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-design.attribute.buttonDataSourceFailed'),
    );
    throw Object.assign(error instanceof Error ? error : new Error(String(error)), {
      __notified: true,
    });
  }

  const callbackScript = actionConfig.callbackScript;
  if (callbackScript?.trim()) {
    const callbackCtx = { ...callbackScriptContext };
    const resultIndex = callbackCtx.argNames.indexOf('$result');
    if (resultIndex >= 0) {
      callbackCtx.argValues[resultIndex] = response;
    } else {
      callbackCtx.argNames.push('$result');
      callbackCtx.argValues.push(response);
    }
    const callbackResult = await executeScriptAction(
      callbackScript,
      callbackCtx,
    );
    if (isBlocking && callbackResult === false) {
      return false;
    }
  }

  return response;
}

function executeRedirectAction(
  actionConfig: FormLifecycleActionConfig,
  variableData: Record<string, any>,
  variableId?: string,
) {
  const url = replaceActionVariables(
    actionConfig.url || '',
    variableData,
    variableId,
  );
  if (!url) return;

  if (actionConfig.openInNewTab) {
    window.open(url, '_blank');
  } else {
    window.location.href = url;
  }
}

function executeMessageAction(
  actionConfig: FormLifecycleActionConfig,
  variableData: Record<string, any>,
  variableId?: string,
) {
  const message = replaceActionVariables(
    actionConfig.message || '',
    variableData,
    variableId,
  );
  if (!message) return;

  const messageType = actionConfig.messageType || 'success';
  ElMessage[messageType](message);
}

async function executeWorkflowAction(
  actionConfig: FormLifecycleActionConfig,
  workflowInputs: ActionHookExecutorOptions['workflowInputs'],
  variableData: Record<string, any>,
  workflowFixedInputs?: Record<string, any>,
) {
  const workflowId = actionConfig.workflowId;
  if (!workflowId) return;

  const run = async () => {
    const workflow = await getWorkflowDetailApi(workflowId);
    if (
      workflow.status !== 'published' ||
      !WORKFLOW_TYPES.includes(
        workflow.workflow_type as (typeof WORKFLOW_TYPES)[number],
      )
    ) {
      throw new Error('Workflow is not published or type not allowed');
    }

    const inputs = buildWorkflowInputsFromMappings(
      workflowInputs,
      variableData,
      workflowFixedInputs,
    );
    const result = await runWorkflowApi(workflowId, inputs);
    if (result.status === 'failed') {
      throw new Error(result.error_message || 'Workflow execution failed');
    }
    return result;
  };

  if (actionConfig.async) {
    run().catch((error) => {
      console.warn('[ActionHook] async workflow failed:', error);
    });
    return;
  }

  await run();
}

export async function executeActionHook(
  options: ActionHookExecutorOptions,
): Promise<{ blocked: boolean }> {
  const {
    actionType,
    actionConfig,
    variableData,
    variableId,
    scriptContext,
    callbackScriptContext = scriptContext,
    workflowInputs,
    workflowFixedInputs,
    redirectBlocks = false,
    isBlocking = false,
  } = options;

  switch (actionType) {
    case 'script': {
      const result = await executeScriptAction(
        actionConfig.script,
        scriptContext,
      );
      if (isBlocking && result === false) {
        return { blocked: true };
      }
      break;
    }
    case 'dataSource': {
      const result = await executeDataSourceAction(
        actionConfig,
        variableData,
        scriptContext,
        callbackScriptContext,
        isBlocking,
      );
      if (isBlocking && result === false) {
        return { blocked: true };
      }
      break;
    }
    case 'redirect': {
      executeRedirectAction(actionConfig, variableData, variableId);
      if (redirectBlocks) {
        return { blocked: true };
      }
      break;
    }
    case 'message': {
      executeMessageAction(actionConfig, variableData, variableId);
      break;
    }
    case 'workflow': {
      await executeWorkflowAction(
        actionConfig,
        workflowInputs ?? actionConfig.workflowInputs,
        variableData,
        workflowFixedInputs,
      );
      break;
    }
    default:
      break;
  }

  return { blocked: false };
}

export {
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
};
