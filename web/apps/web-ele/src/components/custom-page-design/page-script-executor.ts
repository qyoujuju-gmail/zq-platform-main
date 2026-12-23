import type { FormScriptContext } from '#/components/form-design/utils/form-script-executor';
import {
  createButtonScriptHelpers,
  createFieldControlHelpers,
  createSafeProxy,
} from '#/components/form-design/utils/form-script-helpers';
import { buildCustomBlockContext } from '#/components/form-design/utils/form-script-executor';
import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '#/components/form-design/utils/scriptRuntimeHelpers';
import {
  createDataSourceWorkflowScriptHelpers,
  createPrintTemplateHelper,
  createScriptRequestHelper,
} from '#/utils/script-runner-helpers';
import { createScriptIconHelpers } from '#/components/form-design/utils/scriptIconHelpers';
import { appendFieldPropScriptParams } from '#/components/form-design/utils/formScriptFieldPropInjection';
import { createCustomBlockThemeHelpers } from '#/components/form-design/utils/customBlockTheme';

export interface CustomPageScriptContext extends Record<string, any> {
  model: Record<string, any>;
  rootModel: Record<string, any>;
  pageState: Record<string, any>;
  pageCode?: string;
  $page: Record<string, any>;
  $getPageState: (key?: string) => any;
  $setPageState: (key: string, value: unknown) => void;
  $container: HTMLElement | null;
  $refreshWidget?: (widgetId: string) => void;
  $result?: any;
}

export function buildCustomPageContext(
  context: FormScriptContext & {
    pageCode?: string;
    pageState: Record<string, any>;
    readonly?: boolean;
    previewMode?: boolean;
    $refreshWidget?: (widgetId: string) => void;
  },
): CustomPageScriptContext {
  const pageState = context.pageState || {};
  const base = buildCustomBlockContext({
    model: pageState,
    rootModel: pageState,
    formCode: context.pageCode,
    editId: context.editId,
    blockProps: {},
    readonly: context.readonly,
    previewMode: context.previewMode,
    $container: context.$container,
  });

  const $getPageState = (key?: string) => {
    if (key === undefined || key === null || key === '') return pageState;
    return pageState[key];
  };
  const $setPageState = (key: string, value: unknown) => {
    pageState[key] = value;
  };

  return {
    ...base,
    pageState,
    pageCode: context.pageCode,
    $page: pageState,
    $getPageState,
    $setPageState,
    $refreshWidget: context.$refreshWidget,
  };
}

export async function executeCustomPageScript(
  script: string,
  context: CustomPageScriptContext,
): Promise<any> {
  if (!script?.trim()) return undefined;

  const model = context.model;
  const { $runDataSource, $runWorkflow, rootData } =
    createDataSourceWorkflowScriptHelpers(context);
  const $request = createScriptRequestHelper();
  const $printTemplate = createPrintTemplateHelper({
    model: context.model || context.pageState,
    rootModel: context.rootModel || context.pageState,
  });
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
  const safePage = createSafeProxy(context.pageState || model);
  const $getPageState = context.$getPageState;
  const $setPageState = context.$setPageState;
  const $refreshWidget = context.$refreshWidget ?? (() => {});

  const argNames = [
    'model',
    '$root',
    '$page',
    '$getPageState',
    '$setPageState',
    '$refreshWidget',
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
    safePage,
    $getPageState,
    $setPageState,
    $refreshWidget,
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
