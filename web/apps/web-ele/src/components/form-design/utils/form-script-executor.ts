import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from './scriptRuntimeHelpers';
import {
  createButtonScriptHelpers,
  createFieldControlHelpers,
  createSafeProxy,
} from './form-script-helpers';
import {
  createDataSourceWorkflowScriptHelpers,
  createPrintTemplateHelper,
  createScriptRequestHelper,
} from '#/utils/script-runner-helpers';
import { createScriptIconHelpers } from './scriptIconHelpers';
import { createCustomBlockThemeHelpers } from './customBlockTheme';
import { appendFieldPropScriptParams } from './formScriptFieldPropInjection';

export {
  createButtonScriptHelpers,
  createFieldControlHelpers,
  createSafeProxy,
} from './form-script-helpers';

export interface FormScriptContext {
  model: Record<string, any>;
  rootModel?: Record<string, any>;
  formCode?: string;
  editId?: string;
  formItems?: any[] | null;
  $container?: HTMLElement | null;
  $result?: any;
}

export async function executeFormScript(
  script: string,
  context: FormScriptContext,
): Promise<any> {
  if (!script?.trim()) return undefined;

  const model = context.model;
  const { $runDataSource, $runWorkflow, rootData } =
    createDataSourceWorkflowScriptHelpers(context);
  const $request = createScriptRequestHelper();
  const $printTemplate = createPrintTemplateHelper(context);
  const { $renderIcon } = createScriptIconHelpers();
  const themeHelpers = createCustomBlockThemeHelpers();
  const helpers = createButtonScriptHelpers(rootData, {
    formItems: context.formItems,
  });
  const fieldCtrl = createFieldControlHelpers(rootData, {
    formItems: context.formItems,
  });
  const safeModel = createSafeProxy(model);
  const safeRoot = createSafeProxy(rootData);

  const argNames = [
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
  ];
  const argValues: any[] = [
    safeModel,
    safeRoot,
    context.$result,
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
  argNames.push(
    '$runDataSource',
    '$runWorkflow',
    '$request',
    '$printTemplate',
    '$container',
    '$renderIcon',
    '$isDark',
    '$getColorScheme',
    '$onThemeChange',
    'ElMessage',
    'ElMessageBox',
  );
  argValues.push(
    $runDataSource,
    $runWorkflow,
    $request,
    $printTemplate,
    context.$container ?? null,
    $renderIcon,
    themeHelpers.$isDark,
    themeHelpers.$getColorScheme,
    themeHelpers.$onThemeChange,
    scriptRuntimeElMessage,
    scriptRuntimeElMessageBox,
  );

  const fn = new Function(...argNames, wrapScriptBodyAsAsync(script));

  return resolveScriptResult(fn(...argValues));
}

export function buildCustomBlockContext(
  context: FormScriptContext & {
    blockProps?: Record<string, any>;
    readonly?: boolean;
    previewMode?: boolean;
  },
) {
  const rootData = context.rootModel || context.model;
  const { $runDataSource, $runWorkflow } =
    createDataSourceWorkflowScriptHelpers(context);
  const $request = createScriptRequestHelper();
  const $printTemplate = createPrintTemplateHelper(context);
  const { $renderIcon } = createScriptIconHelpers();
  const themeHelpers = createCustomBlockThemeHelpers();
  const helpers = createButtonScriptHelpers(rootData, {
    formItems: context.formItems,
  });
  const fieldCtrl = createFieldControlHelpers(rootData, {
    formItems: context.formItems,
  });

  return {
    model: context.model,
    blockProps: context.blockProps || {},
    readonly: !!context.readonly,
    previewMode: context.previewMode,
    formCode: context.formCode,
    editId: context.editId,
    $root: rootData,
    ...helpers,
    ...fieldCtrl,
    $runDataSource,
    $runWorkflow,
    $request,
    $printTemplate,
    $renderIcon,
    ...themeHelpers,
    ElMessage: scriptRuntimeElMessage,
    ElMessageBox: scriptRuntimeElMessageBox,
    $container: context.$container ?? null,
  };
}
