import type {
  FormLifecycleHook,
  FormLifecycleMode,
} from '#/components/form-design/store/formDesignStore';

import { ElMessage } from 'element-plus';

import {
  executeActionHook,
  replaceActionVariables,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
} from '#/utils/action-hook-executor';
import { appendScriptRunnerHelpers } from '#/utils/script-runner-helpers';
import {
  createButtonScriptHelpers,
  createFieldControlHelpers,
} from '#/components/form-design/utils/form-script-helpers';
import { appendFieldPropScriptParams } from '#/components/form-design/utils/formScriptFieldPropInjection';

export { replaceActionVariables as replaceLifecycleVariables };

export interface FormLifecycleContext {
  formCode: string;
  formData: Record<string, any>;
  editId?: string;
  routeQuery?: Record<string, any>;
  savedId?: string;
  error?: any;
  payload?: { main: Record<string, any>; sub_tables?: Record<string, any> };
  response?: any;
  formItems?: any[] | null;
}

export interface FormLifecycleResult {
  blocked: boolean;
}

export interface FormLoadPipelineOptions {
  hooks?: FormLifecycleHook[];
  mode: FormLifecycleMode;
  formCode: string;
  formData: Record<string, any>;
  editId?: string;
  routeQuery?: Record<string, any>;
  initForm: () => void;
  applyDefaults?: () => void;
  fetchDetail?: () => Promise<void>;
  onBlocked: () => void;
  formItems?: any[] | null;
}

const BLOCKING_EVENTS = new Set<FormLifecycleHook['event']>([
  'beforeLoad',
  'beforeSubmit',
]);

function isBlockingEvent(event: FormLifecycleHook['event']) {
  return BLOCKING_EVENTS.has(event);
}

function appendLoadScriptArgs(
  hook: FormLifecycleHook,
  context: FormLifecycleContext,
  argNames: string[],
  argValues: any[],
) {
  if (hook.event === 'beforeLoad' || hook.event === 'afterLoadSuccess') {
    argNames.push('$editId', '$query');
    argValues.push(context.editId, context.routeQuery || {});
  }
  if (hook.event === 'afterLoadSuccess') {
    argNames.push('$savedId');
    argValues.push(context.savedId || context.editId);
  }
  if (hook.event === 'afterLoadFail' || hook.event === 'afterSubmitFail') {
    argNames.push('$error');
    argValues.push(context.error);
  }
  if (hook.event === 'afterSubmitSuccess') {
    argNames.push('$savedId', '$response');
    argValues.push(context.savedId, context.response);
  }
}

function buildLifecycleScriptContext(
  hook: FormLifecycleHook,
  context: FormLifecycleContext,
  mode: FormLifecycleMode,
  includeResult = false,
) {
  const rootData = context.formData;
  const helpers = createButtonScriptHelpers(rootData, {
    formItems: context.formItems,
  });
  const fieldCtrl = createFieldControlHelpers(rootData, {
    formItems: context.formItems,
  });
  const argNames = [
    'model',
    '$root',
    ...(includeResult ? ['$result'] : []),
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
    '$show',
    '$hide',
    '$disable',
    '$enable',
  ];
  const argValues: any[] = [
    rootData,
    rootData,
    ...(includeResult ? [undefined] : []),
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
    fieldCtrl.$show,
    fieldCtrl.$hide,
    fieldCtrl.$disable,
    fieldCtrl.$enable,
  ];
  appendFieldPropScriptParams(argNames, argValues, fieldCtrl);

  argNames.push('ElMessage', 'ElMessageBox');
  argValues.push(scriptRuntimeElMessage, scriptRuntimeElMessageBox);
  appendScriptRunnerHelpers(argNames, argValues, {
    model: rootData,
    rootModel: rootData,
  });
  appendLoadScriptArgs(hook, context, argNames, argValues);

  return { argNames, argValues };
}

