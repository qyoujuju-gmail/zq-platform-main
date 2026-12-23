import type { FormLifecycleActionConfig } from '#/components/form-design/store/formDesignStore';

import {
  executeActionHook,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
} from '#/utils/action-hook-executor';
import { appendScriptRunnerHelpers } from '#/utils/script-runner-helpers';

export interface CustomButtonActionContext {
  button: {
    id: string;
    name: string;
    actionType: string;
    actionConfig: FormLifecycleActionConfig;
  };
  row?: Record<string, any>;
  selectedRows?: Record<string, any>[];
  selectedIds?: Array<number | string>;
  formCode: string;
  onSuccess?: () => void;
}

function buildCustomButtonScriptContext(
  context: CustomButtonActionContext,
  includeResult = false,
) {
  const selectedRows = context.selectedRows || [];
  const row = context.row || selectedRows[0] || {};
  const selectedIds =
    context.selectedIds ??
    selectedRows
      .map((item) => item?.id)
      .filter((id) => id !== undefined && id !== null);
  const $getRowField = (name: string) => row[name];

  const argNames = [
    'row',
    'selectedRows',
    'selectedIds',
    '$button',
    '$getRowField',
    ...(includeResult ? ['$result'] : []),
    '$error',
    '$response',
    'ElMessage',
    'ElMessageBox',
  ];
  const argValues: any[] = [
    row,
    selectedRows,
    selectedIds,
    context.button.name || context.button.id,
    $getRowField,
    ...(includeResult ? [undefined] : []),
    undefined,
    undefined,
    scriptRuntimeElMessage,
    scriptRuntimeElMessageBox,
  ];

  appendScriptRunnerHelpers(argNames, argValues, { row });

  return { argNames, argValues };
}

export async function executeCustomButtonAction(
  context: CustomButtonActionContext,
): Promise<void> {
  const { button, row, selectedRows, selectedIds, formCode, onSuccess } = context;
  const actionType = button.actionType as
    | 'dataSource'
    | 'message'
    | 'redirect'
    | 'script'
    | 'workflow';

  const rows = selectedRows || (row ? [row] : []);
  const variableData = row || rows[0] || {};
  // 优先使用调用方传入的业务主键 selectedIds（FormDataList 已用 getRowPk）
  const variableId = selectedIds?.length
    ? selectedIds.map(String).join(',')
    : row?.id !== undefined && row?.id !== null && row?.id !== ''
      ? String(row.id)
      : undefined;
  const scriptContext = buildCustomButtonScriptContext(context);
  const callbackScriptContext = buildCustomButtonScriptContext(context, true);

  await executeActionHook({
    actionType,
    actionConfig: button.actionConfig || {},
    variableData,
    variableId,
    scriptContext,
    callbackScriptContext,
    workflowInputs: button.actionConfig?.workflowInputs,
    workflowFixedInputs: {
      form_code: formCode,
      ...(variableId ? { form_data_id: variableId } : {}),
    },
    redirectBlocks: false,
    isBlocking: false,
  });

  if (!onSuccess) {
    return;
  }

  if (actionType === 'dataSource') {
    onSuccess();
    return;
  }

  if (actionType === 'workflow' && !button.actionConfig?.async) {
    onSuccess();
  }
}
