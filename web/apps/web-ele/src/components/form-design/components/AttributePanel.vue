<script setup lang="ts">
import { ZqCollapsePanel, ZqTabs } from '@zq/ui';
import type {
  DataSourceParamConfig,
  DataSourceType,
  FormDataFilter,
  OcrSchemaField,
} from '../store/formDesignStore';

import type {
  DataSource,
  DataSourceSimple,
  ParamDefinition,
} from '#/api/core/data-source';
import type { Dict } from '#/api/core/dict';
import type { PublishedFormSimple } from '#/api/online-dev/form-manager';
import type { FormViewItem } from '#/views/online-dev/form-manager/views/types';
import type { DocumentTemplateListItem } from '#/api/online-dev/document-generator';

import {
  canConfigureReverseAutoFill,
  createDefaultReverseAutoFillConfig,
  getReverseAutoFillConfig,
  hasReverseAutoFillEnabled,
} from '#/utils/reverse-auto-fill';

import type { ScriptDependencySelectorSection } from '../utils/collectFormScriptFields';
import {
  buildScriptDependencySelectorSections,
  collectAllFormFieldsForCustomBlock,
  collectScriptDialogFormFields,
  collectSimpleFormScriptFields,
  findParentSubTableItemForTarget,
  findParentSubTableChildrenForTarget,
  getScriptDepsForSection,
  mergeScriptDepsForSection,
  pruneScriptDeps,
} from '../utils/collectFormScriptFields';
import { buildAIFormTableConfigsFromDataSource } from '../utils/buildAIFormTableConfigs';
import { createNestedChildTableConfig } from '../utils/nestedChildTables';
import { isRiskyAutoFillColumn } from '../utils/subTableHelpers';
import {
  applyFieldMappingOptions,
  buildDesignTimeDataSourceParams,
  extractListRows,
  inferFieldOptionsFromRows,
  mergeTableSelectorFieldOptions,
  resolveTableSelectorLabelField,
  resolveTableSelectorValueField,
  type TableSelectorFieldOption,
} from '../utils/table-selector-field-probe';

import { computed, nextTick, ref, watch } from 'vue';

import { CircleHelp } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  Close,
  Delete,
  Edit,
  Rank,
} from '@element-plus/icons-vue';
import {
  ElButton,
  ElCascader,
  ElCheckbox,
  ElCheckboxGroup,
  ElColorPicker,
  ElDatePicker,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElRadio,
  ElRadioButton,
  ElRadioGroup,
  ElRate,
  ElScrollbar,
  ElSelect,
  ElSlider,
  ElSwitch,
  ElTag,
  ElTimePicker,
  ElTooltip,
  ElTreeSelect,
} from 'element-plus';
import { storeToRefs } from 'pinia';
import draggable from 'vuedraggable';

import {
  executeDataSourceGetApi,
  getAllDataSourceApi,
  getDataSourceByCodeApi,
} from '#/api/core/data-source';
import { getAllDictApi, getDictItemByCodeApi } from '#/api/core/dict';
import {
  getWorkflowDetailApi,
  getWorkflowListApi,
  type WorkflowListItem,
} from '#/api/ai-platform/ai-platform';
import { getFormByCodeApi, getPublishedFormsSimpleApi } from '#/api/online-dev/form-manager';
import {
  formatFormSelectorListViewOptionLabel,
  getListViews,
  normalizeViewsConfig,
  resolveDefaultFormSelectorViewId,
} from '#/views/online-dev/form-manager/views/views-config';
import { uploadFile } from '#/api/core/file';
import { getTemplatesByFormCodeApi } from '#/api/online-dev/document-generator';
import {
  getPrintTemplateListApi,
  type PrintTemplateListItem,
} from '#/api/online-dev/print-manager';
import PrintParamPresetForm from '#/components/print-runtime/PrintParamPresetForm.vue';
import { usePrintButtonParamSchema } from '#/composables/usePrintButtonParamSchema';
import {
  syncPrintPresetMappings,
} from '#/utils/print-param-schema';
import { requestClient } from '#/api/request';
import { useAppContextStore } from '#/store/app-context';
import { SchemaConfigDialog } from '#/components/schema-config-dialog';

import { CodeEditor } from '../../zq-form/code-editor';
import { supportedLanguages } from '../../zq-form/code-editor/languages';
import { JsonVisualEditor } from '../../zq-form/json-visual-editor';
import { DeptSelector } from '../../zq-form/dept-selector';
import { FormSelector } from '../../zq-form/form-selector';
import { FILE_ACCEPT_PRESET_OPTIONS } from '../../zq-form/shared/fileAcceptPresets';
import { normalizeAcceptList } from '../../zq-form/shared/normalizeAcceptList';
import { TableSelector } from '../../zq-form/table-selector';
import { ZqIconPicker } from '#/components/zq-form/zq-icon-picker';


import { useFormDesignStore } from '../store/formDesignStore';
import {
  useFormDesignActiveId,
  useFormDesignConf,
} from '../composables/formDesignContext';
import CodeCompositionDialog from './CodeCompositionDialog.vue';
import CodeReservedNumberDialog from './CodeReservedNumberDialog.vue';
import { collectFormFieldsFromItems } from '../utils/codeCompositionHelpers';
import {
  DEFAULT_V2_SEGMENTS,
  migrateLegacyToSegments,
} from '#/components/zq-form/code-generator/types';
import { createDefaultDropdownMenuItem } from '../composables/buttonActionDefaults';
import {
  collectDeptSelectorFields,
  type SelectionScopeConfig,
  type SelectionScopeType,
} from '../utils/selectionScope';
import ButtonScriptEditorDialog from './ButtonScriptEditorDialog.vue';
import CustomBlockUnifiedScriptEditorDialog from './CustomBlockUnifiedScriptEditorDialog.vue';
import CustomBlockFieldHelp from './CustomBlockFieldHelp.vue';
import CustomBlockHelpDialog from './CustomBlockHelpDialog.vue';
import CodeDisplaySettings from './CodeDisplaySettings.vue';
import ConditionBuilder from './ConditionBuilder.vue';
import FormDataSourceFilterEditor from './FormDataSourceFilterEditor.vue';
import FormLifecycleHooksPanel from './FormLifecycleHooksPanel.vue';
import OptionsEditor from './OptionsEditor.vue';
import ScriptEditorDialog from './ScriptEditorDialog.vue';
import {
  ensureZqTabItem,
  ensureZqTabsProps,
} from '../utils/zqTabsHelpers';
import { ensureZqCollapseProps } from '../utils/zqCollapseHelpers';
import { ensureTransferItem } from '../utils/transferHelpers';
import {
  DEFAULT_LABEL_SEPARATOR,
  formatFormDataRecordLabel,
  getFormDataLabelFields,
  getFormDataLabelSeparator,
  getSelectorLabelFields,
  getSelectorLabelSeparator,
  hasFormDataLabelFields,
  setFormDataLabelFields,
  setSelectorLabelFields,
} from '../utils/displayLabelFields';
import {
  getCustomBlockDefinition,
  listCustomBlockOptions,
} from '../custom-blocks/registry';
import {
  CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED,
  getDefaultCustomBlockRenderMode,
} from '../custom-blocks/featureFlags';
import {
  composeCustomBlockScriptDocument,
  type CustomBlockScriptParts,
} from '../utils/customBlockScriptDocument';
import { extractScriptModelDeps } from '../utils/renderBlockTemplate';
import type { CustomBlockPropField } from '../custom-blocks/types';

// 数据来源类型选项
const DATA_SOURCE_OPTIONS: { label: string; value: DataSourceType }[] = [
  { label: $t('form-design.attribute.staticData'), value: 'static' },
  { label: $t('form-design.attribute.dictData'), value: 'dict' },
  { label: $t('form-design.attribute.dataSource'), value: 'dataSource' },
  { label: $t('form-design.attribute.formData'), value: 'formData' },
];

// 字典列表
const dictList = ref<Dict[]>([]);
const loadingDict = ref(false);

// 数据源列表
const dataSourceList = ref<DataSourceSimple[]>([]);
const loadingDataSource = ref(false);

// 已发布表单列表
const publishedFormList = ref<PublishedFormSimple[]>([]);
const formSelectorTargetListViews = ref<FormViewItem[]>([]);
const loadingFormSelectorViews = ref(false);
const loadingPublishedForms = ref(false);
const appContextStore = useAppContextStore();
const store = useFormDesignStore();
const formConf = useFormDesignConf();
const activeId = useFormDesignActiveId();
const { dataSource } = storeToRefs(store);

function isExternalPublishedForm(form: PublishedFormSimple): boolean {
  return (form.application_id ?? null) !== (appContextStore.currentApp?.id ?? null);
}

// 加载字典列表
async function loadDictList() {
  if (dictList.value.length > 0) return; // 已加载过
  try {
    loadingDict.value = true;
    const appContextStore = useAppContextStore();
    const data = await getAllDictApi(appContextStore.currentApp?.id);
    dictList.value = data || [];
  } catch (error) {
    console.error($t('common.loadError'), error);
  } finally {
    loadingDict.value = false;
  }
}

// 加载数据源列表
async function loadDataSourceList() {
  if (dataSourceList.value.length > 0) return; // 已加载过
  try {
    loadingDataSource.value = true;
    const appContextStore = useAppContextStore();
    const data = await getAllDataSourceApi(appContextStore.currentApp?.id);
    dataSourceList.value = data || [];
  } catch (error) {
    console.error($t('common.loadError'), error);
  } finally {
    loadingDataSource.value = false;
  }
}

// 当前选中数据源的详情（包含参数定义）
const currentDataSourceDetail = ref<DataSource | null>(null);
const loadingDataSourceDetail = ref(false);

// 加载数据源详情（获取参数定义）
async function loadDataSourceDetail(code: string) {
  if (!code) {
    currentDataSourceDetail.value = null;
    return;
  }
  try {
    loadingDataSourceDetail.value = true;
    const data = await getDataSourceByCodeApi(code);
    currentDataSourceDetail.value = data;
    // 自动初始化参数配置
    initDataSourceParams(data.params || []);
  } catch (error) {
    console.error($t('common.loadError'), error);
    currentDataSourceDetail.value = null;
  } finally {
    loadingDataSourceDetail.value = false;
  }
}

// 初始化数据源参数配置
function initDataSourceParams(paramDefs: ParamDefinition[]) {
  if (!activeItem.value?.dataSource) return;

  const existingParams = activeItem.value.dataSource.dataSourceParams || [];
  const newParams: DataSourceParamConfig[] = [];

  for (const paramDef of paramDefs) {
    // 查找已有配置
    const existing = existingParams.find((p) => p.name === paramDef.name);
    if (existing) {
      // 更新数据源定义中的元数据（label, type, required, default），但保留用户配置（valueSource, fixedValue, sourceField）
      newParams.push({
        ...existing,
        label: paramDef.label || paramDef.name,
        type: paramDef.type || 'string',
        required: paramDef.required || false,
        default: paramDef.default, // 始终从数据源定义获取最新默认值
      });
    } else {
      // 创建新配置，默认使用固定值
      newParams.push({
        name: paramDef.name,
        label: paramDef.label || paramDef.name,
        type: paramDef.type || 'string',
        required: paramDef.required || false,
        default: paramDef.default,
        valueSource: 'fixed',
        fixedValue: undefined, // 不自动填充默认值，让用户手动设置
      });
    }
  }

  activeItem.value.dataSource.dataSourceParams = newParams;
}

// 参数值来源选项
const PARAM_VALUE_SOURCE_OPTIONS = [
  { label: $t('form-design.attribute.paramSource.fixed'), value: 'fixed' },
  { label: $t('form-design.attribute.paramSource.field'), value: 'field' },
  { label: $t('form-design.attribute.paramSource.search'), value: 'search' },
];

// 获取当前表单所有字段（用于参数来源选择、生命周期钩子等）
const allFormFields = computed(() => {
  const items = formConf.value?.items;
  if (!items?.length) return [];
  return collectSimpleFormScriptFields(items);
});

const userSelectionScopeOptions: Array<{
  label: string;
  value: SelectionScopeType;
}> = [
  { label: $t('form-design.attribute.selectionScopeAll'), value: 'all' },
  { label: $t('form-design.attribute.selectionScopeDept'), value: 'dept' },
  {
    label: $t('form-design.attribute.selectionScopeCurrentDept'),
    value: 'currentDept',
  },
  {
    label: $t('form-design.attribute.selectionScopeCurrentDeptAndChildren'),
    value: 'currentDeptAndChildren',
  },
  {
    label: $t('form-design.attribute.selectionScopeFormField'),
    value: 'formField',
  },
];

const deptSelectionScopeOptions: Array<{
  label: string;
  value: SelectionScopeType;
}> = [
  { label: $t('form-design.attribute.selectionScopeAll'), value: 'all' },
  { label: $t('form-design.attribute.selectionScopeCustom'), value: 'custom' },
  {
    label: $t('form-design.attribute.selectionScopeCurrentDept'),
    value: 'currentDept',
  },
  {
    label: $t('form-design.attribute.selectionScopeCurrentDeptAndChildren'),
    value: 'currentDeptAndChildren',
  },
  {
    label: $t('form-design.attribute.selectionScopeFormField'),
    value: 'formField',
  },
];

// 加载已发布表单列表
async function loadPublishedFormList(forceReload = false) {
  if (!forceReload && publishedFormList.value.length > 0) return; // 已加载过
  try {
    loadingPublishedForms.value = true;
    const appContextStore = useAppContextStore();
    const data = await getPublishedFormsSimpleApi(
      appContextStore.currentApp?.id,
    );
    publishedFormList.value = data || [];
  } catch (error) {
    console.error($t('common.loadError'), error);
  } finally {
    loadingPublishedForms.value = false;
  }
}

// === 默认值动态选项（根据数据源类型加载） ===
const defaultValueDynamicOptions = ref<{ label: string; value: any }[]>([]);
const defaultValueTreeOptions = ref<any[]>([]);
const loadingDefaultValueOptions = ref(false);

function dvTransformOptions(data: any[], config: any): any[] {
  const labelField = config.labelField || 'label';
  const valueField = config.valueField || 'value';
  const childrenField = config.childrenField || 'children';

  function transform(items: any[]): any[] {
    return items.map((item) => ({
      label: item[labelField],
      value: item[valueField],
      children: item[childrenField]
        ? transform(item[childrenField])
        : undefined,
    }));
  }

  return transform(data);
}

function isTreeComponent(): boolean {
  return ['cascader', 'tree-select'].includes(activeItem.value?.type || '');
}

async function loadDefaultValueDictOptions(dictCode: string) {
  try {
    loadingDefaultValueOptions.value = true;
    const data = await getDictItemByCodeApi(dictCode);
    const opts = (data || []).map((item: any) => ({
      label: item.label,
      value: item.value,
    }));
    defaultValueDynamicOptions.value = opts;
    defaultValueTreeOptions.value = opts;
  } catch {
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
  } finally {
    loadingDefaultValueOptions.value = false;
  }
}

async function loadDefaultValueDataSourceOptions(config: any) {
  if (!config.dataSourceCode) return;
  try {
    loadingDefaultValueOptions.value = true;
    const response = await executeDataSourceGetApi(config.dataSourceCode);
    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || [];
    const labelField = config.labelField || 'label';
    const valueField = config.valueField || 'value';
    const flat =
      Array.isArray(data) &&
      data.length > 0 &&
      data[0]?.label !== undefined &&
      data[0]?.value !== undefined
        ? data
        : data.map((item: any) => ({
            label: item[labelField] ?? '',
            value: item[valueField] ?? '',
          }));
    defaultValueDynamicOptions.value = flat;
    if (isTreeComponent()) {
      defaultValueTreeOptions.value = dvTransformOptions(data, config);
    } else {
      defaultValueTreeOptions.value = flat;
    }
  } catch {
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
  } finally {
    loadingDefaultValueOptions.value = false;
  }
}

async function loadDefaultValueFormDataOptions(config: any) {
  if (!config.formCode || !hasFormDataLabelFields(config) || !config.formValueField)
    return;
  try {
    loadingDefaultValueOptions.value = true;
    const params: Record<string, any> = {
      page: 1,
      pageSize: config.formPageSize || 100,
    };
    const response = await requestClient.get(
      `/api/online_dev/form-data/${config.formCode}/list`,
      { params },
    );
    const items = response?.items || [];

    if (isTreeComponent() && config.formParentField) {
      const parentField = config.formParentField;
      const valueField = config.formValueField;

      function buildTree(flatItems: any[], parentId: any = null): any[] {
        return flatItems
          .filter((item: any) => {
            const pv = item[parentField];
            if (parentId === null) {
              return pv === null || pv === undefined || pv === '' || pv === 0;
            }
            return String(pv) === String(parentId);
          })
          .map((item: any) => {
            const children = buildTree(flatItems, item[valueField]);
            const node: any = {
              label: formatFormDataRecordLabel(item, config, ''),
              value: item[valueField] ?? '',
            };
            if (children.length > 0) {
              node.children = children;
            }
            return node;
          })
          .filter(
            (node: any) =>
              node.value !== '' &&
              node.value !== null &&
              node.value !== undefined,
          );
      }

      const treeData = buildTree(items);
      defaultValueTreeOptions.value = treeData;
      defaultValueDynamicOptions.value = items
        .map((item: any) => ({
          label: formatFormDataRecordLabel(item, config, ''),
          value: item[config.formValueField] ?? '',
        }))
        .filter(
          (opt: any) =>
            opt.value !== '' && opt.value !== null && opt.value !== undefined,
        );
    } else {
      const flat = items
        .map((item: any) => ({
          label: formatFormDataRecordLabel(item, config, ''),
          value: item[config.formValueField] ?? '',
        }))
        .filter(
          (opt: any) =>
            opt.value !== '' && opt.value !== null && opt.value !== undefined,
        );
      defaultValueDynamicOptions.value = flat;
      defaultValueTreeOptions.value = flat;
    }
  } catch {
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
  } finally {
    loadingDefaultValueOptions.value = false;
  }
}

// 默认值 - cascader 懒加载函数
async function dvCascaderLazyLoadFn(
  node: any,
  resolve: (data: any[]) => void,
) {
  const ds = activeItem.value?.dataSource;
  if (!ds?.formCode || !hasFormDataLabelFields(ds) || !ds.formValueField) {
    resolve([]);
    return;
  }
  const parentField = ds.formParentField || 'parent_id';
  const parentId = node.root ? undefined : node.value;
  const params: Record<string, any> = {
    parentField,
    ...(parentId !== undefined ? { parentId } : {}),
  };
  try {
    const items = await requestClient.get(
      `/api/online_dev/form-data/${ds.formCode}/tree/children`,
      { params },
    );
    const nodeList = (items || [])
      .map((item: any) => ({
        label: formatFormDataRecordLabel(item, ds, ''),
        value: item[ds.formValueField!] ?? '',
        leaf: !item.has_children,
      }))
      .filter(
        (n: any) =>
          n.value !== '' && n.value !== null && n.value !== undefined,
      );
    resolve(nodeList);
  } catch {
    resolve([]);
  }
}

// 默认值 - tree-select 懒加载函数
async function dvTreeSelectLoadFn(
  node: any,
  resolve: (data: any[]) => void,
) {
  const ds = activeItem.value?.dataSource;
  if (!ds?.formCode || !hasFormDataLabelFields(ds) || !ds.formValueField) {
    resolve([]);
    return;
  }
  const parentField = ds.formParentField || 'parent_id';
  const parentId = node.level === 0 ? undefined : node.data?.value;
  const params: Record<string, any> = {
    parentField,
    ...(parentId !== undefined ? { parentId } : {}),
  };
  try {
    const items = await requestClient.get(
      `/api/online_dev/form-data/${ds.formCode}/tree/children`,
      { params },
    );
    const nodeList = (items || [])
      .map((item: any) => ({
        label: formatFormDataRecordLabel(item, ds, ''),
        value: item[ds.formValueField!] ?? '',
        isLeaf: !item.has_children,
      }))
      .filter(
        (n: any) =>
          n.value !== '' && n.value !== null && n.value !== undefined,
      );
    resolve(nodeList);
  } catch {
    resolve([]);
  }
}

// 默认值 - cascader 是否懒加载
const dvIsCascaderLazy = computed(() => {
  if (activeItem.value?.type !== 'cascader') return false;
  const ds = activeItem.value?.dataSource;
  if (ds?.type !== 'formData' || !ds.formCode) return false;
  return ds.formLazyLoad === true;
});

// 默认值 - cascader ElProps（含懒加载配置）
const dvCascaderElProps = computed(() => {
  if (activeItem.value?.type !== 'cascader') return undefined;
  const itemProps = activeItem.value?.props || {};
  const cascaderConfig: Record<string, any> = {};
  if (itemProps.expandTrigger)
    cascaderConfig.expandTrigger = itemProps.expandTrigger;
  if (itemProps.checkStrictly)
    cascaderConfig.checkStrictly = itemProps.checkStrictly;
  if (itemProps.emitPath !== undefined)
    cascaderConfig.emitPath = itemProps.emitPath;
  if (itemProps.multiple !== undefined)
    cascaderConfig.multiple = itemProps.multiple;
  if (dvIsCascaderLazy.value) {
    cascaderConfig.lazy = true;
    cascaderConfig.lazyLoad = dvCascaderLazyLoadFn;
  }
  return Object.keys(cascaderConfig).length > 0 ? cascaderConfig : undefined;
});

// 默认值 - tree-select 是否懒加载
const dvIsTreeSelectLazy = computed(() => {
  if (activeItem.value?.type !== 'tree-select') return false;
  const ds = activeItem.value?.dataSource;
  if (ds?.type !== 'formData' || !ds.formCode) return false;
  return ds.formLazyLoad === true;
});

// 默认值 - tree-select/cascader 的选项
const defaultValueTreeOptionsForComponent = computed(() => {
  const ds = activeItem.value?.dataSource;
  if (!ds || ds.type === 'static') {
    return activeItem.value?.options || [];
  }
  return defaultValueTreeOptions.value;
});

// 获取选中表单的字段列表
const selectedFormFields = computed(() => {
  // 支持 table-selector 的 dataSource.formCode 和 form-selector 的 formSelectorConfig.formCode
  const formCode =
    activeItem.value?.dataSource?.formCode ||
    activeItem.value?.formSelectorConfig?.formCode;
  if (!formCode) return [];
  const form = publishedFormList.value.find((f) => f.code === formCode);
  return form?.fields || [];
});

/** 表单数据源：显示字段多选 */
const formDataLabelFieldsModel = computed({
  get: () => {
    const ds = activeItem.value?.dataSource;
    if (!ds) return [];
    // 优先返回已落盘数组引用，避免每次 get 新建数组导致 ElSelect 抖动
    if (Array.isArray(ds.formLabelFields) && ds.formLabelFields.length > 0) {
      return ds.formLabelFields;
    }
    return getFormDataLabelFields(ds);
  },
  set: (fields: string[]) => {
    if (!activeItem.value?.dataSource) return;
    setFormDataLabelFields(activeItem.value.dataSource, fields);
  },
});

const formDataLabelSeparatorModel = computed({
  get: () => getFormDataLabelSeparator(activeItem.value?.dataSource),
  set: (val: string) => {
    if (!activeItem.value?.dataSource) return;
    activeItem.value.dataSource.formLabelSeparator =
      val === undefined || val === null ? DEFAULT_LABEL_SEPARATOR : val;
  },
});

/** 表单选择器：显示字段多选 */
const formSelectorLabelFieldsModel = computed({
  get: () => {
    const cfg = activeItem.value?.formSelectorConfig;
    if (!cfg) return [];
    if (Array.isArray(cfg.labelFields) && cfg.labelFields.length > 0) {
      return cfg.labelFields;
    }
    return getSelectorLabelFields(cfg);
  },
  set: (fields: string[]) => {
    if (!activeItem.value?.formSelectorConfig) return;
    setSelectorLabelFields(activeItem.value.formSelectorConfig, fields);
  },
});

const formSelectorLabelSeparatorModel = computed({
  get: () => getSelectorLabelSeparator(activeItem.value?.formSelectorConfig),
  set: (val: string) => {
    if (!activeItem.value?.formSelectorConfig) return;
    activeItem.value.formSelectorConfig.labelSeparator =
      val === undefined || val === null ? DEFAULT_LABEL_SEPARATOR : val;
  },
});

// 表格选择器：探测到的数据源 / API 字段
const tableSelectorProbedFields = ref<TableSelectorFieldOption[]>([]);
const loadingTableSelectorFields = ref(false);
let tableSelectorProbeSeq = 0;

const needsProbeTableSelectorFields = computed(() => {
  if (activeItem.value?.type !== 'table-selector') return false;
  const type = activeItem.value?.dataSource?.type;
  return type === 'dataSource' || type === 'api';
});

const canConfigureTableSelectorColumns = computed(() => {
  if (activeItem.value?.type !== 'table-selector') return false;
  const dataSource = activeItem.value?.dataSource;
  if (!dataSource) return false;
  if (dataSource.type === 'formData') {
    return !!dataSource.formCode && selectedFormFields.value.length > 0;
  }
  if (dataSource.type === 'dict') return !!dataSource.dictCode;
  if (dataSource.type === 'dataSource') return !!dataSource.dataSourceCode;
  if (dataSource.type === 'api') return !!dataSource.apiUrl;
  if (dataSource.type === 'static') return true;
  return false;
});

async function probeTableSelectorFields() {
  const probeSeq = ++tableSelectorProbeSeq;

  if (activeItem.value?.type !== 'table-selector') {
    tableSelectorProbedFields.value = [];
    return;
  }

  const dataSource = activeItem.value.dataSource;
  if (!dataSource) {
    tableSelectorProbedFields.value = [];
    return;
  }

  loadingTableSelectorFields.value = true;
  try {
    let probed: TableSelectorFieldOption[] = [];
    if (dataSource.type === 'dataSource' && dataSource.dataSourceCode) {
      const params = buildDesignTimeDataSourceParams(
        dataSource.dataSourceParams,
      );
      const response = await executeDataSourceGetApi(
        dataSource.dataSourceCode,
        params,
      );
      const rows = extractListRows(response);
      const fieldMapping =
        currentDataSourceDetail.value?.code === dataSource.dataSourceCode
          ? currentDataSourceDetail.value.field_mapping
          : undefined;
      probed = applyFieldMappingOptions(
        inferFieldOptionsFromRows(rows, fieldMapping),
        fieldMapping,
      );
    } else if (dataSource.type === 'api' && dataSource.apiUrl) {
      const response =
        dataSource.apiMethod === 'POST'
          ? await requestClient.post(
              dataSource.apiUrl,
              dataSource.apiParams || {},
            )
          : await requestClient.get(dataSource.apiUrl, {
              params: dataSource.apiParams || {},
            });
      probed = inferFieldOptionsFromRows(extractListRows(response));
    } else if (
      dataSource.type === 'static' &&
      (activeItem.value.options?.length ?? 0) > 0
    ) {
      probed = inferFieldOptionsFromRows(
        activeItem.value.options as Record<string, any>[],
      );
    }

    if (probeSeq !== tableSelectorProbeSeq) return;
    tableSelectorProbedFields.value = probed;
  } catch (error) {
    if (probeSeq !== tableSelectorProbeSeq) return;
    console.error('Probe table selector fields failed:', error);
    tableSelectorProbedFields.value = [];
    ElMessage.warning($t('form-design.attribute.probeTableSelectorFieldsFailed'));
  } finally {
    if (probeSeq === tableSelectorProbeSeq) {
      loadingTableSelectorFields.value = false;
    }
  }
}

// 表格选择器可用字段列表（根据数据源类型）
const tableSelectorAvailableFields = computed(() => {
  if (activeItem.value?.type !== 'table-selector') return [];
  const dataSource = activeItem.value?.dataSource;
  if (!dataSource) return [];

  const configuredColumns = (activeItem.value.tableSelectorConfig?.columns || [])
    .filter((col) => col.field)
    .map((col) => ({ field: col.field, label: col.label || col.field }));

  // 表单数据模式：使用 selectedFormFields
  if (dataSource.type === 'formData' && dataSource.formCode) {
    return mergeTableSelectorFieldOptions(
      selectedFormFields.value.map((f: any) => ({
        field: f.field,
        label: f.label || f.field,
      })),
      configuredColumns,
    );
  }

  // 字典模式：固定字段
  if (dataSource.type === 'dict') {
    return mergeTableSelectorFieldOptions(
      [
        { field: 'label', label: '标签' },
        { field: 'value', label: '值' },
        { field: 'sort', label: '排序' },
      ],
      configuredColumns,
    );
  }

  // 数据源 / API 模式：优先使用探测字段，并合并已配置列
  if (dataSource.type === 'dataSource' || dataSource.type === 'api') {
    const fallback: TableSelectorFieldOption[] = [];
    if (dataSource.labelField) {
      fallback.push({
        field: dataSource.labelField,
        label: $t('form-design.attribute.labelField'),
      });
    }
    if (dataSource.valueField) {
      fallback.push({
        field: dataSource.valueField,
        label: $t('form-design.attribute.formValueField'),
      });
    }
    return mergeTableSelectorFieldOptions(
      tableSelectorProbedFields.value,
      fallback,
      configuredColumns,
    );
  }

  if (dataSource.type === 'static') {
    return mergeTableSelectorFieldOptions(
      tableSelectorProbedFields.value,
      configuredColumns,
    );
  }

  return configuredColumns;
});

// 表单选择器可用字段列表
const formSelectorAvailableFields = computed(() => {
  if (activeItem.value?.type !== 'form-selector') return [];
  const config = activeItem.value?.formSelectorConfig;
  if (!config?.formCode) return [];
  // 直接从 publishedFormList 中查找，确保响应式更新
  const form = publishedFormList.value.find((f) => f.code === config.formCode);
  return form?.fields || [];
});

// 列配置字段变更时自动填充标题
function handleColumnFieldChange(col: any, field: string) {
  col.field = field;
  const fieldInfo = tableSelectorAvailableFields.value.find(
    (f) => f.field === field,
  );
  if (fieldInfo && !col.label) {
    col.label = fieldInfo.label;
  } else if (field && !col.label) {
    col.label = field;
  }
}

// 结果类型标签映射
const resultTypeLabelMap: Record<string, string> = {
  list: $t('form-design.attribute.resultType.list'),
  tree: $t('form-design.attribute.resultType.tree'),
  object: $t('form-design.attribute.resultType.object'),
  value: $t('form-design.attribute.resultType.value'),
  'chart-axis': $t('form-design.attribute.resultType.chartAxis'),
  'chart-pie': $t('form-design.attribute.resultType.chartPie'),
  'chart-gauge': $t('form-design.attribute.resultType.chartGauge'),
  'chart-radar': $t('form-design.attribute.resultType.chartRadar'),
  'chart-scatter': $t('form-design.attribute.resultType.chartScatter'),
  'chart-heatmap': $t('form-design.attribute.resultType.chartHeatmap'),
};

// 获取结果类型标签
function getResultTypeLabel(resultType: string): string {
  return resultTypeLabelMap[resultType] || resultType;
}

// AI OCR Schema配置Dialog显示状态
const schemaDialogVisible = ref(false);

// AI OCR 预设模板配置
const OCR_TEMPLATES: Record<
  string,
  { name: string; schema: OcrSchemaField[] }
> = {
  custom: {
    name: $t('form-design.aiImageOcr.customTemplate'),
    schema: [],
  },
  id_card: {
    name: $t('form-design.aiImageOcr.idCard'),
    schema: [
      { name: 'name', type: 'string', description: '姓名', required: true },
      { name: 'gender', type: 'string', description: '性别', required: false },
      { name: 'nation', type: 'string', description: '民族', required: false },
      {
        name: 'birth_date',
        type: 'string',
        description: '出生日期',
        required: false,
      },
      { name: 'address', type: 'string', description: '住址', required: false },
      {
        name: 'id_number',
        type: 'string',
        description: '身份证号码',
        required: true,
      },
    ],
  },
  business_license: {
    name: $t('form-design.aiImageOcr.businessLicense'),
    schema: [
      {
        name: 'company_name',
        type: 'string',
        description: '企业名称',
        required: true,
      },
      {
        name: 'unified_social_credit_code',
        type: 'string',
        description: '统一社会信用代码',
        required: true,
      },
      {
        name: 'legal_representative',
        type: 'string',
        description: '法定代表人',
        required: false,
      },
      {
        name: 'registered_capital',
        type: 'string',
        description: '注册资本',
        required: false,
      },
      {
        name: 'establishment_date',
        type: 'string',
        description: '成立日期',
        required: false,
      },
      {
        name: 'business_scope',
        type: 'string',
        description: '经营范围',
        required: false,
      },
      { name: 'address', type: 'string', description: '住所', required: false },
    ],
  },
  invoice: {
    name: $t('form-design.aiImageOcr.invoice'),
    schema: [
      {
        name: 'invoice_code',
        type: 'string',
        description: '发票代码',
        required: false,
      },
      {
        name: 'invoice_number',
        type: 'string',
        description: '发票号码',
        required: true,
      },
      {
        name: 'invoice_date',
        type: 'string',
        description: '开票日期',
        required: true,
      },
      {
        name: 'buyer_name',
        type: 'string',
        description: '购买方名称',
        required: false,
      },
      {
        name: 'seller_name',
        type: 'string',
        description: '销售方名称',
        required: false,
      },
      {
        name: 'total_amount',
        type: 'number',
        description: '合计金额',
        required: true,
      },
      {
        name: 'tax_amount',
        type: 'number',
        description: '税额',
        required: false,
      },
      {
        name: 'total_with_tax',
        type: 'number',
        description: '价税合计',
        required: false,
      },
    ],
  },
  receipt: {
    name: $t('form-design.aiImageOcr.receipt'),
    schema: [
      {
        name: 'merchant_name',
        type: 'string',
        description: '商户名称',
        required: false,
      },
      {
        name: 'transaction_date',
        type: 'string',
        description: '交易日期',
        required: true,
      },
      {
        name: 'total_amount',
        type: 'number',
        description: '总金额',
        required: true,
      },
      {
        name: 'payment_method',
        type: 'string',
        description: '支付方式',
        required: false,
      },
      {
        name: 'items',
        type: 'array',
        description: '商品明细',
        required: false,
        items: {
          name: 'item',
          type: 'object',
          description: '',
          required: false,
          properties: [
            {
              name: 'name',
              type: 'string',
              description: '商品名称',
              required: true,
            },
            {
              name: 'quantity',
              type: 'number',
              description: '数量',
              required: false,
            },
            {
              name: 'price',
              type: 'number',
              description: '单价',
              required: false,
            },
          ],
        },
      },
    ],
  },
  contract: {
    name: $t('form-design.aiImageOcr.contract'),
    schema: [
      {
        name: 'contract_title',
        type: 'string',
        description: '合同标题',
        required: true,
      },
      {
        name: 'contract_number',
        type: 'string',
        description: '合同编号',
        required: false,
      },
      { name: 'party_a', type: 'string', description: '甲方', required: true },
      { name: 'party_b', type: 'string', description: '乙方', required: true },
      {
        name: 'sign_date',
        type: 'string',
        description: '签订日期',
        required: false,
      },
      {
        name: 'effective_date',
        type: 'string',
        description: '生效日期',
        required: false,
      },
      {
        name: 'contract_amount',
        type: 'number',
        description: '合同金额',
        required: false,
      },
    ],
  },
};

// 打开Schema配置Dialog
function openSchemaDialog() {
  schemaDialogVisible.value = true;
}

// Schema配置确认
function handleSchemaConfirm(schema: OcrSchemaField[]) {
  if (!activeItem.value?.aiOcrConfig) return;
  activeItem.value.aiOcrConfig.outputSchema = schema;
}

// 处理模板类型变更
function handleTemplateChange(templateType: string) {
  if (!activeItem.value?.aiOcrConfig) return;
  const template = OCR_TEMPLATES[templateType];
  if (template && templateType !== 'custom') {
    // 深拷贝模板schema
    activeItem.value.aiOcrConfig.outputSchema = JSON.parse(
      JSON.stringify(template.schema),
    );
  }
}

// 计算当前Schema的字段列表（用于字段映射下拉框）
const ocrSchemaFields = computed(() => {
  if (!activeItem.value?.aiOcrConfig?.outputSchema) return [];
  const fields: { label: string; value: string }[] = [];

  const extractFields = (schema: OcrSchemaField[], prefix = '') => {
    for (const field of schema) {
      if (!field.name) continue;
      const fullName = prefix ? `${prefix}.${field.name}` : field.name;
      fields.push({
        label: field.description
          ? `${field.name} (${field.description})`
          : field.name,
        value: fullName,
      });
      // 递归处理嵌套对象
      if (field.type === 'object' && field.properties) {
        extractFields(field.properties, fullName);
      }
    }
  };

  extractFields(activeItem.value.aiOcrConfig.outputSchema);
  return fields;
});

// 计算Schema预览JSON
const schemaPreviewJson = computed(() => {
  if (!activeItem.value?.aiOcrConfig?.outputSchema?.length) return '';

  const buildSchema = (fields: OcrSchemaField[]): any => {
    const properties: Record<string, any> = {};
    const required: string[] = [];

    for (const field of fields) {
      if (!field.name) continue;

      const prop: any = {
        type: field.type,
        description: field.description || undefined,
      };

      if (field.type === 'object' && field.properties) {
        const nested = buildSchema(field.properties);
        prop.properties = nested.properties;
        if (nested.required?.length > 0) {
          prop.required = nested.required;
        }
      } else if (field.type === 'array' && field.items) {
        if (field.items.type === 'object' && field.items.properties) {
          const nested = buildSchema(field.items.properties);
          prop.items = {
            type: 'object',
            properties: nested.properties,
          };
          if (nested.required?.length > 0) {
            prop.items.required = nested.required;
          }
        } else {
          prop.items = { type: field.items.type };
        }
      }

      properties[field.name] = prop;
      if (field.required) {
        required.push(field.name);
      }
    }

    return { properties, required };
  };

  return JSON.stringify(
    buildSchema(activeItem.value.aiOcrConfig.outputSchema),
    null,
    2,
  );
});

// AI OCR 字段映射操作
function addAiOcrFieldMapping() {
  if (!activeItem.value?.aiOcrConfig) return;
  if (!activeItem.value.aiOcrConfig.fieldMapping) {
    activeItem.value.aiOcrConfig.fieldMapping = [];
  }
  activeItem.value.aiOcrConfig.fieldMapping.push({
    source: '',
    target: '',
  });
}

function removeAiOcrFieldMapping(index: number) {
  if (!activeItem.value?.aiOcrConfig?.fieldMapping) return;
  activeItem.value.aiOcrConfig.fieldMapping.splice(index, 1);
}

function ensureAiOcrConfig() {
  if (!activeItem.value || activeItem.value.type !== 'ai-image-ocr') return;
  if (!activeItem.value.aiOcrConfig) {
    activeItem.value.aiOcrConfig = {
      enabled: true,
      templateType: 'custom',
      acceptFileTypes: ['image'],
      outputSchema: [],
      fieldMapping: [],
      confirmMode: 'auto',
    };
    return;
  }
  const cfg = activeItem.value.aiOcrConfig;
  if (cfg.enabled === undefined) cfg.enabled = true;
  if (!cfg.templateType) cfg.templateType = 'custom';
  if (!cfg.acceptFileTypes?.length) cfg.acceptFileTypes = ['image'];
  if (!cfg.outputSchema) cfg.outputSchema = [];
  if (!cfg.fieldMapping) cfg.fieldMapping = [];
  if (!cfg.confirmMode) cfg.confirmMode = 'auto';
  syncAiOcrOutputSchemaFromFieldMapping();
}

function syncAiOcrOutputSchemaFromFieldMapping() {
  const cfg = activeItem.value?.aiOcrConfig;
  if (!cfg?.fieldMapping?.length || cfg.outputSchema?.length) return;

  const seen = new Set<string>();
  cfg.outputSchema = cfg.fieldMapping
    .map((mapping) => mapping.source?.trim())
    .filter((source): source is string => {
      if (!source || seen.has(source)) return false;
      seen.add(source);
      return true;
    })
    .map((source) => ({
      name: source,
      type: 'string',
      description: source,
      required: false,
    }));
}

// 表格选择器列配置操作
function addTableSelectorColumn() {
  if (!activeItem.value?.tableSelectorConfig) return;
  if (!activeItem.value.tableSelectorConfig.columns) {
    activeItem.value.tableSelectorConfig.columns = [];
  }
  activeItem.value.tableSelectorConfig.columns.push({
    field: '',
    label: '',
    width: undefined,
  });
}

function removeTableSelectorColumn(index: number) {
  if (!activeItem.value?.tableSelectorConfig?.columns) return;
  activeItem.value.tableSelectorConfig.columns.splice(index, 1);
}

// 表单选择器栅格卡片字段配置操作
function ensureCardFields(): string[] {
  if (!activeItem.value?.props) activeItem.value!.props = {} as any;
  if (!Array.isArray(activeItem.value.props.cardFields)) {
    activeItem.value.props.cardFields = [];
  }
  return activeItem.value.props.cardFields;
}
function addCardField(field: string) {
  const list = ensureCardFields();
  if (field && !list.includes(field)) list.push(field);
}
function removeCardField(index: number) {
  const list = ensureCardFields();
  list.splice(index, 1);
}
function moveCardField(index: number, dir: -1 | 1) {
  const list = ensureCardFields();
  const target = index + dir;
  if (target < 0 || target >= list.length) return;
  const tmp = list[index];
  list[index] = list[target];
  list[target] = tmp;
}
// 栅格卡片"添加字段"的临时选择
const cardFieldToAdd = ref('');
function onAddCardField() {
  if (cardFieldToAdd.value) addCardField(cardFieldToAdd.value);
  cardFieldToAdd.value = '';
}

// 表单选择器表单变更时加载 list 视图列表
async function loadFormSelectorListViews(formCode: string) {
  if (!formCode) {
    formSelectorTargetListViews.value = [];
    return;
  }

  loadingFormSelectorViews.value = true;
  try {
    const meta = await getFormByCodeApi(formCode);
    const normalized = normalizeViewsConfig(meta.views_config, meta.list_config);
    formSelectorTargetListViews.value = getListViews(normalized);

    const config = activeItem.value?.formSelectorConfig;
    if (!config) return;

    const currentViewId = config.viewId;
    const isValid =
      !!currentViewId &&
      formSelectorTargetListViews.value.some((view) => view.id === currentViewId);
    if (!isValid) {
      config.viewId = resolveDefaultFormSelectorViewId(
        normalized,
        meta.list_config,
      );
    }
  } catch (error) {
    console.error($t('common.loadError'), error);
    formSelectorTargetListViews.value = [];
  } finally {
    loadingFormSelectorViews.value = false;
  }
}

function getFormSelectorListViewLabel(view: FormViewItem): string {
  return formatFormSelectorListViewOptionLabel(view, $t);
}

async function handleFormSelectorFormChange(formCode: string) {
  if (activeItem.value?.formSelectorConfig) {
    activeItem.value.formSelectorConfig.viewId = undefined;
  }
  await loadFormSelectorListViews(formCode);
}

const props = defineProps<{
  /** 当前表单编码，用于按钮「生成单据」绑定模板 */
  formCode?: string;
  /** 当前表单名称 */
  formName?: string;
  /** 表单物理库连接 code */
  formDbConfig?: string;
}>();

const dataSourceConnectionMismatch = computed(() => {
  if (currentDataSourceType.value !== 'dataSource') return false;
  const formConn = (props.formDbConfig || 'default').trim() || 'default';
  const dsConn =
    (currentDataSourceDetail.value?.db_connection || 'default').trim() ||
    'default';
  return !!activeItem.value?.dataSource?.dataSourceCode && dsConn !== formConn;
});

const documentTemplates = ref<DocumentTemplateListItem[]>([]);
const documentTemplatesLoading = ref(false);

async function loadDocumentTemplates() {
  if (!props.formCode) {
    documentTemplates.value = [];
    return;
  }
  documentTemplatesLoading.value = true;
  try {
    documentTemplates.value = await getTemplatesByFormCodeApi(props.formCode);
  } catch {
    documentTemplates.value = [];
  } finally {
    documentTemplatesLoading.value = false;
  }
}

watch(
  () => props.formCode,
  () => {
    loadDocumentTemplates();
  },
  { immediate: true },
);

const printTemplates = ref<PrintTemplateListItem[]>([]);
const printTemplatesLoading = ref(false);
const {
  schema: buttonPrintParamSchema,
  loading: buttonPrintParamSchemaLoading,
  loadFailed: buttonPrintParamSchemaLoadFailed,
  load: loadButtonPrintParamSchema,
} = usePrintButtonParamSchema();

const buttonPrintParamsModel = computed({
  get: () =>
    (buttonActionProps.value?.actionPrintParams || {}) as Record<
      string,
      unknown
    >,
  set: (val: Record<string, unknown>) => {
    const target = buttonActionProps.value;
    if (!target) return;
    target.actionPrintParams = val;
  },
});

async function loadPrintTemplates() {
  if (printTemplates.value.length > 0) return;
  printTemplatesLoading.value = true;
  try {
    const appContextStore = useAppContextStore();
    const res = await getPrintTemplateListApi({
      page: 1,
      pageSize: 200,
      status: 'published',
      applicationId: appContextStore.currentApp?.id,
    });
    printTemplates.value = res?.items || [];
  } catch {
    printTemplates.value = [];
  } finally {
    printTemplatesLoading.value = false;
  }
}

function ensureButtonGenerateDocumentProps() {
  const target = buttonActionProps.value;
  if (!target) return;
  if (!Array.isArray(target.actionTemplateIds)) {
    target.actionTemplateIds = [];
  }
  if (target.actionAutoRefresh === undefined) {
    target.actionAutoRefresh = true;
  }
}

function ensureButtonPrintTemplateProps() {
  const target = buttonActionProps.value;
  if (!target) return;
  if (!Array.isArray(target.actionPrintTemplateIds)) {
    target.actionPrintTemplateIds = [];
  }
  if (
    !target.actionPrintParams ||
    typeof target.actionPrintParams !== 'object' ||
    Array.isArray(target.actionPrintParams)
  ) {
    target.actionPrintParams = {};
  }
}

function ensureButtonWorkflowProps() {
  const target = buttonActionProps.value;
  if (!target) return;
  if (!target.actionWorkflowId) {
    target.actionWorkflowId = '';
  }
  if (!Array.isArray(target.actionWorkflowInputs)) {
    target.actionWorkflowInputs = [];
  }
}

function onButtonActionTypeChange(actionType: string) {
  if (actionType === 'generateDocument') {
    ensureButtonGenerateDocumentProps();
  } else if (actionType === 'printTemplate') {
    ensureButtonPrintTemplateProps();
    void loadPrintTemplates();
  } else if (actionType === 'workflow') {
    ensureButtonWorkflowProps();
  }
}

const BUTTON_WORKFLOW_TYPES = ['data_process', 'automation'] as const;

function isButtonWorkflowAllowed(workflow: {
  status?: string;
  workflow_type?: string;
}) {
  return (
    workflow.status === 'published' &&
    BUTTON_WORKFLOW_TYPES.includes(
      workflow.workflow_type as (typeof BUTTON_WORKFLOW_TYPES)[number],
    )
  );
}

const workflowList = ref<WorkflowListItem[]>([]);
const loadingWorkflowList = ref(false);

async function loadWorkflowList() {
  if (workflowList.value.length > 0) return;
  loadingWorkflowList.value = true;
  try {
    const appContextStore = useAppContextStore();
    const res = await getWorkflowListApi({
      pageSize: 100,
      status: 'published',
      applicationId: appContextStore.currentApp?.id,
    });
    workflowList.value = (res.items || []).filter((wf) =>
      BUTTON_WORKFLOW_TYPES.includes(
        wf.workflow_type as (typeof BUTTON_WORKFLOW_TYPES)[number],
      ),
    );
  } catch (error) {
    console.error('Load workflow list error:', error);
    workflowList.value = [];
  } finally {
    loadingWorkflowList.value = false;
  }
}

function getWorkflowStartVariables(workflow: {
  definition?: Record<string, any>;
  input_variables?: any[];
  published_definition?: Record<string, any>;
}) {
  const definition =
    workflow.published_definition?.nodes?.length
      ? workflow.published_definition
      : workflow.definition;
  const startNode = (definition?.nodes || []).find(
    (node: any) => node.type === 'start',
  );
  return startNode?.data?.variables || workflow.input_variables || [];
}

async function handleButtonWorkflowChange(workflowId: string) {
  const target = buttonActionProps.value;
  if (!target || !workflowId) {
    if (target) target.actionWorkflowInputs = [];
    return;
  }
  try {
    const workflow = await getWorkflowDetailApi(workflowId);
    if (!isButtonWorkflowAllowed(workflow)) {
      ElMessage.warning($t('form-design.attribute.buttonWorkflowTypeNotAllowed'));
      target.actionWorkflowId = '';
      target.actionWorkflowInputs = [];
      return;
    }
    const variables = getWorkflowStartVariables(workflow);
    const existingParams = target.actionWorkflowInputs || [];
    const newParams: any[] = [];
    for (const variableDef of variables) {
      const varName = variableDef.variable || variableDef.name;
      if (!varName) continue;
      const existing = existingParams.find((p: any) => p.name === varName);
      if (existing) {
        newParams.push({
          ...existing,
          label: variableDef.label || varName,
          type: variableDef.type || 'string',
          required: variableDef.required || false,
          default: variableDef.default_value,
        });
      } else {
        newParams.push({
          name: varName,
          label: variableDef.label || varName,
          type: variableDef.type || 'string',
          required: variableDef.required || false,
          default: variableDef.default_value,
          valueSource: 'fixed',
          fixedValue: undefined,
          sourceField: undefined,
          scriptValue: '',
        });
      }
    }
    target.actionWorkflowInputs = newParams;
  } catch (error) {
    console.error('Load workflow detail error:', error);
    if (target) target.actionWorkflowInputs = [];
  }
}

const activeTab = ref('props');

const tabItems = [
  { key: 'props', label: $t('form-design.attribute.componentProps') },
  { key: 'form', label: $t('form-design.attribute.formProps') },
];

const codeCompositionVisible = ref(false);
const codeReservedVisible = ref(false);

const isCodeGeneratorV2 = computed(() => activeItem.value?.props?.ruleVersion === 2);

const codeGeneratorAvailableFields = computed(() => {
  if (!activeItem.value) return [];
  return collectFormFieldsFromItems(
    formConf.value?.items || [],
    activeItem.value.field,
  );
});

function ensureCodeGeneratorV2Props() {
  if (!activeItem.value?.props) return;
  if (activeItem.value.props.ruleVersion === 2) return;
  activeItem.value.props.ruleVersion = 2;
  activeItem.value.props.segments = migrateLegacyToSegments(activeItem.value.props);
  activeItem.value.props.generateTrigger =
    activeItem.value.props.generateTrigger || 'deps_ready';
  activeItem.value.props.reservedEnabled =
    activeItem.value.props.reservedEnabled !== false;
}

function switchCodeGeneratorMode(v2: boolean) {
  if (!activeItem.value?.props) return;
  if (v2) {
    ensureCodeGeneratorV2Props();
    if (!activeItem.value.props.segments?.length) {
      activeItem.value.props.segments = JSON.parse(
        JSON.stringify(DEFAULT_V2_SEGMENTS),
      );
    }
  } else {
    activeItem.value.props.ruleVersion = 1;
  }
}

function openCodeComposition() {
  ensureCodeGeneratorV2Props();
  if (!activeItem.value?.props.segments?.length) {
    activeItem.value.props.segments = JSON.parse(
      JSON.stringify(DEFAULT_V2_SEGMENTS),
    );
  }
  codeCompositionVisible.value = true;
}

function handleCodeCompositionConfirm(segments: any[], separator: string) {
  if (!activeItem.value?.props) return;
  activeItem.value.props.segments = segments;
  activeItem.value.props.separator = separator;
  activeItem.value.props.ruleVersion = 2;
}

// 查找包含当前组件的子表单（返回 children 数组，支持布局容器内嵌套）
const findParentSubTable = findParentSubTableChildrenForTarget;

// 查找包含当前组件的子表单（返回子表单对象本身，支持布局容器内嵌套）
const findParentSubTableItem = findParentSubTableItemForTarget;

// 当前编辑字段所在的从表（与 scriptDeps 分区逻辑保持一致）
const scriptParentSubTable = computed(() => {
  if (!activeId.value) return null;
  return findParentSubTableItem(formConf.value?.items || [], activeId.value);
});

// 当前列的父子表是否开启了合计
const parentSubTableHasSummary = computed(() => {
  return scriptParentSubTable.value?.props?.summary === true;
});

// 支持公式计算的组件类型（除 formula-input 专用组件外）
const FORMULA_CAPABLE_TYPES = new Set([
  'input-number',
  'money-input',
  'rate',
  'slider',
]);

// 判断当前组件是否支持公式计算配置
const supportsFormula = computed(() => {
  if (!activeItem.value) return false;
  return FORMULA_CAPABLE_TYPES.has(activeItem.value.type);
});

/** 布局类组件：无字段绑定，不展示通用表单项属性 */
const LAYOUT_TYPES = new Set([
  'alert',
  'barcode-generator',
  'button',
  'button-dropdown',
  'collapse',
  'custom-block',
  'divider',
  'grid',
  'html',
  'qrcode-generator',
  'spacer',
  'steps',
  'tabs',
  'text',
  'timeline',
  'title',
  'zq-collapse',
  'zq-tabs',
]);

// 不支持 JS 代码的组件类型（布局 + 子表）
const NO_CUSTOM_SCRIPT_TYPES = new Set([...LAYOUT_TYPES, 'sub-table']);

const customBlockScriptFields = computed(() => {
  const items = formConf.value?.items || [];
  return collectAllFormFieldsForCustomBlock(items, {
    mainFormGroupLabel: $t('form-design.attribute.mainForm'),
  });
});

const customBlockTableConfigs = computed(() =>
  buildAIFormTableConfigsFromDataSource(dataSource.value),
);

const scriptEditorDialogRef = ref<InstanceType<typeof ScriptEditorDialog>>();
const buttonScriptEditorRef =
  ref<InstanceType<typeof ButtonScriptEditorDialog>>();

const openScriptEditor = () => {
  scriptEditorDialogRef.value?.open();
};

const openButtonScriptEditor = () => {
  buttonScriptEditorRef.value?.open();
};

async function handleButtonDataSourceChange(code: string) {
  const target = buttonActionProps.value;
  if (!target || !code) {
    if (target) target.actionDataSourceParams = [];
    return;
  }
  try {
    const data = await getDataSourceByCodeApi(code);
    const paramDefs = data.params || [];
    const existingParams = target.actionDataSourceParams || [];
    const newParams: any[] = [];
    for (const paramDef of paramDefs) {
      const existing = existingParams.find(
        (p: any) => p.name === paramDef.name,
      );
      if (existing) {
        newParams.push({
          ...existing,
          label: paramDef.label || paramDef.name,
          type: paramDef.type || 'string',
          required: paramDef.required || false,
          default: paramDef.default,
        });
      } else {
        newParams.push({
          name: paramDef.name,
          label: paramDef.label || paramDef.name,
          type: paramDef.type || 'string',
          required: paramDef.required || false,
          default: paramDef.default,
          valueSource: 'fixed',
          fixedValue: undefined,
        });
      }
    }
    target.actionDataSourceParams = newParams;
  } catch (error) {
    console.error('Load button data source detail error:', error);
    if (target) target.actionDataSourceParams = [];
  }
}

// 公式计算可用字段列表（数字类型字段，主表单+子表单全部可选）
const formulaAvailableFields = computed(() => {
  if (
    activeItem.value?.type !== 'formula-input' &&
    !FORMULA_CAPABLE_TYPES.has(activeItem.value?.type || '')
  )
    return [];

  const numericFields: Array<{
    field: string;
    group?: string;
    isSubTableField?: boolean;
    label: string;
    subTableField?: string;
  }> = [];
  const numericTypes = new Set([
    'formula-input',
    'input-number',
    'money-input',
    'rate',
    'slider',
  ]);
  const currentField = activeItem.value?.field;

  // 找到当前组件所在的子表单 field（如果有）
  let currentSubTableField = '';
  if (isInsideSubTable.value && activeId.value) {
    const items = formConf.value?.items || [];
    for (const item of items) {
      if (item.type === 'sub-table' && item.children) {
        const found = item.children.some(
          (child: any) => child.id === activeId.value,
        );
        if (found) {
          currentSubTableField = item.field;
          break;
        }
      }
    }
  }

  // 收集所有数字字段
  // subTableField: 子表单的 field 名（空字符串表示主表单）
  // subTableLabel: 子表单的 label（用于分组显示）
  function collectFields(items: any[], subTableField = '', subTableLabel = '') {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      if (item.type === 'sub-table') {
        const stField = item.field;
        const stLabel = item.label || item.field;
        if (item.children) {
          collectFields(item.children, stField, stLabel);
        }
        continue;
      }
      // 仅排除同一张表内的当前字段自身；主表与子表可能存在同名字段
      // （如主表 qty 与子表 record_item.qty），跨表同名必须保留，
      // 否则主表“数量”无法引用子表“数量”做 SUM 聚合。
      const isSelfField =
        item.field === currentField && subTableField === currentSubTableField;
      if (numericTypes.has(item.type) && item.field && !isSelfField) {
        // 判断是否跨表引用
        const isCrossTable = subTableField
          ? currentSubTableField !== subTableField // 子表单字段，但不在当前子表单
          : !!currentSubTableField; // 主表单字段，但当前在子表单内（也算跨表，不过主表单字段直接引用即可）

        if (subTableField && currentSubTableField !== subTableField) {
          // 跨表引用子表单字段：用 subTableField.childField 格式，默认 SUM 聚合
          numericFields.push({
            field: `${subTableField}.${item.field}`,
            label: item.label || item.field,
            group: subTableLabel,
            isSubTableField: true,
            subTableField,
          });
        } else {
          // 同表引用（主表单引用主表单、子表单引用同一子表单）
          numericFields.push({
            field: item.field,
            label: item.label || item.field,
            group: subTableLabel || $t('form-design.attribute.mainForm'),
          });
        }
      }
      if (item.columns) {
        for (const col of item.columns) {
          collectFields(col.children || [], subTableField, subTableLabel);
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          collectFields(subItem.children || [], subTableField, subTableLabel);
        }
      }
      if (item.children && item.type !== 'sub-table') {
        collectFields(item.children, subTableField, subTableLabel);
      }
    }
  }

  collectFields(formConf.value?.items || []);
  return numericFields;
});

// 公式可用字段按分组（主表单/各子表单）
const formulaFieldGroups = computed(() => {
  const groups: Array<{
    fields: typeof formulaAvailableFields.value;
    group: string;
  }> = [];
  const groupMap = new Map<string, typeof formulaAvailableFields.value>();
  for (const field of formulaAvailableFields.value) {
    const g = field.group || $t('form-design.attribute.mainForm');
    if (!groupMap.has(g)) {
      groupMap.set(g, []);
    }
    groupMap.get(g)!.push(field);
  }
  for (const [group, fields] of groupMap) {
    groups.push({ group, fields });
  }
  return groups;
});

// 插入公式字段（子表单字段自动包裹 SUM 聚合函数）
function insertFormulaField(field: string, isSubTableField = false) {
  if (!activeItem.value) return;
  const currentFormula = activeItem.value.props.formula || '';
  activeItem.value.props.formula = isSubTableField
    ? `${currentFormula}SUM{${field}}`
    : `${currentFormula}{${field}}`;
}

// 公式计算可用日期字段列表（用于 DATEDIFF 函数）
const formulaDateFields = computed(() => {
  if (
    activeItem.value?.type !== 'formula-input' &&
    !FORMULA_CAPABLE_TYPES.has(activeItem.value?.type || '')
  )
    return [];

  const dateFields: Array<{ field: string; group?: string; label: string }> =
    [];
  const dateTypes = new Set(['current-datetime', 'date']);
  const currentField = activeItem.value?.field;

  // 找到当前组件所在的子表单 field（如果有）
  let currentSubTableField = '';
  if (isInsideSubTable.value && activeId.value) {
    const items = formConf.value?.items || [];
    for (const item of items) {
      if (item.type === 'sub-table' && item.children) {
        const found = item.children.some(
          (child: any) => child.id === activeId.value,
        );
        if (found) {
          currentSubTableField = item.field;
          break;
        }
      }
    }
  }

  function collectDateFields(
    items: any[],
    subTableField = '',
    subTableLabel = '',
  ) {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      if (item.type === 'sub-table') {
        if (item.children) {
          collectDateFields(
            item.children,
            item.field,
            item.label || item.field,
          );
        }
        continue;
      }
      if (
        dateTypes.has(item.type) &&
        item.field &&
        item.field !== currentField && // 同表引用：主表单引用主表单日期字段，或子表单引用同一子表单日期字段
        subTableField === currentSubTableField
      ) {
        dateFields.push({
          field: item.field,
          label: item.label || item.field,
          group: subTableLabel || $t('form-design.attribute.mainForm'),
        });
      }
      if (item.columns) {
        for (const col of item.columns) {
          collectDateFields(col.children || [], subTableField, subTableLabel);
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          collectDateFields(
            subItem.children || [],
            subTableField,
            subTableLabel,
          );
        }
      }
      if (item.children && item.type !== 'sub-table') {
        collectDateFields(item.children, subTableField, subTableLabel);
      }
    }
  }

  collectDateFields(formConf.value?.items || []);
  return dateFields;
});

// 日期关联：收集当前表单中可供关联的日期字段（排除自身）
const dateLinkedFields = computed(() => {
  if (activeItem.value?.type !== 'date') return [];
  const fields: Array<{ field: string; label: string }> = [];
  const currentField = activeItem.value?.field;

  function collect(items: any[]) {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      if (item.type === 'date' && item.field && item.field !== currentField) {
        fields.push({ field: item.field, label: item.label || item.field });
      }
      if (item.columns) {
        for (const col of item.columns) {
          collect(col.children || []);
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          collect(subItem.children || []);
        }
      }
      if (item.children && item.type !== 'sub-table') {
        collect(item.children);
      }
    }
  }

  collect(formConf.value?.items || []);
  return fields;
});

// 插入 DATEDIFF 公式模板
const dateDiffEndField = ref('');
const dateDiffStartField = ref('');
const dateDiffUnit = ref('days');

function insertDateDiffFormula(
  endField: string,
  startField: string,
  unit: string = 'days',
) {
  if (!activeItem.value) return;
  const currentFormula = activeItem.value.props.formula || '';
  activeItem.value.props.formula = `${currentFormula}DATEDIFF{${endField}, ${startField}, ${unit}}`;
}

// 关联字段可用的源字段列表（选择类组件）
const linkedFieldSourceFields = computed(() => {
  const selectFields: Array<{ field: string; label: string; type: string }> =
    [];
  const selectTypes = new Set([
    'cascader',
    'dept-selector',
    'form-selector',
    'post-selector',
    'role-selector',
    'select',
    'table-selector',
    'tree-select',
    'user-selector',
  ]);

  // 如果当前组件在子表单内，只收集同一子表单内的选择类组件
  if (isInsideSubTable.value && activeId.value) {
    const subTableChildren = findParentSubTable(
      formConf.value?.items || [],
      activeId.value,
    );
    if (subTableChildren) {
      for (const item of subTableChildren) {
        if (
          selectTypes.has(item.type) &&
          item.field &&
          item.field !== activeItem.value?.field
        ) {
          selectFields.push({
            field: item.field,
            label: item.label || item.field,
            type: item.type,
          });
        }
      }
      return selectFields;
    }
  }

  // 主表单：收集所有非子表单内的选择类组件
  function collectFields(items: any[], skipSubTable = true) {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      // 跳过子表单内部的字段
      if (item.type === 'sub-table' && skipSubTable) {
        continue;
      }
      // 选择类组件
      if (
        selectTypes.has(item.type) &&
        item.field &&
        item.field !== activeItem.value?.field
      ) {
        selectFields.push({
          field: item.field,
          label: item.label || item.field,
          type: item.type,
        });
      }
      if (item.columns) {
        for (const col of item.columns) {
          collectFields(col.children || [], skipSubTable);
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          collectFields(subItem.children || [], skipSubTable);
        }
      }
      if (item.children && item.type !== 'sub-table') {
        collectFields(item.children, skipSubTable);
      }
    }
  }

  collectFields(formConf.value?.items || []);
  return selectFields;
});

// 关联字段可用的显示字段列表（根据源字段类型动态获取）
// 支持 linked-field 组件的 sourceField 和其他组件的 valueSourceField
const linkedFieldDisplayFields = computed(() => {
  // 优先使用 linked-field 的 sourceField，其次使用值关联的 valueSourceField
  const sourceField =
    activeItem.value?.props?.sourceField ||
    activeItem.value?.props?.valueSourceField;
  if (!sourceField) return [];

  const sourceItem = linkedFieldSourceFields.value.find(
    (f) => f.field === sourceField,
  );

  if (!sourceItem) return [];

  // 根据源字段类型返回常用字段
  const commonFields = [
    { field: 'id', label: 'ID' },
    { field: 'code', label: '编码' },
    { field: 'name', label: '名称' },
    { field: 'label', label: '标签' },
    { field: 'value', label: '值' },
  ];

  // 根据不同类型添加特定字段
  switch (sourceItem.type) {
    case 'dept-selector': {
      return [
        { field: 'id', label: '部门ID' },
        { field: 'code', label: '部门编码' },
        { field: 'name', label: '部门名称' },
        { field: 'parentId', label: '父部门ID' },
      ];
    }
    case 'form-selector': {
      // 表单选择器：从已发布表单列表中获取关联表单的字段
      const formItem = findItemByField(sourceField);
      const formCode = formItem?.formSelectorConfig?.formCode;
      if (formCode) {
        loadPublishedFormList();
        const form = publishedFormList.value.find((f) => f.code === formCode);
        if (form?.fields && form.fields.length > 0) {
          return form.fields.map((f: any) => ({
            field: f.field,
            label: f.label || f.field,
          }));
        }
      }

      break;
    }
    case 'post-selector': {
      return [
        { field: 'id', label: '岗位ID' },
        { field: 'code', label: '岗位编码' },
        { field: 'name', label: '岗位名称' },
      ];
    }
    case 'role-selector': {
      return [
        { field: 'id', label: '角色ID' },
        { field: 'code', label: '角色编码' },
        { field: 'name', label: '角色名称' },
      ];
    }
    case 'select': {
      // select 组件：根据数据源类型返回不同的字段
      const selectItem = findItemByField(sourceField);
      const dataSource = selectItem?.dataSource;

      if (dataSource?.type === 'formData' && dataSource.formCode) {
        // 表单数据源：从已发布表单列表中获取字段
        loadPublishedFormList();
        const form = publishedFormList.value.find(
          (f) => f.code === dataSource.formCode,
        );
        if (form?.fields && form.fields.length > 0) {
          return form.fields.map((f: any) => ({
            field: f.field,
            label: f.label || f.field,
          }));
        }
      }

      // 其他数据源（dict/api/dataSource/static）：选项数据只有 label、value、desc 三个字段
      return [
        { field: 'label', label: '标签' },
        { field: 'value', label: '值' },
        { field: 'desc', label: '描述' },
      ];
    }
    case 'table-selector': {
      // 表格选择器：从配置的列中获取字段
      const tableItem = findItemByField(sourceField);
      if (tableItem?.tableSelectorConfig?.columns) {
        return tableItem.tableSelectorConfig.columns.map((col: any) => ({
          field: col.field,
          label: col.label || col.field,
        }));
      }

      break;
    }
    case 'user-selector': {
      return [
        { field: 'id', label: '用户ID' },
        { field: 'username', label: '用户名' },
        { field: 'name', label: '姓名' },
        { field: 'email', label: '邮箱' },
        { field: 'mobile', label: '手机号' },
        { field: 'dept_id', label: '部门ID' },
      ];
    }
    // No default
  }

  return commonFields;
});

// 支持值关联的组件类型（非 linked-field 组件）
const VALUE_LINKABLE_TYPES = new Set([
  'cascader',
  'color',
  'date',
  'dept-selector',
  'form-selector',
  'input',
  'input-number',
  'money-input',
  'post-selector',
  'rate',
  'region-selector',
  'role-selector',
  'select',
  'slider',
  'switch',
  'textarea',
  'time',
  'tree-select',
  'user-selector',
]);

// 判断当前组件是否支持值关联
const supportsValueLink = computed(() => {
  if (!activeItem.value) return false;
  if (!VALUE_LINKABLE_TYPES.has(activeItem.value.type)) return false;
  // 表单选择器 / select（表单数据源）启用「关联自动填充」时，不与「值关联」混用
  if (hasReverseAutoFillEnabled(activeItem.value)) {
    return false;
  }
  return true;
});

// 判断当前组件是否支持虚拟字段（与值关联独立配置）
const supportsVirtualField = computed(() => {
  if (!activeItem.value?.field) return false;
  return VALUE_LINKABLE_TYPES.has(activeItem.value.type);
});

// 根据字段名查找组件
function findItemByField(field: string): any {
  function find(items: any[]): any {
    if (!items || !Array.isArray(items)) return null;
    for (const item of items) {
      if (item.field === field) return item;
      if (item.columns) {
        for (const col of item.columns) {
          const found = find(col.children || []);
          if (found) return found;
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          const found = find(subItem.children || []);
          if (found) return found;
        }
      }
      if (item.children) {
        const found = find(item.children);
        if (found) return found;
      }
    }
    return null;
  }
  return find(formConf.value?.items || []);
}

const showOptionsEditor = ref(false);

const handleOptionsConfirm = (data: any[]) => {
  if (activeItem.value) {
    activeItem.value.options = data;
  }
};

// 组件类型选项
const COMPONENT_TYPES = [
  { label: $t('form-design.material.components.input'), value: 'input' },
  { label: $t('form-design.material.components.textarea'), value: 'textarea' },
  { label: $t('form-design.material.components.richText'), value: 'rich-text' },
  {
    label: $t('form-design.material.components.number'),
    value: 'input-number',
  },
  { label: $t('form-design.material.components.select'), value: 'select' },
  { label: $t('form-design.material.components.radio'), value: 'radio' },
  { label: $t('form-design.material.components.checkbox'), value: 'checkbox' },
  { label: $t('form-design.material.components.transfer'), value: 'transfer' },
  { label: $t('form-design.material.components.date'), value: 'date' },
  { label: $t('form-design.material.components.time'), value: 'time' },
  { label: $t('form-design.material.components.switch'), value: 'switch' },
  { label: $t('form-design.material.components.slider'), value: 'slider' },
  { label: $t('form-design.material.components.rate'), value: 'rate' },
  { label: $t('form-design.material.components.color'), value: 'color' },
  { label: $t('form-design.material.components.cascader'), value: 'cascader' },
  {
    label: $t('form-design.material.components.treeSelect'),
    value: 'tree-select',
  },
  { label: $t('form-design.material.components.dept'), value: 'dept-selector' },
  { label: $t('form-design.material.components.user'), value: 'user-selector' },
  { label: $t('form-design.material.components.role'), value: 'role-selector' },
  { label: $t('form-design.material.components.post'), value: 'post-selector' },
  { label: $t('form-design.material.components.cron'), value: 'cron-selector' },
  {
    label: $t('form-design.material.components.image'),
    value: 'image-selector',
  },
  {
    label: $t('form-design.material.components.imageCompress'),
    value: 'image-compress-upload',
  },
  { label: $t('form-design.material.components.file'), value: 'file-selector' },
  {
    label: $t('form-design.material.components.regionSelector'),
    value: 'region-selector',
  },
  {
    label: $t('form-design.material.components.aiImageOcr'),
    value: 'ai-image-ocr',
  },
  {
    label: $t('form-design.material.components.tableSelector'),
    value: 'table-selector',
  },
  {
    label: $t('form-design.material.components.formSelector'),
    value: 'form-selector',
  },
  {
    label: $t('form-design.material.components.formulaInput'),
    value: 'formula-input',
  },
  {
    label: $t('form-design.material.components.linkedField'),
    value: 'linked-field',
  },
  {
    label: $t('form-design.material.components.codeGenerator'),
    value: 'code-generator',
  },
  {
    label: $t('form-design.material.components.signaturePad'),
    value: 'signature-pad',
  },
  {
    label: $t('form-design.material.components.qrcodeGenerator'),
    value: 'qrcode-generator',
  },
  {
    label: $t('form-design.material.components.barcodeGenerator'),
    value: 'barcode-generator',
  },
  {
    label: $t('form-design.material.components.scanInput'),
    value: 'scan-input',
  },
  {
    label: $t('form-design.material.components.codeEditor'),
    value: 'code-editor',
  },
  {
    label: $t('form-design.material.components.jsonVisualEditor'),
    value: 'json-visual-editor',
  },
  {
    label: $t('form-design.material.components.zqMark'),
    value: 'zq-mark',
  },
];

// 切换组件类型
const handleTypeChange = (type: string) => {
  if (!activeItem.value) return;

  // 备份部分通用属性
  const placeholder = activeItem.value.props?.placeholder;

  // 初始化新属性
  const newProps: Record<string, any> = {
    width: '100%',
    placeholder,
    disabled: false,
  };

  // 根据类型设置特定的默认属性
  switch (type) {
    case 'cascader': {
      Object.assign(newProps, {
        clearable: true,
        separator: '/',
        filterable: false,
        emitPath: false,
        checkStrictly: false,
      });
      break;
    }
    case 'color': {
      Object.assign(newProps, {
        showAlpha: false,
        clearable: true,
      });
      break;
    }
    case 'date': {
      Object.assign(newProps, {
        type: 'date',
        format: 'YYYY-MM-DD',
        valueFormat: 'YYYY-MM-DD',
        clearable: true,
        disabled: false,
        readonly: false,
        editable: true,
      });
      break;
    }
    case 'input': {
      Object.assign(newProps, {
        clearable: true,
        maxlength: null,
        showWordLimit: true,
        showPassword: false,
        readonly: false,
        trimSpace: 'none',
      });
      break;
    }
    case 'input-number': {
      Object.assign(newProps, {
        controls: true,
        min: 0,
        readonly: false,
        clearable: true,
      });
      break;
    }
    case 'rate': {
      Object.assign(newProps, { max: 5 });
      break;
    }
    case 'rich-text': {
      Object.assign(newProps, {
        minHeight: 200,
        maxHeight: 500,
        toolbarConfig: {
          insert: {
            link: true,
            image: true,
            table: true,
            attachment: false,
            video: false,
          },
        },
      });
      break;
    }
    case 'code-editor': {
      Object.assign(newProps, {
        language: 'javascript',
        theme: 'auto',
        height: 240,
        minHeight: 120,
        tabSize: 2,
        lineNumbers: true,
        lineWrapping: false,
        foldGutter: true,
        highlightActiveLine: true,
        bracketMatching: true,
        autocompletion: true,
        readonly: false,
        disabled: false,
      });
      // CodeEditor 自身 CSS 已是 100% 宽，避免无效 width 属性残留
      delete newProps.width;
      break;
    }
    case 'json-visual-editor': {
      Object.assign(newProps, {
        height: 240,
        minHeight: 120,
        defaultMode: 'visual',
        displayMode: 'dialog',
        rootAsObject: true,
        visualMaxHeight: '360px',
        placeholder: '{}',
        readonly: false,
        disabled: false,
      });
      delete newProps.width;
      break;
    }
    case 'zq-mark': {
      Object.assign(newProps, {
        minHeight: 360,
        readonly: false,
        disabled: false,
        documentTitle: '',
        showChromeBar: true,
        showToolbar: true,
        showExport: true,
        showSourceToggle: true,
        showOutline: true,
        outlineDefaultVisible: false,
        outlineDefaultPosition: 'right',
      });
      break;
    }
    case 'select': {
      Object.assign(newProps, {
        clearable: true,
        filterable: false,
        multiple: false,
        collapseTags: false,
      });
      break;
    }
    case 'slider': {
      Object.assign(newProps, { min: 0, max: 100, clearable: true });
      break;
    }
    case 'switch': {
      Object.assign(newProps, { width: 40 });
      break;
    }
    case 'textarea': {
      Object.assign(newProps, {
        type: 'textarea',
        rows: 3,
        maxlength: null,
        showWordLimit: true,
        readonly: false,
        clearable: true,
      });
      break;
    }
    case 'time': {
      Object.assign(newProps, {
        format: 'HH:mm:ss',
        valueFormat: 'HH:mm:ss',
        arrowControl: false,
        clearable: true,
        disabled: false,
        readonly: false,
      });
      break;
    }
    case 'tree-select': {
      Object.assign(newProps, {
        clearable: true,
        multiple: false,
        showCheckbox: false,
        checkStrictly: false,
        filterable: false,
        checkOnClickNode: true,
      });
      break;
    }
    case 'transfer': {
      Object.assign(newProps, {
        filterable: true,
        filterPlaceholder: '',
        titles: [
          $t('form-design.attribute.transferTitlesLeftDefault'),
          $t('form-design.attribute.transferTitlesRightDefault'),
        ],
        buttonTexts: [],
        targetOrder: 'original',
        panelHeight: 300,
        propAliases: { key: 'value', label: 'label', disabled: 'disabled' },
      });
      activeItem.value.transferConfig = activeItem.value.transferConfig || {};
      break;
    }
  }

  // 如果切换到选择类组件，初始化 options
  if (
    ['cascader', 'checkbox', 'radio', 'select', 'tree-select', 'transfer'].includes(type)
  ) {
    if (!activeItem.value.options && !activeItem.value.dataSource) {
      activeItem.value.options = [
        { label: `${$t('form-design.attribute.addOption')} 1`, value: 1 },
        { label: `${$t('form-design.attribute.addOption')} 2`, value: 2 },
      ];
    }
    // 清理 tableSelectorConfig 和 formSelectorConfig
    delete activeItem.value.tableSelectorConfig;
    delete activeItem.value.formSelectorConfig;
  } else
    switch (type) {
      case 'code-generator': {
        Object.assign(newProps, {
          ruleVersion: 2,
          segments: JSON.parse(JSON.stringify(DEFAULT_V2_SEGMENTS)),
          separator: '',
          generateTrigger: 'deps_ready',
          reservedEnabled: true,
          prefix: '',
          generateMode: 'date_seq',
          dateFormat: 'YYYYMMDD',
          seqLength: 4,
          seqResetRule: 'daily',
          randomLength: 8,
          businessType: 'default',
          disabled: true,
          readonly: true,
          generateOnMount: true,
        });
        delete activeItem.value.options;
        delete activeItem.value.dataSource;
        delete activeItem.value.tableSelectorConfig;
        delete activeItem.value.formSelectorConfig;

        break;
      }
      case 'form-selector': {
        // 表单选择器：初始化 formSelectorConfig
        if (!activeItem.value.formSelectorConfig) {
          activeItem.value.formSelectorConfig = {
            formCode: '',
            viewId: undefined,
            valueField: 'id',
            labelField: '',
            labelFields: [],
            labelSeparator: DEFAULT_LABEL_SEPARATOR,
          };
        }
        Object.assign(newProps, {
          dialogTitle: $t('form-design.attribute.selectData'),
          dialogWidth: '1200px',
          displayMode: 'table',
          gridColumns: 4,
          appearanceScheme: 'card',
          cardTitleField: '',
          cardFields: [],
          selectableField: '',
          selectableValues: [],
          emptySelectable: true,
        });
        delete activeItem.value.options;
        delete activeItem.value.dataSource;
        delete activeItem.value.tableSelectorConfig;

        break;
      }
      case 'formula-input': {
        // 公式计算：设置默认属性
        Object.assign(newProps, {
          formula: '',
          precision: 2,
          disabled: true,
          showFormula: true,
        });
        delete activeItem.value.options;
        delete activeItem.value.dataSource;
        delete activeItem.value.tableSelectorConfig;
        delete activeItem.value.formSelectorConfig;

        break;
      }
      case 'linked-field': {
        // 关联字段：设置默认属性
        Object.assign(newProps, {
          sourceField: '',
          displayField: '',
          disabled: true,
        });
        delete activeItem.value.options;
        delete activeItem.value.dataSource;
        delete activeItem.value.tableSelectorConfig;
        delete activeItem.value.formSelectorConfig;

        break;
      }
      case 'table-selector': {
        // 表格选择器：初始化 tableSelectorConfig 和 options
        if (!activeItem.value.tableSelectorConfig) {
          activeItem.value.tableSelectorConfig = {
            dialogTitle: $t('form-design.attribute.selectData'),
            dialogWidth: '800px',
            columns: [],
            searchFields: [],
            collapseTags: false,
          };
        }
        if (!activeItem.value.options) {
          activeItem.value.options = [];
        }
        if (!activeItem.value.dataSource) {
          activeItem.value.dataSource = {
            type: 'static',
            formCode: '',
            formLabelField: '',
            formLabelFields: [],
            formLabelSeparator: DEFAULT_LABEL_SEPARATOR,
            formValueField: '',
          };
        }
        delete activeItem.value.formSelectorConfig;

        break;
      }
      default: {
        // 非选择类组件，清理 options 和 dataSource 和 tableSelectorConfig 和 formSelectorConfig
        delete activeItem.value.options;
        delete activeItem.value.dataSource;
        delete activeItem.value.tableSelectorConfig;
        delete activeItem.value.formSelectorConfig;
      }
    }

  // 公式计算属性处理
  if (FORMULA_CAPABLE_TYPES.has(type)) {
    // 切换到支持公式的类型：保留已有的公式配置
    const oldProps = activeItem.value.props || {};
    if (oldProps.enableFormula) {
      newProps.enableFormula = oldProps.enableFormula;
      newProps.formula = oldProps.formula;
      newProps.formulaPrecision = oldProps.formulaPrecision ?? 2;
    }
  } else {
    // 切换到不支持公式的类型：清理公式相关属性
    delete newProps.enableFormula;
    delete newProps.formula;
    delete newProps.formulaPrecision;
  }

  // JS 代码属性处理
  if (NO_CUSTOM_SCRIPT_TYPES.has(type)) {
    delete newProps.enableCustomScript;
    delete newProps.customScript;
    delete newProps.scriptTrigger;
    delete newProps.scriptDeps;
  } else {
    const oldProps = activeItem.value.props || {};
    if (oldProps.enableCustomScript) {
      newProps.enableCustomScript = oldProps.enableCustomScript;
      newProps.customScript = oldProps.customScript;
      newProps.scriptTrigger = oldProps.scriptTrigger;
      newProps.scriptDeps = oldProps.scriptDeps;
    }
  }

  // 根据新类型和当前标签自动更新占位提示
  if (activeItem.value.label) {
    if (type === 'json-visual-editor') {
      // JSON 编辑器占位用示例 JSON，不走「请输入」文案
      newProps.placeholder = newProps.placeholder || '{}';
    } else {
      newProps.placeholder = generatePlaceholder(type, activeItem.value.label);
    }
  }

  // 切换类型时清理默认值（旧默认值可能与新类型不兼容）
  delete activeItem.value.defaultValue;
  delete activeItem.value.defaultValueMode;

  // 应用更改
  activeItem.value.type = type;
  activeItem.value.props = newProps;

  // 部分类型需要类型切换后的默认值（必须在清理之后设置）
  if (type === 'json-visual-editor') {
    activeItem.value.defaultValue = {};
  }

  ElMessage.success(
    $t('form-design.message.switchTypeSuccess', {
      type: COMPONENT_TYPES.find((t) => t.value === type)?.label,
    }),
  );
};

/** JSON 可视化：切换「根节点固定为对象」时同步默认值形态 */
function handleJsonRootAsObjectChange(enabled: string | number | boolean) {
  if (!activeItem.value || activeItem.value.type !== 'json-visual-editor') {
    return;
  }
  const locked = Boolean(enabled);
  activeItem.value.props.rootAsObject = locked;
  const dv = activeItem.value.defaultValue;
  if (locked) {
    if (
      dv !== null &&
      dv !== undefined &&
      !(typeof dv === 'object' && !Array.isArray(dv))
    ) {
      activeItem.value.defaultValue = {};
    } else if (dv === null || dv === undefined) {
      activeItem.value.defaultValue = {};
    }
  }
}

// 日期显示类型切换时，自动更新显示格式和值格式
const handleDateTypeChange = (dateType: string) => {
  if (!activeItem.value) return;
  const formatMap: Record<string, { format: string; valueFormat: string }> = {
    date: { format: 'YYYY-MM-DD', valueFormat: 'YYYY-MM-DD' },
    week: { format: 'YYYY [W]ww', valueFormat: 'YYYY-[W]ww' },
    month: { format: 'YYYY-MM', valueFormat: 'YYYY-MM' },
    year: { format: 'YYYY', valueFormat: 'YYYY' },
    datetime: {
      format: 'YYYY-MM-DD HH:mm:ss',
      valueFormat: 'YYYY-MM-DD HH:mm:ss',
    },
    daterange: { format: 'YYYY-MM-DD', valueFormat: 'YYYY-MM-DD' },
    datetimerange: {
      format: 'YYYY-MM-DD HH:mm:ss',
      valueFormat: 'YYYY-MM-DD HH:mm:ss',
    },
  };
  const mapping = formatMap[dateType];
  if (mapping) {
    activeItem.value.props.format = mapping.format;
    activeItem.value.props.valueFormat = mapping.valueFormat;
  }
  if (dateType.includes('range') && activeItem.value.props) {
    activeItem.value.props.defaultNow = false;
  }
};

const handleDefaultNowChange = (enabled: boolean) => {
  if (!activeItem.value) return;
  if (!activeItem.value.props) {
    activeItem.value.props = {};
  }
  activeItem.value.props.defaultNow = enabled;
  if (enabled) {
    delete activeItem.value.defaultValue;
  }
};

// 获取当前选中的组件对象（支持递归查找）
const activeItem = computed(() => {
  if (!activeId.value) return null;

  function findItem(items: any[]): any {
    if (!items || !Array.isArray(items)) return null;
    for (const item of items) {
      if (item.id === activeId.value) return item;

      // 递归查找 grid
      if (item.columns) {
        for (const col of item.columns) {
          const found = findItem(col.children || []);
          if (found) return found;
        }
      }

      // 递归查找 collapse / tabs
      if (item.items) {
        for (const subItem of item.items) {
          const found = findItem(subItem.children || []);
          if (found) return found;
        }
      }

      // 递归查找 sub-table 或其他直接 children
      if (item.children) {
        const found = findItem(item.children);
        if (found) return found;
      }
    }
    return null;
  }

  return findItem(formConf.value?.items || []);
});

// 旧配置仅有单字段时，进入属性面板即迁移为多字段数组，保证回显稳定
// 必须放在 activeItem 声明之后：immediate watch 会立刻读 getter，否则 TDZ
watch(
  () =>
    [
      activeItem.value?.id,
      activeItem.value?.dataSource?.type,
      activeItem.value?.dataSource?.formLabelField,
      activeItem.value?.formSelectorConfig?.labelField,
    ] as const,
  () => {
    const item = activeItem.value;
    if (!item) return;
    if (item.dataSource?.type === 'formData') {
      const ds = item.dataSource;
      if (
        ds.formLabelField &&
        (!Array.isArray(ds.formLabelFields) || ds.formLabelFields.length === 0)
      ) {
        setFormDataLabelFields(ds, [ds.formLabelField]);
      }
      if (ds.formLabelSeparator === undefined || ds.formLabelSeparator === null) {
        ds.formLabelSeparator = DEFAULT_LABEL_SEPARATOR;
      }
    }
    if (item.type === 'form-selector' && item.formSelectorConfig) {
      const cfg = item.formSelectorConfig;
      if (
        cfg.labelField &&
        (!Array.isArray(cfg.labelFields) || cfg.labelFields.length === 0)
      ) {
        setSelectorLabelFields(cfg, [cfg.labelField]);
      }
      if (cfg.labelSeparator === undefined || cfg.labelSeparator === null) {
        cfg.labelSeparator = DEFAULT_LABEL_SEPARATOR;
      }
    }
  },
  { immediate: true },
);

watch(
  () => [activeItem.value?.id, activeItem.value?.type] as const,
  () => {
    ensureAiOcrConfig();
  },
  { immediate: true },
);

// 判断当前组件是否支持 JS 代码配置
const supportsCustomScript = computed(() => {
  if (!activeItem.value) return false;
  return !NO_CUSTOM_SCRIPT_TYPES.has(activeItem.value.type);
});

// JS 代码依赖字段：主表一个下拉，每个从表各一个下拉
const scriptDependencySelectorSections = computed(() => {
  if (!activeItem.value) return [];

  const items = formConf.value?.items || [];
  return buildScriptDependencySelectorSections(items, {
    activeField: activeItem.value.field,
    isInsideSubTable: !!scriptParentSubTable.value,
    parentSubTable: scriptParentSubTable.value,
    mainFormGroupLabel: $t('form-design.attribute.mainForm'),
    subTableSectionLabelPrefix: $t('form-design.attribute.subTableLabel'),
    subTableWholeSuffix: $t('form-design.attribute.scriptDepSubTableWhole'),
    subTableAllRowsSuffix: $t('form-design.attribute.scriptDepSubTableAllRows'),
  });
});

watch(
  () =>
    [
      activeItem.value?.id,
      activeItem.value?.props?.enableCustomScript,
      scriptDependencySelectorSections.value,
    ] as const,
  ([, enabled, sections]) => {
    if (!enabled || !activeItem.value?.props) return;
    const currentDeps = activeItem.value.props.scriptDeps || [];
    const pruned = pruneScriptDeps(currentDeps, sections ?? []);
    if (pruned.length !== currentDeps.length) {
      activeItem.value.props.scriptDeps = pruned;
    }
  },
  { deep: true, immediate: true },
);

function getScriptSectionDeps(section: ScriptDependencySelectorSection) {
  return getScriptDepsForSection(
    section,
    activeItem.value?.props?.scriptDeps || [],
  );
}

function updateScriptSectionDeps(
  section: ScriptDependencySelectorSection,
  selected: string[],
) {
  if (!activeItem.value) return;
  if (!activeItem.value.props) {
    activeItem.value.props = {};
  }
  if (!Array.isArray(activeItem.value.props.scriptDeps)) {
    activeItem.value.props.scriptDeps = [];
  }
  activeItem.value.props.scriptDeps = mergeScriptDepsForSection(
    section,
    selected,
    activeItem.value.props.scriptDeps,
  );
}

// JS 代码编辑器弹窗中的字段列表（根据组件所在位置区分主表/子表视角）
const scriptDialogFields = computed(() => {
  if (!activeItem.value) return [];

  const items = formConf.value?.items || [];
  return collectScriptDialogFormFields(items, {
    activeField: activeItem.value.field,
    isInsideSubTable: !!scriptParentSubTable.value,
    parentSubTable: scriptParentSubTable.value,
    mainFormGroupLabel: $t('form-design.attribute.mainForm'),
    currentRowGroupSuffix: $t('form-design.scriptEditor.currentRow'),
    rootGroupSuffix: $t('form-design.attribute.mainForm'),
  });
});

const customBlockUnifiedEditorRef =
  ref<InstanceType<typeof CustomBlockUnifiedScriptEditorDialog>>();
const customBlockComponentPropsJson = ref('{}');
const customBlockHelpVisible = ref(false);

const customBlockOptions = computed(() => listCustomBlockOptions());

const customBlockDefinition = computed(() => {
  if (activeItem.value?.type !== 'custom-block') return undefined;
  return getCustomBlockDefinition(activeItem.value.props?.componentKey);
});

const customBlockPropsSchema = computed<CustomBlockPropField[]>(() => {
  return customBlockDefinition.value?.propsSchema || [];
});

function ensureCustomBlockComponentProps() {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return;
  if (!activeItem.value.props.componentProps) {
    activeItem.value.props.componentProps = {};
  }
}

function onCustomBlockComponentKeyChange(key: string) {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return;
  ensureCustomBlockComponentProps();
  const def = getCustomBlockDefinition(key);
  if (!def) return;
  activeItem.value.props.componentProps = {
    ...(def.defaultProps || {}),
    ...(activeItem.value.props.componentProps || {}),
  };
  for (const field of def.propsSchema || []) {
    if (
      activeItem.value.props.componentProps[field.key] === undefined &&
      field.defaultValue !== undefined
    ) {
      activeItem.value.props.componentProps[field.key] = field.defaultValue;
    }
  }
}

function openCustomBlockUnifiedEditor() {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return;
  const props = activeItem.value.props;
  nextTick(() => {
    customBlockUnifiedEditorRef.value?.open(
      composeCustomBlockScriptDocument({
        templateHtml: props.templateHtml,
        styleCss: props.styleCss,
        mountedScript: props.mountedScript,
        updatedScript: props.updatedScript,
        unmountedScript: props.unmountedScript,
      }),
    );
  });
}

function applyCustomBlockUnifiedScript(parts: CustomBlockScriptParts) {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return;
  activeItem.value.props.templateHtml = parts.templateHtml;
  activeItem.value.props.styleCss = parts.styleCss;
  activeItem.value.props.mountedScript = parts.mountedScript;
  activeItem.value.props.updatedScript = parts.updatedScript;
  activeItem.value.props.unmountedScript = parts.unmountedScript;
  const autoDeps = extractScriptModelDeps(parts.updatedScript || '');
  if (autoDeps.length) {
    const current = Array.isArray(activeItem.value.props.scriptDeps)
      ? activeItem.value.props.scriptDeps
      : [];
    activeItem.value.props.scriptDeps = [...new Set([...current, ...autoDeps])];
  }
}

const customBlockScriptPreview = computed(() => {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return '';
  const props = activeItem.value.props;
  return composeCustomBlockScriptDocument({
    templateHtml: props.templateHtml,
    styleCss: props.styleCss,
    mountedScript: props.mountedScript,
    updatedScript: props.updatedScript,
    unmountedScript: props.unmountedScript,
  });
});

const showCustomBlockRegisteredPanel = computed(() => {
  if (activeItem.value?.type !== 'custom-block') return false;
  return (
    CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED &&
    activeItem.value.props.renderMode === 'registered'
  );
});

const showCustomBlockScriptPanel = computed(() => {
  if (activeItem.value?.type !== 'custom-block') return false;
  if (CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED) {
    return activeItem.value.props.renderMode === 'script';
  }
  return activeItem.value.props.renderMode !== 'registered';
});

watch(
  () =>
    activeItem.value?.type === 'custom-block'
      ? activeItem.value.props?.componentProps
      : undefined,
  (propsVal) => {
    if (activeItem.value?.type !== 'custom-block') return;
    if (customBlockPropsSchema.value.length) return;
    try {
      customBlockComponentPropsJson.value = JSON.stringify(propsVal || {}, null, 2);
    } catch {
      customBlockComponentPropsJson.value = '{}';
    }
  },
  { immediate: true, deep: true },
);

function applyCustomBlockComponentPropsJson() {
  if (!activeItem.value || activeItem.value.type !== 'custom-block') return;
  try {
    activeItem.value.props.componentProps = JSON.parse(
      customBlockComponentPropsJson.value || '{}',
    );
  } catch {
    ElMessage.error($t('form-design.customBlock.invalidComponentPropsJson'));
  }
}

watch(
  () =>
    activeItem.value?.type === 'custom-block' ? activeItem.value.id : null,
  () => {
    if (activeItem.value?.type !== 'custom-block') return;
    if (!activeItem.value.props.renderMode) {
      activeItem.value.props.renderMode = getDefaultCustomBlockRenderMode();
    }
    if (!activeItem.value.props.scriptDeps) {
      activeItem.value.props.scriptDeps = [];
    }
    ensureCustomBlockComponentProps();
    const key = activeItem.value.props.componentKey;
    if (key) {
      onCustomBlockComponentKeyChange(key);
    }
  },
  { immediate: true },
);

watch(
  () =>
    [
      activeItem.value?.id,
      supportsCustomScript.value && activeItem.value?.props?.enableCustomScript,
    ] as const,
  ([, enabled]) => {
    if (!enabled || !activeItem.value) return;
    if (!activeItem.value.props) {
      activeItem.value.props = {};
    }
    if (!activeItem.value.props.scriptTrigger) {
      activeItem.value.props.scriptTrigger = 'deps';
    }
    if (!Array.isArray(activeItem.value.props.scriptDeps)) {
      activeItem.value.props.scriptDeps = [];
    }
  },
  { immediate: true },
);

watch(
  () => (activeItem.value?.type === 'zq-tabs' ? activeItem.value : null),
  (item) => {
    if (!item) return;
    item.props = ensureZqTabsProps(item.props);
    (item.items || []).forEach((tab: any) => ensureZqTabItem(tab));
  },
  { immediate: true, deep: true },
);

watch(
  () => (activeItem.value?.type === 'zq-collapse' ? activeItem.value : null),
  (item) => {
    if (!item) return;
    item.props = ensureZqCollapseProps(item.props);
    if (!Array.isArray(item.children)) {
      item.children = [];
    }
  },
  { immediate: true },
);

const deptSelectorFormFields = computed(() => {
  return collectDeptSelectorFields(
    formConf.value?.items || [],
    activeItem.value?.field,
  );
});

function ensureSelectionScope(): SelectionScopeConfig {
  if (!activeItem.value) {
    return { type: 'all' };
  }
  if (!activeItem.value.props.selectionScope) {
    activeItem.value.props.selectionScope = { type: 'all' };
  }
  const scope = activeItem.value.props.selectionScope;
  if (
    ['custom', 'dept', 'formField'].includes(scope.type || 'all') &&
    scope.includeChildren === undefined
  ) {
    scope.includeChildren = true;
  }
  return scope;
}

function handleSelectionScopeTypeChange(type: SelectionScopeType) {
  const scope = ensureSelectionScope();
  scope.type = type;
  if (type === 'dept' || type === 'custom') {
    scope.deptIds = scope.deptIds || [];
    scope.includeChildren = scope.includeChildren !== false;
    delete scope.formField;
  } else if (type === 'formField') {
    scope.formField = scope.formField || '';
    scope.includeChildren = scope.includeChildren !== false;
    delete scope.deptIds;
  } else {
    delete scope.deptIds;
    delete scope.formField;
    delete scope.includeChildren;
  }
}

const fileAcceptPresetOptions = computed(() =>
  FILE_ACCEPT_PRESET_OPTIONS.map((opt) => ({
    value: opt.value,
    label: $t(opt.labelKey),
  })),
);

function ensureFileSelectorAcceptProps() {
  if (activeItem.value?.type !== 'file-selector' || !activeItem.value.props) {
    return;
  }
  if (!Array.isArray(activeItem.value.props.accept)) {
    activeItem.value.props.accept = normalizeAcceptList(
      activeItem.value.props.accept,
    );
  }
  if (activeItem.value.props.showRecentFiles === undefined) {
    activeItem.value.props.showRecentFiles = true;
  }
  if (activeItem.value.props.enableFileTemplate === undefined) {
    activeItem.value.props.enableFileTemplate = false;
  }
  if (activeItem.value.props.templateFileId === undefined) {
    activeItem.value.props.templateFileId = '';
  }
  if (activeItem.value.props.templateFileName === undefined) {
    activeItem.value.props.templateFileName = '';
  }
  if (activeItem.value.props.templateDownloadText === undefined) {
    activeItem.value.props.templateDownloadText = '';
  }
}

const fileTemplateUploadInputRef = ref<HTMLInputElement | null>(null);
const fileTemplateUploading = ref(false);

function openFileTemplateUpload() {
  fileTemplateUploadInputRef.value?.click();
}

async function handleFileTemplateUploadChange(event: Event) {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];
  if (!file || !activeItem.value?.props) return;

  fileTemplateUploading.value = true;
  try {
    const response = await uploadFile(file, { source: 'form-template' });
    if (response?.id) {
      activeItem.value.props.templateFileId = String(response.id);
      activeItem.value.props.templateFileName =
        response.original_name || response.name || file.name;
      ElMessage.success($t('form-design.attribute.fileTemplateUploadSuccess'));
    }
  } catch {
    ElMessage.error($t('form-design.attribute.fileTemplateUploadFailed'));
  } finally {
    fileTemplateUploading.value = false;
    target.value = '';
  }
}

function clearFileTemplate() {
  if (!activeItem.value?.props) return;
  activeItem.value.props.templateFileId = '';
  activeItem.value.props.templateFileName = '';
}

function ensureImageSelectorProps() {
  if (activeItem.value?.type !== 'image-selector' || !activeItem.value.props) {
    return;
  }
  if (activeItem.value.props.showRecentFiles === undefined) {
    activeItem.value.props.showRecentFiles = true;
  }
}

watch(
  () => [activeItem.value?.id, activeItem.value?.type] as const,
  () => {
    ensureFileSelectorAcceptProps();
    ensureImageSelectorProps();
  },
  { immediate: true },
);

const activeDropdownMenuItemId = ref<string | null>(null);

const buttonActionProps = computed(() => {
  if (!activeItem.value) return null;
  if (activeItem.value.type === 'button') return activeItem.value.props;
  if (
    activeItem.value.type === 'button-dropdown' &&
    activeDropdownMenuItemId.value
  ) {
    return (
      activeItem.value.items?.find(
        (menuItem: any) => menuItem.id === activeDropdownMenuItemId.value,
      ) ?? null
    );
  }
  return null;
});

watch(
  () => {
    const props = buttonActionProps.value;
    if (!props) return null;
    return {
      actionType: props.actionType as string | undefined,
      targetId:
        (props as any).id ||
        activeItem.value?.field ||
        activeItem.value?.id,
      templateIdsKey: Array.isArray(props.actionPrintTemplateIds)
        ? [...props.actionPrintTemplateIds].filter(Boolean).sort().join('|')
        : '',
    };
  },
  async (next) => {
    if (!next) return;
    if (next.actionType === 'printTemplate') {
      ensureButtonPrintTemplateProps();
      void loadPrintTemplates();
      const templateIds = next.templateIdsKey
        ? next.templateIdsKey.split('|').filter(Boolean)
        : [];
      const loaded = await loadButtonPrintParamSchema(templateIds);
      // 请求过期或已切换到其他按钮/模板时，禁止回写
      const current = buttonActionProps.value;
      const currentKey = Array.isArray(current?.actionPrintTemplateIds)
        ? [...current.actionPrintTemplateIds].filter(Boolean).sort().join('|')
        : '';
      const currentTargetId =
        (current as any)?.id ||
        activeItem.value?.field ||
        activeItem.value?.id;
      if (
        loaded === null ||
        !current ||
        current.actionType !== 'printTemplate' ||
        currentTargetId !== next.targetId ||
        currentKey !== next.templateIdsKey
      ) {
        return;
      }
      current.actionPrintParams = syncPrintPresetMappings(
        loaded.schema,
        (current.actionPrintParams || {}) as Record<string, unknown>,
        { retainUnlisted: loaded.failedIds.length > 0 },
      );
    } else if (next.actionType === 'generateDocument') {
      ensureButtonGenerateDocumentProps();
    } else if (next.actionType === 'workflow') {
      ensureButtonWorkflowProps();
      void loadWorkflowList();
    } else if (next.actionType === 'dataSource') {
      void loadDataSourceList();
    }
  },
  { immediate: true },
);

watch(
  activeItem,
  (item) => {
    if (item?.type === 'button-dropdown' && item.items?.length) {
      const exists = item.items.some(
        (menuItem: any) => menuItem.id === activeDropdownMenuItemId.value,
      );
      if (!activeDropdownMenuItemId.value || !exists) {
        activeDropdownMenuItemId.value = item.items[0].id;
      }
    } else if (item?.type !== 'button-dropdown') {
      activeDropdownMenuItemId.value = null;
    }
  },
  { immediate: true },
);

function addDropdownMenuItem() {
  if (!activeItem.value || activeItem.value.type !== 'button-dropdown') return;
  if (!Array.isArray(activeItem.value.items)) {
    activeItem.value.items = [];
  }
  const newItem = createDefaultDropdownMenuItem(
    `${$t('form-design.attribute.buttonDropdown.menuItem')} ${activeItem.value.items.length + 1}`,
  );
  activeItem.value.items.push(newItem);
  activeDropdownMenuItemId.value = newItem.id;
}

function removeDropdownMenuItem(index: number) {
  if (!activeItem.value?.items) return;
  const removed = activeItem.value.items[index];
  activeItem.value.items.splice(index, 1);
  if (removed?.id === activeDropdownMenuItemId.value) {
    activeDropdownMenuItemId.value = activeItem.value.items[0]?.id ?? null;
  }
}

watch(
  activeItem,
  (item) => {
    if (!item?.props) return;
    if (item.type === 'qrcode-generator') {
      item.props.vcardInfo ||= {};
      item.props.wifiInfo ||= {
        ssid: '',
        encryption: 'WPA',
        hidden: false,
      };
    }
  },
  { immediate: true, deep: true },
);

// === 默认值动态选项：依赖 activeItem 的部分 ===
function refreshDefaultValueOptions() {
  const ds = activeItem.value?.dataSource;
  if (!ds || ds.type === 'static') {
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
    return;
  }
  if (ds.type === 'dict' && ds.dictCode) {
    loadDefaultValueDictOptions(ds.dictCode);
  } else if (ds.type === 'dataSource' && ds.dataSourceCode) {
    loadDefaultValueDataSourceOptions(ds);
  } else if (
    ds.type === 'formData' &&
    ds.formCode &&
    hasFormDataLabelFields(ds) &&
    ds.formValueField
  ) {
    loadDefaultValueFormDataOptions(ds);
  } else {
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
  }
}

const defaultValueOptionsForSelect = computed(() => {
  const ds = activeItem.value?.dataSource;
  if (!ds || ds.type === 'static') {
    return activeItem.value?.options || [];
  }
  return defaultValueDynamicOptions.value;
});

const isSelectLikeDefaultValueComponent = computed(() => {
  const type = activeItem.value?.type;
  return type === 'select' || type === 'radio' || type === 'checkbox' || type === 'transfer';
});

const isMultipleOptionDefaultValue = computed(() => {
  const item = activeItem.value;
  if (!item) return false;
  if (item.type === 'checkbox' || item.type === 'transfer') return true;
  return item.type === 'select' && !!item.props?.multiple;
});

const activeDefaultValueMode = computed({
  get: () =>
    activeItem.value?.defaultValueMode === 'index' ? 'index' : 'value',
  set: (mode: 'index' | 'value') => {
    if (!activeItem.value) return;
    if (mode === 'index') {
      activeItem.value.defaultValueMode = 'index';
    } else {
      delete activeItem.value.defaultValueMode;
    }
    delete activeItem.value.defaultValue;
  },
});

const defaultValueIndexPickerOptions = computed(() =>
  defaultValueOptionsForSelect.value.map((opt, idx) => ({
    label: $t('form-design.attribute.defaultValueIndexOptionLabel', {
      n: idx + 1,
      label: opt.label,
    }),
    value: idx + 1,
  })),
);

const COMPONENTS_WITH_OPTIONS = [
  'checkbox',
  'radio',
  'select',
  'cascader',
  'tree-select',
  'table-selector',
  'transfer',
];

watch(
  () => activeItem.value?.id,
  () => {
    if (activeItem.value?.type === 'transfer') {
      ensureTransferItem(activeItem.value);
    }
  },
  { immediate: true },
);

watch(
  () => {
    const item = activeItem.value;
    if (!item) return null;
    const ds = item.dataSource;
    const dsKey = ds
      ? `${ds.type}|${ds.dictCode || ''}|${ds.dataSourceCode || ''}|${ds.formCode || ''}|${getFormDataLabelFields(ds).join(',')}|${ds.formLabelSeparator || ''}|${ds.formValueField || ''}|${ds.formParentField || ''}`
      : 'static';
    return `${item.id}|${item.type}|${dsKey}`;
  },
  () => {
    if (
      activeItem.value &&
      COMPONENTS_WITH_OPTIONS.includes(activeItem.value.type)
    ) {
      refreshDefaultValueOptions();
    }
  },
  { immediate: true },
);

// 表单内边距联动：上下联动、左右联动
watch(
  () => formConf.value.formPaddingTop,
  (val) => {
    if (formConf.value.formPaddingLinked) {
      formConf.value.formPaddingBottom = val;
    }
  },
);
watch(
  () => formConf.value.formPaddingBottom,
  (val) => {
    if (formConf.value.formPaddingLinked) {
      formConf.value.formPaddingTop = val;
    }
  },
);
watch(
  () => formConf.value.formPaddingLeft,
  (val) => {
    if (formConf.value.formPaddingLinked) {
      formConf.value.formPaddingRight = val;
    }
  },
);
watch(
  () => formConf.value.formPaddingRight,
  (val) => {
    if (formConf.value.formPaddingLinked) {
      formConf.value.formPaddingLeft = val;
    }
  },
);
// 表单外边距联动
watch(
  () => formConf.value.formMarginTop,
  (val) => {
    if (formConf.value.formMarginLinked) {
      formConf.value.formMarginBottom = val;
    }
  },
);
watch(
  () => formConf.value.formMarginBottom,
  (val) => {
    if (formConf.value.formMarginLinked) {
      formConf.value.formMarginTop = val;
    }
  },
);
watch(
  () => formConf.value.formMarginLeft,
  (val) => {
    if (formConf.value.formMarginLinked) {
      formConf.value.formMarginRight = val;
    }
  },
);
watch(
  () => formConf.value.formMarginRight,
  (val) => {
    if (formConf.value.formMarginLinked) {
      formConf.value.formMarginLeft = val;
    }
  },
);

// 监听 activeItem：二次进入时自动预加载依赖的远程选项列表
// （否则仅 @focus 加载时，已选中的下拉会显示为空 / 仅显示 code）
watch(
  () =>
    [
      activeItem.value?.id,
      activeItem.value?.type,
      activeItem.value?.dataSource?.type,
      activeItem.value?.dataSource?.dictCode,
      activeItem.value?.dataSource?.dataSourceCode,
      activeItem.value?.dataSource?.formCode,
      activeItem.value?.formSelectorConfig?.formCode,
      buttonActionProps.value?.actionType,
      buttonActionProps.value?.actionDataSourceCode,
      buttonActionProps.value?.actionWorkflowId,
    ] as const,
  ([
    ,
    type,
    dsType,
    dictCode,
    dataSourceCode,
    dsFormCode,
    selectorFormCode,
    buttonActionType,
    buttonDsCode,
    buttonWorkflowId,
  ]) => {
    if (
      type === 'form-selector' ||
      dsType === 'formData' ||
      !!dsFormCode ||
      !!selectorFormCode
    ) {
      void loadPublishedFormList();
    }
    if (dsType === 'dict' || !!dictCode) {
      void loadDictList();
    }
    if (
      dsType === 'dataSource' ||
      !!dataSourceCode ||
      buttonActionType === 'dataSource' ||
      !!buttonDsCode
    ) {
      void loadDataSourceList();
    }
    if (buttonActionType === 'workflow' || !!buttonWorkflowId) {
      void loadWorkflowList();
    }
  },
  { immediate: true },
);

watch(
  () => activeItem.value?.formSelectorConfig?.formCode,
  (formCode) => {
    if (activeItem.value?.type === 'form-selector' && formCode) {
      void loadFormSelectorListViews(formCode);
    } else {
      formSelectorTargetListViews.value = [];
    }
  },
  { immediate: true },
);

// 监听数据源编码变化，自动加载数据源详情（获取参数定义）
watch(
  () => activeItem.value?.dataSource?.dataSourceCode,
  (code) => {
    if (code) {
      loadDataSourceDetail(code);
    } else {
      currentDataSourceDetail.value = null;
    }
  },
  { immediate: true },
);

// 表格选择器：数据源 / API 变更时自动探测可选列字段
watch(
  () => {
    if (activeItem.value?.type !== 'table-selector') return '';
    const ds = activeItem.value.dataSource;
    if (!ds) return '';
    const itemId = activeItem.value.id;
    if (ds.type === 'dataSource') {
      return [
        itemId,
        ds.dataSourceCode,
        JSON.stringify(ds.dataSourceParams || []),
        currentDataSourceDetail.value?.code,
        JSON.stringify(currentDataSourceDetail.value?.field_mapping || {}),
      ].join('|');
    }
    if (ds.type === 'api') {
      return [
        itemId,
        ds.apiUrl,
        ds.apiMethod,
        JSON.stringify(ds.apiParams || {}),
      ].join('|');
    }
    if (ds.type === 'static') {
      return [
        itemId,
        'static',
        JSON.stringify(activeItem.value.options || []),
      ].join('|');
    }
    return '';
  },
  (signature) => {
    if (!signature) {
      tableSelectorProbedFields.value = [];
      return;
    }
    void probeTableSelectorFields();
  },
  { immediate: true },
);

// 判断当前组件是否在子表单内
const isInsideSubTable = computed(() => {
  if (!activeId.value) return false;
  let isInside = false;

  function traverse(items: any[], inside: boolean): boolean {
    if (!items || !Array.isArray(items)) return false;
    for (const item of items) {
      if (item.id === activeId.value) {
        isInside = inside;
        return true;
      }

      const childInside = inside || item.type === 'sub-table';

      if (item.columns) {
        for (const col of item.columns) {
          if (traverse(col.children || [], childInside)) return true;
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          if (traverse(subItem.children || [], childInside)) return true;
        }
      }
      if (item.children && traverse(item.children, childInside)) return true;
    }
    return false;
  }

  traverse(formConf.value?.items || [], false);
  return isInside;
});

// 后端自动处理的系统字段（禁止选择，标注"自动处理"）
const AUTO_HANDLED_FIELDS = new Set([
  'sys_create_datetime',
  'sys_creator_id',
  'sys_dept_id',
  'sys_modifier_id',
  'sys_update_datetime',
]);

// 判断字段是否为系统字段（主键、ID、外键）
const isSystemField = (field: any, foreignKey?: string) => {
  return (
    field.isPrimaryKey ||
    field.name.toLowerCase() === 'id' ||
    (foreignKey && field.name === foreignKey)
  );
};

// 判断字段是否为自动处理字段（后端自动处理）
const isAutoHandledField = (fieldName: string) => {
  return AUTO_HANDLED_FIELDS.has(fieldName);
};

/** 步骤进度字段候选（主表数值/整型字段优先） */
const mainTableProgressFields = computed(() => {
  const numericPattern =
    /int|serial|number|decimal|numeric|float|double|real|money|smallint|bigint|tinyint/i;
  return (dataSource.value.mainTable?.fields || [])
    .filter((f) => !isAutoHandledField(f.name))
    .map((f) => ({
      label: `${f.name} (${f.comment || f.type})`,
      value: f.name,
      isNumeric: numericPattern.test(f.type || ''),
    }))
    .sort((a, b) => Number(b.isNumeric) - Number(a.isNumeric));
});

// 可选字段列表（包含主键、ID、外键，但标记为系统字段；自动处理字段禁止选择）
const availableFields = computed(() => {
  if (isInsideSubTable.value) {
    // 子表单内，显示所有从表的字段（包括主键、ID、外键）
    return (dataSource.value.subTables || []).flatMap((t) =>
      t.fields.map((f) => {
        const autoHandled = isAutoHandledField(f.name);
        const systemField = isSystemField(f, t.foreignKey);
        let labelSuffix = '';
        if (autoHandled) {
          labelSuffix = ` [${$t('form-design.attribute.autoHandled')}]`;
        } else if (systemField) {
          labelSuffix = ` [${$t('form-design.attribute.system')}]`;
        }
        return {
          ...f,
          label: `${f.name} (${f.comment}) - [${t.tableName}]${labelSuffix}`,
          value: f.name,
          tableType: 'sub',
          foreignKey: t.foreignKey,
          isSystemField: systemField,
          isAutoHandled: autoHandled,
          disabled: autoHandled,
        };
      }),
    );
  } else {
    // 主表字段（包括主键、ID）
    return (dataSource.value.mainTable?.fields || []).map((f) => {
      const autoHandled = isAutoHandledField(f.name);
      const systemField = isSystemField(f);
      let labelSuffix = '';
      if (autoHandled) {
        labelSuffix = ` [${$t('form-design.attribute.autoHandled')}]`;
      } else if (systemField) {
        labelSuffix = ` [${$t('form-design.attribute.system')}]`;
      }
      return {
        ...f,
        label: `${f.name} (${f.comment})${labelSuffix}`,
        value: f.name,
        tableType: 'main',
        isSystemField: systemField,
        isAutoHandled: autoHandled,
        disabled: autoHandled,
      };
    });
  }
});

// 根据组件类型和字段标签自动生成占位提示
const generatePlaceholder = (type: string, label: string): string => {
  if (!label) return '';
  // 选择类组件用“请选择”
  const selectTypes = [
    'select',
    'cascader',
    'tree-select',
    'radio',
    'checkbox',
    'date',
    'time',
    'color',
    'rate',
    'slider',
    'dept-selector',
    'user-selector',
    'role-selector',
    'post-selector',
    'cron-selector',
    'image-selector',
    'file-selector',
    'region-selector',
    'table-selector',
    'form-selector',
  ];
  // 自动生成类组件不需要占位提示
  const autoTypes = [
    'code-generator',
    'current-user',
    'current-datetime',
    'formula-input',
    'linked-field',
  ];
  if (autoTypes.includes(type)) {
    return $t('form-design.attribute.systemAutoGenerate');
  }
  // 图片压缩上传：`placeholder` 在组件里渲染成「投放区标题」（不是输入框里的人灰提示），
  // 自动生成的「请输入 + 字段名」是错文案 —— 不生成，返回空串由组件回落到自带文案（本地补丁 §069）
  const noPlaceholderTypes = ['image-compress-upload'];
  if (noPlaceholderTypes.includes(type)) {
    return '';
  }
  if (selectTypes.includes(type)) {
    return $t('common.selectPlaceholder') + label;
  }
  return $t('common.placeholder') + label;
};

// 字段变更处理
const onFieldChange = (val: string) => {
  if (!activeItem.value) return;

  const field = availableFields.value.find((f) => f.value === val);
  if (field) {
    // 自动同步属性
    // 如果当前 Label 是默认值或空，才覆盖
    // 或者始终覆盖？为了体验，既然选了字段，通常期望同步 Label
    activeItem.value.label = field.comment || field.name;

    // 自动填充占位提示
    if (activeItem.value.props) {
      activeItem.value.props.placeholder = generatePlaceholder(
        activeItem.value.type,
        activeItem.value.label,
      );
    }

    if (activeItem.value.type === 'input' && field.type) {
      // 解析长度
      const match = field.type.match(/\((\d+)\)/);
      if (match && match[1] && activeItem.value.props) {
        activeItem.value.props.maxlength = Number.parseInt(match[1], 10);
      }
    }

    ElMessage.success(
      $t('form-design.message.fieldLinked', { name: field.name }),
    );
  }
};

// 根据字段类型映射组件类型
const getComponentTypeByFieldType = (fieldType: string) => {
  const type = fieldType.toLowerCase();
  if (
    type.includes('int') ||
    type.includes('decimal') ||
    type.includes('numeric') ||
    type.includes('float') ||
    type.includes('double')
  ) {
    return 'input-number';
  }
  if (
    type.includes('datetime') ||
    type.includes('timestamp') ||
    type.includes('date')
  ) {
    return 'date';
  }
  if (type.includes('text') || type.includes('long') || type.includes('blob')) {
    return 'textarea';
  }
  if (type.includes('bool') || type.includes('tinyint(1)')) {
    return 'switch';
  }
  return 'input';
};

const onStepsProgressFieldChange = (fieldName: string) => {
  if (!activeItem.value || activeItem.value.type !== 'steps') return;
  if (!fieldName) return;
  if (!activeItem.value.props.progressMode) {
    activeItem.value.props.progressMode = 'readonly';
  }
  if (
    activeItem.value.props.progressBase === undefined ||
    activeItem.value.props.progressBase === null ||
    activeItem.value.props.progressBase === ''
  ) {
    activeItem.value.props.progressBase = 1;
  }
};

// 子表单关联从表变更处理
const onSubTableLinkChange = (tableName: string) => {
  if (!activeItem.value || activeItem.value.type !== 'sub-table') return;

  const subTable = dataSource.value.subTables.find(
    (t) => t.tableName === tableName,
  );
  if (subTable) {
    // 自动更新子表单的 field 和 label
    activeItem.value.field = subTable.tableName;
    activeItem.value.label = subTable.alias || subTable.tableName;
    ElMessage.success(
      $t('form-design.message.tableLinked', { name: subTable.tableName }),
    );
  }
};

const subTableAutoRowColumnCandidates = computed(() => {
  if (activeItem.value?.type !== 'sub-table') return [];
  return (activeItem.value.children || [])
    .filter(
      (col: any) =>
        col.field &&
        ['checkbox', 'radio', 'select'].includes(col.type) &&
        ((col.dataSource?.type && col.dataSource.type !== 'static') ||
          (Array.isArray(col.options) && col.options.length > 0)),
    )
    .map((col: any) => ({
      field: col.field,
      label: col.label || col.field,
    }));
});

/** 主表（根层级，不进入任何子表内部）的字段名集合 */
const mainFormFields = computed<Set<string>>(() => {
  const set = new Set<string>();
  const walk = (list: any[]) => {
    list?.forEach((item: any) => {
      if (!item) return;
      // 子表内部字段不算主表字段
      if (item.type === 'sub-table') return;
      if (item.field) set.add(item.field);
      item.columns?.forEach((col: any) => walk(col.children || []));
      item.items?.forEach((sub: any) => walk(sub.children || []));
      if (item.children) walk(item.children);
    });
  };
  walk(formConf.value?.items || []);
  return set;
});

/**
 * 「同步主表字段」的候选：子表列里与主表同名的字段。（本地补丁 §023）
 * risky = 系统列 / 值关联列 / 子表脚本列 / 按选项生成行的源列
 */
const autoFillFieldCandidates = computed(() => {
  if (activeItem.value?.type !== 'sub-table') return [];
  const main = mainFormFields.value;
  return (activeItem.value.children || [])
    .filter((c: any) => c?.field && main.has(c.field))
    .map((c: any) => ({
      value: c.field as string,
      label: `${c.label || c.field}（${c.field}）`,
      risky: isRiskyAutoFillColumn(c, activeItem.value),
    }));
});

/** 同步字段名单（一行一个字段），直接读写 props.autoFillFields */
const autoFillRows = computed<string[]>({
  get: () => {
    const item = activeItem.value;
    if (!item) return [];
    if (Array.isArray(item.props?.autoFillFields)) {
      return item.props.autoFillFields;
    }
    // 旧配置（inheritMainFields: true，无新 key）→ 展开成同名列
    if (item.props?.inheritMainFields) {
      const main = mainFormFields.value;
      return (item.children || [])
        .filter(
          (c: any) =>
            c?.field && main.has(c.field) && !isRiskyAutoFillColumn(c, item),
        )
        .map((c: any) => c?.field);
    }
    return [];
  },
  set: (v) => {
    const item = activeItem.value;
    if (!item) return;
    if (!item.props) item.props = {};
    item.props.autoFillFields = v;
    // 用户一旦编辑名单就废掉旧开关，避免清空名单后被旧开关偷偷恢复
    item.props.inheritMainFields = false;
  },
});

/** 第 idx 行的下拉选项：已被其它行选中的字段不再出现；风险列保留但禁用 */
function autoFillOptionsFor(idx: number) {
  const picked = new Set(autoFillRows.value.filter((_, j) => j !== idx));
  return autoFillFieldCandidates.value
    .map((c: any) => ({ ...c, disabled: c.risky }))
    .filter((c: any) => !picked.has(c.value));
}

/** 末行还没选值时不许继续添加（避免堆一排空行） */
const autoFillLastRowEmpty = computed(() => {
  const rows = autoFillRows.value;
  return rows.length > 0 && !rows[rows.length - 1];
});

/** 是否还有能真正选上的字段（风险列禁用，不算数） */
const autoFillHasLeft = computed(() => {
  const picked = new Set(autoFillRows.value.filter(Boolean));
  return autoFillFieldCandidates.value.some(
    (c: any) => !c.risky && !picked.has(c.value),
  );
});

const canAddAutoFillRow = computed(
  () => !autoFillLastRowEmpty.value && autoFillHasLeft.value,
);

/** 禁用原因是「所有字段都已添加」（而不是末行还没选值）→ 显示灰字 */
const autoFillExhausted = computed(
  () => !autoFillLastRowEmpty.value && !autoFillHasLeft.value,
);

function addAutoFillRow() {
  autoFillRows.value = [...autoFillRows.value, ''];
}

function removeAutoFillRow(idx: number) {
  const next = [...autoFillRows.value];
  next.splice(idx, 1);
  autoFillRows.value = next;
}

function setAutoFillRow(idx: number, value: any) {
  const next = [...autoFillRows.value];
  next[idx] = value ?? '';
  autoFillRows.value = next;
}

/** 已配置但当前子表/主表里已不存在的字段（列被删或改名）→ 黄字提示 */
const autoFillMissingFields = computed(() => {
  const exists = new Set(
    autoFillFieldCandidates.value.map((c: any) => c.value),
  );
  return autoFillRows.value.filter((f) => f && !exists.has(f));
});

/** 已配置但属于风险列的字段（多为旧配置残留）→ 黄字提示 */
const autoFillRiskyFields = computed(() => {
  const risky = new Set(
    autoFillFieldCandidates.value
      .filter((c: any) => c.risky)
      .map((c: any) => c.value),
  );
  return autoFillRows.value.filter((f) => f && risky.has(f));
});

/** 可作为嵌套孙表的其它从表（排除自身） */
const nestedChildTableCandidates = computed(() => {
  if (activeItem.value?.type !== 'sub-table') return [];
  const self = activeItem.value.field;
  return (dataSource.value.subTables || []).filter(
    (t) => t.tableName && t.tableName !== self,
  );
});

function getNestedChildFkFieldCandidates(childTable: string) {
  const table = dataSource.value.subTables.find(
    (t) => t.tableName === childTable,
  );
  return table?.fields || [];
}

function ensureNestedChildDialogDefaults(row: Record<string, any>) {
  if (!row) return;
  if (row.dialogWidth === undefined || row.dialogWidth === null || row.dialogWidth === '') {
    row.dialogWidth = '860px';
  }
  if (
    row.dialogContentHeight === undefined ||
    row.dialogContentHeight === null ||
    row.dialogContentHeight === ''
  ) {
    row.dialogContentHeight = '480px';
  }
  if (typeof row.dialogFullscreen !== 'boolean') {
    row.dialogFullscreen = false;
  }
  if (typeof row.dialogDraggable !== 'boolean') {
    row.dialogDraggable = true;
  }
  if (typeof row.dialogCloseOnClickModal !== 'boolean') {
    row.dialogCloseOnClickModal = false;
  }
  if (typeof row.dialogCloseOnPressEscape !== 'boolean') {
    row.dialogCloseOnPressEscape = true;
  }
}

function ensureNestedChildTablesArray() {
  if (!activeItem.value || activeItem.value.type !== 'sub-table') return;
  if (!activeItem.value.props) activeItem.value.props = {};
  if (!Array.isArray(activeItem.value.props.nestedChildTables)) {
    activeItem.value.props.nestedChildTables = [];
  }
  for (const row of activeItem.value.props.nestedChildTables) {
    ensureNestedChildDialogDefaults(row);
  }
}

watch(
  () =>
    activeItem.value?.type === 'sub-table'
      ? activeItem.value.props?.nestedChildTables
      : null,
  () => {
    if (activeItem.value?.type === 'sub-table') {
      ensureNestedChildTablesArray();
    }
  },
  { immediate: true },
);

function addNestedChildTable() {
  ensureNestedChildTablesArray();
  activeItem.value!.props.nestedChildTables.push(
    createNestedChildTableConfig({
      buttonText: $t('form-design.attribute.subTable.nestedButtonTextPlaceholder'),
    }),
  );
}

function removeNestedChildTable(index: number) {
  ensureNestedChildTablesArray();
  activeItem.value!.props.nestedChildTables.splice(index, 1);
}

function onNestedChildTableChange(index: number, tableName: string) {
  ensureNestedChildTablesArray();
  const row = activeItem.value!.props.nestedChildTables[index];
  if (!row) return;
  row.childTable = tableName || '';
  const fields = getNestedChildFkFieldCandidates(tableName);
  if (
    row.parentFkField &&
    !fields.some((f) => f.name === row.parentFkField)
  ) {
    row.parentFkField = '';
  }
  // 默认尝试 `${父表}_id`
  if (!row.parentFkField && activeItem.value?.field) {
    const guess = `${activeItem.value.field}_id`;
    if (fields.some((f) => f.name === guess)) {
      row.parentFkField = guess;
    }
  }
}

// 自动填充子表单字段
const autoFillSubTableFields = () => {
  if (!activeItem.value || activeItem.value.type !== 'sub-table') return;

  const tableName = activeItem.value.field;
  const subTable = dataSource.value.subTables.find(
    (t) => t.tableName === tableName,
  );

  if (!subTable) {
    ElMessage.warning($t('form-design.message.selectSubTableFirst'));
    return;
  }

  // 生成子表单的子组件（包括主键、ID、外键，但设为禁用）
  const newChildren = subTable.fields.map((field) => {
    const type = getComponentTypeByFieldType(field.type);
    const isSystem = isSystemField(field, subTable.foreignKey);
    return store.cloneComponent({
      type,
      label: field.comment || field.name,
      field: field.name,
      props: {
        placeholder: isSystem
          ? $t('form-design.attribute.systemAutoGenerate')
          : $t('common.placeholder') + (field.comment || field.name),
        width: '100%',
        disabled: isSystem, // 系统字段默认禁用
      },
      isSystemField: isSystem,
    });
  });

  // 确保 children 数组存在
  if (!activeItem.value.children) {
    activeItem.value.children = [];
  }

  // 追加新字段（不覆盖已有的）
  const existingFields = new Set(
    activeItem.value.children.map((c: any) => c.field),
  );
  const fieldsToAdd = newChildren.filter((c) => !existingFields.has(c.field));

  if (fieldsToAdd.length === 0) {
    ElMessage.info($t('form-design.message.noNewFields'));
    return;
  }

  activeItem.value.children.push(...fieldsToAdd);
  ElMessage.success(
    $t('form-design.message.fieldsAdded', { count: fieldsToAdd.length }),
  );
};

// 检查当前组件是否有该属性
const hasProp = (propName: string) => {
  if (!activeItem.value) return false;
  return (
    activeItem.value.props &&
    Object.prototype.hasOwnProperty.call(activeItem.value.props, propName)
  );
};

// 选项管理（options 缺失时兜底为空数组，保证「添加选项」可用）
const ensureStaticOptions = () => {
  if (!activeItem.value) return;
  if (!Array.isArray(activeItem.value.options)) {
    activeItem.value.options = [];
  }
};

const addOption = () => {
  if (!activeItem.value) return;
  ensureStaticOptions();
  activeItem.value.options.push({
    label: `${$t('form-design.attribute.addOption')} ${activeItem.value.options.length + 1}`,
    value: activeItem.value.options.length + 1,
  });
};

const removeOption = (index: number) => {
  if (!activeItem.value || !Array.isArray(activeItem.value.options)) return;
  activeItem.value.options.splice(index, 1);
};

// 栅格列管理
const redistributeGridSpan = () => {
  if (
    !activeItem.value ||
    activeItem.value.type !== 'grid' ||
    !activeItem.value.columns
  ) {
    return;
  }

  const columnCount = activeItem.value.columns.length;
  const averageSpan = Math.floor(24 / columnCount);
  const remainder = 24 % columnCount;

  activeItem.value.columns.forEach((col: any, index: number) => {
    // 前 remainder 列多分配 1 个单位
    col.span = averageSpan + (index < remainder ? 1 : 0);
  });
};

const addGridColumn = () => {
  if (!activeItem.value || !activeItem.value.columns) return;

  activeItem.value.columns.push({ span: 12, children: [] });
  redistributeGridSpan();
};

const removeGridColumn = (index: number) => {
  if (!activeItem.value || !activeItem.value.columns) return;
  if (activeItem.value.columns.length <= 1) return;

  activeItem.value.columns.splice(index, 1);
  redistributeGridSpan();
};

// 校验规则相关
const REG_PATTERNS = [
  { label: $t('form-design.attribute.custom'), pattern: 'custom', message: '' },
  {
    label: $t('form-design.attribute.mobile'),
    pattern: String.raw`/^1[3-9]\d{9}$/`,
    message:
      $t('form-design.attribute.mobile') +
      $t('form-design.attribute.errorMessageSuffix'),
  },
  {
    label: $t('form-design.attribute.email'),
    pattern: String.raw`/^[\w-]+(\.[\w-]+)*@[\w-]+(\.[\w-]+)+$/`,
    message:
      $t('form-design.attribute.email') +
      $t('form-design.attribute.errorMessageSuffix'),
  },
  {
    label: $t('form-design.attribute.idCard'),
    pattern: String.raw`/^[1-9]\d{5}(18|19|20)\d{2}((0[1-9])|(1[0-2]))(([0-2][1-9])|10|20|30|31)\d{3}[0-9Xx]$/`,
    message:
      $t('form-design.attribute.idCard') +
      $t('form-design.attribute.errorMessageSuffix'),
  },
  {
    label: $t('form-design.attribute.url'),
    pattern: String.raw`/^((https?|ftp|file):\/\/)?([\da-z\.-]+)\.([a-z\.]{2,6})([\/\w \.-]*)*\/?$/`,
    message:
      $t('form-design.attribute.url') +
      $t('form-design.attribute.errorMessageSuffix'),
  },
  {
    label: $t('form-design.attribute.integer'),
    pattern: String.raw`/^-?\d+$/`,
    message: $t('common.placeholder') + $t('form-design.attribute.integer'),
  },
  {
    label: $t('form-design.attribute.number'),
    pattern: String.raw`/^-?\d+(\.\d+)?$/`,
    message: $t('common.placeholder') + $t('form-design.attribute.number'),
  },
  {
    label: $t('form-design.attribute.code'),
    pattern: String.raw`/^[a-z][a-z0-9_]*$/`,
    message:
      $t('form-design.attribute.code') +
      $t('form-design.attribute.errorMessageSuffix'),
  },
];

const isLayoutComponent = computed(() => {
  if (!activeItem.value) return false;
  return LAYOUT_TYPES.has(activeItem.value.type);
});

/** 布局类组件不展示字段绑定、标签等通用表单项属性 */
const showCommonFieldProps = computed(() => {
  if (!activeItem.value) return false;
  return !LAYOUT_TYPES.has(activeItem.value.type);
});

/** 显隐相关属性（隐藏开关、显示/隐藏条件），布局组件同样需要 */
const showVisibilityProps = computed(() => !!activeItem.value);

/** 是否展示「操作属性」分组（子表单等无此项配置的类型不展示） */
const showOperationPropsSection = computed(() => {
  if (!activeItem.value || isLayoutComponent.value) return false;
  if (activeItem.value.type === 'sub-table') return false;
  return true;
});

// 不支持默认值的组件类型（布局、自动生成、计算类、文件类等）
const NO_DEFAULT_VALUE_TYPES = new Set([
  'ai-image-ocr',
  'alert',
  'code-generator',
  'cron-selector',
  'current-datetime',
  'current-user',
  'file-selector',
  'formula-input',
  'image-compress-upload',
  'image-selector',
  'linked-field',
  'rich-text',
  'zq-mark',
  'signature-pad',
  'sub-table',
  ...LAYOUT_TYPES,
]);

const supportsDefaultValue = computed(() => {
  if (!activeItem.value) return false;
  return !NO_DEFAULT_VALUE_TYPES.has(activeItem.value.type);
});

// 需要显示正则校验的组件类型（仅文本输入类）
const REGEX_VALIDATION_TYPES = new Set(['input', 'textarea']);

const showValidation = computed(() => {
  if (!activeItem.value) return false;
  const type = activeItem.value.type;
  // 只有文本输入类组件才显示正则校验
  return REGEX_VALIDATION_TYPES.has(type);
});

const addRegRule = () => {
  if (!activeItem.value) return;
  if (!activeItem.value.regList) {
    activeItem.value.regList = [];
  }
  activeItem.value.regList.push({ pattern: '', message: '' });
};

function updateZqMarkShowToolbar(value: boolean) {
  if (!activeItem.value || activeItem.value.type !== 'zq-mark') return;
  activeItem.value.props.showToolbar = value;
  activeItem.value.props.showChromeBar = value;
}

type ZqMarkOutlineMode = 'left' | 'right' | 'hidden';

function getZqMarkOutlineMode(
  props: Record<string, unknown> | undefined | null,
): ZqMarkOutlineMode {
  if (!props?.outlineDefaultVisible) return 'hidden';
  return props.outlineDefaultPosition === 'right' ? 'right' : 'left';
}

function updateZqMarkOutlineMode(mode: ZqMarkOutlineMode) {
  if (!activeItem.value || activeItem.value.type !== 'zq-mark') return;
  if (mode === 'hidden') {
    activeItem.value.props.outlineDefaultVisible = false;
    return;
  }
  activeItem.value.props.outlineDefaultVisible = true;
  activeItem.value.props.outlineDefaultPosition = mode;
}

const handlePatternChange = (val: string, rule: any) => {
  if (val === 'custom') {
    rule.pattern = '';
    rule.message = '';
    return;
  }
  const pattern = REG_PATTERNS.find((p) => p.pattern === val);
  if (pattern) {
    rule.pattern = pattern.pattern;
    rule.message = pattern.message;
  }
};

// 获取规则对应的 Select 值（预设正则返回对应值，否则返回 'custom'）
const getPatternSelectValue = (pattern: string) => {
  if (!pattern) return 'custom';
  const found = REG_PATTERNS.find(
    (p) => p.pattern === pattern && p.pattern !== 'custom',
  );
  return found ? found.pattern : 'custom';
};

// 唯一性校验：支持的组件类型
const UNIQUE_CHECK_TYPES = new Set([
  'code-generator',
  'input',
  'input-number',
  'money-input',
  'select',
  'textarea',
]);

// 是否显示唯一性校验
const showUniqueCheck = computed(() => {
  if (!activeItem.value) return false;
  return UNIQUE_CHECK_TYPES.has(activeItem.value.type);
});

// 跨字段校验：支持的组件类型
const CROSS_VALIDATION_TYPES = new Set([
  'date',
  'input-number',
  'money-input',
  'rate',
  'slider',
]);

// 是否显示跨字段校验
const showCrossValidation = computed(() => {
  if (!activeItem.value) return false;
  return CROSS_VALIDATION_TYPES.has(activeItem.value.type);
});

// 跨字段校验运算符
const crossValidationOperators = computed(() => {
  const isDate = activeItem.value?.type === 'date';
  return [
    {
      value: 'gt',
      label: isDate
        ? $t('form-design.attribute.crossValidation.afterTarget')
        : $t('form-design.attribute.crossValidation.greaterThan'),
    },
    {
      value: 'gte',
      label: isDate
        ? $t('form-design.attribute.crossValidation.afterOrEqualTarget')
        : $t('form-design.attribute.crossValidation.greaterThanOrEqual'),
    },
    {
      value: 'lt',
      label: isDate
        ? $t('form-design.attribute.crossValidation.beforeTarget')
        : $t('form-design.attribute.crossValidation.lessThan'),
    },
    {
      value: 'lte',
      label: isDate
        ? $t('form-design.attribute.crossValidation.beforeOrEqualTarget')
        : $t('form-design.attribute.crossValidation.lessThanOrEqual'),
    },
    { value: 'eq', label: $t('form-design.attribute.crossValidation.equalTo') },
    {
      value: 'ne',
      label: $t('form-design.attribute.crossValidation.notEqualTo'),
    },
  ];
});

// 收集可比较的字段（同类型：日期对日期，数字对数字）
const crossValidationFields = computed(() => {
  if (!activeItem.value) return [];
  const currentType = activeItem.value.type;
  const currentField = activeItem.value.field;
  const fields: Array<{ field: string; label: string }> = [];

  const dateTypes = new Set(['current-datetime', 'date']);
  const numberTypes = new Set([
    'formula-input',
    'input-number',
    'money-input',
    'rate',
    'slider',
  ]);

  const isDateType = dateTypes.has(currentType);
  const matchTypes = isDateType ? dateTypes : numberTypes;

  function collect(items: any[]) {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      if (
        matchTypes.has(item.type) &&
        item.field &&
        item.field !== currentField
      ) {
        fields.push({ field: item.field, label: item.label || item.field });
      }
      if (item.columns) {
        for (const col of item.columns) collect(col.children || []);
      }
      if (item.items) {
        for (const subItem of item.items) collect(subItem.children || []);
      }
      if (item.children && item.type !== 'sub-table') {
        collect(item.children);
      }
    }
  }

  collect(formConf.value?.items || []);
  return fields;
});

function addCrossValidation() {
  if (!activeItem.value) return;
  if (!activeItem.value.props.crossValidations) {
    activeItem.value.props.crossValidations = [];
  }
  activeItem.value.props.crossValidations.push({
    targetField: '',
    operator: 'lte',
    message: '',
  });
}

function removeCrossValidation(index: number) {
  if (!activeItem.value?.props.crossValidations) return;
  activeItem.value.props.crossValidations.splice(index, 1);
}

// 获取当前数据来源类型
const currentDataSourceType = computed(() => {
  if (!activeItem.value) return 'static';
  return activeItem.value.dataSource?.type || 'static';
});

// 切换数据来源类型
const handleDataSourceTypeChange = (
  val: boolean | number | string | undefined,
) => {
  if (!activeItem.value || !val) return;
  const type = val as DataSourceType;

  // 切换数据源类型时清理默认值（旧默认值可能与新数据源不兼容）
  delete activeItem.value.defaultValue;
  delete activeItem.value.defaultValueMode;

  if (type === 'static') {
    activeItem.value.dataSource = undefined;
    // 保留已配置的静态 options；仅缺失时兜底为空数组
    ensureStaticOptions();
    defaultValueDynamicOptions.value = [];
    defaultValueTreeOptions.value = [];
  } else {
    // 保留 options：切回静态后仍可恢复；运行时非静态走 dataSource，不会用到 options
    // 初始化 dataSource 配置
    activeItem.value.dataSource = {
      type,
      labelField: 'label',
      valueField: 'value',
      descField: '',
      childrenField: 'children',
      apiMethod: 'GET',
    };

    // 如果是字典模式，加载字典列表
    if (type === 'dict') {
      loadDictList();
    }
    // 如果是数据源模式，加载数据源列表
    if (type === 'dataSource') {
      loadDataSourceList();
    }
    // 如果是表单数据模式，加载已发布表单列表
    if (type === 'formData') {
      loadPublishedFormList();
    }
  }
};

// 添加表单数据过滤条件
const addFormDataFilter = () => {
  if (!activeItem.value?.dataSource) return;
  if (!activeItem.value.dataSource.formFilters) {
    activeItem.value.dataSource.formFilters = [];
  }
  activeItem.value.dataSource.formFilters.push({
    targetField: '',
    sourceField: '',
    filterType: 'eq',
  } as FormDataFilter);
};

// 删除表单数据过滤条件
const removeFormDataFilter = (index: number) => {
  if (!activeItem.value?.dataSource?.formFilters) return;
  activeItem.value.dataSource.formFilters.splice(index, 1);
};

// 关联自动填充：可依赖字段（排除自身）
const dependableFieldsForReverseAutoFill = computed(() => {
  if (!activeItem.value?.field) return dependableFields.value;
  return dependableFields.value.filter(
    (f) => f.value !== activeItem.value!.field,
  );
});

const showReverseAutoFillForSelect = computed(
  () =>
    activeItem.value?.type === 'select' &&
    currentDataSourceType.value === 'formData',
);

const ensureReverseAutoFillConfig = () => {
  if (!activeItem.value) return;
  if (activeItem.value.type === 'form-selector') {
    if (!activeItem.value.formSelectorConfig) return;
    if (!activeItem.value.formSelectorConfig.reverseAutoFill) {
      activeItem.value.formSelectorConfig.reverseAutoFill =
        createDefaultReverseAutoFillConfig();
    }
    return;
  }
  if (
    activeItem.value.type === 'select' &&
    activeItem.value.dataSource?.type === 'formData'
  ) {
    if (!activeItem.value.dataSource.reverseAutoFill) {
      activeItem.value.dataSource.reverseAutoFill =
        createDefaultReverseAutoFillConfig();
    }
  }
};

const handleReverseAutoFillToggle = (enabled: boolean) => {
  if (!canConfigureReverseAutoFill(activeItem.value)) return;
  ensureReverseAutoFillConfig();
  const cfg = getReverseAutoFillConfig(activeItem.value);
  if (!cfg) return;
  cfg.enabled = enabled;
  if (enabled) {
    if (activeItem.value!.props?.enableValueLink) {
      activeItem.value!.props.enableValueLink = false;
      activeItem.value!.props.valueSourceField = '';
      activeItem.value!.props.valueDisplayField = '';
    }
    if (!activeItem.value!.props?.multiple) {
      if (!activeItem.value!.props) activeItem.value!.props = {};
      activeItem.value!.props.multiple = true;
      syncDefaultValueForMultipleChange(true);
      ElMessage.info($t('form-design.message.reverseAutoFillMultipleEnabled'));
    }
  }
};

/** 切换 select 等多选开关时，同步 defaultValue 标量/数组形态 */
function syncDefaultValueForMultipleChange(enabled: boolean) {
  if (!activeItem.value) return;
  const dv = activeItem.value.defaultValue;
  if (enabled) {
    if (dv !== undefined && dv !== null && dv !== '' && !Array.isArray(dv)) {
      activeItem.value.defaultValue = [dv];
    }
  } else {
    if (Array.isArray(dv)) {
      activeItem.value.defaultValue =
        dv.length > 0 ? dv[0] : undefined;
    }
    if (activeItem.value.props) {
      activeItem.value.props.collapseTags = false;
    }
  }
}

function handleSelectMultipleChange(enabled: boolean | number | string) {
  if (!activeItem.value) return;
  if (!activeItem.value.props) activeItem.value.props = {};
  const next = enabled === true || enabled === 1 || enabled === 'true';
  activeItem.value.props.multiple = next;
  syncDefaultValueForMultipleChange(next);
}

const addFormSelectorFilter = () => {
  if (!activeItem.value?.formSelectorConfig) return;
  if (!activeItem.value.formSelectorConfig.formFilters) {
    activeItem.value.formSelectorConfig.formFilters = [];
  }
  activeItem.value.formSelectorConfig.formFilters.push({
    targetField: '',
    sourceField: '',
    filterType: 'eq',
  } as FormDataFilter);
};

const removeFormSelectorFilter = (index: number) => {
  if (!activeItem.value?.formSelectorConfig?.formFilters) return;
  activeItem.value.formSelectorConfig.formFilters.splice(index, 1);
};

const syncReverseAutoFillToFilters = () => {
  const cfg = getReverseAutoFillConfig(activeItem.value);
  if (!cfg?.sourceField || !cfg?.targetField) {
    ElMessage.warning($t('form-design.attribute.reverseAutoFillSyncNeedFields'));
    return;
  }

  let filters: FormDataFilter[] | undefined;
  if (activeItem.value?.type === 'form-selector') {
    if (!activeItem.value.formSelectorConfig?.formFilters) {
      activeItem.value.formSelectorConfig!.formFilters = [];
    }
    activeItem.value.formSelectorConfig!.formFilterMode = 'fieldMapping';
    filters = activeItem.value.formSelectorConfig!.formFilters!;
  } else if (
    activeItem.value?.type === 'select' &&
    activeItem.value.dataSource?.type === 'formData'
  ) {
    if (!activeItem.value.dataSource.formFilters) {
      activeItem.value.dataSource.formFilters = [];
    }
    activeItem.value.dataSource.formFilterMode = 'fieldMapping';
    filters = activeItem.value.dataSource.formFilters;
  }

  if (!filters) return;

  const existing = filters.find(
    (f) =>
      f.sourceField === cfg.sourceField && f.targetField === cfg.targetField,
  );
  if (existing) {
    existing.filterType = cfg.filterType || 'eq';
  } else {
    filters.push({
      sourceField: cfg.sourceField,
      targetField: cfg.targetField,
      filterType: cfg.filterType || 'eq',
    });
  }
  ElMessage.success($t('form-design.message.reverseAutoFillFiltersSynced'));
};

// 获取表单中所有可依赖的字段（排除自身和布局组件）
const dependableFields = computed(() => {
  if (!activeItem.value) return [];

  const fields: { label: string; type?: string; value: string }[] = [];
  const currentId = activeItem.value.id;

  function collectFields(items: any[]) {
    if (!items || !Array.isArray(items)) return;
    for (const item of items) {
      // 排除自身、布局组件，以及未绑定字段名的组件
      if (
        item.field &&
        item.id !== currentId &&
        ![
          'alert',
          'collapse',
          'divider',
          'grid',
          'sub-table',
          'tabs',
          'zq-collapse',
          'zq-tabs',
          'timeline',
        ].includes(item.type)
      ) {
        fields.push({
          label: item.label || item.field,
          value: item.field,
          type: item.type, // 添加组件类型信息
        });
      }
      // 递归收集
      if (item.columns) {
        for (const col of item.columns) {
          collectFields(col.children || []);
        }
      }
      if (item.items) {
        for (const subItem of item.items) {
          collectFields(subItem.children || []);
        }
      }
      if (item.children && Array.isArray(item.children)) {
        collectFields(item.children);
      }
    }
  }

  collectFields(formConf.value?.items || []);
  return fields;
});
</script>

<template>
  <div
    class="attribute-panel flex h-full w-full flex-col rounded border-[var(--el-border-color)] bg-[var(--el-bg-color)]"
  >
    <div class="p-2">
      <ZqTabs v-model="activeTab" :items="tabItems" />
    </div>
    <div class="flex-1 overflow-hidden">
      <div v-if="activeTab === 'props'" class="h-full">
        <ElScrollbar v-if="activeItem" class="h-full">
          <div class="px-4 pb-4">
            <ElForm label-position="top" size="small">
              <ZqCollapsePanel
                class="mb-2"
                :title="$t('form-design.attribute.basicSettings')"
                :default-expanded="true"
              >
                <ElFormItem :label="$t('form-design.attribute.type')">
                  <ElSelect
                    :model-value="activeItem.type"
                    :placeholder="$t('form-design.attribute.type')"
                    filterable
                    class="w-full"
                    @change="handleTypeChange"
                  >
                    <ElOption
                      v-for="type in COMPONENT_TYPES"
                      :key="type.value"
                      :label="type.label"
                      :value="type.value"
                    />
                  </ElSelect>
                </ElFormItem>

                <ElFormItem
                  v-if="showCommonFieldProps"
                  :label="$t('form-design.attribute.field')"
                >
                  <div class="flex w-full items-center gap-1">
                    <ElSelect
                      v-model="activeItem.field"
                      filterable
                      allow-create
                      default-first-option
                      :placeholder="$t('form-design.attribute.field')"
                      class="flex-1"
                      @change="onFieldChange"
                    >
                      <ElOption
                        v-for="field in availableFields"
                        :key="field.value"
                        :label="field.label"
                        :value="field.value"
                        :disabled="field.disabled"
                      >
                        <div class="flex items-center justify-between">
                          <span>{{ field.value }}</span>
                          <span
                            class="text-xs text-[var(--el-text-color-secondary)]"
                            >{{ field.comment }}</span>
                        </div>
                      </ElOption>
                    </ElSelect>
                  </div>
                </ElFormItem>

                <ElFormItem
                  v-if="showCommonFieldProps"
                  :label="$t('form-design.attribute.label')"
                >
                  <ElInput v-model="activeItem.label" />
                </ElFormItem>

                <ElFormItem
                  v-if="showCommonFieldProps"
                  :label="$t('form-design.attribute.hideLabel')"
                >
                  <ElSwitch v-model="activeItem.hideLabel" />
                </ElFormItem>

                <ElFormItem
                  v-if="showCommonFieldProps"
                  :label="$t('form-design.attribute.labelPosition')"
                >
                  <ElRadioGroup v-model="activeItem.labelPosition" size="small">
                    <ElRadioButton label="">
                      {{ $t('form-design.attribute.followForm') }}
                    </ElRadioButton>
                    <ElRadioButton label="left">
                      {{ $t('form-design.attribute.location.left') }}
                    </ElRadioButton>
                    <ElRadioButton label="right">
                      {{ $t('form-design.attribute.location.right') }}
                    </ElRadioButton>
                    <ElRadioButton label="top">
                      {{ $t('form-design.attribute.location.top') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>

                <ElFormItem
                  v-if="showVisibilityProps"
                  :label="$t('form-design.attribute.isHidden')"
                >
                  <ElSwitch v-model="activeItem.isHidden" />
                </ElFormItem>

                <!-- 通用属性 -->
                <ElFormItem
                  :label="$t('form-design.attribute.width')"
                  v-if="hasProp('width') && activeItem.type !== 'switch' && activeItem.type !== 'code-editor' && activeItem.type !== 'json-visual-editor'"
                >
                  <ElInput v-model="activeItem.props.width" />
                </ElFormItem>

                <ElFormItem
                  :label="$t('form-design.attribute.placeholder')"
                  v-if="hasProp('placeholder')"
                >
                  <ElInput v-model="activeItem.props.placeholder" />
                </ElFormItem>

                <ElFormItem
                  v-if="!isLayoutComponent"
                  :label="$t('form-design.attribute.helpText')"
                >
                  <ElSwitch v-model="activeItem.props.showHelp" />
                </ElFormItem>
                <template
                  v-if="!isLayoutComponent && activeItem.props.showHelp"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.helpDisplayMode')"
                  >
                    <ElRadioGroup
                      v-model="activeItem.props.helpDisplayMode"
                      size="small"
                    >
                      <ElRadioButton value="text">
                        {{ $t('form-design.attribute.helpModeText') }}
                      </ElRadioButton>
                      <ElRadioButton value="icon">
                        {{ $t('form-design.attribute.helpModeIcon') }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.helpContent')">
                    <ElInput
                      v-model="activeItem.props.helpText"
                      type="textarea"
                      :rows="2"
                      :placeholder="
                        $t('form-design.attribute.helpTextPlaceholder')
                      "
                    />
                  </ElFormItem>
                </template>
              </ZqCollapsePanel>

              <!-- Input / Textarea 特有属性 -->
              <template v-if="['input', 'textarea'].includes(activeItem.type)">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.textProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.maxlength')">
                    <ElInputNumber
                      v-model="activeItem.props.maxlength"
                      :min="0"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.rows')"
                    v-if="activeItem.type === 'textarea'"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.rows"
                      :min="1"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.showWordLimit')"
                  >
                    <ElSwitch v-model="activeItem.props.showWordLimit" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.readonly')">
                    <ElSwitch v-model="activeItem.props.readonly" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.password')"
                    v-if="activeItem.type === 'input'"
                  >
                    <ElSwitch v-model="activeItem.props.showPassword" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.type === 'input'"
                    :label="$t('form-design.attribute.autoUppercase')"
                  >
                    <ElSwitch
                      v-model="activeItem.props.autoUppercase"
                      @change="
                        (val: boolean) => {
                          if (val) activeItem.props.autoLowercase = false;
                        }
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.type === 'input'"
                    :label="$t('form-design.attribute.autoLowercase')"
                  >
                    <ElSwitch
                      v-model="activeItem.props.autoLowercase"
                      @change="
                        (val: boolean) => {
                          if (val) activeItem.props.autoUppercase = false;
                        }
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.type === 'input'"
                    :label="$t('form-design.attribute.trimSpace')"
                  >
                    <ElSelect
                      v-model="activeItem.props.trimSpace"
                      class="w-full"
                      :placeholder="$t('form-design.attribute.trimSpaceNone')"
                    >
                      <ElOption
                        :label="$t('form-design.attribute.trimSpaceNone')"
                        value="none"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.trimSpaceLeading')"
                        value="leading"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.trimSpaceTrailing')"
                        value="trailing"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.trimSpaceBoth')"
                        value="both"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.type === 'input'"
                    :label="$t('form-design.attribute.showAddon')"
                  >
                    <ElSwitch v-model="activeItem.props.showAddon" />
                  </ElFormItem>
                  <template
                    v-if="
                      activeItem.type === 'input' && activeItem.props.showAddon
                    "
                  >
                    <ElFormItem
                      :label="$t('form-design.attribute.addonBefore')"
                    >
                      <ElInput
                        v-model="activeItem.props.addonBefore"
                        :placeholder="
                          $t('form-design.attribute.addonPlaceholder')
                        "
                        clearable
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.addonAfter')">
                      <ElInput
                        v-model="activeItem.props.addonAfter"
                        :placeholder="
                          $t('form-design.attribute.addonPlaceholder')
                        "
                        clearable
                      />
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 虚拟字段（独立于值关联） -->
              <template v-if="supportsVirtualField">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.virtualFieldProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.isVirtualField')"
                  >
                    <ElSwitch v-model="activeItem.props.isVirtualField" />
                  </ElFormItem>
                  <div
                    v-if="activeItem.props.isVirtualField"
                    class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.virtualFieldTip') }}
                  </div>
                </ZqCollapsePanel>
              </template>

              <!-- 值关联设置（适用于输入类组件） -->
              <template v-if="supportsValueLink">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.valueLinkProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.enableValueLink')"
                  >
                    <ElSwitch v-model="activeItem.props.enableValueLink" />
                  </ElFormItem>
                  <template v-if="activeItem.props.enableValueLink">
                    <ElFormItem
                      :label="$t('form-design.attribute.linkedSourceField')"
                    >
                      <ElSelect
                        v-model="activeItem.props.valueSourceField"
                        :placeholder="
                          $t('form-design.attribute.selectSourceField')
                        "
                        filterable
                        clearable
                        class="w-full"
                      >
                        <ElOption
                          v-for="field in linkedFieldSourceFields"
                          :key="field.field"
                          :label="`${field.label} (${field.field})`"
                          :value="field.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.linkedDisplayField')"
                    >
                      <ElSelect
                        v-model="activeItem.props.valueDisplayField"
                        :placeholder="
                          $t('form-design.attribute.displayFieldPlaceholder')
                        "
                        filterable
                        allow-create
                        clearable
                        class="w-full"
                        :disabled="!activeItem.props.valueSourceField"
                      >
                        <ElOption
                          v-for="field in linkedFieldDisplayFields"
                          :key="field.field"
                          :label="`${field.label} (${field.field})`"
                          :value="field.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <div
                      class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.valueLinkTip') }}
                    </div>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 公式计算设置（适用于数字类组件） -->
              <template v-if="supportsFormula">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.formulaCalcProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.enableFormula')"
                  >
                    <ElSwitch v-model="activeItem.props.enableFormula" />
                  </ElFormItem>
                  <template v-if="activeItem.props.enableFormula">
                    <ElFormItem :label="$t('form-design.attribute.formula')">
                      <ElInput
                        v-model="activeItem.props.formula"
                        type="textarea"
                        :rows="3"
                        :placeholder="
                          $t('form-design.attribute.formulaPlaceholder')
                        "
                      />
                    </ElFormItem>
                    <div
                      class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.formulaTip') }}
                    </div>
                    <!-- 可用字段列表（分组显示） -->
                    <div class="mb-2">
                      <div class="mb-1 text-xs font-medium">
                        {{ $t('form-design.attribute.availableFields') }}
                      </div>
                      <template
                        v-for="group in formulaFieldGroups"
                        :key="group.group"
                      >
                        <div
                          class="mb-1 mt-2 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ group.group }}
                        </div>
                        <div class="flex flex-wrap gap-1">
                          <ElTag
                            v-for="field in group.fields"
                            :key="field.field"
                            size="small"
                            class="cursor-pointer"
                            @click="
                              insertFormulaField(
                                field.field,
                                field.isSubTableField,
                              )
                            "
                          >
                            {{ field.label }} ({{
                              field.isSubTableField ? 'SUM' : ''
                            }}{{ '{' }}{{ field.field }}{{ '}' }}）
                          </ElTag>
                        </div>
                      </template>
                      <div
                        v-if="
                          formulaAvailableFields.length === 0 &&
                          formulaDateFields.length === 0
                        "
                        class="text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.attribute.noAvailableFields') }}
                      </div>
                    </div>
                    <!-- 日期差值计算（DATEDIFF） -->
                    <div v-if="formulaDateFields.length >= 2" class="mb-2">
                      <!-- <div class="mb-1 text-xs font-medium">{{ $t('form-design.attribute.dateDiffTitle') }}</div> -->
                      <div
                        class="mb-1 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.dateDiffTip') }}
                      </div>
                      <div class="flex flex-col gap-2">
                        <ElSelect
                          v-model="dateDiffEndField"
                          :placeholder="
                            $t('form-design.attribute.dateDiffEndField')
                          "
                          size="small"
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in formulaDateFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                        <ElSelect
                          v-model="dateDiffStartField"
                          :placeholder="
                            $t('form-design.attribute.dateDiffStartField')
                          "
                          size="small"
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in formulaDateFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                        <ElSelect
                          v-model="dateDiffUnit"
                          :placeholder="
                            $t('form-design.attribute.dateDiffUnit')
                          "
                          size="small"
                          class="w-full"
                        >
                          <ElOption label="days" value="days" />
                          <ElOption label="hours" value="hours" />
                          <ElOption label="minutes" value="minutes" />
                        </ElSelect>
                        <ElButton
                          size="small"
                          type="primary"
                          plain
                          :disabled="!dateDiffEndField || !dateDiffStartField"
                          @click="
                            insertDateDiffFormula(
                              dateDiffEndField,
                              dateDiffStartField,
                              dateDiffUnit,
                            )
                          "
                        >
                          {{ $t('form-design.attribute.insertDateDiff') }}
                        </ElButton>
                      </div>
                    </div>
                    <ElFormItem :label="$t('form-design.attribute.precision')">
                      <ElInputNumber
                        v-model="activeItem.props.formulaPrecision"
                        :min="0"
                        :max="10"
                        controls-position="right"
                      />
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 富文本特有属性 -->
              <template v-if="activeItem.type === 'rich-text'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.richTextProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.minHeight')">
                    <ElInputNumber
                      v-model="activeItem.props.minHeight"
                      :min="100"
                      :max="800"
                      :step="50"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.maxHeight')">
                    <ElInputNumber
                      v-model="activeItem.props.maxHeight"
                      :min="200"
                      :max="1200"
                      :step="50"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <template v-if="activeItem.props.toolbarConfig?.insert">
                    <div
                      class="mt-3 border-t border-[var(--el-border-color-lighter)] pt-3"
                    >
                      <div
                        class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.toolbar') }}
                      </div>
                      <ElFormItem :label="$t('form-design.attribute.url')">
                        <ElSwitch
                          v-model="activeItem.props.toolbarConfig.insert.link"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.material.components.image')"
                      >
                        <ElSwitch
                          v-model="activeItem.props.toolbarConfig.insert.image"
                        />
                      </ElFormItem>
                      <ElFormItem :label="$t('common.table')">
                        <ElSwitch
                          v-model="activeItem.props.toolbarConfig.insert.table"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.material.components.file')"
                      >
                        <ElSwitch
                          v-model="
                            activeItem.props.toolbarConfig.insert.attachment
                          "
                        />
                      </ElFormItem>
                      <ElFormItem :label="$t('common.video')">
                        <ElSwitch
                          v-model="activeItem.props.toolbarConfig.insert.video"
                        />
                      </ElFormItem>
                    </div>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- Select 特有属性 -->
              <template v-if="activeItem.type === 'select'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.selectProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.filterable')">
                    <ElSwitch v-model="activeItem.props.filterable" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch
                      :model-value="activeItem.props.multiple"
                      @update:model-value="handleSelectMultipleChange"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.collapseTags')"
                    v-if="activeItem.props.multiple"
                  >
                    <ElSwitch v-model="activeItem.props.collapseTags" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- Transfer 特有属性 -->
              <template v-if="activeItem.type === 'transfer'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.transferProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.filterable')">
                    <ElSwitch v-model="activeItem.props.filterable" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.filterPlaceholder')"
                  >
                    <ElInput v-model="activeItem.props.filterPlaceholder" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.transferTitlesLeft')"
                  >
                    <ElInput v-model="activeItem.props.titles[0]" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.transferTitlesRight')"
                  >
                    <ElInput v-model="activeItem.props.titles[1]" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.targetOrder')">
                    <ElRadioGroup v-model="activeItem.props.targetOrder">
                      <ElRadioButton value="original">
                        {{ $t('form-design.attribute.targetOrderOriginal') }}
                      </ElRadioButton>
                      <ElRadioButton value="push">
                        {{ $t('form-design.attribute.targetOrderPush') }}
                      </ElRadioButton>
                      <ElRadioButton value="unshift">
                        {{ $t('form-design.attribute.targetOrderUnshift') }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.panelHeight')">
                    <ElInputNumber
                      v-model="activeItem.props.panelHeight"
                      :min="200"
                      :max="600"
                      :step="10"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.minSelected')">
                    <ElInputNumber
                      v-model="activeItem.transferConfig.minSelected"
                      :min="0"
                      :step="1"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.maxSelected')">
                    <ElInputNumber
                      v-model="activeItem.transferConfig.maxSelected"
                      :min="1"
                      :step="1"
                    />
                  </ElFormItem>
                  <ZqCollapsePanel
                    class="mb-2 mt-2"
                    :title="$t('form-design.attribute.propAliases')"
                    :default-expanded="true"
                    :bordered="false"
                  >
                    <ElFormItem :label="$t('form-design.attribute.propAliasKey')">
                      <ElInput v-model="activeItem.props.propAliases.key" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.propAliasLabel')">
                      <ElInput v-model="activeItem.props.propAliases.label" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.propAliasDisabled')">
                      <ElInput v-model="activeItem.props.propAliases.disabled" />
                    </ElFormItem>
                  </ZqCollapsePanel>
                </ZqCollapsePanel>
              </template>
              <!-- 选项配置 (针对 Select/Radio/Checkbox/Cascader/TreeSelect/TableSelector/Transfer) -->
              <div
                v-if="
                  [
                    'select',
                    'radio',
                    'checkbox',
                    'cascader',
                    'tree-select',
                    'table-selector',
                    'transfer',
                  ].includes(activeItem.type)
                "
                class="mt-4"
              >
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.dataConfig')"
                  :default-expanded="true"
                >
                  <!-- 数据来源类型选择 - 单选按钮 -->
                  <ElFormItem label="">
                    <ElRadioGroup
                      :model-value="currentDataSourceType"
                      @change="handleDataSourceTypeChange"
                      class="flex flex-wrap"
                    >
                      <ElRadioButton
                        v-for="opt in DATA_SOURCE_OPTIONS"
                        :key="opt.value"
                        :value="opt.value"
                      >
                        {{ opt.label }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>

                  <!-- 静态数据配置 -->
                  <template v-if="currentDataSourceType === 'static'">
                    <div class="mb-2 flex items-center justify-between">
                      <span class="text-xs">{{
                        $t('form-design.attribute.optionsList')
                      }}</span>
                      <ElButton
                        type="primary"
                        link
                        size="small"
                        @click="addOption"
                        v-if="
                          [
                            'select',
                            'radio',
                            'checkbox',
                            'table-selector',
                            'transfer',
                          ].includes(activeItem.type)
                        "
                      >
                        {{ $t('form-design.attribute.addOption') }}
                      </ElButton>
                    </div>

                    <!-- 简单列表编辑 (Select/Radio/Checkbox/TableSelector) -->
                    <draggable
                      v-if="
                        [
                          'select',
                          'radio',
                          'checkbox',
                          'table-selector',
                          'transfer',
                        ].includes(activeItem.type)
                      "
                      v-model="activeItem.options"
                      item-key="value"
                      handle=".handle"
                      :animation="200"
                    >
                      <template #item="{ element, index }">
                        <div class="mb-2 flex items-center gap-2">
                          <ElIcon
                            class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                          >
                            <Rank />
                          </ElIcon>
                          <ElInput
                            v-model="element.label"
                            placeholder="Label"
                            size="small"
                          />
                          <ElInput
                            v-model="element.value"
                            placeholder="Value"
                            size="small"
                          />
                          <ElButton
                            type="danger"
                            link
                            size="small"
                            @click="removeOption(index)"
                          >
                            <ElIcon class="w-4"><Delete /></ElIcon>
                          </ElButton>
                        </div>
                      </template>
                    </draggable>

                    <!-- 复杂树形编辑 (Cascader/TreeSelect) -->
                    <div v-else class="flex flex-col gap-2">
                      <div
                        class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.selectNodeTip') }}
                      </div>
                      <ElButton
                        type="primary"
                        plain
                        class="w-full"
                        @click="showOptionsEditor = true"
                      >
                        <ElIcon class="mr-1 h-4 w-4"><Edit /></ElIcon>
                        {{ $t('form-design.attribute.dataSource') }}
                      </ElButton>
                    </div>
                  </template>

                  <!-- 字典数据配置 -->
                  <template v-else-if="currentDataSourceType === 'dict'">
                    <ElFormItem :label="$t('form-design.attribute.dictData')">
                      <ElSelect
                        v-model="activeItem.dataSource!.dictCode"
                        :placeholder="$t('form-design.attribute.dictData')"
                        filterable
                        :loading="loadingDict"
                        class="w-full"
                        @focus="() => loadDictList()"
                      >
                        <ElOption
                          v-for="dict in dictList"
                          :key="dict.code"
                          :label="dict.name"
                          :value="dict.code"
                        >
                          <div class="flex w-full items-center justify-between">
                            <span>{{ dict.name }}</span>
                            <span
                              class="ml-2 text-xs text-[var(--el-text-color-secondary)]"
                              >{{ dict.code }}</span>
                          </div>
                        </ElOption>
                      </ElSelect>
                    </ElFormItem>
                  </template>

                  <!-- 数据源配置 -->
                  <template v-else-if="currentDataSourceType === 'dataSource'">
                    <ElFormItem :label="$t('form-design.attribute.dataSource')">
                      <ElSelect
                        v-model="activeItem.dataSource!.dataSourceCode"
                        :placeholder="$t('form-design.attribute.dataSource')"
                        filterable
                        :loading="loadingDataSource"
                        class="w-full"
                        @focus="() => loadDataSourceList()"
                      >
                        <ElOption
                          v-for="ds in dataSourceList"
                          :key="ds.code"
                          :label="ds.name"
                          :value="ds.code"
                        >
                          <div class="flex w-full items-center justify-between">
                            <span>{{ ds.name }}</span>
                            <div class="ml-2 flex items-center gap-1">
                              <ElTag
                                v-if="ds.result_type"
                                size="small"
                                type="primary"
                              >
                                {{ getResultTypeLabel(ds.result_type) }}
                              </ElTag>
                              <span
                                class="text-xs text-[var(--el-text-color-secondary)]"
                                >{{ ds.code }}</span>
                            </div>
                          </div>
                        </ElOption>
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      v-if="currentDataSourceDetail?.db_connection"
                      :label="$t('form-design.attribute.dataSourceDbConnection')"
                    >
                      <ElTag size="small" type="info">
                        {{ currentDataSourceDetail.db_connection }}
                      </ElTag>
                    </ElFormItem>
                    <ElAlert
                      v-if="dataSourceConnectionMismatch"
                      type="warning"
                      :closable="false"
                      show-icon
                      class="mb-2"
                    >
                      <template #title>
                        <span class="text-xs">
                          {{
                            $t('form-design.attribute.dataSourceConnectionMismatch', {
                              ds: currentDataSourceDetail?.db_connection || 'default',
                              form: props.formDbConfig || 'default',
                            })
                          }}
                        </span>
                      </template>
                    </ElAlert>
                    <!-- 对象转选项配置 -->
                    <ElFormItem
                      :label="$t('form-design.attribute.objectToOptions')"
                    >
                      <ElSwitch
                        v-model="activeItem.dataSource!.objectToOptions"
                        size="small"
                      />
                    </ElFormItem>
                    <div
                      v-if="activeItem.dataSource?.objectToOptions"
                      class="mb-2 rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.objectToOptionsTip') }}
                    </div>
                    <ElFormItem
                      v-if="activeItem.dataSource?.objectToOptions"
                      :label="$t('form-design.attribute.objectExcludeFields')"
                    >
                      <ElSelect
                        v-model="activeItem.dataSource!.objectExcludeFields"
                        multiple
                        filterable
                        allow-create
                        default-first-option
                        size="small"
                        class="w-full"
                        :placeholder="
                          $t(
                            'form-design.attribute.objectExcludeFieldsPlaceholder',
                          )
                        "
                      />
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.dataSource?.objectToOptions"
                      :label="$t('form-design.attribute.objectLabelMaxLength')"
                    >
                      <ElInputNumber
                        v-model="activeItem.dataSource!.objectLabelMaxLength"
                        :min="0"
                        :max="500"
                        :placeholder="
                          $t(
                            'form-design.attribute.objectLabelMaxLengthPlaceholder',
                          )
                        "
                        size="small"
                        class="w-full"
                        controls-position="right"
                      />
                    </ElFormItem>
                    <!-- 字段映射配置（对象转选项模式下隐藏） -->
                    <template v-if="!activeItem.dataSource?.objectToOptions">
                      <div
                        class="mb-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                      >
                        {{ $t('form-design.attribute.mapping') }}
                      </div>
                      <ElFormItem
                        :label="$t('form-design.attribute.formLabelField')"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.labelField"
                          placeholder="label"
                          size="small"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.formValueField')"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.valueField"
                          placeholder="value"
                          size="small"
                        />
                      </ElFormItem>
                      <ElFormItem
                        v-if="activeItem.type !== 'table-selector'"
                        :label="$t('form-design.attribute.formDescField')"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.descField"
                          :placeholder="
                            $t('form-design.attribute.selectDescField')
                          "
                          size="small"
                          clearable
                        />
                      </ElFormItem>
                      <ElFormItem
                        v-if="
                          ['cascader', 'tree-select'].includes(activeItem.type)
                        "
                        :label="$t('form-design.attribute.nodeProps')"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.childrenField"
                          placeholder="children"
                          size="small"
                        />
                      </ElFormItem>
                      <div
                        class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        <p>{{ $t('form-design.attribute.mappingTip') }}</p>
                      </div>
                    </template>

                    <!-- 数据源参数配置 -->
                    <template
                      v-if="activeItem.dataSource?.dataSourceParams?.length"
                    >
                      <div
                        class="mb-2 mt-3 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                      >
                        {{ $t('form-design.attribute.paramConfig') }}
                      </div>
                      <div
                        v-for="(param, index) in activeItem.dataSource
                          .dataSourceParams"
                        :key="param.name"
                        class="mb-3 rounded border border-[var(--el-border-color)] p-2"
                      >
                        <div class="mb-2 flex items-center justify-between">
                          <span class="text-sm font-medium">
                            {{ param.name }}
                            <span
                              v-if="param.label && param.label !== param.name"
                              class="text-xs text-[var(--el-text-color-secondary)]"
                              >({{ param.label }})</span
                            >
                            <span
                              v-if="param.required"
                              class="text-[var(--el-color-danger)]"
                              >*</span
                            >
                          </span>
                          <ElTag size="small" type="info">
                            {{ param.type || 'string' }}
                          </ElTag>
                        </div>
                        <div
                          v-if="
                            param.default !== undefined && param.default !== ''
                          "
                          class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ $t('form-design.attribute.defaultValue') }}:
                          {{ param.default }}
                        </div>
                        <ElFormItem
                          :label="$t('form-design.attribute.paramValueSource')"
                          class="mb-2"
                        >
                          <ElSelect
                            v-model="param.valueSource"
                            size="small"
                            class="w-full"
                          >
                            <ElOption
                              v-for="opt in PARAM_VALUE_SOURCE_OPTIONS"
                              :key="opt.value"
                              :label="opt.label"
                              :value="opt.value"
                            />
                          </ElSelect>
                        </ElFormItem>
                        <!-- 固定值 -->
                        <ElFormItem
                          v-show="param.valueSource === 'fixed'"
                          :label="$t('form-design.attribute.paramFixedValue')"
                        >
                          <ElInput
                            v-model="param.fixedValue"
                            size="small"
                            :placeholder="
                              param.default !== undefined
                                ? String(param.default)
                                : ''
                            "
                          />
                        </ElFormItem>
                        <!-- 表单字段 -->
                        <ElFormItem
                          v-show="param.valueSource === 'field'"
                          :label="$t('form-design.attribute.paramSourceField')"
                        >
                          <ElSelect
                            v-model="param.sourceField"
                            size="small"
                            filterable
                            clearable
                            class="w-full"
                            :placeholder="
                              $t('form-design.attribute.selectField')
                            "
                          >
                            <ElOption
                              v-for="field in allFormFields"
                              :key="field.field"
                              :label="`${field.label} (${field.field})`"
                              :value="field.field"
                            />
                          </ElSelect>
                        </ElFormItem>
                        <!-- 搜索输入 -->
                        <div
                          v-show="param.valueSource === 'search'"
                          class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ $t('form-design.attribute.paramSearchTip') }}
                        </div>
                      </div>
                    </template>
                    <div
                      v-else-if="loadingDataSourceDetail"
                      class="mt-2 text-center text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('common.loading') }}
                    </div>
                  </template>

                  <!-- 表单数据配置 -->
                  <template v-else-if="currentDataSourceType === 'formData'">
                    <ElFormItem :label="$t('form-design.attribute.formData')">
                      <ElSelect
                        v-model="activeItem.dataSource!.formCode"
                        :placeholder="$t('form-design.attribute.selectForm')"
                        filterable
                        :loading="loadingPublishedForms"
                        class="w-full"
                        @focus="() => loadPublishedFormList()"
                      >
                        <ElOption
                          v-for="form in publishedFormList"
                          :key="form.code"
                          :label="form.name"
                          :value="form.code"
                        >
                          <div class="flex w-full items-center justify-between">
                            <span>{{ form.name }}</span>
                            <span class="ml-2 flex items-center gap-2 text-xs text-[var(--el-text-color-secondary)]">
                              <ElTag
                                v-if="isExternalPublishedForm(form)"
                                size="small"
                                type="info"
                                effect="plain"
                              >
                                {{
                                  $t('form-manager.sharedFromApp', {
                                    app: form.application_name || form.application_id,
                                  })
                                }}
                              </ElTag>
                              <span>{{ form.code }}</span>
                            </span>
                          </div>
                        </ElOption>
                      </ElSelect>
                    </ElFormItem>
                    <template v-if="activeItem.dataSource?.formCode">
                      <div
                        class="mb-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                      >
                        {{ $t('form-design.attribute.mapping') }}
                      </div>
                      <ElFormItem
                        :label="$t('form-design.attribute.formLabelField')"
                      >
                        <ElSelect
                          v-model="formDataLabelFieldsModel"
                          :placeholder="
                            $t('form-design.attribute.selectLabelFields')
                          "
                          filterable
                          multiple
                          collapse-tags
                          collapse-tags-tooltip
                          :loading="loadingPublishedForms"
                          :disabled="
                            loadingPublishedForms &&
                            selectedFormFields.length === 0
                          "
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in selectedFormFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                        <div
                          class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ $t('form-design.attribute.labelFieldsTip') }}
                        </div>
                      </ElFormItem>
                      <ElFormItem
                        v-if="formDataLabelFieldsModel.length > 1"
                        :label="$t('form-design.attribute.labelSeparator')"
                      >
                        <ElInput
                          v-model="formDataLabelSeparatorModel"
                          :placeholder="DEFAULT_LABEL_SEPARATOR"
                          maxlength="10"
                          class="w-full"
                        />
                        <div
                          class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ $t('form-design.attribute.labelSeparatorTip') }}
                        </div>
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.formValueField')"
                      >
                        <ElSelect
                          v-model="activeItem.dataSource!.formValueField"
                          :placeholder="
                            $t('form-design.attribute.selectValueField')
                          "
                          filterable
                          :loading="loadingPublishedForms"
                          :disabled="
                            loadingPublishedForms &&
                            selectedFormFields.length === 0
                          "
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in selectedFormFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                      </ElFormItem>
                      <ElFormItem
                        v-if="activeItem.type !== 'table-selector'"
                        :label="$t('form-design.attribute.formDescField')"
                      >
                        <ElSelect
                          v-model="activeItem.dataSource!.formDescField"
                          :placeholder="
                            $t('form-design.attribute.selectDescField')
                          "
                          filterable
                          clearable
                          :loading="loadingPublishedForms"
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in selectedFormFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                      </ElFormItem>
                      <!-- 级联/树形选择 树形数据配置 -->
                      <template
                        v-if="
                          ['cascader', 'tree-select'].includes(activeItem.type)
                        "
                      >
                        <div
                          class="mb-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                        >
                          {{ $t('form-design.attribute.cascaderTreeConfig') }}
                        </div>
                        <ElFormItem
                          :label="$t('form-design.attribute.formParentField')"
                        >
                          <ElSelect
                            v-model="activeItem.dataSource!.formParentField"
                            placeholder="parent_id"
                            filterable
                            clearable
                            class="w-full"
                          >
                            <ElOption
                              v-for="field in selectedFormFields"
                              :key="field.field"
                              :label="`${field.label} (${field.field})`"
                              :value="field.field"
                            />
                          </ElSelect>
                        </ElFormItem>
                        <div class="flex gap-2">
                          <ElFormItem
                            :label="$t('form-design.attribute.formLazyLoad')"
                            class="flex-1"
                          >
                            <ElSwitch
                              v-model="activeItem.dataSource!.formLazyLoad"
                              size="small"
                              :checked-value="true"
                              :unchecked-value="false"
                            />
                          </ElFormItem>
                        </div>
                        <div
                          class="mb-2 rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                        >
                          {{ $t('form-design.attribute.formCascaderTip') }}
                        </div>
                      </template>
                      <!-- 分页和搜索配置（级联/树形选择不显示搜索，懒加载时无法后端搜索，全量时用前端 filterable） -->
                      <div class="flex gap-2">
                        <ElFormItem
                          :label="$t('form-design.attribute.formPageSize')"
                          class="flex-1"
                        >
                          <ElInputNumber
                            v-model="activeItem.dataSource!.formPageSize"
                            :min="10"
                            :max="1000"
                            :step="10"
                            size="small"
                            class="w-full"
                            placeholder="100"
                          />
                        </ElFormItem>
                        <ElFormItem
                          v-if="
                            !['cascader', 'tree-select'].includes(
                              activeItem.type,
                            )
                          "
                          :label="$t('form-design.attribute.formEnableSearch')"
                          class="flex-1"
                        >
                          <ElSwitch
                            v-model="activeItem.dataSource!.formEnableSearch"
                            size="small"
                          />
                        </ElFormItem>
                      </div>
                      <div
                        v-if="
                          !['cascader', 'tree-select'].includes(
                            activeItem.type,
                          ) && activeItem.dataSource?.formEnableSearch
                        "
                        class="mb-2 rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.formSearchTip') }}
                      </div>
                      <FormDataSourceFilterEditor
                        v-if="activeItem.dataSource"
                        :settings="activeItem.dataSource"
                        :target-fields="selectedFormFields"
                        :form-fields="dependableFields"
                        :title="$t('form-design.attribute.formDataFilters')"
                        :tip="$t('form-design.attribute.formDataFiltersTip')"
                      />
                      <!-- select + 表单数据源：关联自动填充 -->
                      <template v-if="showReverseAutoFillForSelect">
                        <ZqCollapsePanel
                          class="mb-2 mt-4"
                          :title="$t('form-design.attribute.reverseAutoFillProps')"
                          :default-expanded="true"
                          :bordered="false"
                        >
                          <ElFormItem
                            :label="$t('form-design.attribute.enableReverseAutoFill')"
                          >
                            <ElSwitch
                              :model-value="
                                activeItem.dataSource?.reverseAutoFill?.enabled
                              "
                              @update:model-value="handleReverseAutoFillToggle"
                            />
                          </ElFormItem>
                          <template
                            v-if="activeItem.dataSource?.reverseAutoFill?.enabled"
                          >
                            <div class="text-muted-foreground mb-3 text-xs">
                              {{ $t('form-design.attribute.reverseAutoFillTip') }}
                            </div>
                            <ElFormItem
                              :label="
                                $t('form-design.attribute.reverseAutoFillSourceField')
                              "
                            >
                              <ElSelect
                                v-model="
                                  activeItem.dataSource!.reverseAutoFill!
                                    .sourceField
                                "
                                :placeholder="
                                  $t('form-design.attribute.selectSourceField')
                                "
                                filterable
                                class="w-full"
                                size="small"
                              >
                                <ElOption
                                  v-for="field in dependableFieldsForReverseAutoFill"
                                  :key="field.value"
                                  :label="field.label"
                                  :value="field.value"
                                />
                              </ElSelect>
                            </ElFormItem>
                            <ElFormItem
                              :label="
                                $t('form-design.attribute.reverseAutoFillTargetField')
                              "
                            >
                              <ElSelect
                                v-model="
                                  activeItem.dataSource!.reverseAutoFill!
                                    .targetField
                                "
                                :placeholder="
                                  $t('form-design.attribute.selectTargetField')
                                "
                                filterable
                                class="w-full"
                                size="small"
                                :disabled="selectedFormFields.length === 0"
                              >
                                <ElOption
                                  v-for="field in selectedFormFields"
                                  :key="field.field"
                                  :label="`${field.label} (${field.field})`"
                                  :value="field.field"
                                />
                              </ElSelect>
                            </ElFormItem>
                            <ElFormItem
                              :label="$t('form-design.attribute.formPageSize')"
                            >
                              <ElInputNumber
                                v-model="
                                  activeItem.dataSource!.reverseAutoFill!.pageSize
                                "
                                :min="1"
                                :max="5000"
                                controls-position="right"
                                class="w-full"
                                size="small"
                              />
                            </ElFormItem>
                            <ElFormItem
                              :label="
                                $t(
                                  'form-design.attribute.reverseAutoFillClearWhenEmpty',
                                )
                              "
                            >
                              <ElSwitch
                                v-model="
                                  activeItem.dataSource!.reverseAutoFill!
                                    .clearWhenEmpty
                                "
                              />
                            </ElFormItem>
                            <ElButton
                              type="primary"
                              link
                              size="small"
                              class="mb-3"
                              @click="syncReverseAutoFillToFilters"
                            >
                              {{
                                $t('form-design.attribute.reverseAutoFillSyncFilters')
                              }}
                            </ElButton>
                          </template>
                        </ZqCollapsePanel>
                      </template>
                      <div
                        class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        <p>{{ $t('form-design.attribute.formDataTip') }}</p>
                      </div>
                    </template>
                  </template>

                  <!-- API接口配置 -->
                  <template v-else-if="currentDataSourceType === 'api'">
                    <ElFormItem :label="$t('form-design.attribute.apiUrl')">
                      <ElInput
                        v-model="activeItem.dataSource!.apiUrl"
                        placeholder="/api/xxx/list"
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.apiMethod')">
                      <ElRadioGroup v-model="activeItem.dataSource!.apiMethod">
                        <ElRadioButton label="GET">GET</ElRadioButton>
                        <ElRadioButton label="POST">POST</ElRadioButton>
                      </ElRadioGroup>
                    </ElFormItem>
                    <div
                      class="mb-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                    >
                      {{ $t('form-design.attribute.mapping') }}
                    </div>
                    <div class="flex gap-2">
                      <ElFormItem
                        :label="$t('form-design.attribute.sourceField')"
                        class="flex-1"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.labelField"
                          placeholder="label"
                          size="small"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.targetField')"
                        class="flex-1"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.valueField"
                          placeholder="value"
                          size="small"
                        />
                      </ElFormItem>
                    </div>
                    <ElFormItem
                      v-if="
                        ['cascader', 'tree-select'].includes(activeItem.type)
                      "
                      :label="$t('form-design.attribute.nodeProps')"
                    >
                      <ElInput
                        v-model="activeItem.dataSource!.childrenField"
                        placeholder="children"
                        size="small"
                      />
                    </ElFormItem>
                    <div
                      class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      <p>{{ $t('form-design.attribute.apiTip') }}</p>
                      <code class="mt-1 block">[{ "label": "Option 1", "value": 1 }, ...]</code>
                    </div>
                  </template>

                  <!-- 依赖字段配置 -->
                  <template v-else-if="currentDataSourceType === 'dependent'">
                    <ElFormItem
                      :label="$t('form-design.attribute.dependField')"
                    >
                      <ElSelect
                        v-model="activeItem.dataSource!.dependField"
                        :placeholder="$t('form-design.attribute.dependField')"
                        class="w-full"
                      >
                        <ElOption
                          v-for="field in dependableFields"
                          :key="field.value"
                          :label="field.label"
                          :value="field.value"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.apiUrl')">
                      <ElInput
                        v-model="activeItem.dataSource!.apiUrl"
                        placeholder="/api/xxx/list"
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.paramName')">
                      <ElInput
                        v-model="activeItem.dataSource!.dependParamName"
                        :placeholder="
                          $t('form-design.attribute.paramNamePlaceholder')
                        "
                      />
                    </ElFormItem>
                    <div
                      class="mb-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                    >
                      {{ $t('form-design.attribute.mapping') }}
                    </div>
                    <div class="flex gap-2">
                      <ElFormItem
                        :label="$t('form-design.attribute.sourceField')"
                        class="flex-1"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.labelField"
                          placeholder="label"
                          size="small"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.targetField')"
                        class="flex-1"
                      >
                        <ElInput
                          v-model="activeItem.dataSource!.valueField"
                          placeholder="value"
                          size="small"
                        />
                      </ElFormItem>
                    </div>
                    <div
                      class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      <p>
                        {{ $t('form-design.attribute.dependTip1') }}
                      </p>
                      <p>{{ $t('form-design.attribute.dependTip2') }}</p>
                    </div>
                  </template>
                </ZqCollapsePanel>
              </div>
              <!-- Radio / Checkbox 特有属性 -->
              <template v-if="['radio', 'checkbox'].includes(activeItem.type)">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.optionStyle')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    v-if="activeItem.type === 'radio'"
                    :label="$t('form-design.attribute.buttonStyle')"
                  >
                    <ElSwitch v-model="activeItem.props.buttonStyle" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.showBorder')"
                    v-if="!activeItem.props.buttonStyle"
                  >
                    <ElSwitch v-model="activeItem.props.border" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- Date 特有属性 -->
              <template v-if="activeItem.type === 'date'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.dateProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.displayType')">
                    <ElSelect
                      v-model="activeItem.props.type"
                      @change="handleDateTypeChange"
                    >
                      <ElOption
                        :label="`${$t('form-design.material.components.date')} (date)`"
                        value="date"
                      />
                      <ElOption
                        :label="`${$t('form-design.attribute.week')} (week)`"
                        value="week"
                      />
                      <ElOption
                        :label="`${$t('form-design.attribute.month')} (month)`"
                        value="month"
                      />
                      <ElOption
                        :label="`${$t('form-design.attribute.year')} (year)`"
                        value="year"
                      />
                      <ElOption
                        :label="`${$t('form-design.attribute.datetime')} (datetime)`"
                        value="datetime"
                      />
                      <ElOption
                        :label="`${$t('form-design.attribute.dateRange')} (daterange)`"
                        value="daterange"
                      />
                      <ElOption
                        :label="`${$t(
                          'form-design.attribute.datetimeRange',
                        )} (datetimerange)`"
                        value="datetimerange"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.displayFormat')"
                  >
                    <ElInput v-model="activeItem.props.format" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.valueFormat')">
                    <ElInput v-model="activeItem.props.valueFormat" />
                  </ElFormItem>
                  <template v-if="activeItem.props.type?.includes('range')">
                    <ElFormItem :label="$t('form-design.attribute.separator')">
                      <ElInput v-model="activeItem.props.rangeSeparator" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.startPlaceholder')"
                    >
                      <ElInput v-model="activeItem.props.startPlaceholder" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.endPlaceholder')"
                    >
                      <ElInput v-model="activeItem.props.endPlaceholder" />
                    </ElFormItem>
                  </template>
                  <ElFormItem :label="$t('form-design.attribute.editable')">
                    <ElSwitch v-model="activeItem.props.editable" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="!activeItem.props.type?.includes('range')"
                    :label="$t('form-design.attribute.defaultNow')"
                  >
                    <ElSwitch
                      :model-value="!!activeItem.props.defaultNow"
                      @update:model-value="handleDefaultNowChange"
                    />
                    <div
                      class="mt-1 text-xs leading-relaxed text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.defaultNowHint') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.readonly')">
                    <ElSwitch v-model="activeItem.props.readonly" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.disabled')">
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>
                  <template v-if="!activeItem.props.type?.includes('range')">
                    <ElFormItem
                      :label="$t('form-design.attribute.dateLinkedField')"
                    >
                      <ElSelect
                        v-model="activeItem.props.dateLinkedField"
                        :placeholder="$t('ui.placeholder.select')"
                        clearable
                      >
                        <ElOption
                          v-for="f in dateLinkedFields"
                          :key="f.field"
                          :label="`${f.label} (${f.field})`"
                          :value="f.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.props.dateLinkedField"
                      :label="$t('form-design.attribute.dateLinkedRule')"
                    >
                      <ElSelect v-model="activeItem.props.dateLinkedRule">
                        <ElOption
                          :label="$t('form-design.attribute.dateLinkRule.lt')"
                          value="lt"
                        />
                        <ElOption
                          :label="$t('form-design.attribute.dateLinkRule.lte')"
                          value="lte"
                        />
                        <ElOption
                          :label="$t('form-design.attribute.dateLinkRule.gt')"
                          value="gt"
                        />
                        <ElOption
                          :label="$t('form-design.attribute.dateLinkRule.gte')"
                          value="gte"
                        />
                      </ElSelect>
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- Time 特有属性 -->
              <template v-if="activeItem.type === 'time'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.timeProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.displayFormat')"
                  >
                    <ElInput v-model="activeItem.props.format" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.valueFormat')">
                    <ElInput v-model="activeItem.props.valueFormat" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.arrowControl')">
                    <ElSwitch v-model="activeItem.props.arrowControl" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.defaultNow')">
                    <ElSwitch
                      :model-value="!!activeItem.props.defaultNow"
                      @update:model-value="handleDefaultNowChange"
                    />
                    <div
                      class="mt-1 text-xs leading-relaxed text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.defaultNowHint') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.readonly')">
                    <ElSwitch v-model="activeItem.props.readonly" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.disabled')">
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 数字/滑块相关属性 -->
              <template
                v-if="['input-number', 'slider'].includes(activeItem.type)"
              >
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.textProps')"
                  :default-expanded="true"
                >
                  <div class="mb-2 flex gap-2">
                    <ElFormItem
                      :label="$t('form-design.attribute.min')"
                      class="flex-1"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.min"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.max')"
                      class="flex-1"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.max"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                  </div>
                  <ElFormItem :label="$t('form-design.attribute.step')">
                    <ElInputNumber
                      v-model="activeItem.props.step"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>

                  <template v-if="activeItem.type === 'input-number'">
                    <ElFormItem :label="$t('form-design.attribute.precision')">
                      <ElInputNumber
                        v-model="activeItem.props.precision"
                        :min="0"
                        controls-position="right"
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.controls')">
                      <ElSwitch v-model="activeItem.props.controls" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.controlsPosition')"
                      v-if="activeItem.props.controls"
                    >
                      <ElRadioGroup v-model="activeItem.props.controlsPosition">
                        <ElRadioButton label="">
                          {{ $t('form-design.attribute.default') }}
                        </ElRadioButton>
                        <ElRadioButton label="right">
                          {{ $t('form-design.attribute.location.right') }}
                        </ElRadioButton>
                      </ElRadioGroup>
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.readonly')">
                      <ElSwitch v-model="activeItem.props.readonly" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.showAddon')">
                      <ElSwitch v-model="activeItem.props.showAddon" />
                    </ElFormItem>
                    <template v-if="activeItem.props.showAddon">
                      <ElFormItem
                        :label="$t('form-design.attribute.addonBefore')"
                      >
                        <ElInput
                          v-model="activeItem.props.addonBefore"
                          :placeholder="
                            $t('form-design.attribute.addonPlaceholder')
                          "
                          clearable
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.addonAfter')"
                      >
                        <ElInput
                          v-model="activeItem.props.addonAfter"
                          :placeholder="
                            $t('form-design.attribute.addonPlaceholder')
                          "
                          clearable
                        />
                      </ElFormItem>
                    </template>
                  </template>

                  <template v-if="activeItem.type === 'slider'">
                    <ElFormItem :label="$t('form-design.attribute.showInput')">
                      <ElSwitch v-model="activeItem.props.showInput" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.showStops')">
                      <ElSwitch v-model="activeItem.props.showStops" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.range')">
                      <ElSwitch v-model="activeItem.props.range" />
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 开关相关属性 -->
              <template v-if="activeItem.type === 'switch'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.switchProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.width')">
                    <ElInputNumber
                      v-model="activeItem.props.width"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.inlinePrompt')">
                    <ElSwitch v-model="activeItem.props.inlinePrompt" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.activeText')">
                    <ElInput v-model="activeItem.props.activeText" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.inactiveText')">
                    <ElInput v-model="activeItem.props.inactiveText" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 编码生成属性 -->
              <template v-if="activeItem.type === 'code-generator'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.codeGenerator.props')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.codeComposition.ruleMode')">
                    <ElRadioGroup
                      :model-value="activeItem.props.ruleVersion === 2"
                      @update:model-value="switchCodeGeneratorMode"
                    >
                      <ElRadioButton :value="true">
                        {{ $t('form-design.codeComposition.advancedMode') }}
                      </ElRadioButton>
                      <ElRadioButton :value="false">
                        {{ $t('form-design.codeComposition.simpleMode') }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>

                  <template v-if="isCodeGeneratorV2">
                    <ElFormItem :label="$t('form-design.codeComposition.title')">
                      <ElButton type="primary" plain class="w-full" @click="openCodeComposition">
                        {{ $t('form-design.codeComposition.configure') }}
                      </ElButton>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.codeGenerator.trigger.label')"
                    >
                      <ElSelect
                        v-model="activeItem.props.generateTrigger"
                        class="w-full"
                      >
                        <ElOption
                          value="deps_ready"
                          :label="$t('form-design.codeGenerator.trigger.depsReady')"
                        />
                        <ElOption
                          value="on_mount"
                          :label="$t('form-design.codeGenerator.trigger.onMount')"
                        />
                        <ElOption
                          value="on_submit"
                          :label="$t('form-design.codeGenerator.trigger.onSubmit')"
                        />
                        <ElOption
                          value="manual"
                          :label="$t('form-design.codeGenerator.trigger.manual')"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.codeReserved.manage')"
                    >
                      <ElButton
                        plain
                        class="w-full"
                        :disabled="!formCode || !activeItem.field"
                        @click="codeReservedVisible = true"
                      >
                        {{ $t('form-design.codeReserved.manage') }}
                      </ElButton>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.codeReserved.enabled')"
                    >
                      <ElSwitch v-model="activeItem.props.reservedEnabled" />
                    </ElFormItem>
                  </template>

                  <template v-else>
                  <ElFormItem
                    :label="$t('form-design.attribute.codeGenerator.prefix')"
                  >
                    <ElInput
                      v-model="activeItem.props.prefix"
                      :placeholder="
                        $t(
                          'form-design.attribute.codeGenerator.prefixPlaceholder',
                        )
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.codeGenerator.separator')"
                  >
                    <ElInput
                      v-model="activeItem.props.separator"
                      :placeholder="
                        $t(
                          'form-design.attribute.codeGenerator.separatorPlaceholder',
                        )
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.codeGenerator.generateMode')
                    "
                  >
                    <ElSelect
                      v-model="activeItem.props.generateMode"
                      class="w-full"
                    >
                      <ElOption
                        value="date_seq"
                        :label="
                          $t(
                            'form-design.attribute.codeGenerator.modes.date_seq',
                          )
                        "
                      />
                      <ElOption
                        value="datetime"
                        :label="
                          $t(
                            'form-design.attribute.codeGenerator.modes.datetime',
                          )
                        "
                      />
                      <ElOption
                        value="random"
                        :label="
                          $t('form-design.attribute.codeGenerator.modes.random')
                        "
                      />
                      <ElOption
                        value="uuid"
                        :label="
                          $t('form-design.attribute.codeGenerator.modes.uuid')
                        "
                      />
                      <ElOption
                        value="snowflake"
                        :label="
                          $t(
                            'form-design.attribute.codeGenerator.modes.snowflake',
                          )
                        "
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template
                    v-if="
                      activeItem.props.generateMode === 'date_seq' ||
                      activeItem.props.generateMode === 'datetime'
                    "
                  >
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.codeGenerator.dateFormat')
                      "
                    >
                      <ElSelect
                        v-model="activeItem.props.dateFormat"
                        class="w-full"
                      >
                        <ElOption
                          value="YYYYMMDD"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.dateFormats.YYYYMMDD',
                            )
                          "
                        />
                        <ElOption
                          value="YYMMDD"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.dateFormats.YYMMDD',
                            )
                          "
                        />
                        <ElOption
                          value="YYYYMM"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.dateFormats.YYYYMM',
                            )
                          "
                        />
                        <ElOption
                          value="YYMM"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.dateFormats.YYMM',
                            )
                          "
                        />
                      </ElSelect>
                    </ElFormItem>
                  </template>
                  <template v-if="activeItem.props.generateMode === 'date_seq'">
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.codeGenerator.seqLength')
                      "
                    >
                      <ElInputNumber
                        v-model="activeItem.props.seqLength"
                        :min="1"
                        :max="10"
                        controls-position="right"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.codeGenerator.seqResetRule')
                      "
                    >
                      <ElSelect
                        v-model="activeItem.props.seqResetRule"
                        class="w-full"
                      >
                        <ElOption
                          value="daily"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.resetRules.daily',
                            )
                          "
                        />
                        <ElOption
                          value="monthly"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.resetRules.monthly',
                            )
                          "
                        />
                        <ElOption
                          value="yearly"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.resetRules.yearly',
                            )
                          "
                        />
                        <ElOption
                          value="never"
                          :label="
                            $t(
                              'form-design.attribute.codeGenerator.resetRules.never',
                            )
                          "
                        />
                      </ElSelect>
                    </ElFormItem>
                  </template>
                  <template v-if="activeItem.props.generateMode === 'random'">
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.codeGenerator.randomLength')
                      "
                    >
                      <ElInputNumber
                        v-model="activeItem.props.randomLength"
                        :min="4"
                        :max="20"
                        controls-position="right"
                      />
                    </ElFormItem>
                  </template>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.codeGenerator.businessType')
                    "
                  >
                    <ElInput
                      v-model="activeItem.props.businessType"
                      :placeholder="
                        $t(
                          'form-design.attribute.codeGenerator.businessTypePlaceholder',
                        )
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.codeGenerator.generateOnMount')
                    "
                  >
                    <ElSwitch v-model="activeItem.props.generateOnMount" />
                    <span
                      class="ml-2 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{
                        $t(
                          'form-design.attribute.codeGenerator.generateOnMountTip',
                        )
                      }}
                    </span>
                  </ElFormItem>
                  </template>
                </ZqCollapsePanel>

                <CodeCompositionDialog
                  v-model:visible="codeCompositionVisible"
                  :segments="activeItem.props.segments || []"
                  :separator="activeItem.props.separator || ''"
                  :form-items="formConf?.items || []"
                  :available-fields="codeGeneratorAvailableFields"
                  @confirm="handleCodeCompositionConfirm"
                />
                <CodeReservedNumberDialog
                  v-model:visible="codeReservedVisible"
                  :form-code="formCode"
                  :field-code="activeItem.field"
                  :segments="activeItem.props.segments || []"
                  :separator="activeItem.props.separator || ''"
                  :form-items="formConf?.items || []"
                />
              </template>

              <!-- 公式计算属性 -->
              <template v-if="activeItem.type === 'formula-input'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.formulaProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.formula')">
                    <ElInput
                      v-model="activeItem.props.formula"
                      type="textarea"
                      :rows="3"
                      :placeholder="
                        $t('form-design.attribute.formulaPlaceholder')
                      "
                    />
                  </ElFormItem>
                  <div
                    class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.formulaTip') }}
                  </div>
                  <!-- 可用字段列表（分组显示） -->
                  <div class="mb-2">
                    <div class="mb-1 text-xs font-medium">
                      {{ $t('form-design.attribute.availableFields') }}
                    </div>
                    <template
                      v-for="group in formulaFieldGroups"
                      :key="group.group"
                    >
                      <div
                        class="mb-1 mt-2 text-xs text-[var(--el-text-color-secondary)]"
                      >
                        {{ group.group }}
                      </div>
                      <div class="flex flex-wrap gap-1">
                        <ElTag
                          v-for="field in group.fields"
                          :key="field.field"
                          size="small"
                          class="cursor-pointer"
                          @click="
                            insertFormulaField(
                              field.field,
                              field.isSubTableField,
                            )
                          "
                        >
                          {{ field.label }} ({{
                            field.isSubTableField ? 'SUM' : ''
                          }}{{ '{' }}{{ field.field }}{{ '}' }}）
                        </ElTag>
                      </div>
                    </template>
                    <div
                      v-if="
                        formulaAvailableFields.length === 0 &&
                        formulaDateFields.length === 0
                      "
                      class="text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.noAvailableFields') }}
                    </div>
                  </div>
                  <!-- 日期差值计算（DATEDIFF） -->
                  <div v-if="formulaDateFields.length >= 2" class="mb-2">
                    <!-- <div class="mb-1 text-xs font-medium">{{ $t('form-design.attribute.dateDiffTitle') }}</div> -->
                    <div
                      class="mb-1 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.dateDiffTip') }}
                    </div>
                    <div class="flex flex-col gap-2">
                      <ElSelect
                        v-model="dateDiffEndField"
                        :placeholder="
                          $t('form-design.attribute.dateDiffEndField')
                        "
                        size="small"
                        class="w-full"
                      >
                        <ElOption
                          v-for="field in formulaDateFields"
                          :key="field.field"
                          :label="`${field.label} (${field.field})`"
                          :value="field.field"
                        />
                      </ElSelect>
                      <ElSelect
                        v-model="dateDiffStartField"
                        :placeholder="
                          $t('form-design.attribute.dateDiffStartField')
                        "
                        size="small"
                        class="w-full"
                      >
                        <ElOption
                          v-for="field in formulaDateFields"
                          :key="field.field"
                          :label="`${field.label} (${field.field})`"
                          :value="field.field"
                        />
                      </ElSelect>
                      <ElSelect
                        v-model="dateDiffUnit"
                        :placeholder="$t('form-design.attribute.dateDiffUnit')"
                        size="small"
                        class="w-full"
                      >
                        <ElOption label="days" value="days" />
                        <ElOption label="hours" value="hours" />
                        <ElOption label="minutes" value="minutes" />
                      </ElSelect>
                      <ElButton
                        size="small"
                        type="primary"
                        plain
                        :disabled="!dateDiffEndField || !dateDiffStartField"
                        @click="
                          insertDateDiffFormula(
                            dateDiffEndField,
                            dateDiffStartField,
                            dateDiffUnit,
                          )
                        "
                      >
                        {{ $t('form-design.attribute.insertDateDiff') }}
                      </ElButton>
                    </div>
                  </div>
                  <ElFormItem :label="$t('form-design.attribute.precision')">
                    <ElInputNumber
                      v-model="activeItem.props.precision"
                      :min="0"
                      :max="10"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showFormula')">
                    <ElSwitch v-model="activeItem.props.showFormula" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 关联字段属性 -->
              <template v-if="activeItem.type === 'linked-field'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.linkedFieldProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.linkedSourceField')"
                  >
                    <ElSelect
                      v-model="activeItem.props.sourceField"
                      :placeholder="
                        $t('form-design.attribute.selectSourceField')
                      "
                      filterable
                      clearable
                      class="w-full"
                    >
                      <ElOption
                        v-for="field in linkedFieldSourceFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.linkedDisplayField')"
                  >
                    <ElSelect
                      v-model="activeItem.props.displayField"
                      :placeholder="
                        $t('form-design.attribute.displayFieldPlaceholder')
                      "
                      filterable
                      allow-create
                      clearable
                      class="w-full"
                      :disabled="!activeItem.props.sourceField"
                    >
                      <ElOption
                        v-for="field in linkedFieldDisplayFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <div
                    class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.linkedFieldTip') }}
                  </div>
                </ZqCollapsePanel>
              </template>

              <!-- 评分相关属性 -->
              <template v-if="activeItem.type === 'rate'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.rateProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.maxScore')">
                    <ElInputNumber
                      v-model="activeItem.props.max"
                      :min="1"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.allowHalf')">
                    <ElSwitch v-model="activeItem.props.allowHalf" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showScore')">
                    <ElSwitch v-model="activeItem.props.showScore" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 颜色相关属性 -->
              <template v-if="activeItem.type === 'color'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.colorProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.showAlpha')">
                    <ElSwitch v-model="activeItem.props.showAlpha" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 级联选择属性 -->
              <template v-if="activeItem.type === 'cascader'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.cascaderProps')"
                  :default-expanded="true"
                >
                  <!-- <ElFormItem :label="$t('form-design.attribute.emitPath')">
                    <ElSwitch v-model="activeItem.props.emitPath" />
                  </ElFormItem> -->
                  <ElFormItem
                    :label="$t('form-design.attribute.checkStrictly')"
                  >
                    <ElSwitch v-model="activeItem.props.checkStrictly" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.separator')">
                    <ElInput v-model="activeItem.props.separator" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.showAllLevels')"
                  >
                    <ElSwitch v-model="activeItem.props['show-all-levels']" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.filterable')">
                    <ElSwitch v-model="activeItem.props.filterable" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 树形选择属性 -->
              <template v-if="activeItem.type === 'tree-select'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.treeProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showCheckbox')">
                    <ElSwitch v-model="activeItem.props.showCheckbox" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.checkStrictly')"
                  >
                    <ElSwitch v-model="activeItem.props.checkStrictly" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.filterable')">
                    <ElSwitch v-model="activeItem.props.filterable" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.checkOnClickNode')"
                  >
                    <ElSwitch v-model="activeItem.props.checkOnClickNode" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 部门/用户/角色/岗位选择通用属性 -->
              <template
                v-if="
                  [
                    'dept-selector',
                    'user-selector',
                    'role-selector',
                    'post-selector',
                  ].includes(activeItem.type)
                "
              >
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.selectorProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.filterable')">
                    <ElSwitch v-model="activeItem.props.filterable" />
                  </ElFormItem>

                  <!-- 用户选择器特有属性 -->
                  <template v-if="activeItem.type === 'user-selector'">
                    <ElFormItem
                      :label="$t('form-design.attribute.selectionScope')"
                    >
                      <ElSelect
                        :model-value="ensureSelectionScope().type || 'all'"
                        class="w-full"
                        @update:model-value="handleSelectionScopeTypeChange"
                      >
                        <ElOption
                          v-for="opt in userSelectionScopeOptions"
                          :key="opt.value"
                          :label="opt.label"
                          :value="opt.value"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      v-if="ensureSelectionScope().type === 'dept'"
                      :label="$t('form-design.attribute.selectionScopeDeptIds')"
                    >
                      <DeptSelector
                        v-model="ensureSelectionScope().deptIds"
                        multiple
                        class="w-full"
                      />
                    </ElFormItem>
                    <ElFormItem
                      v-if="
                        ['dept', 'formField'].includes(
                          ensureSelectionScope().type || 'all',
                        )
                      "
                      :label="
                        $t('form-design.attribute.selectionScopeIncludeChildren')
                      "
                    >
                      <ElSwitch
                        v-model="ensureSelectionScope().includeChildren"
                      />
                    </ElFormItem>
                    <ElFormItem
                      v-if="ensureSelectionScope().type === 'formField'"
                      :label="$t('form-design.attribute.selectionScopeFormField')"
                    >
                      <ElSelect
                        v-model="ensureSelectionScope().formField"
                        clearable
                        filterable
                        class="w-full"
                        :placeholder="
                          $t(
                            'form-design.attribute.selectionScopeFormFieldPlaceholder',
                          )
                        "
                      >
                        <ElOption
                          v-for="field in deptSelectorFormFields"
                          :key="field.field"
                          :label="field.label"
                          :value="field.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.displayMode')"
                    >
                      <ElRadioGroup v-model="activeItem.props.displayMode">
                        <ElRadioButton label="select">
                          {{ $t('form-design.attribute.dropdown') }}
                        </ElRadioButton>
                        <ElRadioButton label="button">
                          {{ $t('form-design.attribute.button') }}
                        </ElRadioButton>
                      </ElRadioGroup>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.autoCurrentUser')"
                    >
                      <ElSwitch v-model="activeItem.props.autoCurrentUser" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.readonly')">
                      <ElSwitch v-model="activeItem.props.readonly" />
                    </ElFormItem>
                  </template>

                  <!-- 部门选择器特有属性 -->
                  <template v-if="activeItem.type === 'dept-selector'">
                    <ElFormItem
                      :label="$t('form-design.attribute.selectionScope')"
                    >
                      <ElSelect
                        :model-value="ensureSelectionScope().type || 'all'"
                        class="w-full"
                        @update:model-value="handleSelectionScopeTypeChange"
                      >
                        <ElOption
                          v-for="opt in deptSelectionScopeOptions"
                          :key="opt.value"
                          :label="opt.label"
                          :value="opt.value"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      v-if="ensureSelectionScope().type === 'custom'"
                      :label="$t('form-design.attribute.selectionScopeDeptIds')"
                    >
                      <DeptSelector
                        v-model="ensureSelectionScope().deptIds"
                        multiple
                        class="w-full"
                      />
                    </ElFormItem>
                    <ElFormItem
                      v-if="
                        ['custom', 'formField'].includes(
                          ensureSelectionScope().type || 'all',
                        )
                      "
                      :label="
                        $t('form-design.attribute.selectionScopeIncludeChildren')
                      "
                    >
                      <ElSwitch
                        v-model="ensureSelectionScope().includeChildren"
                      />
                    </ElFormItem>
                    <ElFormItem
                      v-if="ensureSelectionScope().type === 'formField'"
                      :label="$t('form-design.attribute.selectionScopeFormField')"
                    >
                      <ElSelect
                        v-model="ensureSelectionScope().formField"
                        clearable
                        filterable
                        class="w-full"
                        :placeholder="
                          $t(
                            'form-design.attribute.selectionScopeFormFieldPlaceholder',
                          )
                        "
                      >
                        <ElOption
                          v-for="field in deptSelectorFormFields"
                          :key="field.field"
                          :label="field.label"
                          :value="field.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.autoCurrentDept')"
                    >
                      <ElSwitch v-model="activeItem.props.autoCurrentDept" />
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- Cron表达式属性 -->
              <template v-if="activeItem.type === 'cron-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.cron')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.hideSecond')">
                    <ElSwitch v-model="activeItem.props.hideSecond" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.hideYear')">
                    <ElSwitch v-model="activeItem.props.hideYear" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 图片选择属性 -->
              <template v-if="activeItem.type === 'image-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.imageProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showRecentFiles')">
                    <ElSwitch v-model="activeItem.props.showRecentFiles" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.maxSize')">
                    <ElInputNumber
                      v-model="activeItem.props.maxSize"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.column')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.gridColumns"
                      :min="1"
                      :max="12"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.enableCrop')">
                    <ElSwitch v-model="activeItem.props.enableCrop" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.aspectRatioPreset')"
                  >
                    <ElSelect
                      v-model="activeItem.props.aspectRatioPreset"
                      clearable
                      class="w-full"
                      :placeholder="
                        $t('form-design.attribute.aspectRatioPresetPlaceholder')
                      "
                    >
                      <ElOption
                        :label="$t('form-design.attribute.aspectRatioNone')"
                        value=""
                      />
                      <ElOption label="1:1" value="1:1" />
                      <ElOption label="4:3" value="4:3" />
                      <ElOption label="16:9" value="16:9" />
                      <ElOption label="3:4" value="3:4" />
                      <ElOption label="9:16" value="9:16" />
                      <ElOption
                        :label="$t('form-design.attribute.aspectRatioCustom')"
                        value="custom"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template
                    v-if="activeItem.props.aspectRatioPreset === 'custom'"
                  >
                    <div class="grid grid-cols-2 gap-2">
                      <ElFormItem
                        :label="$t('form-design.attribute.aspectRatioWidth')"
                        class="!mb-0"
                      >
                        <ElInputNumber
                          v-model="activeItem.props.aspectRatioWidth"
                          :min="1"
                          controls-position="right"
                          class="w-full"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.aspectRatioHeight')"
                        class="!mb-0"
                      >
                        <ElInputNumber
                          v-model="activeItem.props.aspectRatioHeight"
                          :min="1"
                          controls-position="right"
                          class="w-full"
                        />
                      </ElFormItem>
                    </div>
                  </template>
                  <template v-if="activeItem.props.aspectRatioPreset">
                    <ElFormItem
                      :label="$t('form-design.attribute.aspectRatioMode')"
                    >
                      <ElRadioGroup v-model="activeItem.props.aspectRatioMode">
                        <ElRadio value="validate">
                          {{
                            $t('form-design.attribute.aspectRatioModeValidate')
                          }}
                        </ElRadio>
                        <ElRadio value="crop">
                          {{ $t('form-design.attribute.aspectRatioModeCrop') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.props.aspectRatioMode === 'validate'"
                      :label="$t('form-design.attribute.aspectRatioTolerance')"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.aspectRatioTolerance"
                        :min="0"
                        :max="0.2"
                        :step="0.01"
                        :precision="2"
                        controls-position="right"
                        class="w-full"
                      />
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          $t('form-design.attribute.aspectRatioToleranceHint')
                        }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.props.aspectRatioMode === 'crop'"
                      :label="$t('form-design.attribute.cropShape')"
                    >
                      <ElRadioGroup v-model="activeItem.props.cropShape">
                        <ElRadio value="rect">
                          {{ $t('form-design.attribute.cropShapeRect') }}
                        </ElRadio>
                        <ElRadio value="circle">
                          {{ $t('form-design.attribute.cropShapeCircle') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 图片压缩上传属性（本地补丁 §064） -->
              <template v-if="activeItem.type === 'image-compress-upload'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.imageCompressProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.compress')">
                    <ElSwitch v-model="activeItem.props.compress" />
                  </ElFormItem>
                  <template v-if="activeItem.props.compress">
                    <ElFormItem :label="$t('form-design.attribute.quality')">
                      <ElInputNumber
                        v-model="activeItem.props.quality"
                        :min="0"
                        :max="1"
                        :step="0.05"
                        :precision="2"
                        controls-position="right"
                      />
                    </ElFormItem>
                    <div class="grid grid-cols-2 gap-2">
                      <ElFormItem
                        :label="$t('form-design.attribute.maxWidth')"
                        class="!mb-0"
                      >
                        <ElInputNumber
                          v-model="activeItem.props.maxWidth"
                          :min="1"
                          controls-position="right"
                          class="w-full"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.maxHeight')"
                        class="!mb-0"
                      >
                        <ElInputNumber
                          v-model="activeItem.props.maxHeight"
                          :min="1"
                          controls-position="right"
                          class="w-full"
                        />
                      </ElFormItem>
                    </div>
                    <ElFormItem :label="$t('form-design.attribute.targetSize')">
                      <ElInputNumber
                        v-model="activeItem.props.targetSize"
                        :min="0"
                        controls-position="right"
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.attribute.outputType')">
                      <ElSelect
                        v-model="activeItem.props.outputType"
                        class="w-full"
                      >
                        <ElOption label="auto" value="auto" />
                        <ElOption label="JPEG" value="image/jpeg" />
                        <ElOption label="PNG" value="image/png" />
                        <ElOption label="WebP" value="image/webp" />
                      </ElSelect>
                    </ElFormItem>
                  </template>
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.limit')">
                    <ElInputNumber
                      v-model="activeItem.props.limit"
                      :min="1"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <!-- 开了压缩就不按原始体积拦（压缩本就是吃大图的），故该上限只在关掉压缩时才有意义 -->
                  <ElFormItem
                    v-if="!activeItem.props.compress"
                    :label="$t('form-design.attribute.maxSize')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.fileMaxSize"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.autoUpload')">
                    <ElSwitch v-model="activeItem.props.autoUpload" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.valueType')">
                    <ElSelect
                      v-model="activeItem.props.valueType"
                      class="w-full"
                    >
                      <ElOption label="文件 ID" value="id" />
                      <ElOption label="Base64" value="base64" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.listenPaste')">
                    <ElSwitch v-model="activeItem.props.listenPaste" />
                  </ElFormItem>
                  <!-- 调试用：打开后才显示分辨率 / 压缩比 / 体积对比 / 汇总 -->
                  <ElFormItem
                    :label="$t('form-design.attribute.showCompressInfo')"
                  >
                    <ElSwitch v-model="activeItem.props.showCompressInfo" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.source')">
                    <ElInput v-model="activeItem.props.source" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.disabled')">
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 手写签名属性 -->
              <template v-if="activeItem.type === 'signature-pad'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.signaturePad.penColor')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.signaturePad.penColor')">
                    <ElColorPicker v-model="activeItem.props.penColor" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.signaturePad.penWidth')">
                    <ElSlider
                      v-model="activeItem.props.penWidth"
                      :min="1"
                      :max="10"
                      :step="1"
                      show-input
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.signaturePad.backgroundColor')"
                  >
                    <ElColorPicker
                      v-model="activeItem.props.backgroundColor"
                      show-alpha
                      color-format="hex"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.signaturePad.height')">
                    <ElInputNumber
                      v-model="activeItem.props.height"
                      :min="100"
                      :max="500"
                      :step="10"
                      controls-position="right"
                    >
                      <template #suffix>px</template>
                    </ElInputNumber>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 二维码属性 -->
              <template v-if="activeItem.type === 'qrcode-generator'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.qrcode.settings')"
                  :default-expanded="true"
                >
                  <CodeDisplaySettings
                    :active-item="activeItem"
                    :available-fields="availableFields"
                  />
                  <ElFormItem :label="$t('form-design.qrcode.qrcodeType')">
                    <ElSelect v-model="activeItem.props.qrcodeType">
                      <ElOption
                        value="text"
                        :label="$t('form-design.qrcode.typeText')"
                      />
                      <ElOption
                        value="url"
                        :label="$t('form-design.qrcode.typeUrl')"
                      />
                      <ElOption
                        value="tel"
                        :label="$t('form-design.qrcode.typeTel')"
                      />
                      <ElOption
                        value="sms"
                        :label="$t('form-design.qrcode.typeSms')"
                      />
                      <ElOption
                        value="email"
                        :label="$t('form-design.qrcode.typeEmail')"
                      />
                      <ElOption
                        value="vcard"
                        :label="$t('form-design.qrcode.typeVcard')"
                      />
                      <ElOption
                        value="wifi"
                        :label="$t('form-design.qrcode.typeWifi')"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template v-if="activeItem.props.qrcodeType === 'vcard'">
                    <ElFormItem :label="$t('form-design.qrcode.vcardFirstName')">
                      <ElInput v-model="activeItem.props.vcardInfo.firstName" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.vcardLastName')">
                      <ElInput v-model="activeItem.props.vcardInfo.lastName" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.vcardPhone')">
                      <ElInput v-model="activeItem.props.vcardInfo.phone" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.vcardEmail')">
                      <ElInput v-model="activeItem.props.vcardInfo.email" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.vcardOrganization')">
                      <ElInput v-model="activeItem.props.vcardInfo.organization" />
                    </ElFormItem>
                  </template>
                  <template v-if="activeItem.props.qrcodeType === 'wifi'">
                    <ElFormItem :label="$t('form-design.qrcode.wifiSsid')">
                      <ElInput v-model="activeItem.props.wifiInfo.ssid" />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.wifiPassword')">
                      <ElInput v-model="activeItem.props.wifiInfo.password" type="password" show-password />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.wifiEncryption')">
                      <ElSelect v-model="activeItem.props.wifiInfo.encryption">
                        <ElOption value="WPA" label="WPA/WPA2" />
                        <ElOption value="WEP" label="WEP" />
                        <ElOption value="nopass" :label="$t('form-design.qrcode.wifiNoPass')" />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.qrcode.wifiHidden')">
                      <ElSwitch v-model="activeItem.props.wifiInfo.hidden" />
                    </ElFormItem>
                  </template>
                  <ElFormItem :label="$t('form-design.qrcode.size')">
                    <ElInputNumber
                      v-model="activeItem.props.size"
                      :min="100"
                      :max="500"
                      :step="10"
                      controls-position="right"
                    >
                      <template #suffix>px</template>
                    </ElInputNumber>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.qrcode.errorCorrectionLevel')"
                  >
                    <ElSelect v-model="activeItem.props.errorCorrectionLevel">
                      <ElOption value="L" label="L (7%)" />
                      <ElOption value="M" label="M (15%)" />
                      <ElOption value="Q" label="Q (25%)" />
                      <ElOption value="H" label="H (30%)" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.qrcode.foregroundColor')">
                    <ElColorPicker v-model="activeItem.props.foregroundColor" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.qrcode.backgroundColor')">
                    <ElColorPicker v-model="activeItem.props.backgroundColor" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.qrcode.logoUrl')">
                    <ElInput
                      v-model="activeItem.props.logoUrl"
                      :placeholder="$t('form-design.qrcode.logoUrlPlaceholder')"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 条形码属性 -->
              <template v-if="activeItem.type === 'barcode-generator'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.barcode.settings')"
                  :default-expanded="true"
                >
                  <CodeDisplaySettings
                    :active-item="activeItem"
                    :available-fields="availableFields"
                  />
                  <ElFormItem :label="$t('form-design.barcode.format')">
                    <ElSelect v-model="activeItem.props.format">
                      <ElOption value="code128" label="Code 128" />
                      <ElOption value="code39" label="Code 39" />
                      <ElOption value="ean13" label="EAN-13" />
                      <ElOption value="ean8" label="EAN-8" />
                      <ElOption value="upc" label="UPC" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.height')">
                    <ElInputNumber
                      v-model="activeItem.props.height"
                      :min="40"
                      :max="200"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.lineWidth')">
                    <ElInputNumber
                      v-model="activeItem.props.width"
                      :min="1"
                      :max="6"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.margin')">
                    <ElInputNumber
                      v-model="activeItem.props.margin"
                      :min="0"
                      :max="50"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.displayValue')">
                    <ElSwitch v-model="activeItem.props.displayValue" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.lineColor')">
                    <ElColorPicker v-model="activeItem.props.lineColor" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.barcode.backgroundColor')">
                    <ElColorPicker v-model="activeItem.props.backgroundColor" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 扫码录入属性 -->
              <template v-if="activeItem.type === 'scan-input'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.scanInput.settings')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.scanInput.scanMode')">
                    <ElSelect v-model="activeItem.props.scanMode">
                      <ElOption value="all" :label="$t('form-design.scanInput.scanModeAll')" />
                      <ElOption value="qr" :label="$t('form-design.scanInput.scanModeQr')" />
                      <ElOption value="barcode" :label="$t('form-design.scanInput.scanModeBarcode')" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.autoClose')">
                    <ElSwitch v-model="activeItem.props.autoClose" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.continuousScan')">
                    <ElSwitch v-model="activeItem.props.continuousScan" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.showManualInput')">
                    <ElSwitch v-model="activeItem.props.showManualInput" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.trimValue')">
                    <ElSwitch v-model="activeItem.props.trimValue" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.uppercase')">
                    <ElSwitch v-model="activeItem.props.uppercase" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.lowercase')">
                    <ElSwitch v-model="activeItem.props.lowercase" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.validatePattern')">
                    <ElInput
                      v-model="activeItem.props.validatePattern"
                      :placeholder="$t('form-design.scanInput.validatePatternPlaceholder')"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.scanInput.dedupeInterval')">
                    <ElInputNumber
                      v-model="activeItem.props.dedupeInterval"
                      :min="0"
                      :step="100"
                      controls-position="right"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- ZqMark 编辑器属性 -->
              <template v-if="activeItem.type === 'zq-mark'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.zqMarkProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.minHeight')">
                    <ElInputNumber
                      v-model="activeItem.props.minHeight"
                      :min="240"
                      :max="1200"
                      :step="20"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.zqMarkDocumentTitle')">
                    <ElInput
                      v-model="activeItem.props.documentTitle"
                      :placeholder="$t('form-design.attribute.zqMarkDocumentTitlePlaceholder')"
                      clearable
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.zqMarkShowToolbar')">
                    <ElSwitch
                      :model-value="activeItem.props.showToolbar ?? true"
                      @update:model-value="updateZqMarkShowToolbar"
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.showToolbar ?? true"
                    :label="$t('form-design.attribute.zqMarkShowExport')"
                  >
                    <ElSwitch v-model="activeItem.props.showExport" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.showToolbar ?? true"
                    :label="$t('form-design.attribute.zqMarkShowSourceToggle')"
                  >
                    <ElSwitch v-model="activeItem.props.showSourceToggle" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.showToolbar ?? true"
                    :label="$t('form-design.attribute.zqMarkShowOutline')"
                  >
                    <ElSwitch v-model="activeItem.props.showOutline" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="
                      (activeItem.props.showToolbar ?? true) &&
                      (activeItem.props.showOutline ?? true)
                    "
                    :label="$t('form-design.attribute.zqMarkOutlineLayout')"
                  >
                    <ElRadioGroup
                      :model-value="getZqMarkOutlineMode(activeItem.props)"
                      class="w-full"
                      @update:model-value="updateZqMarkOutlineMode"
                    >
                      <ElRadioButton value="left">
                        {{ $t('form-design.attribute.zqMarkOutlineLeft') }}
                      </ElRadioButton>
                      <ElRadioButton value="right">
                        {{ $t('form-design.attribute.zqMarkOutlineRight') }}
                      </ElRadioButton>
                      <ElRadioButton value="hidden">
                        {{ $t('form-design.attribute.zqMarkOutlineHidden') }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 代码编辑属性 -->
              <template v-if="activeItem.type === 'code-editor'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.codeEditor.settings')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.codeEditor.language')">
                    <ElSelect v-model="activeItem.props.language">
                      <ElOption
                        v-for="lang in supportedLanguages"
                        :key="lang"
                        :value="lang"
                        :label="lang"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.theme')">
                    <ElSelect v-model="activeItem.props.theme">
                      <ElOption
                        value="auto"
                        :label="$t('form-design.codeEditor.themeAuto')"
                      />
                      <ElOption
                        value="light"
                        :label="$t('form-design.codeEditor.themeLight')"
                      />
                      <ElOption
                        value="dark"
                        :label="$t('form-design.codeEditor.themeDark')"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.height')">
                    <ElInputNumber
                      v-model="activeItem.props.height"
                      :min="80"
                      :max="800"
                      :step="20"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.minHeight')">
                    <ElInputNumber
                      v-model="activeItem.props.minHeight"
                      :min="60"
                      :max="600"
                      :step="20"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.tabSize')">
                    <ElInputNumber
                      v-model="activeItem.props.tabSize"
                      :min="1"
                      :max="8"
                      :step="1"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.lineNumbers')">
                    <ElSwitch v-model="activeItem.props.lineNumbers" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.lineWrapping')">
                    <ElSwitch v-model="activeItem.props.lineWrapping" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.foldGutter')">
                    <ElSwitch v-model="activeItem.props.foldGutter" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.highlightActiveLine')">
                    <ElSwitch v-model="activeItem.props.highlightActiveLine" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.bracketMatching')">
                    <ElSwitch v-model="activeItem.props.bracketMatching" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.codeEditor.autocompletion')">
                    <ElSwitch v-model="activeItem.props.autocompletion" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.readonly')">
                    <ElSwitch v-model="activeItem.props.readonly" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- JSON 可视化编辑属性 -->
              <template v-if="activeItem.type === 'json-visual-editor'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.jsonVisualEditor.settings')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.jsonVisualEditor.displayMode')">
                    <ElSelect v-model="activeItem.props.displayMode">
                      <ElOption
                        value="dialog"
                        :label="$t('form-design.jsonVisualEditor.displayDialog')"
                      />
                      <ElOption
                        value="inline"
                        :label="$t('form-design.jsonVisualEditor.displayInline')"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.jsonVisualEditor.defaultMode')">
                    <ElSelect v-model="activeItem.props.defaultMode">
                      <ElOption
                        value="visual"
                        :label="$t('form-design.jsonVisualEditor.modeVisual')"
                      />
                      <ElOption
                        value="json"
                        :label="$t('form-design.jsonVisualEditor.modeJson')"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template v-if="activeItem.props.displayMode === 'dialog'">
                    <ElFormItem :label="$t('form-design.jsonVisualEditor.dialogTitle')">
                      <ElInput
                        v-model="activeItem.props.dialogTitle"
                        clearable
                        :placeholder="$t('common.jsonVisualEditor.dialogTitle')"
                      />
                    </ElFormItem>
                    <ElFormItem :label="$t('form-design.jsonVisualEditor.dialogWidth')">
                      <ElInput
                        v-model="activeItem.props.dialogWidth"
                        clearable
                        placeholder="900px"
                      />
                    </ElFormItem>
                  </template>
                  <ElFormItem :label="$t('form-design.jsonVisualEditor.height')">
                    <ElInputNumber
                      v-model="activeItem.props.height"
                      :min="80"
                      :max="800"
                      :step="20"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.displayMode !== 'dialog'"
                    :label="$t('form-design.jsonVisualEditor.minHeight')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.minHeight"
                      :min="80"
                      :max="600"
                      :step="20"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.displayMode !== 'dialog'"
                    :label="$t('form-design.jsonVisualEditor.visualMaxHeight')"
                  >
                    <ElInput
                      v-model="activeItem.props.visualMaxHeight"
                      placeholder="360px"
                      clearable
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.jsonVisualEditor.rootAsObject')">
                    <ElSwitch
                      v-model="activeItem.props.rootAsObject"
                      @change="handleJsonRootAsObjectChange"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.readonly')">
                    <ElSwitch v-model="activeItem.props.readonly" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- AI图片识别属性 -->
              <template v-if="activeItem.type === 'ai-image-ocr'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.aiOcrProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.aiOcrAcceptFileTypes')"
                  >
                    <ElCheckboxGroup
                      v-model="activeItem.aiOcrConfig.acceptFileTypes"
                    >
                      <ElCheckbox label="image">
                        {{ $t('form-design.aiImageOcr.imageFile') }}
                      </ElCheckbox>
                      <ElCheckbox label="text">
                        {{ $t('form-design.aiImageOcr.textFile') }}
                      </ElCheckbox>
                      <ElCheckbox label="pdf">PDF</ElCheckbox>
                      <ElCheckbox label="word">Word</ElCheckbox>
                      <ElCheckbox label="excel">Excel</ElCheckbox>
                    </ElCheckboxGroup>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.maxSize')">
                    <ElInputNumber
                      v-model="activeItem.props.maxSize"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.height')">
                    <ElInputNumber
                      v-model="activeItem.props.height"
                      :min="0"
                      :placeholder="
                        $t('form-design.attribute.heightPlaceholder')
                      "
                      controls-position="right"
                      class="w-full"
                    >
                      <template #suffix>px</template>
                    </ElInputNumber>
                  </ElFormItem>

                  <!-- 预设模板选择 -->
                  <ElFormItem
                    :label="$t('form-design.attribute.aiOcrTemplate')"
                  >
                    <ElSelect
                      v-model="activeItem.aiOcrConfig.templateType"
                      class="w-full"
                      @change="handleTemplateChange"
                    >
                      <ElOption
                        v-for="(template, key) in OCR_TEMPLATES"
                        :key="key"
                        :label="template.name"
                        :value="key"
                      />
                    </ElSelect>
                  </ElFormItem>

                  <ElFormItem
                    :label="$t('form-design.attribute.aiOcrConfirmMode')"
                  >
                    <ElSelect
                      v-model="activeItem.aiOcrConfig.confirmMode"
                      class="w-full"
                    >
                      <ElOption
                        :label="$t('form-design.attribute.aiOcrAutoFill')"
                        value="auto"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.aiOcrManualConfirm')"
                        value="manual"
                      />
                    </ElSelect>
                  </ElFormItem>

                  <!-- 结构化输出配置 -->
                  <div
                    class="mb-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.aiOcrOutputSchema') }}
                    <ElButton
                      size="small"
                      type="primary"
                      link
                      class="ml-2"
                      @click="openSchemaDialog"
                    >
                      {{ $t('form-design.attribute.aiOcrConfigSchema') }}
                    </ElButton>
                  </div>
                  <div
                    v-if="!activeItem.aiOcrConfig.outputSchema?.length"
                    class="mb-3 cursor-pointer rounded border border-dashed border-[var(--el-border-color)] p-3 text-center text-xs text-[var(--el-text-color-secondary)] hover:border-[var(--el-color-primary)]"
                    @click="openSchemaDialog"
                  >
                    {{ $t('form-design.attribute.aiOcrNoSchema') }}
                  </div>
                  <pre
                    v-else
                    class="mb-3 max-h-40 cursor-pointer overflow-auto rounded border border-[var(--el-border-color)] bg-[var(--el-fill-color-lighter)] p-2 text-xs hover:border-[var(--el-color-primary)]"
                    @click="openSchemaDialog"
                    >{{ schemaPreviewJson }}</pre
                  >

                  <!-- 字段映射配置 -->
                  <div
                    class="mb-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.aiOcrFieldMapping') }}
                    <ElButton
                      size="small"
                      type="primary"
                      link
                      class="ml-2"
                      @click="addAiOcrFieldMapping"
                    >
                      + {{ $t('common.add') }}
                    </ElButton>
                  </div>
                  <div
                    v-for="(mapping, index) in activeItem.aiOcrConfig
                      .fieldMapping"
                    :key="index"
                    class="mb-2 flex items-center gap-2"
                  >
                    <ElSelect
                      v-model="mapping.source"
                      :placeholder="
                        $t('form-design.attribute.aiOcrSourceField')
                      "
                      size="small"
                      class="flex-1"
                      filterable
                      allow-create
                    >
                      <ElOption
                        v-for="field in ocrSchemaFields"
                        :key="field.value"
                        :label="field.label"
                        :value="field.value"
                      />
                    </ElSelect>
                    <span class="text-[var(--el-text-color-secondary)]">→</span>
                    <ElSelect
                      v-model="mapping.target"
                      :placeholder="
                        $t('form-design.attribute.aiOcrTargetField')
                      "
                      size="small"
                      class="flex-1"
                      filterable
                    >
                      <ElOption
                        v-for="field in dependableFields"
                        :key="field.value"
                        :label="field.label"
                        :value="field.value"
                      />
                    </ElSelect>
                    <ElButton
                      size="small"
                      type="danger"
                      link
                      @click="removeAiOcrFieldMapping(Number(index))"
                    >
                      {{ $t('common.delete') }}
                    </ElButton>
                  </div>
                  <div
                    v-if="!activeItem.aiOcrConfig.fieldMapping?.length"
                    class="rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.aiOcrNoMapping') }}
                  </div>

                  <!-- 自定义提示词 -->
                  <ElFormItem
                    :label="$t('form-design.attribute.aiOcrCustomPrompt')"
                    class="mt-4"
                  >
                    <ElInput
                      v-model="activeItem.aiOcrConfig.customPrompt"
                      type="textarea"
                      :rows="3"
                      :placeholder="
                        $t('form-design.attribute.aiOcrCustomPromptPlaceholder')
                      "
                    />
                  </ElFormItem>
                </ZqCollapsePanel>

                <!-- Schema 配置 Dialog -->
                <SchemaConfigDialog
                  v-model="schemaDialogVisible"
                  :schema="activeItem.aiOcrConfig?.outputSchema || []"
                  @confirm="handleSchemaConfirm"
                />
              </template>

              <!-- 表格选择器属性 -->
              <template v-if="activeItem.type === 'table-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.tableSelectorProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.multiple"
                    :label="$t('form-design.attribute.collapseTags')"
                  >
                    <ElSwitch
                      v-model="activeItem.tableSelectorConfig!.collapseTags"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.dialogTitle')">
                    <ElInput
                      v-model="activeItem.tableSelectorConfig!.dialogTitle"
                      :placeholder="$t('form-design.attribute.selectData')"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.dialogWidth')">
                    <ElInput
                      v-model="activeItem.tableSelectorConfig!.dialogWidth"
                      placeholder="800px"
                    />
                  </ElFormItem>

                  <!-- 显示列配置 -->
                  <div
                    class="mb-2 mt-3 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.tableColumns') }}
                  </div>
                  <div class="mb-2 flex items-center justify-end gap-1">
                      <ElButton
                        v-if="needsProbeTableSelectorFields"
                        type="primary"
                        link
                        size="small"
                        :loading="loadingTableSelectorFields"
                        @click="probeTableSelectorFields"
                      >
                        {{
                          loadingTableSelectorFields
                            ? $t('form-design.attribute.probingTableSelectorFields')
                            : $t('form-design.attribute.probeTableSelectorFields')
                        }}
                      </ElButton>
                      <ElButton
                        type="primary"
                        link
                        size="small"
                        @click="addTableSelectorColumn"
                        :disabled="!canConfigureTableSelectorColumns"
                      >
                        {{ $t('form-design.attribute.addColumn') }}
                      </ElButton>
                  </div>
                  <div
                    v-if="!canConfigureTableSelectorColumns"
                    class="mb-2 rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.selectDataSourceFirst') }}
                  </div>
                  <div
                    v-else-if="
                      needsProbeTableSelectorFields &&
                      !loadingTableSelectorFields &&
                      tableSelectorProbedFields.length === 0
                    "
                    class="mb-2 rounded bg-[var(--el-fill-color-light)] p-2 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.probeTableSelectorFieldsHint') }}
                  </div>
                  <div
                    v-for="(col, index) in activeItem.tableSelectorConfig
                      ?.columns || []"
                    :key="index"
                    class="mb-2 flex items-center gap-2"
                  >
                    <ElSelect
                      v-model="col.field"
                      :placeholder="$t('form-design.attribute.columnField')"
                      size="small"
                      class="flex-1"
                      filterable
                      allow-create
                      default-first-option
                      clearable
                      @change="(val: string) => handleColumnFieldChange(col, val)"
                    >
                      <ElOption
                        v-for="field in tableSelectorAvailableFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                    <ElInput
                      v-model="col.label"
                      :placeholder="$t('form-design.attribute.columnLabel')"
                      size="small"
                      class="w-28"
                    />
                    <ElInputNumber
                      v-model="col.width"
                      :placeholder="$t('form-design.attribute.columnWidth')"
                      size="small"
                      :min="50"
                      controls-position="right"
                      class="w-24"
                    />
                    <ElButton
                      type="danger"
                      link
                      size="small"
                      @click="removeTableSelectorColumn(index)"
                    >
                      <ElIcon class="w-4"><Delete /></ElIcon>
                    </ElButton>
                  </div>

                  <!-- 搜索字段配置 -->
                  <div
                    class="mb-2 mt-3 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.searchFields') }}
                  </div>
                  <ElFormItem :label="$t('form-design.attribute.searchFields')">
                    <ElSelect
                      v-model="activeItem.tableSelectorConfig!.searchFields"
                      :placeholder="
                        $t('form-design.attribute.selectSearchFields')
                      "
                      multiple
                      filterable
                      allow-create
                      default-first-option
                      clearable
                      collapse-tags
                      collapse-tags-tooltip
                      class="w-full"
                      :disabled="!canConfigureTableSelectorColumns"
                    >
                      <ElOption
                        v-for="field in tableSelectorAvailableFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 表单选择器属性 -->
              <template v-if="activeItem.type === 'form-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.formSelectorProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.formCode')">
                    <ElSelect
                      v-model="activeItem.formSelectorConfig!.formCode"
                      :placeholder="$t('form-design.attribute.selectForm')"
                      filterable
                      clearable
                      :loading="loadingPublishedForms"
                      class="w-full"
                      @focus="() => loadPublishedFormList()"
                      @change="handleFormSelectorFormChange"
                    >
                      <ElOption
                        v-for="form in publishedFormList"
                        :key="form.code"
                        :label="`${form.name} (${form.code})`"
                        :value="form.code"
                      >
                        <div class="flex w-full items-center justify-between">
                          <span>{{ form.name }} ({{ form.code }})</span>
                          <ElTag
                            v-if="isExternalPublishedForm(form)"
                            size="small"
                            type="info"
                            effect="plain"
                          >
                            {{
                              $t('form-manager.sharedFromApp', {
                                app: form.application_name || form.application_id,
                              })
                            }}
                          </ElTag>
                        </div>
                      </ElOption>
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.formSelectorConfig!.formCode"
                    :label="$t('form-design.attribute.formSelectorListView')"
                  >
                    <ElSelect
                      v-model="activeItem.formSelectorConfig!.viewId"
                      :placeholder="$t('form-design.attribute.selectListView')"
                      filterable
                      clearable
                      :loading="loadingFormSelectorViews"
                      class="w-full"
                      :disabled="formSelectorTargetListViews.length === 0"
                    >
                      <ElOption
                        v-for="view in formSelectorTargetListViews"
                        :key="view.id"
                        :label="getFormSelectorListViewLabel(view)"
                        :value="view.id"
                      />
                    </ElSelect>
                    <div
                      v-if="
                        !loadingFormSelectorViews &&
                        formSelectorTargetListViews.length === 0
                      "
                      class="text-muted-foreground mt-1 text-xs"
                    >
                      {{ $t('form-design.attribute.noListViewAvailable') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.valueField')">
                    <ElSelect
                      v-model="activeItem.formSelectorConfig!.valueField"
                      :placeholder="
                        $t('form-design.attribute.selectValueField')
                      "
                      filterable
                      class="w-full"
                      :loading="loadingPublishedForms"
                      :disabled="
                        !loadingPublishedForms &&
                        formSelectorAvailableFields.length === 0
                      "
                    >
                      <ElOption
                        v-for="field in formSelectorAvailableFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.labelField')">
                    <ElSelect
                      v-model="formSelectorLabelFieldsModel"
                      :placeholder="
                        $t('form-design.attribute.selectLabelFields')
                      "
                      filterable
                      multiple
                      collapse-tags
                      collapse-tags-tooltip
                      class="w-full"
                      :loading="loadingPublishedForms"
                      :disabled="
                        !loadingPublishedForms &&
                        formSelectorAvailableFields.length === 0
                      "
                    >
                      <ElOption
                        v-for="field in formSelectorAvailableFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.labelFieldsTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem
                    v-if="formSelectorLabelFieldsModel.length > 1"
                    :label="$t('form-design.attribute.labelSeparator')"
                  >
                    <ElInput
                      v-model="formSelectorLabelSeparatorModel"
                      :placeholder="DEFAULT_LABEL_SEPARATOR"
                      maxlength="10"
                      class="w-full"
                    />
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.labelSeparatorTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.multiple && isInsideSubTable"
                    :label="$t('form-design.attribute.expandMultipleToRows')"
                  >
                    <ElSwitch v-model="activeItem.props.expandMultipleToRows" />
                  </ElFormItem>
                  <div
                    v-if="
                      activeItem.props.multiple &&
                      isInsideSubTable &&
                      activeItem.props.expandMultipleToRows
                    "
                    class="text-muted-foreground mb-3 text-xs"
                  >
                    {{ $t('form-design.attribute.expandMultipleToRowsTip') }}
                  </div>
                  <ElFormItem
                    v-if="
                      activeItem.props.multiple &&
                      !activeItem.props.expandMultipleToRows
                    "
                    :label="$t('form-design.attribute.collapseTags')"
                  >
                    <ElSwitch v-model="activeItem.props.collapseTags" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="
                      activeItem.props.multiple &&
                      !activeItem.props.expandMultipleToRows &&
                      activeItem.props.collapseTags
                    "
                    :label="$t('form-design.attribute.maxCollapseTags')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.maxCollapseTags"
                      :min="1"
                      :max="10"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.dialogTitle')">
                    <ElInput
                      v-model="activeItem.props.dialogTitle"
                      :placeholder="$t('form-design.attribute.selectData')"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.dialogWidth')">
                    <ElInput
                      v-model="activeItem.props.dialogWidth"
                      placeholder="1200px"
                    />
                  </ElFormItem>

                  <!-- 表单选择器：栅格模式配置 -->
                  <ElFormItem label="显示模式">
                    <ElRadioGroup v-model="activeItem.props.displayMode" size="small">
                      <ElRadioButton label="table">表格</ElRadioButton>
                      <ElRadioButton label="grid">栅格卡片</ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props?.displayMode === 'grid'"
                    label="栅格列数"
                  >
                    <ElSlider
                      v-model="activeItem.props.gridColumns"
                      :min="2"
                      :max="6"
                      :step="1"
                      show-input
                      size="small"
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props?.displayMode === 'grid'"
                    label="外观方案"
                  >
                    <ElRadioGroup v-model="activeItem.props.appearanceScheme" size="small">
                      <ElRadioButton label="card">卡片</ElRadioButton>
                      <ElRadioButton label="bordered">边框</ElRadioButton>
                      <ElRadioButton label="compact">紧凑</ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props?.displayMode === 'grid'"
                    label="标题字段(突出)"
                  >
                    <ElSelect
                      v-model="activeItem.props.cardTitleField"
                      clearable
                      filterable
                      size="small"
                      class="w-full"
                      placeholder="默认同值字段"
                    >
                      <ElOption
                        v-for="f in formSelectorAvailableFields"
                        :key="f.field"
                        :label="(f.label || f.field) + ' (' + f.field + ')'"
                        :value="f.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props?.displayMode === 'grid'"
                    label="卡片展示字段"
                  >
                    <div class="space-y-2">
                      <div
                        v-for="(cf, idx) in (activeItem.props?.cardFields || [])"
                        :key="idx"
                        class="flex items-center gap-2"
                      >
                        <ElSelect
                          v-model="activeItem.props.cardFields[idx]"
                          filterable
                          size="small"
                          class="flex-1"
                        >
                          <ElOption
                            v-for="f in formSelectorAvailableFields"
                            :key="f.field"
                            :label="(f.label || f.field) + ' (' + f.field + ')'"
                            :value="f.field"
                          />
                        </ElSelect>
                        <ElButton
                          size="small"
                          text
                          :disabled="idx === 0"
                          @click="moveCardField(idx, -1)"
                        >
                          ↑
                        </ElButton>
                        <ElButton
                          size="small"
                          text
                          :disabled="idx === activeItem.props.cardFields.length - 1"
                          @click="moveCardField(idx, 1)"
                        >
                          ↓
                        </ElButton>
                        <ElButton
                          size="small"
                          text
                          type="danger"
                          @click="removeCardField(idx)"
                        >
                          ×
                        </ElButton>
                      </div>
                      <ElSelect
                        v-model="cardFieldToAdd"
                        filterable
                        clearable
                        size="small"
                        class="w-full"
                        placeholder="添加展示字段"
                        @change="onAddCardField"
                      >
                        <ElOption
                          v-for="f in formSelectorAvailableFields"
                          :key="f.field"
                          :label="(f.label || f.field) + ' (' + f.field + ')'"
                          :value="f.field"
                        />
                      </ElSelect>
                    </div>
                  </ElFormItem>
                  <ElFormItem label="可勾选判定字段">
                    <ElSelect
                      v-model="activeItem.props.selectableField"
                      clearable
                      filterable
                      size="small"
                      class="w-full"
                      placeholder="不选则全部可选"
                    >
                      <ElOption
                        v-for="f in formSelectorAvailableFields"
                        :key="f.field"
                        :label="(f.label || f.field) + ' (' + f.field + ')'"
                        :value="f.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem label="白名单可选值">
                    <ElSelect
                      v-model="activeItem.props.selectableValues"
                      multiple
                      filterable
                      allow-create
                      default-first-option
                      size="small"
                      class="w-full"
                      placeholder="如 RR"
                    />
                  </ElFormItem>
                  <ElFormItem label="空值可选">
                    <ElSwitch v-model="activeItem.props.emptySelectable" />
                  </ElFormItem>

                  <!-- 关联自动填充 -->
                  <ZqCollapsePanel
                    class="mb-2 mt-4"
                    :title="$t('form-design.attribute.reverseAutoFillProps')"
                    :default-expanded="true"
                    :bordered="false"
                  >
                    <ElFormItem
                      :label="$t('form-design.attribute.enableReverseAutoFill')"
                    >
                      <ElSwitch
                        :model-value="
                          activeItem.formSelectorConfig?.reverseAutoFill
                            ?.enabled
                        "
                        @update:model-value="handleReverseAutoFillToggle"
                      />
                    </ElFormItem>
                    <template
                      v-if="
                        activeItem.formSelectorConfig?.reverseAutoFill?.enabled
                      "
                    >
                      <div
                        class="text-muted-foreground mb-3 text-xs"
                      >
                        {{ $t('form-design.attribute.reverseAutoFillTip') }}
                      </div>
                      <ElFormItem
                        :label="$t('form-design.attribute.reverseAutoFillSourceField')"
                      >
                        <ElSelect
                          v-model="
                            activeItem.formSelectorConfig!.reverseAutoFill!
                              .sourceField
                          "
                          :placeholder="
                            $t('form-design.attribute.selectSourceField')
                          "
                          filterable
                          class="w-full"
                        >
                          <ElOption
                            v-for="field in dependableFieldsForReverseAutoFill"
                            :key="field.value"
                            :label="field.label"
                            :value="field.value"
                          />
                        </ElSelect>
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.reverseAutoFillTargetField')"
                      >
                        <ElSelect
                          v-model="
                            activeItem.formSelectorConfig!.reverseAutoFill!
                              .targetField
                          "
                          :placeholder="
                            $t('form-design.attribute.selectTargetField')
                          "
                          filterable
                          class="w-full"
                          :disabled="formSelectorAvailableFields.length === 0"
                        >
                          <ElOption
                            v-for="field in formSelectorAvailableFields"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.formPageSize')"
                      >
                        <ElInputNumber
                          v-model="
                            activeItem.formSelectorConfig!.reverseAutoFill!
                              .pageSize
                          "
                          :min="1"
                          :max="5000"
                          controls-position="right"
                          class="w-full"
                        />
                      </ElFormItem>
                      <ElFormItem
                        :label="$t('form-design.attribute.reverseAutoFillClearWhenEmpty')"
                      >
                        <ElSwitch
                          v-model="
                            activeItem.formSelectorConfig!.reverseAutoFill!
                              .clearWhenEmpty
                          "
                        />
                      </ElFormItem>
                      <ElButton
                        type="primary"
                        link
                        size="small"
                        class="mb-3"
                        @click="syncReverseAutoFillToFilters"
                      >
                        {{ $t('form-design.attribute.reverseAutoFillSyncFilters') }}
                      </ElButton>
                    </template>
                  </ZqCollapsePanel>

                  <FormDataSourceFilterEditor
                    v-if="activeItem.formSelectorConfig"
                    :settings="activeItem.formSelectorConfig"
                    :target-fields="formSelectorAvailableFields"
                    :form-fields="dependableFieldsForReverseAutoFill"
                    :title="$t('form-design.attribute.formSelectorDialogFilters')"
                    :tip="$t('form-design.attribute.formSelectorDialogFiltersTip')"
                  />
                </ZqCollapsePanel>
              </template>

              <!-- 文件选择属性 -->
              <template v-if="activeItem.type === 'file-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.fileProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.multiple')">
                    <ElSwitch v-model="activeItem.props.multiple" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.maxCount')"
                    v-if="activeItem.props.multiple"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.limit"
                      :min="1"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.maxSize')">
                    <ElInputNumber
                      v-model="activeItem.props.maxSize"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.accept')">
                    <ElSelect
                      v-model="activeItem.props.accept"
                      multiple
                      filterable
                      allow-create
                      default-first-option
                      clearable
                      class="w-full"
                      :placeholder="
                        $t('form-design.attribute.acceptPlaceholder')
                      "
                    >
                      <ElOption
                        v-for="opt in fileAcceptPresetOptions"
                        :key="opt.value"
                        :label="opt.label"
                        :value="opt.value"
                      />
                    </ElSelect>
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.fileAcceptHint') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.displayMode')">
                    <ElSelect v-model="activeItem.props.displayMode">
                      <ElOption
                        :label="$t('form-design.attribute.list')"
                        value="list"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.popover')"
                        value="popover"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showRecentFiles')">
                    <ElSwitch v-model="activeItem.props.showRecentFiles" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showSize')">
                    <ElSwitch v-model="activeItem.props.showSize" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showIcon')">
                    <ElSwitch v-model="activeItem.props.showIcon" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.enableFileTemplate')">
                    <ElSwitch v-model="activeItem.props.enableFileTemplate" />
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.enableFileTemplateHint') }}
                    </div>
                  </ElFormItem>
                  <template v-if="activeItem.props.enableFileTemplate">
                    <ElFormItem
                      :label="$t('form-design.attribute.uploadFileTemplate')"
                    >
                      <input
                        ref="fileTemplateUploadInputRef"
                        type="file"
                        class="hidden"
                        @change="handleFileTemplateUploadChange"
                      />
                      <div class="flex w-full flex-col gap-2">
                        <div
                          v-if="activeItem.props.templateFileId"
                          class="flex items-center gap-2 text-xs text-[var(--el-text-color-regular)]"
                        >
                          <span class="min-w-0 flex-1 truncate">
                            {{
                              activeItem.props.templateFileName ||
                              activeItem.props.templateFileId
                            }}
                          </span>
                          <ElButton
                            type="danger"
                            link
                            size="small"
                            @click="clearFileTemplate"
                          >
                            {{ $t('form-design.attribute.removeFileTemplate') }}
                          </ElButton>
                        </div>
                        <ElButton
                          size="small"
                          :loading="fileTemplateUploading"
                          @click="openFileTemplateUpload"
                        >
                          {{ $t('form-design.attribute.uploadFileTemplate') }}
                        </ElButton>
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.templateDownloadText')"
                    >
                      <ElInput
                        v-model="activeItem.props.templateDownloadText"
                        :placeholder="
                          $t('form-design.attribute.templateDownloadTextPlaceholder')
                        "
                        clearable
                      />
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 警告提示属性 -->
              <template v-if="activeItem.type === 'alert'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.alertProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.label')">
                    <ElInput v-model="activeItem.props.title" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.type')">
                    <ElSelect v-model="activeItem.props.type">
                      <ElOption :label="$t('common.primary')" value="primary" />
                      <ElOption :label="$t('common.success')" value="success" />
                      <ElOption :label="$t('common.warning')" value="warning" />
                      <ElOption :label="$t('common.info')" value="info" />
                      <ElOption :label="$t('common.error')" value="error" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.remark')">
                    <ElInput
                      v-model="activeItem.props.description"
                      type="textarea"
                      :rows="2"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.showIcon')">
                    <ElSwitch v-model="activeItem.props.showIcon" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.closable')">
                    <ElSwitch v-model="activeItem.props.closable" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.center')">
                    <ElSwitch v-model="activeItem.props.center" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 按钮属性 -->
              <template v-if="activeItem.type === 'button'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.buttonProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.buttonText')">
                    <ElInput v-model="activeItem.props.buttonText" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonType')">
                    <ElSelect v-model="activeItem.props.buttonType">
                      <ElOption label="Primary" value="primary" />
                      <ElOption label="Success" value="success" />
                      <ElOption label="Warning" value="warning" />
                      <ElOption label="Danger" value="danger" />
                      <ElOption label="Info" value="info" />
                      <ElOption label="Default" value="" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.size')">
                    <ElRadioGroup v-model="activeItem.props.size">
                      <ElRadio value="large">
                        {{ $t('form-design.attribute.sizeLarge') }}
                      </ElRadio>
                      <ElRadio value="default">
                        {{ $t('form-design.attribute.sizeDefault') }}
                      </ElRadio>
                      <ElRadio value="small">
                        {{ $t('form-design.attribute.sizeSmall') }}
                      </ElRadio>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonPlain')">
                    <ElSwitch v-model="activeItem.props.plain" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonRound')">
                    <ElSwitch v-model="activeItem.props.round" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonBlock')">
                    <ElSwitch v-model="activeItem.props.block" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.disabled')">
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 下拉按钮属性 -->
              <template v-if="activeItem.type === 'button-dropdown'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.buttonDropdown')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.buttonDropdown.triggerText')"
                  >
                    <ElInput v-model="activeItem.props.triggerText" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonType')">
                    <ElSelect v-model="activeItem.props.buttonType">
                      <ElOption label="Primary" value="primary" />
                      <ElOption label="Default" value="default" />
                      <ElOption label="Success" value="success" />
                      <ElOption label="Warning" value="warning" />
                      <ElOption label="Danger" value="danger" />
                      <ElOption label="Info" value="info" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.size')">
                    <ElRadioGroup v-model="activeItem.props.size">
                      <ElRadio value="large">
                        {{ $t('form-design.attribute.sizeLarge') }}
                      </ElRadio>
                      <ElRadio value="default">
                        {{ $t('form-design.attribute.sizeDefault') }}
                      </ElRadio>
                      <ElRadio value="small">
                        {{ $t('form-design.attribute.sizeSmall') }}
                      </ElRadio>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonPlain')">
                    <ElSwitch v-model="activeItem.props.plain" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.buttonBlock')">
                    <ElSwitch v-model="activeItem.props.block" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.buttonDropdown.trigger')"
                  >
                    <ElSelect v-model="activeItem.props.trigger">
                      <ElOption
                        :label="$t('form-design.attribute.buttonDropdown.triggerClick')"
                        value="click"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.buttonDropdown.triggerHover')"
                        value="hover"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.buttonDropdown.placement')"
                  >
                    <ElSelect v-model="activeItem.props.placement">
                      <ElOption label="bottom-start" value="bottom-start" />
                      <ElOption label="bottom-end" value="bottom-end" />
                      <ElOption label="top-start" value="top-start" />
                      <ElOption label="top-end" value="top-end" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.disabled')">
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>

                  <div
                    class="mb-2 mt-4 flex items-center justify-between border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{
                      $t('form-design.attribute.buttonDropdown.menuItems')
                    }}</span>
                    <ElButton type="primary" link size="small" @click="addDropdownMenuItem">
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>
                  <div
                    v-for="(menuItem, menuIndex) in activeItem.items || []"
                    :key="menuItem.id"
                    class="mb-2 rounded border p-2"
                    :class="
                      menuItem.id === activeDropdownMenuItemId
                        ? 'border-[var(--el-color-primary)]'
                        : 'border-[var(--el-border-color)]'
                    "
                    @click="activeDropdownMenuItemId = menuItem.id"
                  >
                    <div class="mb-2 flex items-center gap-2">
                      <ElInput
                        v-model="menuItem.label"
                        size="small"
                        :placeholder="
                          $t('form-design.attribute.buttonDropdown.menuItemLabel')
                        "
                      />
                      <ElButton
                        type="danger"
                        link
                        size="small"
                        @click.stop="removeDropdownMenuItem(menuIndex)"
                      >
                        <ElIcon><Delete /></ElIcon>
                      </ElButton>
                    </div>
                    <div class="flex gap-3 text-xs">
                      <ElCheckbox v-model="menuItem.divided" size="small">
                        {{ $t('form-design.attribute.buttonDropdown.divided') }}
                      </ElCheckbox>
                      <ElCheckbox v-model="menuItem.disabled" size="small">
                        {{ $t('form-design.attribute.disabled') }}
                      </ElCheckbox>
                    </div>
                  </div>
                </ZqCollapsePanel>
              </template>

              <!-- 按钮/菜单项动作配置 -->
              <template v-if="buttonActionProps">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :default-expanded="true"
                >
                  <template #title>
                    <span>{{
                      activeItem.type === 'button-dropdown'
                        ? $t('form-design.attribute.buttonDropdown.menuItemAction')
                        : $t('form-design.attribute.buttonAction')
                    }}</span>
                  </template>
                  <ElFormItem :label="$t('form-design.attribute.buttonAction')">
                    <ElSelect
                      v-model="buttonActionProps.actionType"
                      @change="onButtonActionTypeChange"
                    >
                      <ElOption
                        :label="$t('form-design.attribute.buttonActionNone')"
                        value="none"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.buttonActionUrl')"
                        value="url"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.buttonActionScript')"
                        value="script"
                      />
                      <ElOption
                        :label="
                          $t('form-design.attribute.buttonActionDataSource')
                        "
                        value="dataSource"
                      />
                      <ElOption
                        :label="
                          $t('form-design.attribute.buttonActionGenerateDocument')
                        "
                        value="generateDocument"
                      />
                      <ElOption
                        :label="
                          $t('form-design.attribute.buttonActionPrintTemplate')
                        "
                        value="printTemplate"
                      />
                      <ElOption
                        :label="
                          $t('form-design.attribute.buttonActionWorkflow')
                        "
                        value="workflow"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-if="buttonActionProps.actionType === 'url'"
                    :label="$t('form-design.attribute.buttonActionUrl')"
                  >
                    <ElInput
                      v-model="buttonActionProps.actionUrl"
                      placeholder="https://"
                    />
                  </ElFormItem>
                  <ElFormItem
                    v-if="buttonActionProps.actionType === 'script'"
                    :label="$t('form-design.attribute.buttonActionScript')"
                  >
                    <div
                      class="w-full cursor-pointer rounded border border-[var(--el-border-color)] transition-colors hover:border-[var(--el-color-primary)]"
                      @dblclick="openButtonScriptEditor"
                    >
                      <CodeEditor
                        v-model="buttonActionProps.actionScript"
                        language="javascript"
                        :line-numbers="false"
                        :fold-gutter="false"
                        :highlight-active-line="false"
                        readonly
                        :placeholder="
                          $t('form-design.attribute.buttonScriptPlaceholder')
                        "
                        min-height="60px"
                        max-height="120px"
                      />
                    </div>
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.scriptEditor.openEditor') }}
                    </div>
                  </ElFormItem>
                  <!-- 触发数据源配置 -->
                  <template v-if="buttonActionProps.actionType === 'dataSource'">
                    <ElFormItem :label="$t('form-design.attribute.dataSource')">
                      <ElSelect
                        v-model="buttonActionProps.actionDataSourceCode"
                        :placeholder="$t('form-design.attribute.dataSource')"
                        filterable
                        :loading="loadingDataSource"
                        class="w-full"
                        @focus="() => loadDataSourceList()"
                        @change="handleButtonDataSourceChange"
                      >
                        <ElOption
                          v-for="ds in dataSourceList"
                          :key="ds.code"
                          :label="ds.name"
                          :value="ds.code"
                        >
                          <div class="flex w-full items-center justify-between">
                            <span>{{ ds.name }}</span>
                            <span
                              class="ml-2 text-xs text-[var(--el-text-color-secondary)]"
                              >{{ ds.code }}</span
                            >
                          </div>
                        </ElOption>
                      </ElSelect>
                    </ElFormItem>
                    <!-- 数据源参数配置 -->
                    <template
                      v-if="buttonActionProps.actionDataSourceParams?.length"
                    >
                      <div
                        class="mb-2 mt-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                      >
                        {{ $t('form-design.attribute.paramConfig') }}
                      </div>
                      <div
                        v-for="param in buttonActionProps.actionDataSourceParams"
                        :key="param.name"
                        class="mb-3 rounded border border-[var(--el-border-color)] p-2"
                      >
                        <div class="mb-2 flex items-center justify-between">
                          <span class="text-sm font-medium">
                            {{ param.name }}
                            <span
                              v-if="param.label && param.label !== param.name"
                              class="text-xs text-[var(--el-text-color-secondary)]"
                              >({{ param.label }})</span
                            >
                            <span
                              v-if="param.required"
                              class="text-[var(--el-color-danger)]"
                              >*</span
                            >
                          </span>
                          <ElTag size="small" type="info">
                            {{ param.type || 'string' }}
                          </ElTag>
                        </div>
                        <ElFormItem
                          :label="$t('form-design.attribute.paramValueSource')"
                          class="mb-2"
                        >
                          <ElSelect
                            v-model="param.valueSource"
                            size="small"
                            class="w-full"
                          >
                            <ElOption
                              :label="
                                $t('form-design.attribute.paramSource.fixed')
                              "
                              value="fixed"
                            />
                            <ElOption
                              :label="
                                $t('form-design.attribute.paramSource.field')
                              "
                              value="field"
                            />
                          </ElSelect>
                        </ElFormItem>
                        <ElFormItem
                          v-show="param.valueSource === 'fixed'"
                          :label="$t('form-design.attribute.paramFixedValue')"
                        >
                          <ElInput
                            v-model="param.fixedValue"
                            size="small"
                            :placeholder="
                              param.default !== undefined
                                ? String(param.default)
                                : ''
                            "
                          />
                        </ElFormItem>
                        <ElFormItem
                          v-show="param.valueSource === 'field'"
                          :label="$t('form-design.attribute.paramSourceField')"
                        >
                          <ElSelect
                            v-model="param.sourceField"
                            size="small"
                            filterable
                            clearable
                            class="w-full"
                            :placeholder="
                              $t('form-design.attribute.selectField')
                            "
                          >
                            <ElOption
                              v-for="field in allFormFields"
                              :key="field.field"
                              :label="`${field.label} (${field.field})`"
                              :value="field.field"
                            />
                          </ElSelect>
                        </ElFormItem>
                      </div>
                    </template>
                    <!-- 数据源回调脚本 -->
                    <ElFormItem
                      :label="$t('form-design.attribute.buttonActionScript')"
                    >
                      <div
                        class="w-full cursor-pointer rounded transition-colors hover:border-[var(--el-color-primary)]"
                        @dblclick="openButtonScriptEditor"
                      >
                        <CodeEditor
                          v-model="buttonActionProps.actionScript"
                          language="javascript"
                          :line-numbers="false"
                          :fold-gutter="false"
                          :highlight-active-line="false"
                          readonly
                          :placeholder="
                            $t(
                              'form-design.attribute.buttonDataSourceScriptPlaceholder',
                            )
                          "
                          min-height="60px"
                          max-height="120px"
                        />
                      </div>
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          $t('form-design.attribute.buttonDataSourceScriptTip')
                        }}
                      </div>
                    </ElFormItem>
                  </template>
                  <!-- 流程编排：选择流程与输入变量映射 -->
                  <template v-if="buttonActionProps.actionType === 'workflow'">
                    <ElFormItem
                      :label="$t('form-design.attribute.buttonWorkflow')"
                    >
                      <ElSelect
                        v-model="buttonActionProps.actionWorkflowId"
                        :placeholder="
                          $t('form-design.attribute.buttonWorkflowPlaceholder')
                        "
                        filterable
                        clearable
                        class="w-full"
                        :loading="loadingWorkflowList"
                        @focus="() => loadWorkflowList()"
                        @change="handleButtonWorkflowChange"
                      >
                        <ElOption
                          v-for="wf in workflowList"
                          :key="wf.id"
                          :label="`${wf.name} (${wf.code})`"
                          :value="wf.id"
                        >
                          <div class="flex w-full items-center justify-between">
                            <span>{{ wf.name }}</span>
                            <span
                              class="ml-2 text-xs text-[var(--el-text-color-secondary)]"
                              >{{ wf.code }}</span
                            >
                          </div>
                        </ElOption>
                      </ElSelect>
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.attribute.buttonWorkflowTypeHint') }}
                      </div>
                    </ElFormItem>
                    <template
                      v-if="buttonActionProps.actionWorkflowInputs?.length"
                    >
                      <div
                        class="mb-2 mt-2 border-t border-[var(--el-border-color)] pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                      >
                        {{ $t('form-design.attribute.buttonWorkflowInputMapping') }}
                      </div>
                      <div
                        v-for="param in buttonActionProps.actionWorkflowInputs"
                        :key="param.name"
                        class="mb-3 rounded border border-[var(--el-border-color)] p-2"
                      >
                        <div class="mb-2 flex items-center justify-between">
                          <span class="text-sm font-medium">
                            {{ param.name }}
                            <span
                              v-if="param.label && param.label !== param.name"
                              class="text-xs text-[var(--el-text-color-secondary)]"
                              >({{ param.label }})</span
                            >
                            <span
                              v-if="param.required"
                              class="text-[var(--el-color-danger)]"
                              >*</span
                            >
                          </span>
                          <ElTag size="small" type="info">
                            {{ param.type || 'string' }}
                          </ElTag>
                        </div>
                        <ElFormItem
                          :label="$t('form-design.attribute.paramValueSource')"
                          class="mb-2"
                        >
                          <ElSelect
                            v-model="param.valueSource"
                            size="small"
                            class="w-full"
                          >
                            <ElOption
                              :label="
                                $t('form-design.attribute.paramSource.fixed')
                              "
                              value="fixed"
                            />
                            <ElOption
                              :label="
                                $t('form-design.attribute.paramSource.field')
                              "
                              value="field"
                            />
                          </ElSelect>
                        </ElFormItem>
                        <ElFormItem
                          v-show="param.valueSource === 'fixed'"
                          :label="$t('form-design.attribute.paramFixedValue')"
                        >
                          <ElInput
                            v-model="param.fixedValue"
                            size="small"
                            :placeholder="
                              param.default !== undefined
                                ? String(param.default)
                                : ''
                            "
                          />
                        </ElFormItem>
                        <ElFormItem
                          v-show="param.valueSource === 'field'"
                          :label="$t('form-design.attribute.paramSourceField')"
                        >
                          <ElSelect
                            v-model="param.sourceField"
                            size="small"
                            filterable
                            clearable
                            class="w-full"
                            :placeholder="
                              $t('form-design.attribute.selectField')
                            "
                          >
                            <ElOption
                              v-for="field in allFormFields"
                              :key="field.field"
                              :label="`${field.label} (${field.field})`"
                              :value="field.field"
                            />
                          </ElSelect>
                        </ElFormItem>
                      </div>
                    </template>
                    <div
                      v-else-if="buttonActionProps.actionWorkflowId"
                      class="text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.buttonWorkflowNoVariables') }}
                    </div>
                  </template>
                  <!-- 生成单据：绑定模板 -->
                  <template v-if="buttonActionProps.actionType === 'generateDocument'">
                    <ElFormItem
                      :label="
                        $t('form-manager.listDesign.bindDocumentTemplates')
                      "
                    >
                      <ElSelect
                        v-model="buttonActionProps.actionTemplateIds"
                        multiple
                        filterable
                        clearable
                        collapse-tags
                        collapse-tags-tooltip
                        class="w-full"
                        :loading="documentTemplatesLoading"
                        :disabled="!formCode"
                        :placeholder="
                          $t(
                            'form-manager.listDesign.bindDocumentTemplatesPlaceholder',
                          )
                        "
                        @visible-change="
                          (visible: boolean) => visible && loadDocumentTemplates()
                        "
                      >
                        <ElOption
                          v-for="tpl in documentTemplates"
                          :key="tpl.id"
                          :label="tpl.name"
                          :value="tpl.id"
                        />
                      </ElSelect>
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          $t(
                            'form-manager.listDesign.bindDocumentTemplatesHint',
                          )
                        }}
                      </div>
                      <div
                        v-if="!formCode"
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.attribute.buttonGenerateDocumentNeedFormCode') }}
                      </div>
                      <div
                        v-else-if="
                          !documentTemplatesLoading &&
                          documentTemplates.length === 0
                        "
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-manager.generateDocument.noTemplates') }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-manager.generateDocument.autoRefresh')"
                    >
                      <ElSwitch
                        :model-value="
                          buttonActionProps.actionAutoRefresh !== false
                        "
                        @change="
                          (val: string | number | boolean) => {
                            buttonActionProps.actionAutoRefresh = !!val;
                          }
                        "
                      />
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          $t('form-manager.generateDocument.autoRefreshHint')
                        }}
                      </div>
                    </ElFormItem>
                  </template>
                  <!-- 打印：绑定打印模板 -->
                  <template v-if="buttonActionProps.actionType === 'printTemplate'">
                    <ElFormItem
                      :label="$t('form-manager.listDesign.bindPrintTemplates')"
                    >
                      <ElSelect
                        v-model="buttonActionProps.actionPrintTemplateIds"
                        multiple
                        filterable
                        clearable
                        collapse-tags
                        collapse-tags-tooltip
                        class="w-full"
                        :loading="printTemplatesLoading"
                        :placeholder="
                          $t(
                            'form-manager.listDesign.bindPrintTemplatesPlaceholder',
                          )
                        "
                        @visible-change="
                          (visible: boolean) => visible && loadPrintTemplates()
                        "
                      >
                        <ElOption
                          v-for="tpl in printTemplates"
                          :key="tpl.id"
                          :label="`${tpl.name} (${tpl.code})`"
                          :value="tpl.id"
                        />
                      </ElSelect>
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          $t('form-manager.listDesign.bindPrintTemplatesHint')
                        }}
                      </div>
                      <div
                        v-if="
                          !printTemplatesLoading && printTemplates.length === 0
                        "
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.attribute.buttonPrintTemplateEmpty') }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      v-if="
                        buttonActionProps.actionPrintTemplateIds?.length &&
                        (buttonPrintParamSchemaLoading ||
                          buttonPrintParamSchema.length > 0)
                      "
                      :label="$t('print-manager.params.buttonDefaultsTitle')"
                    >
                      <div
                        v-loading="buttonPrintParamSchemaLoading"
                        class="w-full"
                      >
                        <PrintParamPresetForm
                          v-if="buttonPrintParamSchema.length > 0"
                          v-model="buttonPrintParamsModel"
                          :schema="buttonPrintParamSchema"
                          :field-options="allFormFields"
                        />
                        <div
                          class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                        >
                          {{ $t('print-manager.params.buttonDefaultsHint') }}
                        </div>
                      </div>
                    </ElFormItem>
                    <div
                      v-else-if="
                        buttonActionProps.actionPrintTemplateIds?.length &&
                        !buttonPrintParamSchemaLoading &&
                        buttonPrintParamSchemaLoadFailed
                      "
                      class="mb-3 text-xs text-[var(--el-color-warning)]"
                    >
                      {{ $t('print-manager.params.schemaLoadFailed') }}
                    </div>
                    <div
                      v-else-if="
                        buttonActionProps.actionPrintTemplateIds?.length &&
                        !buttonPrintParamSchemaLoading
                      "
                      class="mb-3 text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('print-manager.params.buttonDefaultsEmpty') }}
                    </div>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 时间线属性 -->
              <template v-if="activeItem.type === 'timeline'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.timeline')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.sort')">
                    <ElSwitch v-model="activeItem.props.reverse" />
                  </ElFormItem>

                  <div
                    class="mb-3 border-b pb-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.basicSettings') }}
                  </div>
                  <div
                    class="mb-2 mt-2 flex items-center justify-between border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{ $t('form-design.attribute.optionsList') }}</span>
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="
                        activeItem?.items &&
                        activeItem.items.push({
                          timestamp: '2024-01-01',
                          content: $t('form-design.attribute.layout.addPanel'),
                          type: 'primary',
                        })
                      "
                    >
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>

                  <draggable
                    v-model="activeItem.items"
                    item-key="timestamp"
                    handle=".handle"
                    :animation="200"
                  >
                    <template #item="{ element, index }">
                      <div
                        class="mb-2 flex flex-col gap-2 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                      >
                        <div class="flex items-center justify-between">
                          <ElIcon
                            class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                          >
                            <Rank />
                          </ElIcon>
                          <span class="text-xs font-bold text-gray-500"
                            >{{ $t('form-design.attribute.layout.addPanel') }}
                            {{ index + 1 }}</span
                          >
                          <ElButton
                            type="danger"
                            link
                            size="small"
                            @click="
                              activeItem?.items &&
                              activeItem.items.splice(index as any, 1)
                            "
                            v-if="activeItem.items.length > 1"
                          >
                            <ElIcon class="w-4"><Delete /></ElIcon>
                          </ElButton>
                        </div>
                        <ElInput
                          v-model="element.content"
                          :placeholder="$t('form-design.attribute.label')"
                          size="small"
                        />
                        <ElInput
                          v-model="element.timestamp"
                          :placeholder="
                            $t(
                              'form-design.material.components.currentDatetime',
                            )
                          "
                          size="small"
                        />
                        <ElSelect
                          v-model="element.type"
                          :placeholder="$t('form-design.attribute.type')"
                          size="small"
                        >
                          <ElOption label="Primary" value="primary" />
                          <ElOption label="Success" value="success" />
                          <ElOption label="Warning" value="warning" />
                          <ElOption label="Danger" value="danger" />
                          <ElOption label="Info" value="info" />
                        </ElSelect>
                        <ElColorPicker
                          v-model="element.color"
                          show-alpha
                          size="small"
                        />
                      </div>
                    </template>
                  </draggable>
                </ZqCollapsePanel>
              </template>

              <!-- 子表单属性 -->
              <template v-if="activeItem.type === 'sub-table'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.subTable')"
                  :default-expanded="true"
                >
                  <!-- 关联从表选择器 -->
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.linkTable')"
                  >
                    <ElSelect
                      :model-value="activeItem.field"
                      :placeholder="
                        $t('form-design.attribute.subTable.linkTable')
                      "
                      clearable
                      class="w-full"
                      @change="onSubTableLinkChange"
                    >
                      <ElOption
                        v-for="table in dataSource.subTables"
                        :key="table.id"
                        :label="`${table.tableName} (${table.alias})`"
                        :value="table.tableName"
                      />
                    </ElSelect>
                  </ElFormItem>

                  <!-- 自动填充字段按钮 -->
                  <div class="mb-3">
                    <ElButton
                      type="primary"
                      plain
                      size="small"
                      class="w-full"
                      :disabled="
                        !dataSource.subTables.find(
                          (t) => t.tableName === activeItem.field,
                        )
                      "
                      @click="autoFillSubTableFields"
                    >
                      {{ $t('form-design.attribute.subTable.autoFill') }}
                    </ElButton>
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.autoFillTip') }}
                    </div>
                  </div>

                  <div
                    class="mb-2 border-t border-[var(--el-border-color-lighter)] pt-2"
                  ></div>

                  <ElFormItem :label="$t('form-design.attribute.hideLabel')">
                    <ElSwitch v-model="activeItem.hideLabel" />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.hideLabelTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.required')">
                    <ElSwitch v-model="activeItem.props.required" />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.requiredTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.required"
                    :label="$t('form-design.attribute.requiredCondition')"
                  >
                    <ConditionBuilder
                      v-model="activeItem.requiredCondition"
                      :fields="dependableFields"
                    />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.requiredConditionTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.displayMode')">
                    <ElSelect
                      v-model="activeItem.props.displayMode"
                      :placeholder="$t('form-design.attribute.placeholder')"
                    >
                      <ElOption :label="$t('common.table')" value="table" />
                      <ElOption
                        :label="$t('form-design.attribute.card')"
                        value="card"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.inline')"
                        value="inline"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template v-if="activeItem.props.displayMode === 'card'">
                    <div
                      class="mb-2 text-xs font-bold text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.cardLayout') }}
                    </div>
                    <ElFormItem
                      :label="$t('form-design.attribute.subTable.cardCollapsible')"
                    >
                      <ElSwitch v-model="activeItem.props.cardCollapsible" />
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.props.cardCollapsible"
                      :label="
                        $t('form-design.attribute.subTable.cardDefaultCollapsed')
                      "
                    >
                      <ElSwitch
                        v-model="activeItem.props.cardDefaultCollapsed"
                      />
                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{
                          $t(
                            'form-design.attribute.subTable.cardDefaultCollapsedTip',
                          )
                        }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.subTable.cardsPerRow')"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.cardsPerRow"
                        :min="1"
                        :max="4"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.subTable.cardFieldsPerRow')
                      "
                    >
                      <ElInputNumber
                        v-model="activeItem.props.cardFieldsPerRow"
                        :min="1"
                        :max="4"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                  </template>
                  <ElFormItem :label="$t('form-design.attribute.buttonText')">
                    <ElInput
                      v-model="activeItem.props.addButtonText"
                      :placeholder="$t('form-design.add')"
                    />
                  </ElFormItem>

                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.stripe')"
                  >
                    <ElSwitch v-model="activeItem.props.stripe" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.showIndex')"
                  >
                    <ElSwitch v-model="activeItem.props.showIndex" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.summary')"
                  >
                    <ElSwitch v-model="activeItem.props.summary" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.addable')"
                  >
                    <ElSwitch v-model="activeItem.props.addable" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.deletable')"
                  >
                    <ElSwitch v-model="activeItem.props.deletable" />
                  </ElFormItem>

                  <div
                    class="mb-2 mt-2 border-t border-[var(--el-border-color-lighter)]"
                  ></div>
                  <div
                    class="mb-2 text-xs font-bold text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.rowControl') }}
                  </div>

                  <div class="flex gap-2">
                    <ElFormItem
                      :label="$t('form-design.attribute.minRows')"
                      class="flex-1"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.minRows"
                        :min="0"
                        :disabled="!!activeItem.props.autoRowsFromField"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.maxRows')"
                      class="flex-1"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.maxRows"
                        :min="0"
                        controls-position="right"
                        class="w-full"
                      />
                    </ElFormItem>
                  </div>

                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.autoRowsFromField')"
                  >
                    <ElSelect
                      v-model="activeItem.props.autoRowsFromField"
                      :placeholder="
                        $t('form-design.attribute.subTable.autoRowsFromFieldPlaceholder')
                      "
                      clearable
                      filterable
                      class="w-full"
                    >
                      <ElOption
                        v-for="col in subTableAutoRowColumnCandidates"
                        :key="col.field"
                        :label="`${col.label} (${col.field})`"
                        :value="col.field"
                      />
                    </ElSelect>
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.autoRowsFromFieldTip') }}
                    </div>
                  </ElFormItem>

                  <ElFormItem
                    :label="
                      $t('form-design.attribute.subTable.autoFillFields')
                    "
                  >
                    <div class="w-full">
                      <div
                        v-for="(fillField, fillIdx) in autoFillRows"
                        :key="fillIdx"
                        class="mb-1 flex items-center gap-1"
                      >
                        <ElSelect
                          :model-value="fillField"
                          clearable
                          filterable
                          class="flex-1"
                          :placeholder="
                            $t(
                              'form-design.attribute.subTable.autoFillFieldsPlaceholder',
                            )
                          "
                          @update:model-value="
                            (v) => setAutoFillRow(fillIdx, v)
                          "
                        >
                          <ElOption
                            v-for="opt in autoFillOptionsFor(fillIdx)"
                            :key="opt.value"
                            :label="opt.label"
                            :value="opt.value"
                            :disabled="opt.disabled"
                          />
                        </ElSelect>
                        <ElButton
                          circle
                          size="small"
                          @click="removeAutoFillRow(fillIdx)"
                        >
                          <ElIcon><Close /></ElIcon>
                        </ElButton>
                      </div>

                      <ElButton
                        size="small"
                        :disabled="!canAddAutoFillRow"
                        @click="addAutoFillRow"
                      >
                        + {{ $t('form-design.attribute.subTable.autoFillAdd') }}
                      </ElButton>
                      <div
                        v-if="autoFillExhausted"
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{
                          $t('form-design.attribute.subTable.autoFillNoCandidate')
                        }}
                      </div>

                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{
                          $t('form-design.attribute.subTable.autoFillFieldsTip')
                        }}
                      </div>
                      <div
                        v-if="autoFillRiskyFields.length"
                        class="mt-1 text-[10px] text-[var(--el-color-warning)]
                          font-medium"
                      >
                        {{
                          $t(
                            'form-design.attribute.subTable.autoFillFieldsRisky',
                            { fields: autoFillRiskyFields.join('、') },
                          )
                        }}
                      </div>
                      <div
                        v-if="autoFillMissingFields.length"
                        class="mt-1 text-[10px] text-[var(--el-color-warning)]
                          font-medium"
                      >
                        {{
                          $t(
                            'form-design.attribute.subTable.autoFillFieldsMissing',
                            { fields: autoFillMissingFields.join('、') },
                          )
                        }}
                      </div>
                    </div>
                  </ElFormItem>

                  <ElFormItem :label="$t('form-design.attribute.sortable')">
                    <ElSwitch v-model="activeItem.props.sortable" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.showSortButtons')"
                  >
                    <ElSwitch v-model="activeItem.props.showSortButtons" />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.copyable')">
                    <ElSwitch v-model="activeItem.props.copyable" />
                  </ElFormItem>

                  <div
                    class="mb-2 mt-2 border-t border-[var(--el-border-color-lighter)]"
                  ></div>
                  <div
                    class="mb-2 text-xs font-bold text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.subTable.nestedChildTables') }}
                  </div>
                  <div
                    class="mb-2 text-[10px] text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.subTable.nestedChildTablesTip') }}
                  </div>
                  <ElFormItem
                    :label="$t('form-design.attribute.subTable.nestHostOnly')"
                  >
                    <ElSwitch
                      :model-value="!!activeItem.props.nestHostOnly"
                      @update:model-value="
                        (v: boolean) => {
                          activeItem.props.nestHostOnly = v;
                          // 仅作列定义时不应再配置嵌套孙表
                          if (v) {
                            activeItem.props.nestedChildTables = [];
                          }
                        }
                      "
                    />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.subTable.nestHostOnlyTip') }}
                    </div>
                  </ElFormItem>
                  <template v-if="!activeItem.props.nestHostOnly">
                  <div class="mb-2 flex justify-end">
                    <ElButton plain size="small" @click="addNestedChildTable">
                      {{ $t('form-design.attribute.subTable.addNestedChild') }}
                    </ElButton>
                  </div>
                  <div
                    v-if="
                      (activeItem.props.nestedChildTables || []).length === 0
                    "
                    class="text-muted-foreground mb-2 text-xs"
                  >
                    —
                  </div>
                  <div
                    v-for="(nested, nestedIndex) in activeItem.props
                      .nestedChildTables || []"
                    :key="nested.id || nestedIndex"
                    class="mb-3 rounded border border-[var(--el-border-color-lighter)] p-2"
                  >
                    <div class="mb-2 flex items-center justify-between">
                      <span class="text-xs font-medium">
                        {{
                          $t('form-design.attribute.subTable.nestedChildTables')
                        }}
                        #{{ nestedIndex + 1 }}
                      </span>
                      <ElButton
                        type="danger"
                        link
                        size="small"
                        @click="removeNestedChildTable(nestedIndex)"
                      >
                        <ElIcon><Delete /></ElIcon>
                      </ElButton>
                    </div>
                    <ElFormItem
                      :label="$t('form-design.attribute.subTable.nestedChildTable')"
                    >
                      <ElSelect
                        :model-value="nested.childTable"
                        class="w-full"
                        filterable
                        clearable
                        :placeholder="
                          $t(
                            'form-design.attribute.subTable.nestedSelectChildTable',
                          )
                        "
                        @update:model-value="
                          (v: string) => onNestedChildTableChange(nestedIndex, v)
                        "
                      >
                        <ElOption
                          v-for="table in nestedChildTableCandidates"
                          :key="table.tableName"
                          :label="`${table.tableName} (${table.alias || table.tableName})`"
                          :value="table.tableName"
                        />
                      </ElSelect>
                      <div
                        v-if="nestedChildTableCandidates.length === 0"
                        class="mt-1 text-[10px] text-[var(--el-color-warning)]"
                      >
                        {{
                          $t(
                            'form-design.attribute.subTable.nestedChildNoCandidates',
                          )
                        }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.subTable.nestedParentFkField')
                      "
                    >
                      <ElSelect
                        v-model="nested.parentFkField"
                        class="w-full"
                        filterable
                        clearable
                        :placeholder="
                          $t(
                            'form-design.attribute.subTable.nestedSelectParentFk',
                          )
                        "
                      >
                        <ElOption
                          v-for="field in getNestedChildFkFieldCandidates(
                            nested.childTable,
                          )"
                          :key="field.name"
                          :label="`${field.name} (${field.comment || field.type})`"
                          :value="field.name"
                        />
                      </ElSelect>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.subTable.nestedButtonText')"
                    >
                      <ElInput
                        v-model="nested.buttonText"
                        :placeholder="
                          $t(
                            'form-design.attribute.subTable.nestedButtonTextPlaceholder',
                          )
                        "
                      />
                    </ElFormItem>

                    <div
                      class="mb-2 mt-3 text-xs font-medium text-[var(--el-text-color-secondary)]"
                    >
                      {{
                        $t(
                          'form-design.attribute.subTable.nestedDialogProperties',
                        )
                      }}
                    </div>
                    <ElFormItem
                      :label="$t('form-manager.listDesign.dialogWidth')"
                    >
                      <ElSelect
                        v-model="nested.dialogWidth"
                        class="w-full"
                        filterable
                        allow-create
                        default-first-option
                        :placeholder="
                          $t(
                            'form-manager.listDesign.containerSizePlaceholder',
                          )
                        "
                      >
                        <ElOption
                          :label="$t('form-manager.listDesign.widthSmall')"
                          value="600px"
                        />
                        <ElOption
                          :label="$t('form-manager.listDesign.widthMedium')"
                          value="800px"
                        />
                        <ElOption
                          :label="$t('form-manager.listDesign.widthLarge')"
                          value="1000px"
                        />
                        <ElOption
                          :label="$t('form-manager.listDesign.widthExtraLarge')"
                          value="1200px"
                        />
                        <ElOption label="80%" value="80%" />
                        <ElOption label="90%" value="90%" />
                      </ElSelect>
                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-manager.listDesign.containerSizeTip') }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="
                        $t(
                          'form-design.attribute.subTable.nestedDialogContentHeight',
                        )
                      "
                    >
                      <ElSelect
                        v-model="nested.dialogContentHeight"
                        class="w-full"
                        filterable
                        allow-create
                        default-first-option
                        :placeholder="
                          $t(
                            'form-manager.listDesign.containerSizePlaceholder',
                          )
                        "
                      >
                        <ElOption label="360px" value="360px" />
                        <ElOption label="480px" value="480px" />
                        <ElOption label="560px" value="560px" />
                        <ElOption label="640px" value="640px" />
                        <ElOption label="50vh" value="50vh" />
                        <ElOption label="70vh" value="70vh" />
                      </ElSelect>
                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{
                          $t(
                            'form-design.attribute.subTable.nestedDialogContentHeightTip',
                          )
                        }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-manager.listDesign.fullscreen')"
                    >
                      <ElSwitch v-model="nested.dialogFullscreen" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-manager.listDesign.draggable')"
                    >
                      <ElSwitch v-model="nested.dialogDraggable" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-manager.listDesign.closeOnClickModal')"
                    >
                      <ElSwitch v-model="nested.dialogCloseOnClickModal" />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-manager.listDesign.closeOnPressEscape')"
                    >
                      <ElSwitch v-model="nested.dialogCloseOnPressEscape" />
                    </ElFormItem>
                  </div>
                  </template>

                  <div
                    class="mb-2 mt-2 border-t border-[var(--el-border-color-lighter)]"
                  ></div>
                  <div
                    class="mb-2 text-xs font-bold text-[var(--el-text-color-secondary)]"
                  >
                    {{ $t('form-design.attribute.pagination') }}
                  </div>
                  <ElFormItem
                    :label="$t('form-design.attribute.enablePagination')"
                  >
                    <ElSwitch v-model="activeItem.props.pagination" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.pageSize')"
                    v-if="activeItem.props.pagination"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.pageSize"
                      :min="1"
                      :max="100"
                      controls-position="right"
                      class="w-full"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 省市区选择器属性 -->
              <template v-if="activeItem.type === 'region-selector'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.regionSelector')"
                  :default-expanded="true"
                >
                  <ElFormItem label="选择级别">
                    <ElSelect v-model="activeItem.props.level" class="w-full">
                      <ElOption label="省份" :value="1" />
                      <ElOption label="省/市" :value="2" />
                      <ElOption label="省/市/区" :value="3" />
                      <ElOption label="省/市/区/街道" :value="4" />
                      <ElOption label="省/市/区/街道/村庄" :value="5" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem label="悬停加载">
                    <ElSwitch
                      :model-value="activeItem.props.expandTrigger === 'hover'"
                      @update:model-value="
                        (val) =>
                          (activeItem.props.expandTrigger = val
                            ? 'hover'
                            : 'click')
                      "
                    />
                  </ElFormItem>
                  <ElFormItem label="可选任意级别">
                    <ElSwitch v-model="activeItem.props.checkStrictly" />
                  </ElFormItem>
                  <ElFormItem label="显示完整路径">
                    <ElSwitch v-model="activeItem.props.showAllLevels" />
                  </ElFormItem>
                  <ElFormItem label="分隔符">
                    <ElInput
                      v-model="activeItem.props.separator"
                      placeholder="/"
                      style="width: 80px"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 表格列设置 (仅在子表单内部组件显示) -->
              <template v-if="isInsideSubTable">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.layout.column')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.width')">
                    <ElInput
                      v-model="activeItem.props.columnWidth"
                      :placeholder="
                        $t('form-design.attribute.widthPlaceholder')
                      "
                    />
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.widthAutoTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.align')">
                    <ElSelect v-model="activeItem.props.columnAlign">
                      <ElOption
                        :label="$t('form-design.attribute.location.left')"
                        value="left"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.middle')"
                        value="center"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.right')"
                        value="right"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.fixed')">
                    <ElSelect v-model="activeItem.props.columnFixed">
                      <ElOption :label="$t('common.none')" value="" />
                      <ElOption
                        :label="$t('form-design.attribute.location.left')"
                        value="left"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.right')"
                        value="right"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <template v-if="parentSubTableHasSummary">
                    <ElFormItem
                      :label="
                        $t('form-design.attribute.subTable.enableColumnSummary')
                      "
                    >
                      <ElSwitch v-model="activeItem.props.enableSummary" />
                    </ElFormItem>
                    <ElFormItem
                      v-if="activeItem.props.enableSummary"
                      :label="$t('form-design.attribute.subTable.summaryType')"
                    >
                      <ElSelect
                        v-model="activeItem.props.summaryType"
                        placeholder="sum"
                      >
                        <ElOption
                          :label="
                            $t('form-design.attribute.subTable.summarySum')
                          "
                          value="sum"
                        />
                        <ElOption
                          :label="
                            $t('form-design.attribute.subTable.summaryAvg')
                          "
                          value="avg"
                        />
                        <ElOption
                          :label="
                            $t('form-design.attribute.subTable.summaryMin')
                          "
                          value="min"
                        />
                        <ElOption
                          :label="
                            $t('form-design.attribute.subTable.summaryMax')
                          "
                          value="max"
                        />
                        <ElOption
                          :label="
                            $t('form-design.attribute.subTable.summaryCount')
                          "
                          value="count"
                        />
                      </ElSelect>
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 栅格布局属性 -->
              <template v-if="activeItem.type === 'grid' && activeItem.columns">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.grid')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.gutter')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.gutter"
                      :min="0"
                      controls-position="right"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.justify')"
                  >
                    <ElSelect v-model="activeItem.props.justify">
                      <ElOption
                        :label="$t('form-design.attribute.location.left')"
                        value="start"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.center')"
                        value="center"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.right')"
                        value="end"
                      />
                      <ElOption label="Space Between" value="space-between" />
                      <ElOption label="Space Around" value="space-around" />
                      <ElOption label="Space Evenly" value="space-evenly" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.layout.align')">
                    <ElSelect v-model="activeItem.props.align">
                      <ElOption
                        :label="$t('form-design.attribute.location.top')"
                        value="top"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.middle')"
                        value="middle"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.bottom')"
                        value="bottom"
                      />
                    </ElSelect>
                  </ElFormItem>

                  <div
                    class="mb-3 border-b pb-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.basicSettings') }}
                  </div>
                  <div
                    class="mb-2 mt-2 border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.layout.column') }}
                  </div>
                  <div
                    v-for="(col, index) in activeItem.columns"
                    :key="index"
                    class="mb-2 flex items-center gap-2"
                  >
                    <span class="w-10 text-xs"
                      >{{ $t('form-design.attribute.layout.column')
                      }}{{ (index as any) + 1 }}</span
                    >
                    <ElInputNumber
                      v-model="col.span"
                      :min="1"
                      :max="24"
                      size="small"
                      class="flex-1"
                    />
                    <ElButton
                      type="danger"
                      link
                      size="small"
                      @click="removeGridColumn(index as any)"
                      v-if="activeItem.columns.length > 1"
                    >
                      <ElIcon class="w-4"><Delete /></ElIcon>
                    </ElButton>
                  </div>
                  <ElButton
                    type="primary"
                    link
                    size="small"
                    @click="addGridColumn"
                  >
                    + {{ $t('form-design.attribute.layout.addTab') }}
                  </ElButton>
                </ZqCollapsePanel>
              </template>

              <!-- 标题组件属性 -->
              <template v-if="activeItem.type === 'title'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.titleProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.titleText')">
                    <ElInput v-model="activeItem.props.text" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.titleFontSize')"
                  >
                    <ElSlider
                      v-model="activeItem.props.fontSize"
                      :min="12"
                      :max="28"
                      :step="1"
                      show-input
                      input-size="small"
                    />
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.titleTheme')">
                    <ElSelect v-model="activeItem.props.theme">
                      <ElOption
                        v-for="t in [
                          'primary',
                          'success',
                          'info',
                          'warning',
                          'danger',
                        ]"
                        :key="t"
                        :label="t"
                        :value="t"
                      >
                        <div class="flex items-center gap-2">
                          <div
                            class="h-3 w-3 rounded-sm"
                            :style="{ backgroundColor: `var(--el-color-${t})` }"
                          ></div>
                          <span>{{ t }}</span>
                        </div>
                      </ElOption>
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.titleShowBar')">
                    <ElSwitch v-model="activeItem.props.showBar" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.titleShowBorder')"
                  >
                    <ElSwitch v-model="activeItem.props.showBorder" />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 间距占位属性 -->
              <template v-if="activeItem.type === 'spacer'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.spacer')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.spacerHeight')">
                    <ElSlider
                      v-model="activeItem.props.height"
                      :min="4"
                      :max="200"
                      :step="4"
                      show-input
                      input-size="small"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 自定义区块属性 -->
              <template v-if="activeItem.type === 'custom-block'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :default-expanded="true"
                >
                  <template #title>
                    <span class="flex items-center">
                      {{ $t('form-design.customBlock.propsTitle') }}
                      <ElTooltip
                        :content="$t('form-design.customBlock.help.openGuide')"
                        placement="top"
                      >
                        <CircleHelp
                          class="ml-1 cursor-help text-[var(--el-text-color-placeholder)] hover:text-[var(--el-color-primary)]"
                          :size="14"
                          @click.stop="customBlockHelpVisible = true"
                        />
                      </ElTooltip>
                    </span>
                  </template>
                  <ElFormItem v-if="CUSTOM_BLOCK_REGISTERED_MODE_UI_ENABLED">
                    <template #label>
                      <span>{{ $t('form-design.customBlock.renderMode') }}</span>
                      <CustomBlockFieldHelp
                        tip-key="form-design.customBlock.help.fields.renderMode"
                      />
                    </template>
                    <ElRadioGroup v-model="activeItem.props.renderMode">
                      <ElRadio value="registered">
                        {{ $t('form-design.customBlock.modeRegistered') }}
                      </ElRadio>
                      <ElRadio value="script">
                        {{ $t('form-design.customBlock.modeScript') }}
                      </ElRadio>
                    </ElRadioGroup>
                  </ElFormItem>
                  <ElFormItem>
                    <template #label>
                      <span>{{ $t('form-design.customBlock.minHeight') }}</span>
                      <CustomBlockFieldHelp
                        tip-key="form-design.customBlock.help.fields.minHeight"
                      />
                    </template>
                    <ElInputNumber
                      v-model="activeItem.props.minHeight"
                      :min="40"
                      :max="800"
                      class="w-full"
                    />
                  </ElFormItem>
                  <ElFormItem>
                    <template #label>
                      <span>{{ $t('form-design.customBlock.showBorder') }}</span>
                      <CustomBlockFieldHelp
                        tip-key="form-design.customBlock.help.fields.showBorder"
                      />
                    </template>
                    <ElSwitch v-model="activeItem.props.showBorder" />
                  </ElFormItem>
                  <!-- 自定义 Class 暂不在属性面板配置
                  <ElFormItem>
                    <template #label>
                      <span>{{ $t('form-design.customBlock.blockClass') }}</span>
                      <CustomBlockFieldHelp
                        tip-key="form-design.customBlock.help.fields.blockClass"
                      />
                    </template>
                    <ElInput
                      v-model="activeItem.props.blockClass"
                      :placeholder="$t('form-design.customBlock.blockClassPlaceholder')"
                    />
                  </ElFormItem>
                  -->

                  <template v-if="showCustomBlockRegisteredPanel">
                    <ElFormItem>
                      <template #label>
                        <span>{{ $t('form-design.customBlock.componentKey') }}</span>
                        <CustomBlockFieldHelp
                          tip-key="form-design.customBlock.help.fields.componentKey"
                        />
                      </template>
                      <ElSelect
                        v-model="activeItem.props.componentKey"
                        filterable
                        clearable
                        class="w-full"
                        :placeholder="$t('form-design.customBlock.componentKeyPlaceholder')"
                        @change="onCustomBlockComponentKeyChange"
                      >
                        <ElOption
                          v-for="opt in customBlockOptions"
                          :key="opt.key"
                          :label="$t(opt.labelKey)"
                          :value="opt.key"
                        >
                          <div class="flex flex-col">
                            <span>{{ $t(opt.labelKey) }}</span>
                            <span
                              v-if="opt.descriptionKey"
                              class="text-xs text-[var(--el-text-color-secondary)]"
                            >
                              {{ $t(opt.descriptionKey) }}
                            </span>
                          </div>
                        </ElOption>
                      </ElSelect>
                    </ElFormItem>
                    <template v-if="customBlockPropsSchema.length">
                      <ElFormItem
                        v-for="field in customBlockPropsSchema"
                        :key="field.key"
                      >
                        <template #label>
                          <span>{{ $t(field.label) }}</span>
                          <CustomBlockFieldHelp
                            v-if="field.description"
                            :tip-key="field.description"
                          />
                        </template>
                        <ElInput
                          v-if="field.type === 'string'"
                          v-model="activeItem.props.componentProps[field.key]"
                          @focus="ensureCustomBlockComponentProps()"
                        />
                        <ElInputNumber
                          v-else-if="field.type === 'number'"
                          v-model="activeItem.props.componentProps[field.key]"
                          class="w-full"
                          @focus="ensureCustomBlockComponentProps()"
                        />
                        <ElSwitch
                          v-else-if="field.type === 'boolean'"
                          v-model="activeItem.props.componentProps[field.key]"
                          @change="ensureCustomBlockComponentProps()"
                        />
                        <CodeEditor
                          v-else
                          v-model="activeItem.props.componentProps[field.key]"
                          language="json"
                          height="120px"
                          @focus="ensureCustomBlockComponentProps()"
                        />
                      </ElFormItem>
                    </template>
                    <ElFormItem v-else>
                      <template #label>
                        <span>{{
                          $t('form-design.customBlock.componentPropsJson')
                        }}</span>
                        <CustomBlockFieldHelp
                          tip-key="form-design.customBlock.help.fields.componentPropsJson"
                        />
                      </template>
                      <CodeEditor
                        v-model="customBlockComponentPropsJson"
                        language="json"
                        height="160px"
                      />
                      <ElButton
                        class="mt-2"
                        size="small"
                        @click="applyCustomBlockComponentPropsJson"
                      >
                        {{ $t('form-design.customBlock.applyComponentPropsJson') }}
                      </ElButton>
                    </ElFormItem>
                  </template>

                  <template v-else-if="showCustomBlockScriptPanel">
                    <ElFormItem>
                      <template #label>
                        <span>{{
                          $t('form-design.customBlock.unifiedScript')
                        }}</span>
                        <CustomBlockFieldHelp
                          tip-key="form-design.customBlock.help.fields.unifiedScript"
                        />
                      </template>
                      <div
                        class="w-full cursor-pointer transition-colors"
                        @dblclick="openCustomBlockUnifiedEditor"
                      >
                        <CodeEditor
                          :model-value="customBlockScriptPreview"
                          language="html"
                          :line-numbers="false"
                          :fold-gutter="false"
                          :highlight-active-line="false"
                          readonly
                          :placeholder="
                            $t('form-design.scriptEditor.openEditor')
                          "
                          min-height="60px"
                          max-height="120px"
                        />
                      </div>
                      <!-- <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.scriptEditor.openEditor') }}
                      </div> -->
                    </ElFormItem>
                    <!-- 依赖字段暂不在属性面板配置
                    <ElFormItem>
                      <template #label>
                        <span>{{ $t('form-design.customBlock.scriptDeps') }}</span>
                        <CustomBlockFieldHelp
                          tip-key="form-design.customBlock.help.fields.scriptDeps"
                        />
                      </template>
                      <ElSelect
                        v-model="activeItem.props.scriptDeps"
                        multiple
                        filterable
                        collapse-tags
                        collapse-tags-tooltip
                        class="w-full"
                        :placeholder="$t('form-design.customBlock.scriptDepsPlaceholder')"
                      >
                        <ElOption
                          v-for="field in allFormFields"
                          :key="field.field"
                          :label="field.label"
                          :value="field.field"
                        />
                      </ElSelect>
                    </ElFormItem>
                    -->
                  </template>
                </ZqCollapsePanel>
              </template>

              <!-- 步骤组件属性 -->
              <template v-if="activeItem.type === 'steps' && activeItem.items">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.steps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.direction')">
                    <ElSelect v-model="activeItem.props.direction">
                      <ElOption
                        :label="$t('form-design.attribute.horizontal')"
                        value="horizontal"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.vertical')"
                        value="vertical"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.progressField')"
                  >
                    <ElSelect
                      v-model="activeItem.props.progressField"
                      filterable
                      clearable
                      class="w-full"
                      :placeholder="
                        $t('form-design.attribute.layout.progressFieldPlaceholder')
                      "
                      @change="onStepsProgressFieldChange"
                    >
                      <ElOption
                        v-for="field in mainTableProgressFields"
                        :key="field.value"
                        :label="field.label"
                        :value="field.value"
                      />
                    </ElSelect>
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.layout.progressFieldTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.progressField"
                    :label="$t('form-design.attribute.layout.progressMode')"
                  >
                    <ElSelect v-model="activeItem.props.progressMode" class="w-full">
                      <ElOption
                        :label="$t('form-design.attribute.layout.progressModeReadonly')"
                        value="readonly"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.layout.progressModeReadwrite')"
                        value="readwrite"
                      />
                    </ElSelect>
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.layout.progressModeTip') }}
                    </div>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.progressField"
                    :label="$t('form-design.attribute.layout.progressBase')"
                  >
                    <ElInputNumber
                      v-model="activeItem.props.progressBase"
                      :min="0"
                      :max="100"
                      controls-position="right"
                      class="w-full"
                    />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.layout.progressBaseTip') }}
                    </div>
                  </ElFormItem>

                  <template v-if="activeItem.props.direction === 'vertical'">
                    <ElFormItem
                      :label="$t('form-design.attribute.layout.stepMinHeight')"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.minHeight"
                        :min="0"
                        :max="1200"
                        :step="50"
                        controls-position="right"
                        class="w-full"
                        placeholder="auto"
                      />
                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.layout.stepMinHeightTip') }}
                      </div>
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.attribute.layout.stepSpace')"
                    >
                      <ElInputNumber
                        v-model="activeItem.props.space"
                        :min="0"
                        :max="500"
                        :step="10"
                        controls-position="right"
                        class="w-full"
                        placeholder="auto"
                      />
                      <div
                        class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                      >
                        {{ $t('form-design.attribute.layout.stepSpaceTip') }}
                      </div>
                    </ElFormItem>
                  </template>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.alignCenter')"
                  >
                    <ElSwitch v-model="activeItem.props.alignCenter" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.simple')"
                  >
                    <ElSwitch v-model="activeItem.props.simple" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.finishStatus')"
                  >
                    <ElSelect v-model="activeItem.props.finishStatus">
                      <ElOption label="success" value="success" />
                      <ElOption label="error" value="error" />
                      <ElOption label="finish" value="finish" />
                      <ElOption label="process" value="process" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.processStatus')"
                  >
                    <ElSelect v-model="activeItem.props.processStatus">
                      <ElOption label="wait" value="wait" />
                      <ElOption label="process" value="process" />
                      <ElOption label="finish" value="finish" />
                      <ElOption label="error" value="error" />
                      <ElOption label="success" value="success" />
                    </ElSelect>
                  </ElFormItem>

                  <div
                    class="mb-2 mt-2 flex items-center justify-between border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{
                      $t('form-design.attribute.layout.addStep')
                    }}</span>
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="
                        activeItem?.items &&
                        activeItem.items.push({
                          title: $t('form-design.attribute.layout.addStep'),
                          description: '',
                          name: `${Date.now()}`,
                          children: [],
                        })
                      "
                    >
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>

                  <draggable
                    v-model="activeItem.items"
                    item-key="name"
                    handle=".handle"
                    :animation="200"
                  >
                    <template #item="{ element, index }">
                      <div
                        class="mb-2 flex items-center gap-2 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                      >
                        <ElIcon
                          class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                        >
                          <Rank />
                        </ElIcon>
                        <div class="flex flex-1 flex-col gap-1">
                          <ElInput
                            v-model="element.title"
                            :placeholder="
                              $t('form-design.attribute.layout.stepTitle')
                            "
                            size="small"
                          />
                          <ElInput
                            v-model="element.description"
                            :placeholder="
                              $t('form-design.attribute.layout.stepDescription')
                            "
                            size="small"
                          />
                        </div>
                        <ElButton
                          type="danger"
                          link
                          size="small"
                          @click="
                            activeItem?.items &&
                            activeItem.items.splice(index as any, 1)
                          "
                          v-if="activeItem.items.length > 1"
                        >
                          <ElIcon class="w-4"><Delete /></ElIcon>
                        </ElButton>
                      </div>
                    </template>
                  </draggable>
                </ZqCollapsePanel>
              </template>

              <!-- 分割线属性 -->
              <template v-if="activeItem.type === 'divider'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.dividerProps')"
                  :default-expanded="true"
                >
                  <ElFormItem :label="$t('form-design.attribute.label')">
                    <ElInput
                      v-model="activeItem.label"
                      :placeholder="
                        $t('form-design.material.components.divider')
                      "
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.contentPosition')"
                  >
                    <ElSelect v-model="activeItem.props.contentPosition">
                      <ElOption
                        :label="$t('form-design.attribute.location.left')"
                        value="left"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.center')"
                        value="center"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.location.right')"
                        value="right"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.borderStyle')">
                    <ElSelect v-model="activeItem.props.borderStyle">
                      <ElOption
                        :label="$t('form-design.attribute.solid')"
                        value="solid"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.dashed')"
                        value="dashed"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.dotted')"
                        value="dotted"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem :label="$t('form-design.attribute.direction')">
                    <ElSelect v-model="activeItem.props.direction">
                      <ElOption
                        :label="$t('form-design.attribute.horizontal')"
                        value="horizontal"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.vertical')"
                        value="vertical"
                      />
                    </ElSelect>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 折叠面板属性 -->
              <template
                v-if="activeItem.type === 'collapse' && activeItem.items"
              >
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.collapse')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.accordion')"
                  >
                    <ElSwitch v-model="activeItem.props.accordion" />
                  </ElFormItem>

                  <div
                    class="mb-3 border-b pb-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.basicSettings') }}
                  </div>
                  <div
                    class="mb-2 mt-2 flex items-center justify-between border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{
                      $t('form-design.attribute.layout.addPanel')
                    }}</span>
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="
                        activeItem?.items &&
                        activeItem.items.push({
                          title: $t('form-design.attribute.layout.addPanel'),
                          name: `${Date.now()}`,
                          children: [],
                        })
                      "
                    >
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>

                  <draggable
                    v-model="activeItem.items"
                    item-key="name"
                    handle=".handle"
                    :animation="200"
                  >
                    <template #item="{ element, index }">
                      <div
                        class="mb-2 flex items-center gap-2 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                      >
                        <ElIcon
                          class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                        >
                          <Rank />
                        </ElIcon>
                        <div class="flex flex-1 flex-col gap-1">
                          <ElInput
                            v-model="element.title"
                            :placeholder="$t('form-design.attribute.label')"
                            size="small"
                          />
                          <ElInput
                            v-model="element.name"
                            placeholder="Name"
                            size="small"
                          />
                        </div>
                        <ElButton
                          type="danger"
                          link
                          size="small"
                          @click="
                            activeItem?.items &&
                            activeItem.items.splice(index as any, 1)
                          "
                          v-if="activeItem.items.length > 1"
                        >
                          <ElIcon class="w-4"><Delete /></ElIcon>
                        </ElButton>
                      </div>
                    </template>
                  </draggable>
                </ZqCollapsePanel>
              </template>

              <!-- ZQ 折叠面板属性 -->
              <template v-if="activeItem.type === 'zq-collapse'">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.zqCollapse')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.zqCollapseTitle')"
                  >
                    <ElInput
                      v-model="activeItem.props.title"
                      :placeholder="
                        $t('form-design.material.components.zqCollapse')
                      "
                      clearable
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.layout.zqCollapseDefaultExpanded')
                    "
                  >
                    <ElSwitch v-model="activeItem.props.defaultExpanded" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.zqCollapseVariant')"
                  >
                    <ElSelect v-model="activeItem.props.variant" class="w-full">
                      <ElOption
                        :label="
                          $t('form-design.attribute.layout.zqCollapseVariantBorder')
                        "
                        value="border"
                      />
                      <ElOption
                        :label="
                          $t(
                            'form-design.attribute.layout.zqCollapseVariantBackground',
                          )
                        "
                        value="background"
                      />
                      <ElOption
                        :label="
                          $t('form-design.attribute.layout.zqCollapseVariantPlain')
                        "
                        value="plain"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.layout.zqCollapseArrowPosition')
                    "
                  >
                    <ElRadioGroup v-model="activeItem.props.arrowPosition">
                      <ElRadio value="left">
                        {{
                          $t(
                            'form-design.attribute.layout.zqCollapseArrowLeft',
                          )
                        }}
                      </ElRadio>
                      <ElRadio value="right">
                        {{
                          $t(
                            'form-design.attribute.layout.zqCollapseArrowRight',
                          )
                        }}
                      </ElRadio>
                    </ElRadioGroup>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 标签页属性 -->
              <template v-if="activeItem.type === 'tabs' && activeItem.items">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.tabs')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.tabType')"
                  >
                    <ElSelect v-model="activeItem.props.type">
                      <ElOption
                        :label="$t('form-design.attribute.default')"
                        value=""
                      />
                      <ElOption label="Card" value="card" />
                      <ElOption label="Border Card" value="border-card" />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.tabPosition')"
                  >
                    <ElRadioGroup
                      v-model="activeItem.props.tabPosition"
                      size="small"
                    >
                      <ElRadioButton label="top">
                        {{ $t('form-design.attribute.location.top') }}
                      </ElRadioButton>
                      <ElRadioButton label="right">
                        {{ $t('form-design.attribute.location.right') }}
                      </ElRadioButton>
                      <ElRadioButton label="bottom">
                        {{ $t('form-design.attribute.location.bottom') }}
                      </ElRadioButton>
                      <ElRadioButton label="left">
                        {{ $t('form-design.attribute.location.left') }}
                      </ElRadioButton>
                    </ElRadioGroup>
                  </ElFormItem>

                  <div
                    class="mb-3 border-b pb-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.basicSettings') }}
                  </div>
                  <div
                    class="mb-2 mt-2 flex items-center justify-between border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{ $t('form-design.attribute.layout.addTab') }}</span>
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="
                        activeItem?.items &&
                        activeItem.items.push({
                          label: $t('form-design.attribute.layout.addTab'),
                          name: `${Date.now()}`,
                          children: [],
                        })
                      "
                    >
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>

                  <draggable
                    v-model="activeItem.items"
                    item-key="name"
                    handle=".handle"
                    :animation="200"
                  >
                    <template #item="{ element, index }">
                      <div
                        class="mb-2 flex items-center gap-2 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                      >
                        <ElIcon
                          class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                        >
                          <Rank />
                        </ElIcon>
                        <div class="flex flex-1 flex-col gap-1">
                          <ElInput
                            v-model="element.label"
                            :placeholder="$t('form-design.attribute.label')"
                            size="small"
                          />
                          <ElInput
                            v-model="element.name"
                            placeholder="Name"
                            size="small"
                          />
                        </div>
                        <ElButton
                          type="danger"
                          link
                          size="small"
                          @click="
                            activeItem?.items &&
                            activeItem.items.splice(index as any, 1)
                          "
                          v-if="activeItem.items.length > 1"
                        >
                          <ElIcon class="w-4"><Delete /></ElIcon>
                        </ElButton>
                      </div>
                    </template>
                  </draggable>
                </ZqCollapsePanel>
              </template>

              <!-- ZQ 标签页属性 -->
              <template v-if="activeItem.type === 'zq-tabs' && activeItem.items">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.material.components.zqTabs')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.zqTabsVertical')"
                  >
                    <ElSwitch v-model="activeItem.props.vertical" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.zqTabsWidth')"
                  >
                    <ElInput
                      v-model="activeItem.props.width"
                      placeholder="fit-content"
                      clearable
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.layout.zqTabsItemWidth')"
                  >
                    <ElInput
                      v-model="activeItem.props.itemWidth"
                      placeholder="120px"
                      clearable
                    />
                  </ElFormItem>

                  <div
                    class="mb-3 border-b pb-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    {{ $t('form-design.attribute.basicSettings') }}
                  </div>
                  <div
                    class="mb-2 mt-2 flex items-center justify-between border-t pt-2 font-bold text-[var(--el-text-color-primary)]"
                  >
                    <span>{{ $t('form-design.attribute.layout.addTab') }}</span>
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="
                        activeItem?.items &&
                        activeItem.items.push({
                          label: $t('form-design.attribute.layout.addTab'),
                          name: `${Date.now()}`,
                          icon: '',
                          children: [],
                        })
                      "
                    >
                      {{ $t('form-design.add') }}
                    </ElButton>
                  </div>

                  <draggable
                    v-model="activeItem.items"
                    item-key="name"
                    handle=".handle"
                    :animation="200"
                  >
                    <template #item="{ element, index }">
                      <div
                        class="mb-2 flex items-center gap-2 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                      >
                        <ElIcon
                          class="handle w-4 cursor-move text-[var(--el-text-color-secondary)]"
                        >
                          <Rank />
                        </ElIcon>
                        <div class="flex flex-1 flex-col gap-1">
                          <ElInput
                            v-model="element.label"
                            :placeholder="$t('form-design.attribute.label')"
                            size="small"
                          />
                          <ElInput
                            v-model="element.name"
                            placeholder="Name"
                            size="small"
                          />
                          <ElFormItem
                            :label="$t('form-design.attribute.layout.tabIcon')"
                            class="!mb-0"
                          >
                            <ZqIconPicker
                              v-model="element.icon"
                              prefix="lucide"
                              class="w-full"
                            />
                          </ElFormItem>
                        </div>
                        <ElButton
                          type="danger"
                          link
                          size="small"
                          @click="
                            activeItem?.items &&
                            activeItem.items.splice(index as any, 1)
                          "
                          v-if="activeItem.items.length > 1"
                        >
                          <ElIcon class="w-4"><Delete /></ElIcon>
                        </ElButton>
                      </div>
                    </template>
                  </draggable>
                </ZqCollapsePanel>
              </template>
              <!-- 操作属性 -->
              <template v-if="showOperationPropsSection">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.operationProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.clearable')"
                    v-if="hasProp('clearable')"
                  >
                    <ElSwitch v-model="activeItem.props.clearable" />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('common.disabled')"
                    v-if="hasProp('disabled')"
                  >
                    <ElSwitch v-model="activeItem.props.disabled" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.type !== 'sub-table'"
                    :label="$t('form-design.attribute.required')"
                  >
                    <ElSwitch v-model="activeItem.props.required" />
                  </ElFormItem>
                  <ElFormItem
                    v-if="
                      activeItem.type !== 'sub-table' &&
                      activeItem.props.required
                    "
                    :label="$t('form-design.attribute.requiredCondition')"
                  >
                    <ConditionBuilder
                      v-model="activeItem.requiredCondition"
                      :fields="dependableFields"
                    />
                    <div
                      class="mt-1 text-[10px] text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.requiredConditionTip') }}
                    </div>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 默认值 -->
              <template v-if="supportsDefaultValue">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.defaultValue')"
                  :default-expanded="true"
                >
                  <!-- 文本输入类 -->
                  <ElFormItem
                    v-if="['input', 'textarea', 'code-editor'].includes(activeItem.type)"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElInput
                      v-model="activeItem.defaultValue"
                      :type="
                        activeItem.type === 'input' ? 'text' : 'textarea'
                      "
                      :rows="activeItem.type === 'code-editor' ? 4 : activeItem.type === 'textarea' ? 2 : undefined"
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      clearable
                      size="small"
                    />
                  </ElFormItem>

                  <!-- JSON 可视化默认值 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'json-visual-editor'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <JsonVisualEditor
                      :model-value="
                        activeItem.defaultValue ??
                        (activeItem.props?.rootAsObject === false ? null : {})
                      "
                      :height="180"
                      :min-height="120"
                      :root-as-object="activeItem.props?.rootAsObject !== false"
                      visual-max-height="240px"
                      default-mode="visual"
                      @update:model-value="
                        (val: unknown) => {
                          activeItem.defaultValue = val;
                        }
                      "
                    />
                  </ElFormItem>

                  <!-- 数字输入 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'input-number'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElInputNumber
                      v-model="activeItem.defaultValue"
                      :min="activeItem.props?.min"
                      :max="activeItem.props?.max"
                      :step="activeItem.props?.step"
                      :precision="activeItem.props?.precision"
                      controls-position="right"
                      class="w-full"
                      size="small"
                    />
                  </ElFormItem>

                  <!-- 下拉/单选/多选：支持指定选项值或按顺序 -->
                  <template v-else-if="isSelectLikeDefaultValueComponent">
                    <ElFormItem
                      :label="$t('form-design.attribute.defaultValueMode')"
                    >
                      <ElRadioGroup
                        v-model="activeDefaultValueMode"
                        size="small"
                      >
                        <ElRadio value="value">
                          {{ $t('form-design.attribute.defaultValueModeValue') }}
                        </ElRadio>
                        <ElRadio value="index">
                          {{ $t('form-design.attribute.defaultValueModeIndex') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>

                    <template v-if="activeDefaultValueMode === 'value'">
                      <ElFormItem
                        :label="$t('form-design.attribute.defaultValue')"
                      >
                        <ElSelect
                          v-model="activeItem.defaultValue"
                          :placeholder="
                            $t('form-design.attribute.defaultValuePlaceholder')
                          "
                          :loading="loadingDefaultValueOptions"
                          :multiple="isMultipleOptionDefaultValue"
                          :collapse-tags="isMultipleOptionDefaultValue"
                          clearable
                          class="w-full"
                          size="small"
                          @focus="refreshDefaultValueOptions"
                        >
                          <ElOption
                            v-for="opt in defaultValueOptionsForSelect"
                            :key="opt.value"
                            :label="opt.label"
                            :value="opt.value"
                          />
                        </ElSelect>
                      </ElFormItem>
                    </template>

                    <template v-else>
                      <ElFormItem
                        :label="$t('form-design.attribute.defaultValueIndex')"
                      >
                        <ElSelect
                          v-if="isMultipleOptionDefaultValue"
                          v-model="activeItem.defaultValue"
                          :placeholder="
                            $t(
                              'form-design.attribute.defaultValueIndexPlaceholder',
                            )
                          "
                          :loading="loadingDefaultValueOptions"
                          :disabled="defaultValueIndexPickerOptions.length === 0"
                          clearable
                          multiple
                          collapse-tags
                          class="w-full"
                          size="small"
                          @focus="refreshDefaultValueOptions"
                        >
                          <ElOption
                            v-for="opt in defaultValueIndexPickerOptions"
                            :key="opt.value"
                            :label="opt.label"
                            :value="opt.value"
                          />
                        </ElSelect>
                        <ElInputNumber
                          v-else
                          v-model="activeItem.defaultValue"
                          :min="1"
                          :max="
                            defaultValueOptionsForSelect.length > 0
                              ? defaultValueOptionsForSelect.length
                              : undefined
                          "
                          :disabled="defaultValueOptionsForSelect.length === 0"
                          :placeholder="
                            $t(
                              'form-design.attribute.defaultValueIndexPlaceholder',
                            )
                          "
                          controls-position="right"
                          class="w-full"
                          size="small"
                          @focus="refreshDefaultValueOptions"
                        />
                      </ElFormItem>
                      <div
                        class="mb-2 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{
                          defaultValueOptionsForSelect.length > 0
                            ? $t('form-design.attribute.defaultValueIndexHint', {
                                count: defaultValueOptionsForSelect.length,
                              })
                            : $t(
                                'form-design.attribute.defaultValueIndexEmptyHint',
                              )
                        }}
                      </div>
                    </template>
                  </template>

                  <!-- 开关 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'switch'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElSwitch v-model="activeItem.defaultValue" />
                  </ElFormItem>

                  <!-- 日期 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'date'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <div
                      v-if="activeItem.props?.defaultNow"
                      class="text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.defaultNowEnabledHint') }}
                    </div>
                    <ElDatePicker
                      v-else
                      v-model="activeItem.defaultValue"
                      :type="activeItem.props?.type || 'date'"
                      :format="activeItem.props?.format || 'YYYY-MM-DD'"
                      :value-format="
                        activeItem.props?.valueFormat || 'YYYY-MM-DD'
                      "
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      class="!w-full"
                      size="small"
                    />
                  </ElFormItem>

                  <!-- 时间 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'time'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <div
                      v-if="activeItem.props?.defaultNow"
                      class="text-xs text-[var(--el-text-color-secondary)]"
                    >
                      {{ $t('form-design.attribute.defaultNowEnabledHint') }}
                    </div>
                    <ElTimePicker
                      v-else
                      v-model="activeItem.defaultValue"
                      :format="activeItem.props?.format || 'HH:mm:ss'"
                      :value-format="
                        activeItem.props?.valueFormat || 'HH:mm:ss'
                      "
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      class="!w-full"
                      size="small"
                    />
                  </ElFormItem>

                  <!-- 滑块 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'slider'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElInputNumber
                      v-model="activeItem.defaultValue"
                      :min="activeItem.props?.min || 0"
                      :max="activeItem.props?.max || 100"
                      :step="activeItem.props?.step || 1"
                      controls-position="right"
                      class="w-full"
                      size="small"
                    />
                  </ElFormItem>

                  <!-- 评分 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'rate'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElRate
                      v-model="activeItem.defaultValue"
                      :max="activeItem.props?.max || 5"
                      :allow-half="activeItem.props?.allowHalf"
                    />
                  </ElFormItem>

                  <!-- 颜色 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'color'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElColorPicker
                      v-model="activeItem.defaultValue"
                      :show-alpha="activeItem.props?.showAlpha"
                    />
                  </ElFormItem>

                  <!-- 级联选择 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'cascader'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElCascader
                      v-model="activeItem.defaultValue"
                      :options="defaultValueTreeOptionsForComponent"
                      :props="dvCascaderElProps"
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      :loading="loadingDefaultValueOptions"
                      clearable
                      class="w-full"
                      size="small"
                      @visible-change="(v: boolean) => v && refreshDefaultValueOptions()"
                    />
                  </ElFormItem>

                  <!-- 树选择 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'tree-select'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElTreeSelect
                      v-model="activeItem.defaultValue"
                      :data="defaultValueTreeOptionsForComponent"
                      :lazy="dvIsTreeSelectLazy"
                      :load="dvIsTreeSelectLazy ? dvTreeSelectLoadFn : undefined"
                      node-key="value"
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      :loading="loadingDefaultValueOptions"
                      :multiple="activeItem.props?.multiple"
                      :check-strictly="activeItem.props?.checkStrictly"
                      :render-after-expand="false"
                      clearable
                      class="w-full"
                      size="small"
                      @visible-change="(v: boolean) => v && refreshDefaultValueOptions()"
                    />
                  </ElFormItem>

                  <!-- 表格选择器 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'table-selector'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <TableSelector
                      v-model="activeItem.defaultValue"
                      :multiple="activeItem.props?.multiple"
                      :data-source-type="activeItem.dataSource?.type || 'static'"
                      :dict-code="activeItem.dataSource?.dictCode"
                      :data-source-code="activeItem.dataSource?.dataSourceCode"
                      :api-url="activeItem.dataSource?.apiUrl"
                      :api-method="activeItem.dataSource?.apiMethod"
                      :api-params="activeItem.dataSource?.apiParams"
                      :data-source-execute-params="
                        activeItem.dataSource?.type === 'dataSource'
                          ? buildDesignTimeDataSourceParams(
                              activeItem.dataSource.dataSourceParams,
                            )
                          : undefined
                      "
                      :data-source-param-configs="
                        activeItem.dataSource?.dataSourceParams
                      "
                      :form-code="activeItem.dataSource?.formCode"
                      :label-field="
                        getFormDataLabelFields(activeItem.dataSource)[0] ||
                        resolveTableSelectorLabelField(activeItem.dataSource)
                      "
                      :label-fields="
                        getFormDataLabelFields(activeItem.dataSource)
                      "
                      :label-separator="
                        getFormDataLabelSeparator(activeItem.dataSource)
                      "
                      :value-field="
                        resolveTableSelectorValueField(activeItem.dataSource)
                      "
                      :columns="activeItem.tableSelectorConfig?.columns || []"
                      :search-fields="
                        activeItem.tableSelectorConfig?.searchFields || []
                      "
                      :dialog-title="activeItem.tableSelectorConfig?.dialogTitle"
                      :dialog-width="activeItem.tableSelectorConfig?.dialogWidth"
                      :options="activeItem.options || []"
                      clearable
                      size="small"
                      class="w-full"
                    />
                  </ElFormItem>

                  <!-- 表单选择器 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'form-selector'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <FormSelector
                      v-model="activeItem.defaultValue"
                      :multiple="activeItem.props?.multiple"
                      :form-code="activeItem.formSelectorConfig?.formCode"
                      :view-id="activeItem.formSelectorConfig?.viewId"
                      :label-field="
                        getSelectorLabelFields(activeItem.formSelectorConfig)[0] ||
                        activeItem.formSelectorConfig?.labelField ||
                        'name'
                      "
                      :label-fields="
                        getSelectorLabelFields(activeItem.formSelectorConfig)
                      "
                      :label-separator="
                        getSelectorLabelSeparator(activeItem.formSelectorConfig)
                      "
                      :value-field="activeItem.formSelectorConfig?.valueField || 'id'"
                      :dialog-title="activeItem.props?.dialogTitle"
                      :dialog-width="activeItem.props?.dialogWidth"
                      clearable
                      size="small"
                      class="w-full"
                    />
                  </ElFormItem>

                  <!-- 金额输入 -->
                  <ElFormItem
                    v-else-if="activeItem.type === 'money-input'"
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElInputNumber
                      v-model="activeItem.defaultValue"
                      :precision="activeItem.props?.precision || 2"
                      controls-position="right"
                      class="w-full"
                      size="small"
                    />
                  </ElFormItem>

                  <!-- 系统选择器类（部门/用户/角色/岗位/区域）+ 二维码 -->
                  <ElFormItem
                    v-else-if="
                      [
                        'dept-selector',
                        'user-selector',
                        'role-selector',
                        'post-selector',
        'region-selector',
        'qrcode-generator',
        'barcode-generator',
        'scan-input',
      ].includes(activeItem.type)
                    "
                    :label="$t('form-design.attribute.defaultValue')"
                  >
                    <ElInput
                      v-model="activeItem.defaultValue"
                      :placeholder="
                        $t('form-design.attribute.defaultValuePlaceholder')
                      "
                      clearable
                      size="small"
                    />
                    <div
                      class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                    >
                      {{ $t('form-design.attribute.defaultValueIdHint') }}
                    </div>
                  </ElFormItem>
                </ZqCollapsePanel>
              </template>

              <!-- 正则校验 -->
              <ZqCollapsePanel
                v-if="showValidation"
                class="mb-2 mt-4"
                :default-expanded="true"
              >
                <template #title>
                  <span class="flex w-full items-center justify-between">
                    <span>{{ $t('form-design.attribute.regex') }}</span>
                    <ElButton
                      type="primary"
                      link
                      style="font-size: smaller"
                      @click.stop="addRegRule"
                    >
                      {{ $t('form-design.attribute.addRegRule') }}
                    </ElButton>
                  </span>
                </template>
                <div
                  v-for="(rule, index) in activeItem.regList"
                  :key="index"
                  class="relative mb-4 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                >
                  <ElButton
                    type="danger"
                    link
                    size="small"
                    class="absolute right-1 top-1"
                    @click="
                      activeItem?.regList &&
                      activeItem.regList.splice(index as any, 1)
                    "
                  >
                    <ElIcon class="w-3"><Close /></ElIcon>
                  </ElButton>

                  <ElFormItem
                    :label="$t('form-design.attribute.regex')"
                    class="mb-1"
                  >
                    <ElSelect
                      :model-value="getPatternSelectValue(rule.pattern)"
                      @change="(val: string) => handlePatternChange(val, rule)"
                      :placeholder="$t('form-design.attribute.regex')"
                    >
                      <ElOption
                        v-for="item in REG_PATTERNS"
                        :key="item.pattern"
                        :label="item.label"
                        :value="item.pattern"
                      />
                    </ElSelect>
                  </ElFormItem>

                  <ElFormItem
                    :label="$t('form-design.attribute.pattern')"
                    class="mb-1"
                  >
                    <ElInput v-model="rule.pattern" placeholder="/^...$/ " />
                  </ElFormItem>

                  <ElFormItem
                    :label="$t('form-design.attribute.errorMessage')"
                    class="mb-0"
                  >
                    <ElInput
                      v-model="rule.message"
                      :placeholder="$t('form-design.attribute.errorMessage')"
                    />
                  </ElFormItem>
                </div>
                <div
                  v-if="!activeItem.regList || activeItem.regList.length === 0"
                  class="py-2 text-center text-xs text-[var(--el-text-color-placeholder)]"
                >
                  {{ $t('form-design.attribute.noValidationRuleTip') }}
                </div>
              </ZqCollapsePanel>

              <!-- 跨字段校验 -->
              <div v-if="showCrossValidation" class="mt-4">
                <div
                  class="group-title mb-2 flex items-center justify-between pb-2 text-xs text-[var(--el-text-color-regular)]"
                >
                  <span class="font-bold">{{
                    $t('form-design.attribute.crossValidation.title')
                  }}</span>
                  <ElButton
                    type="primary"
                    link
                    size="small"
                    @click="addCrossValidation"
                  >
                    {{ $t('form-design.add') }}
                  </ElButton>
                </div>
                <div
                  v-for="(cv, index) in activeItem.props.crossValidations"
                  :key="index"
                  class="relative mb-4 rounded border border-[var(--el-border-color-lighter)] bg-[var(--el-fill-color-light)] p-2"
                >
                  <ElButton
                    type="danger"
                    link
                    size="small"
                    class="absolute right-1 top-1"
                    @click="removeCrossValidation(index)"
                  >
                    <ElIcon class="w-3"><Close /></ElIcon>
                  </ElButton>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.crossValidation.targetField')
                    "
                    class="!mb-2"
                  >
                    <ElSelect
                      v-model="cv.targetField"
                      :placeholder="$t('ui.placeholder.select')"
                      size="small"
                    >
                      <ElOption
                        v-for="f in crossValidationFields"
                        :key="f.field"
                        :label="`${f.label} (${f.field})`"
                        :value="f.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.crossValidation.operator')
                    "
                    class="!mb-2"
                  >
                    <ElSelect v-model="cv.operator" size="small">
                      <ElOption
                        v-for="op in crossValidationOperators"
                        :key="op.value"
                        :label="op.label"
                        :value="op.value"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    :label="
                      $t('form-design.attribute.crossValidation.errorMessage')
                    "
                    class="!mb-0"
                  >
                    <ElInput
                      v-model="cv.message"
                      size="small"
                      :placeholder="
                        $t(
                          'form-design.attribute.crossValidation.errorMessagePlaceholder',
                        )
                      "
                    />
                  </ElFormItem>
                </div>
                <div
                  v-if="
                    !activeItem.props.crossValidations ||
                    activeItem.props.crossValidations.length === 0
                  "
                  class="py-2 text-center text-xs text-[var(--el-text-color-placeholder)]"
                >
                  {{ $t('form-design.attribute.crossValidation.noRuleTip') }}
                </div>
              </div>

              <!-- 唯一性校验 -->
              <div v-if="showUniqueCheck" class="mt-4">
                <ZqCollapsePanel
                  class="mb-2"
                  :title="$t('form-design.attribute.uniqueCheck.title')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.uniqueCheck.enable')"
                  >
                    <ElSwitch v-model="activeItem.props.uniqueCheck" />
                    <ElTooltip
                      :content="
                        $t('form-design.attribute.uniqueCheck.enableTip')
                      "
                      placement="top"
                    >
                      <CircleHelp
                        class="ml-1 cursor-help align-middle text-[var(--el-text-color-placeholder)]"
                        :size="14"
                      />
                    </ElTooltip>
                  </ElFormItem>
                  <ElFormItem
                    v-if="activeItem.props.uniqueCheck"
                    :label="$t('form-design.attribute.uniqueCheck.message')"
                  >
                    <ElInput
                      v-model="activeItem.props.uniqueCheckMessage"
                      size="small"
                      :placeholder="
                        $t(
                          'form-design.attribute.uniqueCheck.messagePlaceholder',
                        )
                      "
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </div>

              <!-- 高级设置（布局组件同样支持显示/隐藏条件） -->
              <div v-if="showVisibilityProps">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.advancedSettings')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.showCondition')"
                  >
                    <ConditionBuilder
                      v-model="activeItem.showCondition"
                      :fields="dependableFields"
                    />
                  </ElFormItem>
                  <ElFormItem
                    :label="$t('form-design.attribute.hideCondition')"
                  >
                    <ConditionBuilder
                      v-model="activeItem.hideCondition"
                      :fields="dependableFields"
                    />
                  </ElFormItem>
                </ZqCollapsePanel>
              </div>

              <!-- JS 代码设置（适用于非布局组件） -->
              <template v-if="supportsCustomScript">
                <ZqCollapsePanel
                  class="mb-2 mt-4"
                  :title="$t('form-design.attribute.customScriptProps')"
                  :default-expanded="true"
                >
                  <ElFormItem
                    :label="$t('form-design.attribute.enableCustomScript')"
                  >
                    <ElSwitch v-model="activeItem.props.enableCustomScript" />
                  </ElFormItem>
                  <template v-if="activeItem.props.enableCustomScript">
                    <ElFormItem
                      :label="$t('form-design.attribute.scriptTrigger')"
                    >
                      <ElRadioGroup v-model="activeItem.props.scriptTrigger">
                        <ElRadio value="deps">
                          {{ $t('form-design.attribute.scriptTriggerDeps') }}
                        </ElRadio>
                        <ElRadio value="any">
                          {{ $t('form-design.attribute.scriptTriggerAny') }}
                        </ElRadio>
                      </ElRadioGroup>
                    </ElFormItem>
                    <template v-if="activeItem.props.scriptTrigger !== 'any'">
                      <ElFormItem
                        v-for="section in scriptDependencySelectorSections"
                        :key="section.key"
                        :label="section.label"
                      >
                        <ElSelect
                          :model-value="getScriptSectionDeps(section)"
                          multiple
                          filterable
                          collapse-tags
                          collapse-tags-tooltip
                          :placeholder="
                            $t('form-design.attribute.scriptDepsPlaceholder')
                          "
                          class="w-full"
                          @update:model-value="
                            updateScriptSectionDeps(section, $event)
                          "
                        >
                          <ElOption
                            v-for="field in section.options"
                            :key="field.field"
                            :label="`${field.label} (${field.field})`"
                            :value="field.field"
                          />
                        </ElSelect>
                      </ElFormItem>
                    </template>
                    <ElFormItem
                      :label="$t('form-design.attribute.customScript')"
                    >
                      <div
                        class="w-full cursor-pointer transition-colors"
                        @dblclick="openScriptEditor"
                      >
                        <CodeEditor
                          v-model="activeItem.props.customScript"
                          language="javascript"
                          :line-numbers="false"
                          :fold-gutter="false"
                          :highlight-active-line="false"
                          readonly
                          :placeholder="
                            $t('form-design.scriptEditor.openEditor')
                          "
                          min-height="60px"
                          max-height="120px"
                        />
                      </div>
                      <div
                        class="mt-1 text-xs text-[var(--el-text-color-placeholder)]"
                      >
                        {{ $t('form-design.scriptEditor.openEditor') }}
                      </div>
                    </ElFormItem>
                  </template>
                </ZqCollapsePanel>
              </template>
            </ElForm>
          </div>
        </ElScrollbar>
        <div
          v-else
          class="flex h-full items-center justify-center p-4 text-sm text-[var(--el-text-color-placeholder)]"
        >
          {{ $t('form-design.attribute.selectComponentTip') }}
        </div>
      </div>

      <div v-else-if="activeTab === 'form'" class="h-full">
        <ElScrollbar class="h-full">
          <div class="p-4">
            <ElForm label-position="top" size="small">
              <!-- 基础属性 -->
              <ZqCollapsePanel
                class="mb-2"
                :title="$t('form-design.attribute.basicSettings')"
                :default-expanded="true"
              >
                <ElFormItem :label="$t('form-design.attribute.align')">
                  <ElRadioGroup v-model="formConf.labelPosition">
                    <ElRadioButton label="left">
                      {{ $t('form-design.attribute.location.left') }}
                    </ElRadioButton>
                    <ElRadioButton label="right">
                      {{ $t('form-design.attribute.location.right') }}
                    </ElRadioButton>
                    <ElRadioButton label="top">
                      {{ $t('form-design.attribute.location.top') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>

                <ElFormItem :label="$t('form-design.attribute.labelWidth')">
                  <ElInputNumber
                    v-model="formConf.labelWidth"
                    :min="0"
                    :step="10"
                    controls-position="right"
                    class="w-full"
                  />
                </ElFormItem>

                <ElFormItem :label="$t('form-design.attribute.componentSize')">
                  <ElSelect v-model="formConf.size" class="w-full">
                    <ElOption
                      :label="$t('form-design.attribute.default')"
                      value="default"
                    />
                    <ElOption
                      :label="$t('form-design.attribute.large')"
                      value="large"
                    />
                    <ElOption
                      :label="$t('form-design.attribute.small')"
                      value="small"
                    />
                  </ElSelect>
                </ElFormItem>

                <ElFormItem label="全局禁用">
                  <ElSwitch v-model="formConf.disabled" />
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    开启后所有表单项将禁用
                  </div>
                </ElFormItem>
              </ZqCollapsePanel>

              <!-- 布局间距 -->
              <ZqCollapsePanel
                class="mb-2 mt-4"
                title="布局间距"
                :default-expanded="true"
              >
                <!-- 表单内边距（四方向） -->
                <div class="mb-3">
                  <div class="mb-1 flex items-center justify-between">
                    <span class="text-xs text-[var(--el-text-color-regular)]">{{
                      $t('form-design.formProps.formPadding')
                    }}</span>
                    <ElButton
                      :type="formConf.formPaddingLinked ? 'primary' : 'default'"
                      link
                      size="small"
                      @click="
                        formConf.formPaddingLinked = !formConf.formPaddingLinked
                      "
                    >
                      <span class="text-xs">{{
                        formConf.formPaddingLinked
                          ? $t('form-design.formProps.linked')
                          : $t('form-design.formProps.unlinked')
                      }}</span>
                    </ElButton>
                  </div>
                  <div class="grid grid-cols-2 gap-2">
                    <ElFormItem
                      :label="$t('form-design.formProps.top')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formPaddingTop"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.bottom')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formPaddingBottom"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.left')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formPaddingLeft"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.right')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formPaddingRight"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                  </div>
                </div>

                <!-- 表单外边距（四方向） -->
                <div class="mb-3">
                  <div class="mb-1 flex items-center justify-between">
                    <span class="text-xs text-[var(--el-text-color-regular)]">{{
                      $t('form-design.formProps.formMargin')
                    }}</span>
                    <ElButton
                      :type="formConf.formMarginLinked ? 'primary' : 'default'"
                      link
                      size="small"
                      @click="
                        formConf.formMarginLinked = !formConf.formMarginLinked
                      "
                    >
                      <span class="text-xs">{{
                        formConf.formMarginLinked
                          ? $t('form-design.formProps.linked')
                          : $t('form-design.formProps.unlinked')
                      }}</span>
                    </ElButton>
                  </div>
                  <div class="grid grid-cols-2 gap-2">
                    <ElFormItem
                      :label="$t('form-design.formProps.top')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formMarginTop"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.bottom')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formMarginBottom"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.left')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formMarginLeft"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                    <ElFormItem
                      :label="$t('form-design.formProps.right')"
                      class="!mb-1"
                    >
                      <ElInputNumber
                        v-model="formConf.formMarginRight"
                        :min="0"
                        :max="100"
                        :step="4"
                        controls-position="right"
                        class="w-full"
                        size="small"
                      />
                    </ElFormItem>
                  </div>
                </div>

                <ElFormItem label="表单项间距">
                  <ElInputNumber
                    v-model="formConf.itemSpacing"
                    :min="0"
                    :max="50"
                    :step="2"
                    controls-position="right"
                    class="w-full"
                  />
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    表单项之间的垂直间距（px）
                  </div>
                </ElFormItem>
              </ZqCollapsePanel>

              <!-- 容器尺寸 -->
              <ZqCollapsePanel
                class="mb-2 mt-4"
                title="容器尺寸"
                :default-expanded="true"
              >
                <ElFormItem label="表单宽度">
                  <ElInput
                    v-model="formConf.formWidth"
                    placeholder="100% 或 800px"
                  />
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    支持百分比或像素值
                  </div>
                </ElFormItem>

                <ElFormItem label="最大宽度">
                  <ElInput
                    v-model="formConf.formMaxWidth"
                    placeholder="留空表示不限制"
                  />
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    限制表单最大宽度（如：1200px）
                  </div>
                </ElFormItem>
              </ZqCollapsePanel>

              <!-- 外观样式 -->
              <ZqCollapsePanel
                class="mb-2 mt-4"
                title="外观样式"
                :default-expanded="true"
              >
                <ElFormItem label="背景颜色">
                  <div class="flex items-center gap-2">
                    <ElColorPicker
                      v-model="formConf.formBackground"
                      show-alpha
                      :predefine="[
                        'rgba(255, 255, 255, 1)',
                        'rgba(245, 247, 250, 1)',
                        'rgba(64, 158, 255, 0.1)',
                        'rgba(103, 194, 58, 0.1)',
                        'rgba(230, 162, 60, 0.1)',
                        'rgba(245, 108, 108, 0.1)',
                      ]"
                    />
                    <ElInput
                      v-model="formConf.formBackground"
                      placeholder="留空使用默认，支持 rgba"
                      class="flex-1"
                    />
                  </div>
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    支持透明度，如：rgba(255, 255, 255, 0.5)
                  </div>
                </ElFormItem>

                <ElFormItem label="显示边框">
                  <ElSwitch v-model="formConf.formBorder" />
                </ElFormItem>

                <ElFormItem label="边框圆角" v-if="formConf.formBorder">
                  <ElInputNumber
                    v-model="formConf.formBorderRadius"
                    :min="0"
                    :max="50"
                    :step="2"
                    controls-position="right"
                    class="w-full"
                  />
                </ElFormItem>

                <ElFormItem label="显示阴影">
                  <ElSwitch v-model="formConf.formShadow" />
                  <div
                    class="mt-1 text-xs text-[var(--el-text-color-secondary)]"
                  >
                    为表单容器添加阴影效果
                  </div>
                </ElFormItem>
              </ZqCollapsePanel>

              <!-- 生命周期触发 -->
              <ZqCollapsePanel
                class="mb-2 mt-4"
                :title="$t('form-design.formLifecycle.title')"
                :default-expanded="true"
              >
                <FormLifecycleHooksPanel />
              </ZqCollapsePanel>
            </ElForm>
          </div>
        </ElScrollbar>
      </div>
    </div>

    <!-- 数据源编辑器弹窗 -->
    <OptionsEditor
      v-if="activeItem"
      v-model="showOptionsEditor"
      :data="activeItem.options || []"
      @confirm="handleOptionsConfirm"
    />

    <!-- JS 代码编辑器弹窗 -->
    <ScriptEditorDialog
      v-if="activeItem"
      ref="scriptEditorDialogRef"
      :model-value="activeItem.props.customScript || ''"
      :fields="scriptDialogFields"
      :current-field="activeItem.field"
      @update:model-value="
        (val: string) => {
          if (activeItem) activeItem.props.customScript = val;
        }
      "
    />

    <!-- 按钮脚本编辑器弹窗 -->
    <ButtonScriptEditorDialog
      v-if="buttonActionProps"
      ref="buttonScriptEditorRef"
      :model-value="buttonActionProps.actionScript || ''"
      :fields="scriptDialogFields"
      :current-field="activeItem?.field"
      :script-mode="
        buttonActionProps.actionType === 'dataSource' ? 'callback' : 'action'
      "
      @update:model-value="
        (val: string) => {
          if (buttonActionProps) buttonActionProps.actionScript = val;
        }
      "
    />

    <CustomBlockUnifiedScriptEditorDialog
      v-if="activeItem?.type === 'custom-block'"
      ref="customBlockUnifiedEditorRef"
      :fields="customBlockScriptFields"
      :table-configs="customBlockTableConfigs"
      :form-code="formCode"
      :form-name="formName"
      :block-label="activeItem?.label"
      :form-conf="formConf"
      :custom-block-item-id="activeItem?.id"
      @confirm="applyCustomBlockUnifiedScript"
    />

    <CustomBlockHelpDialog v-model="customBlockHelpVisible" />
  </div>
</template>

<style scoped>
:deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
}
</style>
