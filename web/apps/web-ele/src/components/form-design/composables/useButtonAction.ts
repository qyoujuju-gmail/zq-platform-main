import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '../utils/scriptRuntimeHelpers';
import { executeFormScript } from '../utils/form-script-executor';
import {
  createButtonScriptHelpers,
  createFieldControlHelpers,
  createSafeProxy,
} from '../utils/form-script-helpers';
import {
  createDataSourceWorkflowScriptHelpers,
  runDataSourceByCode,
  runWorkflowById,
} from '#/utils/script-runner-helpers';
import { resolvePrintPresetParams } from '#/utils/print-param-schema';

export {
  createButtonScriptHelpers,
  createFieldControlHelpers,
} from '../utils/form-script-helpers';

export interface ButtonActionContext {
  model: any;
  rootModel?: any;
  formCode?: string;
  editId?: string;
  formItems?: any[] | null;
  onGenerateDocument?: (config: {
    actionAutoRefresh: boolean;
    actionTemplateIds?: string[];
  }) => void;
  setWorkflowLoading?: (loading: boolean) => void;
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

async function executeButtonScript(
  script: string,
  context: ButtonActionContext,
  options?: { $result?: any },
) {
  await executeFormScript(script, {
    model: context.model,
    rootModel: context.rootModel,
    formCode: context.formCode,
    editId: context.editId,
    formItems: context.formItems,
    $result: options?.$result,
  });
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

async function handlePrintTemplateClick(
  item: any,
  context: ButtonActionContext,
) {
  const templateIds = Array.isArray(item.props?.actionPrintTemplateIds)
    ? item.props.actionPrintTemplateIds.filter(Boolean)
    : [];
  if (templateIds.length === 0) {
    ElMessage.warning($t('form-design.attribute.buttonPrintTemplateNeedIds'));
    return;
  }
  // 未保存记录无法按主键 resolve 在线表单数据
  if (!context.editId) {
    ElMessage.warning($t('print-manager.runtime.needFormData'));
    return;
  }
  const { openPrintRuntime } = await import('#/composables/usePrintRuntime');
  // 子表行内按钮：model 为当前行，覆盖 rootModel；仅通过预设映射解析 params
  // 勿再传 contextRecord，避免行内通用字段同名污染打印数据源参数
  const contextRecord = {
    ...((context.rootModel || {}) as Record<string, unknown>),
    ...((context.model || {}) as Record<string, unknown>),
  };
  const presets = resolvePrintPresetParams(
    item.props?.actionPrintParams,
    contextRecord,
  );
  // 仅当所选模板含在线表单数据集时补注主键，避免污染数据源 :id
  const { injectFormRecordIdForTemplates } = await import(
    '#/utils/print-form-dataset'
  );
  const params = await injectFormRecordIdForTemplates(
    templateIds,
    presets,
    (context.rootModel || context.model) as Record<string, unknown>,
    { pkValue: context.editId },
  );
  openPrintRuntime({
    templateIds,
    params,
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
  } else if (actionType === 'printTemplate') {
    await handlePrintTemplateClick(item, context);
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

export { createDataSourceWorkflowScriptHelpers, createScriptRequestHelper } from '#/utils/script-runner-helpers';
