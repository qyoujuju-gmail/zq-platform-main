import type {
  ListButtonContext,
  ListButtonEvent,
  ListButtonHook,
  ListButtonHookResult,
  ListButtonKey,
} from '#/views/online-dev/form-manager/types/list-button-hook';

import { ElMessage } from 'element-plus';

import {
  executeActionHook,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
} from '#/utils/action-hook-executor';
import { appendScriptRunnerHelpers } from '#/utils/script-runner-helpers';

const BLOCKING_EVENTS = new Set<ListButtonEvent>(['beforeClick']);

function isBlockingEvent(event: ListButtonEvent) {
  return BLOCKING_EVENTS.has(event);
}

function getVariableData(context: ListButtonContext): Record<string, any> {
  if (context.row) {
    return context.row;
  }
  if (context.selectedRows?.length) {
    return context.selectedRows[0]!;
  }
  return {};
}

function getVariableId(context: ListButtonContext): string | undefined {
  // 列表运行态已按业务主键填好 selectedIds，优先使用
  if (context.selectedIds?.length) {
    return context.selectedIds.map(String).join(',');
  }
  if (context.row) {
    const row = context.row as Record<string, any>;
    if (row.id !== undefined && row.id !== null && row.id !== '') {
      return String(row.id);
    }
  }
  return undefined;
}

function buildListButtonScriptContext(
  hook: ListButtonHook,
  context: ListButtonContext,
  includeResult = false,
) {
  const selectedRows = context.selectedRows || [];
  // 与自定义按钮一致：无当前行时回退到选中首行，便于 $printTemplate 自动注入
  const row = context.row || selectedRows[0] || {};
  const selectedIds =
    context.selectedIds ||
    selectedRows
      .map((r) => (r as any)?.id)
      .filter((id) => id !== undefined && id !== null);

  const $getRowField = (name: string) => row[name];

  const argNames = [
    'row',
    'selectedRows',
    'selectedIds',
    '$button',
    '$event',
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
    context.button,
    hook.event,
    $getRowField,
    ...(includeResult ? [undefined] : []),
    context.error,
    context.response,
    scriptRuntimeElMessage,
    scriptRuntimeElMessageBox,
  ];

  appendScriptRunnerHelpers(argNames, argValues, { row });

  return { argNames, argValues };
}

async function executeSingleHook(
  hook: ListButtonHook,
  context: ListButtonContext,
): Promise<{ blocked: boolean }> {
  const variableData = getVariableData(context);
  const variableId = getVariableId(context);
  const scriptContext = buildListButtonScriptContext(hook, context);
  const callbackScriptContext = buildListButtonScriptContext(hook, context, true);

  return executeActionHook({
    actionType: hook.actionType,
    actionConfig: hook.actionConfig,
    variableData,
    variableId,
    scriptContext,
    callbackScriptContext,
    workflowInputs: hook.actionConfig.workflowInputs,
    workflowFixedInputs: {
      form_code: context.formCode,
      ...(variableId ? { form_data_id: variableId } : {}),
    },
    redirectBlocks: hook.event === 'beforeClick',
    isBlocking: isBlockingEvent(hook.event),
  });
}

function getActiveHooks(
  hooks: ListButtonHook[] | undefined,
  event: ListButtonEvent,
  button: ListButtonKey,
): ListButtonHook[] {
  return (hooks || [])
    .filter(
      (hook) =>
        hook.enabled && hook.event === event && hook.button === button,
    )
    .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0));
}

function getBlockErrorMessage() {
  return '操作被阻止';
}

export async function executeListButtonHooks(
  hooks: ListButtonHook[] | undefined,
  event: ListButtonEvent,
  button: ListButtonKey,
  context: ListButtonContext,
): Promise<ListButtonHookResult> {
  const activeHooks = getActiveHooks(hooks, event, button);

  for (const hook of activeHooks) {
    try {
      const result = await executeSingleHook(hook, context);
      if (result.blocked) {
        return { blocked: true };
      }
    } catch (error) {
      console.warn(`[ListButtonHook] ${hook.id} failed:`, error);
      if (isBlockingEvent(hook.event) && hook.blockOnError) {
        if (!(error as { __notified?: boolean })?.__notified) {
          ElMessage.error(
            error instanceof Error ? error.message : getBlockErrorMessage(),
          );
        }
        return { blocked: true };
      }
    }
  }

  return { blocked: false };
}

export interface RunListButtonActionOptions {
  hooks: ListButtonHook[] | undefined;
  button: ListButtonKey;
  context: Omit<ListButtonContext, 'button'>;
  action: () => Promise<void> | void;
}

function isUserCancelError(error: unknown) {
  if (error === 'cancel' || error === 'close') {
    return true;
  }
  if (error instanceof Error) {
    return error.message === 'cancel' || error.message === 'close';
  }
  return false;
}

export { isUserCancelError };

export async function runListButtonAction(
  opts: RunListButtonActionOptions,
): Promise<boolean> {
  const { hooks, button, action } = opts;
  const baseContext: ListButtonContext = { ...opts.context, button };

  const beforeResult = await executeListButtonHooks(
    hooks,
    'beforeClick',
    button,
    baseContext,
  );
  if (beforeResult.blocked) {
    return false;
  }

  try {
    await action();
  } catch (error) {
    if (!isUserCancelError(error)) {
      await executeListButtonHooks(hooks, 'afterClickFail', button, {
        ...baseContext,
        error,
      });
    }
    throw error;
  }

  try {
    await executeListButtonHooks(
      hooks,
      'afterClickSuccess',
      button,
      baseContext,
    );
  } catch (error) {
    console.warn('[ListButtonHook] afterClickSuccess failed:', error);
    throw error;
  }

  return true;
}
