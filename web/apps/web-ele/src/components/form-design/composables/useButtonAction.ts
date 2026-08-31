import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  getWorkflowDetailApi,
  runWorkflowApi,
} from '#/api/ai-platform/ai-platform';
import { requestClient } from '#/api/request';

import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '../utils/scriptRuntimeHelpers';

const FIELD_STATES_KEY = '__fieldStates__';

export interface ButtonActionContext {
  model: any;
  rootModel?: any;
  formCode?: string;
  editId?: string;
  onGenerateDocument?: (config: {
    actionAutoRefresh: boolean;
    actionTemplateIds?: string[];
  }) => void;
  setWorkflowLoading?: (loading: boolean) => void;
}

function getFieldStates(root: any) {
  if (!root[FIELD_STATES_KEY]) {
    root[FIELD_STATES_KEY] = {};
  }
  return root[FIELD_STATES_KEY];
}

export function createFieldControlHelpers(root: any) {
  const states = getFieldStates(root);

  const $show = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].hidden = false;
  };
  const $hide = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].hidden = true;
  };
  const $disable = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].disabled = true;
  };
  const $enable = (field: string) => {
    if (!states[field]) states[field] = {};
    states[field].disabled = false;
  };

  return { $show, $hide, $disable, $enable };
}

export function createButtonScriptHelpers(rootData: any) {
  const $setValue = (field: string, value: any) => {
    if (field.includes('.')) {
      const parts = field.split('.');
      const table = parts[0] as string;
      const subField = parts[1] as string;
      if (Array.isArray(rootData[table])) {
        rootData[table].forEach((row: any) => {
          row[subField] = value;
        });
      }
    } else {
      rootData[field] = value;
    }
  };

  const $setValues = (obj: Record<string, any>) => {
    for (const [field, value] of Object.entries(obj)) {
      $setValue(field, value);
    }
  };

  const $getValue = (field: string) => {
    if (field.includes('.')) {
      const parts = field.split('.');
      const table = parts[0] as string;
      const subField = parts[1] as string;
      if (Array.isArray(rootData[table])) {
        return rootData[table].map((row: any) => row[subField]);
      }
      return undefined;
    }
    return rootData[field];
  };

  const $getSubTable = (field: string) => rootData[field] || [];

  const $setSubTable = (field: string, rows: any[]) => {
    rootData[field] = rows;
  };

  const $addRow = (field: string, row: any) => {
    if (!Array.isArray(rootData[field])) {
      rootData[field] = [];
    }
    rootData[field].push({ _id: `${Date.now()}_${Math.random()}`, ...row });
  };

  const $removeRow = (field: string, index: number) => {
    if (Array.isArray(rootData[field])) {
      rootData[field].splice(index, 1);
    }
  };

  const $updateRow = (field: string, index: number, data: any) => {
    if (Array.isArray(rootData[field]) && rootData[field][index]) {
      Object.assign(rootData[field][index], data);
    }
  };

  const $clearSubTable = (field: string) => {
    rootData[field] = [];
  };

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
  };
}

function createSafeProxy(obj: any) {
  if (!obj || typeof obj !== 'object') return obj;
  return new Proxy(obj, {
    get(target, prop) {
      if (typeof prop === 'symbol') return target[prop];
      const val = target[prop];
      if (val === null) return '';
      return val;
    },
  });
}

export function evaluateWorkflowInputScript(
  script: string,
  rootData: any,
  model: any,
): any {
  if (!script?.trim()) return '';

  try {
    const safeModel = createSafeProxy(model);
    const safeRoot = createSafeProxy(rootData);
    const helpers = createButtonScriptHelpers(rootData);
    let scriptBody = script.trim();
    const hasReturn =
      scriptBody.includes('return ') || scriptBody.includes('return;');
    const hasStatement = /\b(if|for|while|switch|try|const|let|var)\b/.test(
      scriptBody,
    );
    if (!hasReturn && !hasStatement) {
      scriptBody = `return (${scriptBody})`;
    }
    const fn = new Function(
      'model',
      '$root',
      '$getValue',
      'ElMessage',
      scriptBody,
    );
    return fn(safeModel, safeRoot, helpers.$getValue, scriptRuntimeElMessage);
  } catch (error) {
    console.warn('Workflow input script error:', error);
    return '';
  }
}

function buildDataSourceParams(
  paramDefs: any[],
  rootData: any,
): Record<string, any> {
  const params: Record<string, any> = {};
  for (const p of paramDefs) {
    if (p.valueSource === 'fixed') {
      params[p.name] = p.fixedValue ?? p.default ?? '';
    } else if (p.valueSource === 'field' && p.sourceField) {
      params[p.name] = rootData[p.sourceField] ?? '';
    }
  }
  return params;
}

async function runDataSourceByCode(
  code: string,
  params: Record<string, any> = {},
): Promise<any> {
  return requestClient.get(`/api/core/data-source/execute/${code}`, { params });
}

async function runWorkflowById(
  workflowId: string,
  inputs: Record<string, any> = {},
) {
  const workflow = await getWorkflowDetailApi(workflowId);
  if (
    workflow.status !== 'published' ||
    !['data_process', 'automation'].includes(workflow.workflow_type)
  ) {
    throw new Error($t('form-design.attribute.buttonWorkflowTypeNotAllowed'));
  }
  return runWorkflowApi(workflowId, inputs);
}

export function createDataSourceWorkflowScriptHelpers(context: ButtonActionContext) {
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
      throw error;
    }
  };

  const $runWorkflow = async (
    workflowId: string,
    inputs: Record<string, any> = {},
  ) => {
    let notified = false;
    try {
      const run = await runWorkflowById(workflowId, inputs);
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
      throw error;
    }
  };

  return { $runDataSource, $runWorkflow, rootData };
}

