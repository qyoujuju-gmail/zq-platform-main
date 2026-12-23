import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  getWorkflowByCodeApi,
  getWorkflowDetailApi,
  runWorkflowApi,
} from '#/api/ai-platform/ai-platform';
import { requestClient } from '#/api/request';
import { normalizeScriptRequestUrl } from '#/utils/script-request';

const WORKFLOW_TYPES = ['data_process', 'automation'] as const;

export interface ScriptRunnerContext {
  model?: Record<string, any>;
  rootModel?: Record<string, any>;
  /** 列表行按钮上下文 */
  row?: Record<string, any>;
  formCode?: string;
  editId?: string;
  pageCode?: string;
}

function resolvePrintContextRecord(
  context: ScriptRunnerContext,
): Record<string, unknown> | undefined {
  // 列表行优先
  if (context.row && typeof context.row === 'object') {
    return context.row as Record<string, unknown>;
  }
  // 表单：主表 + 当前 model（子表行覆盖同名键）
  const merged = {
    ...((context.rootModel || {}) as Record<string, unknown>),
    ...((context.model || {}) as Record<string, unknown>),
  };
  if (Object.keys(merged).length === 0) return undefined;
  return merged;
}

async function runDataSourceByCode(
  code: string,
  params: Record<string, any> = {},
): Promise<any> {
  return requestClient.get(`/api/core/data-source/execute/${code}`, {
    params,
    skipErrorMessage: true,
  });
}

const WORKFLOW_UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

async function resolveWorkflow(workflowIdOrCode: string) {
  if (WORKFLOW_UUID_RE.test(workflowIdOrCode)) {
    return getWorkflowDetailApi(workflowIdOrCode);
  }
  try {
    return await getWorkflowByCodeApi(workflowIdOrCode);
  } catch {
    return getWorkflowDetailApi(workflowIdOrCode);
  }
}

async function runWorkflowById(
  workflowIdOrCode: string,
  inputs: Record<string, any> = {},
) {
  const workflow = await resolveWorkflow(workflowIdOrCode);
  if (
    workflow.status !== 'published' ||
    !WORKFLOW_TYPES.includes(
      workflow.workflow_type as (typeof WORKFLOW_TYPES)[number],
    )
  ) {
    throw new Error($t('form-design.attribute.buttonWorkflowTypeNotAllowed'));
  }
  return runWorkflowApi(workflow.id, inputs);
}

export { runDataSourceByCode, runWorkflowById };

export interface ScriptRequestConfig {
  params?: Record<string, any>;
  data?: any;
  headers?: Record<string, string>;
  skipErrorMessage?: boolean;
}

export type ScriptRequestClient = ReturnType<typeof createScriptRequestHelper>;

function mergeScriptRequestConfig(
  config?: ScriptRequestConfig,
): ScriptRequestConfig {
  return { ...(config || {}), skipErrorMessage: true };
}

async function executeScriptRequest<T>(promise: Promise<T>): Promise<T> {
  try {
    return await promise;
  } catch (error: any) {
    ElMessage.error(
      error?.message || $t('form-design.scriptRuntime.requestFailed'),
    );
    throw Object.assign(error instanceof Error ? error : new Error(String(error)), {
      __notified: true,
    });
  }
}

/** 注入脚本的受控 HTTP 客户端（基于 requestClient，自动携带鉴权） */
export function createScriptRequestHelper() {
  const get = async (url: string, config?: ScriptRequestConfig) => {
    const safeUrl = normalizeScriptRequestUrl(url);
    return executeScriptRequest(
      requestClient.get(safeUrl, mergeScriptRequestConfig(config)),
    );
  };

  const post = async (
    url: string,
    data?: any,
    config?: ScriptRequestConfig,
  ) => {
    const safeUrl = normalizeScriptRequestUrl(url);
    return executeScriptRequest(
      requestClient.post(safeUrl, data, mergeScriptRequestConfig(config)),
    );
  };

  const put = async (url: string, data?: any, config?: ScriptRequestConfig) => {
    const safeUrl = normalizeScriptRequestUrl(url);
    return executeScriptRequest(
      requestClient.put(safeUrl, data, mergeScriptRequestConfig(config)),
    );
  };

  const del = async (url: string, config?: ScriptRequestConfig) => {
    const safeUrl = normalizeScriptRequestUrl(url);
    return executeScriptRequest(
      requestClient.delete(safeUrl, mergeScriptRequestConfig(config)),
    );
  };

  const patch = async (
    url: string,
    data?: any,
    config?: ScriptRequestConfig,
  ) => {
    const safeUrl = normalizeScriptRequestUrl(url);
    return executeScriptRequest(
      requestClient.patch(safeUrl, data, mergeScriptRequestConfig(config)),
    );
  };

  return { get, post, put, delete: del, patch };
}