async function executeSingleHook(
  hook: FormLifecycleHook,
  context: FormLifecycleContext,
  mode: FormLifecycleMode,
): Promise<{ blocked: boolean }> {
  const rootData = context.formData;
  const savedId = context.savedId || context.editId;
  const scriptContext = buildLifecycleScriptContext(hook, context, mode);
  const callbackScriptContext = buildLifecycleScriptContext(
    hook,
    context,
    mode,
    true,
  );

  return executeActionHook({
    actionType: hook.actionType,
    actionConfig: hook.actionConfig,
    variableData: rootData,
    variableId: savedId,
    scriptContext,
    callbackScriptContext,
    workflowInputs: hook.actionConfig.workflowInputs,
    workflowFixedInputs: {
      form_code: context.formCode,
      ...(savedId ? { form_data_id: savedId } : {}),
    },
    redirectBlocks: hook.event === 'beforeLoad',
    isBlocking: isBlockingEvent(hook.event),
  });
}

function getActiveHooks(
  hooks: FormLifecycleHook[] | undefined,
  event: FormLifecycleHook['event'],
  mode: FormLifecycleMode,
): FormLifecycleHook[] {
  return (hooks || [])
    .filter(
      (hook) =>
        hook.enabled &&
        hook.event === event &&
        Array.isArray(hook.modes) &&
        hook.modes.includes(mode),
    )
    .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0));
}

function getBlockErrorMessage(event: FormLifecycleHook['event']) {
  if (event === 'beforeLoad') {
    return '表单加载被阻止';
  }
  return '提交前校验未通过';
}

export async function executeFormLifecycleHooks(
  hooks: FormLifecycleHook[] | undefined,
  event: FormLifecycleHook['event'],
  mode: FormLifecycleMode,
  context: FormLifecycleContext,
): Promise<FormLifecycleResult> {
  const activeHooks = getActiveHooks(hooks, event, mode);

  for (const hook of activeHooks) {
    try {
      const result = await executeSingleHook(hook, context, mode);
      if (result.blocked) {
        return { blocked: true };
      }
    } catch (error) {
      console.warn(`[FormLifecycleHook] ${hook.id} failed:`, error);
      if (isBlockingEvent(hook.event) && hook.blockOnError) {
        if (!(error as { __notified?: boolean })?.__notified) {
          ElMessage.error(
            error instanceof Error
              ? error.message
              : getBlockErrorMessage(hook.event),
          );
        }
        return { blocked: true };
      }
    }
  }

  return { blocked: false };
}

export async function runFormLoadPipeline(
  opts: FormLoadPipelineOptions,
): Promise<{ loaded: boolean }> {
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
  } = opts;

  const baseContext: FormLifecycleContext = {
    formCode,
    formData,
    editId,
    routeQuery,
    formItems: opts.formItems,
  };

  const beforeResult = await executeFormLifecycleHooks(
    hooks,
    'beforeLoad',
    mode,
    baseContext,
  );
  if (beforeResult.blocked) {
    onBlocked();
    return { loaded: false };
  }

  const preservedFieldStates =
    formData.__fieldStates__ && typeof formData.__fieldStates__ === 'object'
      ? JSON.parse(JSON.stringify(formData.__fieldStates__))
      : undefined;

  initForm();
  applyDefaults?.();

  if (preservedFieldStates && Object.keys(preservedFieldStates).length) {
    formData.__fieldStates__ = {
      ...(formData.__fieldStates__ || {}),
      ...preservedFieldStates,
    };
  }

  if (fetchDetail) {
    try {
      await fetchDetail();
    } catch (error) {
      await executeFormLifecycleHooks(hooks, 'afterLoadFail', mode, {
        ...baseContext,
        error,
      });
      throw error;
    }
  }

  await executeFormLifecycleHooks(hooks, 'afterLoadSuccess', mode, {
    ...baseContext,
    savedId: editId,
  });

  return { loaded: true };
}