async function executeButtonScript(
  script: string,
  context: ButtonActionContext,
  options?: { $result?: any },
) {
  const model = context.model;
  const { $runDataSource, $runWorkflow, rootData } =
    createDataSourceWorkflowScriptHelpers(context);
  const helpers = createButtonScriptHelpers(rootData);
  const fieldCtrl = createFieldControlHelpers(rootData);
  const fn = new Function(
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
    wrapScriptBodyAsAsync(script),
  );
  await resolveScriptResult(
    fn(
      model,
      rootData,
      options?.$result,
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
    ),
  );
}

async function executeButtonDataSource(item: any, context: ButtonActionContext) {
  const rootData = context.rootModel || context.model;
  const dsCode = item.props.actionDataSourceCode;
  const dsParams = item.props.actionDataSourceParams || [];
  const params = buildDataSourceParams(dsParams, rootData);

  try {
    const $result = await runDataSourceByCode(dsCode, params);

    if (item.props.actionScript) {
      await executeButtonScript(item.props.actionScript, context, { $result });
    }
  } catch (error: any) {
    console.warn(`Button data source error for ${item.field}:`, error);
    ElMessage.error(
      error?.message || $t('form-design.attribute.buttonDataSourceFailed'),
    );
  }
}

async function executeButtonWorkflow(item: any, context: ButtonActionContext) {
  const workflowId = item.props?.actionWorkflowId;
  if (!workflowId) {
    ElMessage.warning($t('form-design.attribute.buttonWorkflowNotSelected'));
    return;
  }

  const rootData = context.rootModel || context.model;
  const inputs: Record<string, any> = {};
  const mappings = item.props?.actionWorkflowInputs || [];

  for (const mapping of mappings) {
    if (mapping.valueSource === 'field' && mapping.sourceField) {
      inputs[mapping.name] = rootData[mapping.sourceField] ?? '';
    } else if (mapping.valueSource === 'script' && mapping.scriptValue) {
      inputs[mapping.name] = evaluateWorkflowInputScript(
        mapping.scriptValue,
        rootData,
        context.model,
      );
    } else {
      inputs[mapping.name] = mapping.fixedValue ?? mapping.default ?? '';
    }
  }

  try {
    context.setWorkflowLoading?.(true);
    const run = await runWorkflowById(workflowId, inputs);
    if (run.status === 'failed') {
      ElMessage.error(
        run.error_message || $t('form-design.attribute.buttonWorkflowFailed'),
      );
      return;
    }
    ElMessage.success($t('form-design.attribute.buttonWorkflowSuccess'));
  } catch (error: any) {
    const msg =
      error?.message || $t('form-design.attribute.buttonWorkflowFailed');
    if (msg === $t('form-design.attribute.buttonWorkflowTypeNotAllowed')) {
      ElMessage.warning(msg);
    } else {
      ElMessage.error(msg);
    }
  } finally {
    context.setWorkflowLoading?.(false);
  }
}

function handleGenerateDocumentClick(item: any, context: ButtonActionContext) {
  if (!context.formCode) {
    ElMessage.warning(
      $t('form-design.attribute.buttonGenerateDocumentNoFormCode'),
    );
    return;
  }
  if (!context.editId) {
    ElMessage.warning(
      $t('form-design.attribute.buttonGenerateDocumentNeedSave'),
    );
    return;
  }
  const templateIds = item.props?.actionTemplateIds;
  context.onGenerateDocument?.({
    actionTemplateIds:
      Array.isArray(templateIds) && templateIds.length > 0
        ? templateIds
        : undefined,
    actionAutoRefresh: item.props?.actionAutoRefresh !== false,
  });
}

/** 执行按钮或下拉菜单项的 action */
export async function executeButtonAction(
  item: any,
  context: ButtonActionContext,
) {
  const actionType = item.props?.actionType;
  if (actionType === 'url' && item.props?.actionUrl) {
    window.open(item.props.actionUrl, '_blank');
  } else if (actionType === 'script' && item.props?.actionScript) {
    try {
      await executeButtonScript(item.props.actionScript, context);
    } catch (error) {
      console.warn(`Button script error for ${item.field}:`, error);
    }
  } else if (actionType === 'dataSource' && item.props?.actionDataSourceCode) {
    await executeButtonDataSource(item, context);
  } else if (actionType === 'generateDocument') {
    handleGenerateDocumentClick(item, context);
  } else if (actionType === 'workflow') {
    await executeButtonWorkflow(item, context);
  }
}

/** PreviewItem 内使用的 workflow loading 状态管理 */
export function useButtonWorkflowLoading() {
  const buttonWorkflowLoading = ref(false);
  const dropdownWorkflowLoadingIds = ref<Set<string>>(new Set());

  function setWorkflowLoading(loading: boolean, menuItemId?: string) {
    if (menuItemId) {
      const next = new Set(dropdownWorkflowLoadingIds.value);
      if (loading) {
        next.add(menuItemId);
      } else {
        next.delete(menuItemId);
      }
      dropdownWorkflowLoadingIds.value = next;
      return;
    }
    buttonWorkflowLoading.value = loading;
  }

  function isDropdownMenuItemLoading(menuItemId: string) {
    return dropdownWorkflowLoadingIds.value.has(menuItemId);
  }

  return {
    buttonWorkflowLoading,
    isDropdownMenuItemLoading,
    setWorkflowLoading,
  };
}