export function createDataSourceWorkflowScriptHelpers(
  context: ScriptRunnerContext = {},
) {
  const rootData = context.rootModel || context.model;

  const $runDataSource = async (
    code: string,
    params: Record<string, any> = {},
  ) => {
    try {
      return await runDataSourceByCode(code, params);
    } catch (error: any) {
      ElMessage.error(
        error?.message || $t('form-design.attribute.buttonDataSourceFailed'),
      );
      throw Object.assign(error instanceof Error ? error : new Error(String(error)), {
        __notified: true,
      });
    }
  };

  const $runWorkflow = async (
    workflowIdOrCode: string,
    inputs: Record<string, any> = {},
  ) => {
    let notified = false;
    try {
      const run = await runWorkflowById(workflowIdOrCode, inputs);
      if (run.status === 'failed') {
        const msg =
          run.error_message ||
          $t('form-design.attribute.buttonWorkflowFailed');
        ElMessage.error(msg);
        notified = true;
        throw new Error(msg);
      }
      return run;
    } catch (error: any) {
      if (!notified) {
        ElMessage.error(
          error?.message || $t('form-design.attribute.buttonWorkflowFailed'),
        );
      }
      throw Object.assign(error instanceof Error ? error : new Error(String(error)), {
        __notified: true,
      });
    }
  };

  return { $runDataSource, $runWorkflow, rootData };
}

export function createPrintTemplateHelper(context: ScriptRunnerContext = {}) {
  return async (
    options: {
      templateId?: string;
      templateIds?: string[];
      data?: Record<string, unknown>;
      params?: Record<string, unknown>;
      /** 是否从脚本上下文按参数名自动注入（默认 true） */
      autoParams?: boolean;
      autoResolve?: boolean;
    } = {},
  ) => {
    const { openPrintRuntime } = await import('#/composables/usePrintRuntime');
    const autoParams = options.autoParams !== false;
    const contextRecord = autoParams
      ? resolvePrintContextRecord(context)
      : undefined;
    const templateIds = [
      ...(options.templateId ? [options.templateId] : []),
      ...(options.templateIds || []),
    ].filter(Boolean);

    let params = options.params;
    if (autoParams && contextRecord && templateIds.length) {
      const { injectFormRecordIdForTemplates } = await import(
        '#/utils/print-form-dataset'
      );
      params = await injectFormRecordIdForTemplates(
        templateIds,
        params,
        contextRecord,
      );
    }

    const payload: {
      templateId?: string;
      templateIds?: string[];
      data?: Record<string, unknown>;
      params?: Record<string, unknown>;
      contextRecord?: Record<string, unknown>;
      autoResolve?: boolean;
    } = {
      templateId: options.templateId,
      templateIds: options.templateIds,
      params,
      contextRecord,
      autoResolve: options.autoResolve,
    };
    if (Object.prototype.hasOwnProperty.call(options, 'data')) {
      payload.data = options.data;
    }
    openPrintRuntime(payload);
  };
}

/** 向在线脚本上下文注入 $runDataSource / $runWorkflow / $request / $printTemplate */
export function appendScriptRunnerHelpers(
  argNames: string[],
  argValues: any[],
  context: ScriptRunnerContext = {},
) {
  const { $runDataSource, $runWorkflow } =
    createDataSourceWorkflowScriptHelpers(context);
  const $request = createScriptRequestHelper();
  const $printTemplate = createPrintTemplateHelper(context);
  const helperNames = [
    '$runDataSource',
    '$runWorkflow',
    '$request',
    '$printTemplate',
  ];
  const helperValues = [$runDataSource, $runWorkflow, $request, $printTemplate];
  const elMessageIndex = argNames.indexOf('ElMessage');
  if (elMessageIndex >= 0) {
    argNames.splice(elMessageIndex, 0, ...helperNames);
    argValues.splice(elMessageIndex, 0, ...helperValues);
    return;
  }
  argNames.push(...helperNames);
  argValues.push(...helperValues);
}
