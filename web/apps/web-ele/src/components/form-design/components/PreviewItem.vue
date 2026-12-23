<script setup lang="ts">
import { ZqTabs, ZqCollapsePanel } from '@zq/ui';
import type { DataSourceConfig, FormDataFilter } from '../store/formDesignStore';

import {
  computed,
  inject,
  nextTick,
  onMounted,
  provide,
  ref,
  type Ref,
  watch,
  watchEffect,
} from 'vue';

import { useDebounceFn } from '@vueuse/core';

import { CircleHelp } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ArrowDown,
  Bottom,
  Check,
  CopyDocument,
  Delete,
  Plus,
  Rank,
  Top,
} from '@element-plus/icons-vue';
import dayjs from 'dayjs';
import {
  ElAlert,
  ElButton,
  ElCascader,
  ElCheckbox,
  ElCheckboxGroup,
  ElCol,
  ElCollapse,
  ElCollapseItem,
  ElColorPicker,
  ElDatePicker,
  ElDivider,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElFormItem,
  ElIcon,
  ElMessage,
  ElImage,
  ElImageViewer,
  ElInput,
  ElInputNumber,
  ElOption,
  ElPagination,
  ElRadio,
  ElRadioButton,
  ElRadioGroup,
  ElRate,
  ElRow,
  ElSelect,
  ElSlider,
  ElStep,
  ElSteps,
  ElSwitch,
  ElTable,
  ElTableColumn,
  ElTabPane,
  ElTabs,
  ElTimeline,
  ElTimelineItem,
  ElTimePicker,
  ElTooltip,
  ElTreeSelect,
} from 'element-plus';
import draggable from 'vuedraggable';

import { checkFormDataUniqueApi } from '#/api/online-dev/form-data-api';
import { requestClient } from '#/api/request';
import {
  createButtonScriptHelpers,
  createDataSourceWorkflowScriptHelpers,
  createScriptRequestHelper,
  createFieldControlHelpers,
  executeButtonAction,
  useButtonWorkflowLoading,
} from '../composables/useButtonAction';
import { wrapMenuItemAsButton } from '../composables/buttonActionDefaults';
import {
  areDataSourceFieldDepsReady,
  areFormDataFilterDepsReady,
  areFormDataSourceFilterDepsReady,
  buildFormDataFilterParams,
  buildFormDataSourceFilterParams,
  buildFormSelectorInitialFilters,
  fetchAllFormDataPages,
  getDataSourceFieldDepSignature,
  getEffectiveFormFilterMode,
  getFormDataSourceFilterDepSignature,
  hasFormDataSourceFilters,
  mergeOptionsDataModel,
} from '#/utils/form-data-filters';
import { getDefaultFilterContext } from '#/views/online-dev/form-render/utils/default-filter-helpers';
import { useUserStore } from '@vben/stores';
import {
  getReverseAutoFillContext,
  hasReverseAutoFillEnabled,
} from '#/utils/reverse-auto-fill';
import { getFileUrl } from '#/composables/useFileUrl';
import { IMAGE_PREVIEW_Z_INDEX } from '../../zq-form/shared/imagePreviewZIndex';
import FileListCell from '#/views/online-dev/form-render/components/FileListCell.vue';
import GenerateDocumentDialog from '#/views/online-dev/form-render/components/GenerateDocumentDialog.vue';
import {
  resolveItemDefaultValue,
  shouldResolveIndexDefault,
} from '../utils/defaultValueResolver';
import {
  buildRuntimeDataSourceParams,
  extractListRows,
  resolveTableSelectorLabelField,
  resolveTableSelectorValueField,
} from '../utils/table-selector-field-probe';
import {
  coerceExpandMultipleToRowsCellValue,
  collectSubTableCellIds,
  emptySelectableFieldValue,
  getAutoFillFields,
  getSubTableInitialRowCount,
  getSubTableMinRows,
  SUB_TABLE_AUTO_ROWS_KEY,
  subTableRowsNeedAutoRowSync,
  syncSubTableRowsFromColumnOptions,
} from '../utils/subTableHelpers';
import type { NestedChildTableConfig } from '../utils/nestedChildTables';
import {
  cascadeNestedChildrenAfterParentReplace,
  ensureSubTableRowAutoUuid,
  findSubTableSchema,
  getParentRowKey,
  normalizeNestedChildTables,
  remapNestedChildParentKeys,
  removeNestedChildRowsForParent,
  resolveTablePkField,
} from '../utils/nestedChildTables';
import NestedSubTableDialog from './NestedSubTableDialog.vue';
import {
  getSelectColumnOptionsDepSignature,
  loadSelectColumnOptions,
} from '../utils/loadSelectColumnOptions';
import {
  canActivateStepsIndex,
  canGoStepsNext,
  getStepsContainerStyle,
  getStepsSpace,
  resolveStepsMaxAllowedIndex,
  syncStepsProgressField,
} from '../utils/stepsHelpers';
import { buildZqTabItems, isZqTabActive, normalizeZqTabKey } from '../utils/zqTabsHelpers';
import { isZqCollapseDefaultExpanded } from '../utils/zqCollapseHelpers';
import {
  buildTransferData,
  ensureTransferItem,
  validateTransferSelection,
} from '../utils/transferHelpers';
import CustomBlockHost from '../custom-blocks/CustomBlockHost.vue';
import { useFormDesignStore } from '../store/formDesignStore';
import { useIsolatedFormDesignContext } from '../composables/formDesignContext';
import { normalizeGridGutter, normalizeGridRowGap } from '../utils/parseScriptTemplate';
import { resolveScriptDependencyWatchValues } from '../utils/scriptDependencyResolver';
import { getComponentBindProps } from '../utils/formDesignItemUtils';
import {
  createConditionEvalModel,
  evaluateFormCondition,
  resolveEffectiveFieldProps,
  resolveEffectiveRequired,
} from '../utils/fieldPropRuntime';
import { appendFieldPropScriptParams } from '../utils/formScriptFieldPropInjection';
import {
  buildFormDataSearchFields,
  formatFormDataRecordLabel,
  formatRuntimeRecordLabel,
  getFormDataLabelFields,
  getFormDataLabelSeparator,
  getSelectorLabelFields,
  getSelectorLabelSeparator,
  hasFormDataLabelFields,
  resolveRuntimeLabelFields,
  resolveRuntimeLabelSeparator,
} from '../utils/displayLabelFields';

import AiImageOcr from '../../zq-form/ai-image-ocr/ai-image-ocr.vue';
import CodeGenerator from '../../zq-form/code-generator/code-generator.vue';
import CronSelector from '../../zq-form/cron-selector/cron-selector.vue';
import CurrentDatetime from '../../zq-form/current-datetime/current-datetime.vue';
import CurrentUser from '../../zq-form/current-user/current-user.vue';
import DeptSelector from '../../zq-form/dept-selector/dept-selector.vue';
import FileSelector from '../../zq-form/file-selector/file-selector.vue';
import FormSelector from '../../zq-form/form-selector/form-selector.vue';
import FormulaInput from '../../zq-form/formula-input/formula-input.vue';
import ImageCompressUpload from '../../zq-form/image-compress-upload/image-compress-upload.vue';
import ImageSelector from '../../zq-form/image-selector/image-selector.vue';
import LinkedField from '../../zq-form/linked-field/linked-field.vue';
import MoneyInput from '../../zq-form/money-input/money-input.vue';
import PostSelector from '../../zq-form/post-selector/post-selector.vue';
import QRCodeGenerator from '../../zq-form/qrcode-generator/qrcode-generator.vue';
import BarcodeGenerator from '../../zq-form/barcode-generator/barcode-generator.vue';
import ScanInput from '../../zq-form/scan-input/scan-input.vue';
import CodeEditor from '../../zq-form/code-editor/code-editor.vue';
import JsonVisualEditor from '../../zq-form/json-visual-editor/json-visual-editor.vue';
import RegionSelector from '../../zq-form/region-selector/region-selector.vue';
import RichTextEditor from '../../zq-form/rich-text-editor/rich-text-editor.vue';
import { ZqMarkEditorForm } from '../../zq-form/zq-mark-editor';
import RoleSelector from '../../zq-form/role-selector/role-selector.vue';
import SignaturePad from '../../zq-form/signature-pad/signature-pad.vue';
import {
  normalizeSelectModelValue,
  parseListLikeValue,
} from '../../zq-form/shared/parseListLikeValue';
import {
  resolveScriptResult,
  scriptRuntimeElMessage,
  scriptRuntimeElMessageBox,
  wrapScriptBodyAsAsync,
} from '../utils/scriptRuntimeHelpers';
import { transformInputValue } from '../utils/inputValueTransform';
import { normalizeSchemaRules } from '../utils/formItemRules';
import TableSelector from '../../zq-form/table-selector/table-selector.vue';
import { Transfer } from '../../zq-form/transfer';
import UserSelector from '../../zq-form/user-selector/user-selector.vue';


defineOptions({
  name: 'PreviewItem',
});

const props = defineProps<{
  /** 编辑时的记录ID（唯一性校验时排除自身） */
  editId?: string;
  /** 字段权限配置 */
  fieldPermissions?: Record<
    string,
    { mask_rule?: null | string; permission?: string; permission_type?: string }
  >;
  /** 表单编码（用于唯一性校验等后端调用） */
  formCode?: string;
  /** 表单只读（查看模式或无编辑权限），禁止子表行级增删改 */
  formReadonly?: boolean;
  /** 是否为编辑模式 */
  isEdit?: boolean;
  /** 表单设计器预览模式（编码生成走 preview 接口，不消耗流水号）；设计画布也会传入 pc/mobile 视口标识 */
  previewMode?: boolean | 'mobile' | 'pc';
  isTable?: boolean;
  item: any;
  modelValue: any;
  /** 子表单中 ElFormItem 的 prop 前缀，如 "subTable.0." */
  propPrefix?: string;
  /** 主表表单数据（子表中使用，用于 JS 代码访问主表字段） */
  rootModel?: any;
  /** 子表数据数组引用（用于 expandMultipleToRows 功能） */
  subTableRows?: any[];
  /** 子表配置引用（用于 expandMultipleToRows 获取 children 初始化新行） */
  subTableItem?: any;
  /** 子表按选项自动行：父级传入的驱动列选项（优先于 inject） */
  subTableAutoRowOptions?: Array<{ label?: any; value: any; _raw?: any }>;
}>();

const formDesignStore = useFormDesignStore();
const isIsolatedFormDesignContext = useIsolatedFormDesignContext();

const injectedFormItems = inject<Ref<any[]> | any[] | null>(
  'codeGeneratorFormItems',
  null,
);
const injectedTableConfigs = inject<Ref<any[]> | any[] | null>(
  'formDesignTableConfigs',
  null,
);
const injectedFormRenderRef = inject<Ref<any> | null>('formRenderRef', null);
const formDialogHydrating = inject<Ref<boolean> | null>('formDataDialogHydrating', null);

const nestedDialogVisible = ref(false);
const nestedDialogConfig = ref<NestedChildTableConfig | null>(null);
const nestedDialogParentKey = ref('');
const nestedDialogChildSchema = ref<any | null>(null);
/** 打开弹窗时冻结只读态（含孙表字段权限 / props.readonly） */
const nestedDialogReadonly = ref(false);

const nestedChildTables = computed(() => {
  if (props.item?.type !== 'sub-table' || props.item.props?.nestHostOnly) {
    return [];
  }
  return normalizeNestedChildTables(props.item.props?.nestedChildTables);
});

const rootFormModel = computed(
  () => props.rootModel || props.modelValue || {},
);

function resolveFormItemsList(): any[] {
  const injected = injectedFormItems
    ? ((injectedFormItems as any).value ?? injectedFormItems)
    : null;
  if (Array.isArray(injected) && injected.length) return injected;
  return formDesignStore.formConf?.items || [];
}

function resolveTableConfigsList(): any[] {
  const injected = injectedTableConfigs
    ? ((injectedTableConfigs as any).value ?? injectedTableConfigs)
    : null;
  if (Array.isArray(injected) && injected.length) return injected;
  const fromStore = [
    formDesignStore.dataSource?.mainTable,
    ...(formDesignStore.dataSource?.subTables || []),
  ].filter(Boolean);
  return fromStore as any[];
}

function getCurrentSubTableConfig() {
  if (props.item?.type !== 'sub-table' || !props.item.field) return null;
  const configs = resolveTableConfigsList();
  const fromConfigs = configs.find(
    (t: any) => t?.type === 'sub' && t.tableName === props.item.field,
  );
  if (fromConfigs) return fromConfigs;
  const subs = formDesignStore.dataSource?.subTables || [];
  return subs.find((t: any) => t.tableName === props.item.field) || null;
}

function getCurrentSubTablePkField() {
  return resolveTablePkField(getCurrentSubTableConfig() || undefined, 'id');
}

function getCurrentSubTablePkStrategy() {
  const cfg = getCurrentSubTableConfig() as { pkStrategy?: string } | null;
  return cfg?.pkStrategy || 'auto_uuid';
}

function ensureParentRowKeyForNesting(row: any): string {
  const pkField = getCurrentSubTablePkField();
  const prevKey = getParentRowKey(row, pkField);
  // 嵌套孙表必须有稳定业务主键；只读/字段只读时不改写
  if (
    !props.formReadonly &&
    isSubTableMutable.value &&
    nestedChildTables.value.length > 0
  ) {
    ensureSubTableRowAutoUuid(row, pkField);
  }
  const parentKey = getParentRowKey(row, pkField);
  if (
    !props.formReadonly &&
    isSubTableMutable.value &&
    prevKey &&
    parentKey &&
    String(prevKey) !== String(parentKey)
  ) {
    const root = rootFormModel.value;
    for (const nested of nestedChildTables.value) {
      if (!nested.childTable || !nested.parentFkField) continue;
      root[nested.childTable] = remapNestedChildParentKeys(
        root[nested.childTable],
        nested.parentFkField,
        prevKey,
        parentKey,
      );
    }
  }
  return parentKey;
}

function isNestedChildTableReadonly(childTable: string, childSchema: any) {
  if (props.formReadonly || !isSubTableMutable.value) return true;
  if (childSchema?.props?.readonly) return true;
  const perm = getColumnFieldPermission(childTable);
  if (perm) {
    const permType = perm.permission_type || perm.permission;
    if (permType !== 'write') return true;
  }
  return false;
}

function openNestedChildDialog(nested: NestedChildTableConfig, row: any) {
  const parentKey = ensureParentRowKeyForNesting(row);
  if (!parentKey) {
    ElMessage.warning(
      $t('form-design.attribute.subTable.nestedOpenNeedParentKey'),
    );
    return;
  }
  const schema = findSubTableSchema(resolveFormItemsList(), nested.childTable);
  if (!schema) {
    ElMessage.warning(
      $t('form-design.attribute.subTable.nestedOpenNeedSchema', {
        table: nested.childTable,
      }),
    );
    return;
  }
  nestedDialogConfig.value = nested;
  nestedDialogParentKey.value = parentKey;
  nestedDialogChildSchema.value = schema;
  nestedDialogReadonly.value = isNestedChildTableReadonly(
    nested.childTable,
    schema,
  );
  nestedDialogVisible.value = true;
}

function cascadeRemoveNestedChildrenForRow(row: any) {
  if (!row || nestedChildTables.value.length === 0) return;
  const root = rootFormModel.value;
  const pkField = getCurrentSubTablePkField();
  const parentKey = getParentRowKey(row, pkField);
  if (!parentKey) return;
  for (const nested of nestedChildTables.value) {
    if (!nested.childTable || !nested.parentFkField) continue;
    root[nested.childTable] = removeNestedChildRowsForParent(
      root[nested.childTable],
      nested.parentFkField,
      parentKey,
    );
  }
}

const isDesignPreviewMode = computed(
  () =>
    isIsolatedFormDesignContext ||
    props.previewMode === true ||
    props.previewMode === 'pc' ||
    props.previewMode === 'mobile',
);

/** 查看态仍可执行的按钮动作（不改数据，仅打开弹窗） */
const READONLY_EXECUTABLE_ACTIONS = new Set([
  'printTemplate',
  'generateDocument',
]);

function isReadonlyExecutableAction(actionType?: string) {
  return !!actionType && READONLY_EXECUTABLE_ACTIONS.has(actionType);
}

function isButtonDisabledInReadonly(actionType?: string) {
  return props.formReadonly && !isReadonlyExecutableAction(actionType);
}

function isDropdownDisabledInReadonly(menuItems?: any[]) {
  if (!props.formReadonly) return false;
  return !menuItems?.some((menuItem) =>
    isReadonlyExecutableAction(menuItem?.actionType),
  );
}

/** 编码生成器在设计预览中走 preview 接口 */
const isCodeGeneratorPreviewMode = isDesignPreviewMode;

const fieldProp = computed(() => {
  return props.propPrefix
    ? `${props.propPrefix}${props.item.field}`
    : props.item.field;
});

const effectiveProps = computed(() =>
  resolveEffectiveFieldProps(props.item, props.rootModel || props.modelValue),
);

const effectiveItem = computed(() => ({
  ...props.item,
  props: effectiveProps.value,
}));

const fieldRules = computed(() => getRules(effectiveItem.value));

/**
 * 当前字段是否隐藏标题。
 * 子表开启 hideLabel 时：仅表格模式单元格内隐藏（有表头）；卡片/行内仍显示列 label。
 */
const shouldHideLabel = computed(() => {
  if (props.item.hideLabel) return true;
  if (!props.subTableItem?.hideLabel) return false;
  const mode = props.subTableItem?.props?.displayMode || 'table';
  return mode === 'table' || !props.subTableItem?.props?.displayMode;
});

/** 选项加载 / 过滤依赖的表单数据（主表 + 当前行） */
function getOptionsDataModel(): Record<string, any> {
  return mergeOptionsDataModel(props.rootModel, props.modelValue);
}

const userStore = useUserStore();

function getFilterBuildContext() {
  return getDefaultFilterContext(userStore);
}

/** 将表单数据源过滤配置合并到请求参数；依赖未就绪时返回 false */
function appendFormDataFiltersToParams(
  params: Record<string, any>,
  settings: DataSourceConfig,
): boolean {
  if (!hasFormDataSourceFilters(settings)) return true;
  const dataModel = getOptionsDataModel();
  if (!areFormDataSourceFilterDepsReady(settings, dataModel)) {
    return false;
  }
  Object.assign(
    params,
    buildFormDataSourceFilterParams(settings, dataModel, getFilterBuildContext()),
  );
  return true;
}

function getFormDataFilterState(settings: DataSourceConfig | undefined) {
  if (!settings || !hasFormDataSourceFilters(settings)) {
    return { ready: true, params: {} as Record<string, any>, hasFilters: false };
  }
  const dataModel = getOptionsDataModel();
  const ready = areFormDataSourceFilterDepsReady(settings, dataModel);
  return {
    ready,
    hasFilters: true,
    params: ready
      ? buildFormDataSourceFilterParams(
          settings,
          dataModel,
          getFilterBuildContext(),
        )
      : {},
  };
}

function clearSelectFieldValue() {
  if (isDesignPreviewMode.value) return;
  // 详情回填时（FormDataDialog loading=true）依赖字段从空→记录值也会触发数据源 watcher，
  // 此时不能把刚回填的已选值清空；加载完成后用户手改日期才会正常清空。
  if (formDialogHydrating?.value) return;
  if (
    props.item.type === 'transfer' ||
    props.item.type === 'checkbox' ||
    props.item.props?.multiple
  ) {
    props.modelValue[props.item.field] = [];
  } else {
    props.modelValue[props.item.field] = null;
  }
}

// 动态选项数据
const dynamicOptions = ref<any[]>([]);
const isLoadingOptions = ref(false);

const subTableAutoRowsCtx = inject(
  SUB_TABLE_AUTO_ROWS_KEY,
  computed(() => null),
);

const isAutoRowsDriverColumn = computed(() => {
  const driverField =
    props.subTableItem?.props?.autoRowsFromField ??
    subTableAutoRowsCtx.value?.driverField;
  return (
    !!driverField &&
    driverField === props.item.field &&
    ['checkbox', 'radio', 'select'].includes(props.item.type)
  );
});

const resolvedAutoRowDriverOptions = computed(() => {
  if (props.subTableAutoRowOptions?.length) {
    return props.subTableAutoRowOptions;
  }
  return subTableAutoRowsCtx.value?.options ?? [];
});

function resolveAutoRowOptionLabel(
  opt: { label?: any; value: any; _raw?: any } | undefined,
  val: any,
): string {
  if (!opt) {
    return val !== undefined && val !== null && val !== '' ? String(val) : '';
  }
  const ds = props.item.dataSource as DataSourceConfig | undefined;
  const raw = opt._raw ?? opt;
  if (hasFormDataLabelFields(ds)) {
    const label = formatFormDataRecordLabel(raw, ds, '');
    if (label) return label;
  }
  if (raw.label !== undefined && raw.label !== '') {
    return String(raw.label);
  }
  return String(opt.label ?? val ?? '');
}

const autoRowsDriverDisplayLabel = computed(() => {
  if (!isAutoRowsDriverColumn.value) return '';
  const field = props.item.field;
  if (!field) return '';

  const val = props.modelValue[field];
  const selected = props.modelValue[`${field}_selectedItem`];
  if (selected) {
    const ds = props.item.dataSource as DataSourceConfig | undefined;
    if (hasFormDataLabelFields(ds)) {
      const label = formatFormDataRecordLabel(selected, ds, '');
      if (label) return label;
    }
    if (selected.label !== undefined && selected.label !== '') {
      return String(selected.label);
    }
  }

  const opts = resolvedAutoRowDriverOptions.value;
  const opt = opts.find((o: any) => String(o.value) === String(val));
  return resolveAutoRowOptionLabel(opt, val);
});

// 获取当前字段的权限
const fieldPermission = computed(() => {
  const fieldName = props.item.field;
  if (!fieldName || !props.fieldPermissions) {
    return null;
  }
  return props.fieldPermissions[fieldName] || null;
});

// 判断字段是否只读（read 权限或 masked 权限）
const isFieldReadonly = computed(() => {
  if (props.formReadonly) {
    return true;
  }
  if (!fieldPermission.value) {
    return false;
  }
  // 兼容 permission_type 和 permission 两种key
  const permType =
    fieldPermission.value.permission_type || fieldPermission.value.permission;
  return permType === 'read' || permType === 'masked';
});

// 判断字段是否隐藏
const isFieldHidden = computed(() => {
  if (!fieldPermission.value) {
    return false;
  }
  // 兼容 permission_type 和 permission 两种key
  const permType =
    fieldPermission.value.permission_type || fieldPermission.value.permission;
  return permType === 'hidden';
});

function getColumnFieldPermission(fieldName: string) {
  if (!fieldName || !props.fieldPermissions) {
    return null;
  }
  return props.fieldPermissions[fieldName] || null;
}

function isSubTableColumnHidden(fieldName: string) {
  const perm = getColumnFieldPermission(fieldName);
  if (!perm) {
    return false;
  }
  const permType = perm.permission_type || perm.permission;
  return permType === 'hidden';
}

const isSubTableContainerHidden = computed(() => {
  if (props.item?.type !== 'sub-table' || !props.item.field) {
    return false;
  }
  // 仅作嵌套列定义：运行时主画布隐藏（Dialog 内会临时关闭 nestHostOnly）
  if (props.item.props?.nestHostOnly) {
    return true;
  }
  return isSubTableColumnHidden(props.item.field);
});

const visibleSubTableColumns = computed(() => {
  if (props.item?.type !== 'sub-table') {
    return [];
  }
  return (props.item.children || []).filter(
    (col: any) => col.field && !isSubTableColumnHidden(col.field),
  );
});

/** 子表是否允许行级增删改（受表单只读、props.readonly 及子表字段 write 权限控制） */
const isSubTableMutable = computed(() => {
  if (props.formReadonly) {
    return false;
  }
  if (props.item?.props?.readonly) {
    return false;
  }
  if (props.item?.type === 'sub-table' && props.item.field) {
    const perm = getColumnFieldPermission(props.item.field);
    if (perm) {
      const permType = perm.permission_type || perm.permission;
      if (permType !== 'write') {
        return false;
      }
    }
  }
  return true;
});

// 需要特殊处理的选择器组件类型
const MASKED_SELECTOR_TYPES = new Set([
  'dept-selector',
  'post-selector',
  'region-selector',
  'role-selector',
  'user-selector',
]);

// 判断是否是脱敏的选择器组件（需要显示禁用的 input 而不是选择器）
const isMaskedSelector = computed(() => {
  if (!fieldPermission.value) {
    return false;
  }
  const permType =
    fieldPermission.value.permission_type || fieldPermission.value.permission;
  return permType === 'masked' && MASKED_SELECTOR_TYPES.has(props.item.type);
});

// 获取脱敏选择器的显示值（编辑时显示 name，新增时显示提示）
const maskedSelectorDisplayValue = computed(() => {
  if (!isMaskedSelector.value) return '';
  const fieldName = props.item.field;
  // 尝试获取关联的 _name 字段值
  const nameValue = props.modelValue[`${fieldName}_name`];
  if (nameValue) {
    return nameValue;
  }
  // 如果没有 _name 字段，尝试去掉 _id 后缀获取 name
  if (fieldName.endsWith('_id')) {
    const baseName = fieldName.slice(0, -3);
    const baseNameValue = props.modelValue[`${baseName}_name`];
    if (baseNameValue) {
      return baseNameValue;
    }
  }
  return '';
});

// 获取实际使用的选项（静态或动态）
const effectiveOptions = computed(() => {
  if (isAutoRowsDriverColumn.value && resolvedAutoRowDriverOptions.value.length) {
    return resolvedAutoRowDriverOptions.value;
  }
  const ctx = subTableAutoRowsCtx.value;
  if (isAutoRowsDriverColumn.value && ctx?.options?.length) {
    return ctx.options;
  }
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource || dataSource.type === 'static') {
    return props.item.options || [];
  }
  return dynamicOptions.value;
});

// 用户选择器：把 dataSource 返回的候选（value=用户ID）转成白名单传给 UserSelector。
// 未配置 dataSource 时返回 undefined（不限制）；配置了但结果为空时返回 []（不允许选）。
const userSelectorAllowedUserIds = computed<string[] | undefined>(() => {
  if (props.item.type !== 'user-selector') return undefined;
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource || dataSource.type === 'static') return undefined;
  return effectiveOptions.value
    .map((option: any) => option?.value)
    .filter(
      (value: any) => value !== undefined && value !== null && value !== '',
    )
    .map((value: any) => String(value));
});

const transferData = computed(() => {
  if (props.item.type !== 'transfer') return [];
  return buildTransferData(
    effectiveOptions.value,
    props.item.props?.propAliases,
  );
});

function handleTransferChange(field: string, val: unknown) {
  const config = props.item.transferConfig;
  const validation = validateTransferSelection(val, config);
  if (!validation.valid && validation.message?.startsWith('max:')) {
    ElMessage.warning(
      $t('form-design.message.transferMaxSelected', {
        max: config?.maxSelected,
      }),
    );
    return;
  }
  props.modelValue[field] = parseListLikeValue(val);
}

// 转换接口返回数据为选项格式
function transformOptions(data: any[], config: DataSourceConfig): any[] {
  const labelField = config.labelField || 'label';
  const valueField = config.valueField || 'value';
  const descField = config.descField || '';
  const childrenField = config.childrenField || 'children';

  function transform(items: any[]): any[] {
    return items.map((item) => ({
      label: item[labelField],
      value: item[valueField],
      desc: descField ? (item[descField] ?? '') : '',
      children: item[childrenField]
        ? transform(item[childrenField])
        : undefined,
    }));
  }

  return transform(data);
}

// 加载字典数据
async function loadDictOptions(dictCode: string) {
  try {
    isLoadingOptions.value = true;
    const response = await requestClient.get(
      `/api/core/dict_item/by/dict_code/${dictCode}`,
    );
    const data = response || [];
    dynamicOptions.value = data.map((item: any) => ({
      label: item.label,
      value: item.value,
    }));
  } catch (error) {
    console.error($t('form-design.message.loadDictError'), error);
    dynamicOptions.value = [];
  } finally {
    isLoadingOptions.value = false;
  }
}

// 加载API数据
async function loadApiOptions(
  config: DataSourceConfig,
  params?: Record<string, any>,
) {
  if (!config.apiUrl) return;

  try {
    isLoadingOptions.value = true;
    const requestParams = { ...config.apiParams, ...params };

    let response;
    response = await (config.apiMethod === 'POST'
      ? requestClient.post(config.apiUrl, requestParams)
      : requestClient.get(config.apiUrl, { params: requestParams }));

    const data = Array.isArray(response)
      ? response
      : response?.list || response?.data || [];
    dynamicOptions.value = transformOptions(data, config);
  } catch (error) {
    console.error($t('form-design.message.loadApiError'), error);
    dynamicOptions.value = [];
  } finally {
    isLoadingOptions.value = false;
  }
}

// 构建数据源参数
function buildDataSourceParams(config: DataSourceConfig): Record<string, any> {
  const params: Record<string, any> = {};
  
  console.log('[buildDataSourceParams] config.dataSourceParams:', config.dataSourceParams);
  
  if (!config.dataSourceParams?.length) return params;
  
  for (const paramConfig of config.dataSourceParams) {
    let value: any;
    let useDefaultForEmpty = true; // 是否在值为空时使用默认值
    
    console.log('[buildDataSourceParams] Processing param:', paramConfig.name, {
      valueSource: paramConfig.valueSource,
      fixedValue: paramConfig.fixedValue,
      default: paramConfig.default,
    });
    
    switch (paramConfig.valueSource) {
      case 'fixed':
        // 优先使用用户设置的固定值，只有在用户未设置时才使用数据源默认值
        if (paramConfig.fixedValue !== undefined && paramConfig.fixedValue !== '') {
          value = paramConfig.fixedValue;
        } else if (paramConfig.default !== undefined) {
          value = paramConfig.default;
        }
        console.log('[buildDataSourceParams] Fixed value result:', value);
        break;
      case 'field':
        // 从表单字段获取值（支持子表字段引用主表字段）
        if (paramConfig.sourceField) {
          value = getOptionsDataModel()[paramConfig.sourceField];
        }
        break;
      case 'search':
        // 搜索模式：从 searchKeyword 获取值，不使用默认值
        value = searchKeyword.value || undefined;
        useDefaultForEmpty = false; // 搜索模式不使用默认值，等待用户输入
        break;
    }
    
    // 只有有值时才添加参数（跳过 undefined 和空字符串）
    if (value !== undefined && value !== '') {
      params[paramConfig.name] = value;
    } else if (useDefaultForEmpty && paramConfig.required && paramConfig.default !== undefined) {
      // 必填参数使用默认值（搜索模式除外）
      params[paramConfig.name] = paramConfig.default;
    }
  }
  
  return params;
}

// 搜索关键词（用于 search 类型的参数）
const searchKeyword = ref('');

// 检查是否有 search 类型的参数（用于启用远程搜索）
const hasSearchParam = computed(() => {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (dataSource?.type === 'dataSource' && dataSource.dataSourceParams?.length) {
    return dataSource.dataSourceParams.some(p => p.valueSource === 'search');
  }
  return false;
});

// 远程搜索处理函数
const handleRemoteSearch = useDebounceFn((query: string) => {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (dataSource?.type === 'dataSource' && dataSource.dataSourceCode) {
    searchKeyword.value = query;
    loadDataSourceOptions(dataSource);
  }
}, 300);

// 加载数据源数据
async function loadDataSourceOptions(config: DataSourceConfig) {
  if (!config.dataSourceCode) return;

  const dataModel = getOptionsDataModel();

  // field 类型参数未就绪时不请求（避免缺参导致结果错误）
  if (
    config.dataSourceParams?.some(
      (p) => p.valueSource === 'field' && p.sourceField,
    ) &&
    !areDataSourceFieldDepsReady(config, dataModel)
  ) {
    dynamicOptions.value = [];
    return;
  }

  // 检查是否有 search 类型的参数，如果有且搜索关键词为空，则不加载
  const hasSearchParam = config.dataSourceParams?.some(p => p.valueSource === 'search');
  if (hasSearchParam && !searchKeyword.value) {
    dynamicOptions.value = [];
    return;
  }

  try {
    isLoadingOptions.value = true;
    
    // 构建参数
    const params = buildDataSourceParams(config);
    
    // 调试日志
    console.log('[DataSource] Loading options with params:', {
      code: config.dataSourceCode,
      params,
      dataSourceParams: config.dataSourceParams,
    });
    
    const response = await requestClient.get(
      `/api/core/data-source/execute/${config.dataSourceCode}`,
      { params },
    );
    
    // 处理各种可能的返回格式
    let data: any[] = [];
    let rawObject: Record<string, any> | null = null;
    
    if (Array.isArray(response)) {
      data = response;
    } else if (response?.list && Array.isArray(response.list)) {
      data = response.list;
    } else if (response?.data && Array.isArray(response.data)) {
      data = response.data;
    } else if (response?.result && Array.isArray(response.result)) {
      data = response.result;
    } else if (response?.items && Array.isArray(response.items)) {
      data = response.items;
    } else if (config.objectToOptions && response && typeof response === 'object') {
      // 对象转选项模式：将对象属性转为选项
      // 按优先级从 data/result 等字段获取对象，否则使用整个 response
      if (response.data && typeof response.data === 'object' && !Array.isArray(response.data)) {
        rawObject = response.data;
      } else if (response.result && typeof response.result === 'object' && !Array.isArray(response.result)) {
        rawObject = response.result;
      } else {
        rawObject = response;
      }
    }

    console.log($t('form-design.message.loadDataSourceSuccess'), data, rawObject);

    // 对象转选项模式
    if (config.objectToOptions && rawObject) {
      const excludeFields = config.objectExcludeFields || [];
      const maxLength = config.objectLabelMaxLength;
      dynamicOptions.value = Object.entries(rawObject)
        .filter(([key]) => !excludeFields.includes(key))
        .filter(([, value]) => {
          // 过滤掉 null、undefined、对象和数组类型的值
          if (value === null || value === undefined) return false;
          if (typeof value === 'object') return false;
          return true;
        })
        .map(([key, value]) => {
          const strValue = String(value);
          const label = maxLength && strValue.length > maxLength
            ? strValue.slice(0, maxLength) + '...'
            : strValue;
          return {
            label,
            value: value,
            desc: key,
          };
        });
      console.log($t('form-design.message.transformedOptions'), dynamicOptions.value);
      return;
    }

    // 如果组件配置了字段映射，则使用组件的配置
    // 否则使用默认的 label/value 字段（数据源应该已经处理好字段映射）
    const labelField = config.labelField || 'label';
    const valueField = config.valueField || 'value';
    const childrenField = config.childrenField || 'children';

    // 检查数据是否已经是正确格式
    if (
      data.length > 0 &&
      data[0].label !== undefined &&
      data[0].value !== undefined
    ) {
      dynamicOptions.value = data;
    } else {
      // 需要转换字段
      dynamicOptions.value = transformOptions(data, {
        ...config,
        labelField,
        valueField,
        childrenField,
      });
    }

    console.log(
      $t('form-design.message.transformedOptions'),
      dynamicOptions.value,
    );
  } catch (error) {
    console.error($t('form-design.message.loadDataSourceError'), error);
    dynamicOptions.value = [];
  } finally {
    isLoadingOptions.value = false;
  }
}

// 表单数据搜索关键词
const formDataSearchKeyword = ref('');

// 检查是否启用表单数据远程搜索
const hasFormDataSearch = computed(() => {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  return dataSource?.type === 'formData' && dataSource.formEnableSearch === true;
});

// 表单数据远程搜索处理函数
const handleFormDataRemoteSearch = useDebounceFn((query: string) => {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (dataSource?.type === 'formData' && dataSource.formCode) {
    // 如果搜索关键词没有变化，不重复加载
    if (query === formDataSearchKeyword.value && dynamicOptions.value.length > 0) {
      return;
    }
    formDataSearchKeyword.value = query;
    loadFormDataOptions(dataSource);
  }
}, 300);

// 加载表单数据选项
async function loadFormDataOptions(config: DataSourceConfig) {
  if (!config.formCode || !hasFormDataLabelFields(config) || !config.formValueField)
    return;
  // 级联/树形选择懒加载模式下不做全量加载（由 lazyLoad 函数按需加载）
  if (['cascader', 'tree-select'].includes(props.item.type) && config.formLazyLoad === true) return;

  const dataModel = getOptionsDataModel();

  // 过滤条件依赖未就绪时不请求
  if (
    hasFormDataSourceFilters(config) &&
    !areFormDataSourceFilterDepsReady(config, dataModel)
  ) {
    dynamicOptions.value = [];
    return;
  }

  try {
    isLoadingOptions.value = true;

    // 构建查询参数，使用配置的分页大小（默认100）
    const pageSize = config.formPageSize || 100;
    const params: Record<string, any> = { page: 1, pageSize };

    // 如果启用了搜索且有搜索关键词，添加搜索参数（支持 label 和描述字段混合搜索）
    if (config.formEnableSearch && formDataSearchKeyword.value) {
      // 构建搜索字段列表（多显示字段 + 描述字段）
      const searchFields = buildFormDataSearchFields(config);
      // 使用 search 参数进行多字段模糊搜索
      params.search = formDataSearchKeyword.value;
      params.search_fields = searchFields.join(',');
    }

    // 添加过滤条件
    if (hasFormDataSourceFilters(config)) {
      Object.assign(
        params,
        buildFormDataSourceFilterParams(
          config,
          dataModel,
          getFilterBuildContext(),
        ),
      );
    }

    // 调用表单数据列表接口
    const response = await requestClient.get(
      `/api/online_dev/form-data/${config.formCode}/list`,
      { params },
    );

    const items = response?.items || [];

    // 级联/树形选择 + 表单数据源 + 配置了父节点字段：构建树形结构
    if (['cascader', 'tree-select'].includes(props.item.type) && config.formCode && config.formParentField) {
      const parentField = config.formParentField;
      const valueField = config.formValueField!;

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
              _raw: item,
            };
            if (children.length > 0) {
              node.children = children;
            }
            return node;
          })
          .filter((node: any) => node.value !== '' && node.value !== null && node.value !== undefined);
      }

      dynamicOptions.value = buildTree(items);
    } else {
      // 转换为选项格式（支持描述字段）
      // 保留原始数据对象 _raw，供值关联使用
      dynamicOptions.value = items
        .map((item: any) => ({
          label: formatFormDataRecordLabel(item, config, ''),
          value: item[config.formValueField!] ?? '',
          desc: config.formDescField ? (item[config.formDescField] ?? '') : '',
          _raw: item, // 保留完整的原始数据
        }))
        .filter(
          (opt: any) =>
            opt.value !== '' && opt.value !== null && opt.value !== undefined,
        );
    }
  } catch (error) {
    console.error('加载表单数据失败:', error);
    dynamicOptions.value = [];
  } finally {
    isLoadingOptions.value = false;
  }
}

// 级联组件懒加载函数
async function cascaderLazyLoadFn(node: any, resolve: (data: any[]) => void) {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource?.formCode || !hasFormDataLabelFields(dataSource) || !dataSource.formValueField) {
    resolve([]);
    return;
  }

  const parentField = dataSource.formParentField || 'parent_id';
  const parentId = node.root ? undefined : node.value;
  const params: Record<string, any> = {
    parentField,
    ...(parentId !== undefined ? { parentId } : {}),
  };

  if (!appendFormDataFiltersToParams(params, dataSource)) {
    resolve([]);
    return;
  }

  try {
    const items = await requestClient.get(
      `/api/online_dev/form-data/${dataSource.formCode}/tree/children`,
      { params },
    );
    const nodeList = (items || []).map((item: any) => ({
      label: formatFormDataRecordLabel(item, dataSource, ''),
      value: item[dataSource.formValueField!] ?? '',
      leaf: !item.has_children,
      _raw: item,
    })).filter((n: any) => n.value !== '' && n.value !== null && n.value !== undefined);
    resolve(nodeList);
  } catch {
    resolve([]);
  }
}

// 级联组件是否使用懒加载
const isCascaderLazy = computed(() => {
  if (props.item.type !== 'cascader') return false;
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (dataSource?.type !== 'formData' || !dataSource.formCode) return false;
  return dataSource.formLazyLoad === true;
});

// 级联组件的 CascaderProps（Element Plus 要求 lazy/lazyLoad 在 :props 对象里）
const cascaderElProps = computed(() => {
  if (props.item.type !== 'cascader') return undefined;
  const itemProps = props.item.props || {};
  // 收集 CascaderProps 相关属性
  const cascaderConfig: Record<string, any> = {};
  if (itemProps.expandTrigger) cascaderConfig.expandTrigger = itemProps.expandTrigger;
  if (itemProps.checkStrictly) cascaderConfig.checkStrictly = itemProps.checkStrictly;
  if (itemProps.emitPath !== undefined) cascaderConfig.emitPath = itemProps.emitPath;
  if (itemProps.multiple !== undefined) cascaderConfig.multiple = itemProps.multiple;
  // 懒加载配置
  if (isCascaderLazy.value) {
    cascaderConfig.lazy = true;
    cascaderConfig.lazyLoad = cascaderLazyLoadFn;
  }
  return Object.keys(cascaderConfig).length > 0 ? cascaderConfig : undefined;
});

// 树形选择是否使用懒加载
const isTreeSelectLazy = computed(() => {
  if (props.item.type !== 'tree-select') return false;
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (dataSource?.type !== 'formData' || !dataSource.formCode) return false;
  return dataSource.formLazyLoad === true;
});

// 树形选择懒加载函数（ElTreeSelect 的 load 回调签名：(node, resolve) => void）
async function treeSelectLoadFn(node: any, resolve: (data: any[]) => void) {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource?.formCode || !hasFormDataLabelFields(dataSource) || !dataSource.formValueField) {
    resolve([]);
    return;
  }

  const parentField = dataSource.formParentField || 'parent_id';
  const parentId = node.level === 0 ? undefined : node.data?.value;
  const params: Record<string, any> = {
    parentField,
    ...(parentId !== undefined ? { parentId } : {}),
  };

  if (!appendFormDataFiltersToParams(params, dataSource)) {
    resolve([]);
    return;
  }

  try {
    const items = await requestClient.get(
      `/api/online_dev/form-data/${dataSource.formCode}/tree/children`,
      { params },
    );
    const nodeList = (items || []).map((item: any) => ({
      label: formatFormDataRecordLabel(item, dataSource, ''),
      value: item[dataSource.formValueField!] ?? '',
      isLeaf: !item.has_children,
    })).filter((n: any) => n.value !== '' && n.value !== null && n.value !== undefined);
    resolve(nodeList);
  } catch {
    resolve([]);
  }
}

// 加载选项数据的通用函数
function loadOptionsData() {
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource) return;

  if (dataSource.type === 'dict' && dataSource.dictCode) {
    loadDictOptions(dataSource.dictCode);
  } else if (dataSource.type === 'api' && dataSource.apiUrl) {
    loadApiOptions(dataSource);
  } else if (dataSource.type === 'dataSource' && dataSource.dataSourceCode) {
    loadDataSourceOptions(dataSource);
  } else if (dataSource.type === 'formData' && dataSource.formCode) {
    loadFormDataOptions(dataSource);
  }
}

// 懒加载模式下编辑回显：根据已选值查询对应的 label 预填充选项
const isPreloadingLabels = ref(false);

async function preloadLazySelectedLabels() {
  const itemType = props.item.type;
  if (!['cascader', 'tree-select'].includes(itemType)) return;
  const dataSource = props.item.dataSource as DataSourceConfig | undefined;
  if (!dataSource?.formCode || !hasFormDataLabelFields(dataSource) || !dataSource.formValueField) return;
  if (dataSource.formLazyLoad !== true) return;

  const currentVal = props.modelValue?.[props.item.field];
  if (currentVal === null || currentVal === undefined || currentVal === '') return;

  const values = Array.isArray(currentVal) ? currentVal.flat() : [currentVal];
  const validValues = values.filter((v: any) => v !== null && v !== undefined && v !== '');
  if (validValues.length === 0) return;

  const valueField = dataSource.formValueField;

  isPreloadingLabels.value = true;
  try {
    const preloadParams: Record<string, any> = {
      page: 1,
      pageSize: validValues.length,
      [`filter_${valueField}`]: validValues.join(','),
    };
    if (!appendFormDataFiltersToParams(preloadParams, dataSource)) {
      return;
    }
    const res = await requestClient.get(
      `/api/online_dev/form-data/${dataSource.formCode}/list`,
      { params: preloadParams },
    );
    const items = res?.items || [];
    if (items.length === 0) return;

    const preloadNodes = items.map((item: any) => ({
      label: formatFormDataRecordLabel(item, dataSource, ''),
      value: item[valueField] ?? '',
      leaf: true,
      isLeaf: true,
    })).filter((n: any) => n.value !== '' && n.value !== null);

    dynamicOptions.value = preloadNodes;
  } catch {
    // 静默失败
  } finally {
    isPreloadingLabels.value = false;
  }
}

// 初始化加载选项数据（设计预览也要加载；清空字段等副作用由 clearSelectFieldValue 自行拦截）
onMounted(() => {
  nextTick(() => {
    if (props.item.type === 'transfer') {
      ensureTransferItem(props.item);
    }
    if (!isAutoRowsDriverColumn.value) {
      loadOptionsData();
    }
    preloadLazySelectedLabels();
    loadSubTableColumnOptions();
  });
});

// 监听数据源配置变化（设计器中切换数据源时触发）
watch(
  () => {
    const ds = props.item.dataSource as DataSourceConfig | undefined;
    return ds
      ? `${ds.type}-${ds.dictCode || ''}-${ds.dataSourceCode || ''}-${ds.apiUrl || ''}-${ds.formCode || ''}-${getFormDataLabelFields(ds).join(',')}-${ds.formLabelSeparator || ''}-${ds.formValueField || ''}-${ds.formDescField || ''}-${ds.labelField || ''}-${ds.valueField || ''}-${ds.descField || ''}`
      : '';
  },
  (newVal, oldVal) => {
    if (newVal && newVal !== oldVal) {
      loadOptionsData();
    }
  },
  { immediate: false },
);

// 监听依赖字段变化
watch(
  () => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (dataSource?.type === 'dependent' && dataSource.dependField) {
      return getOptionsDataModel()[dataSource.dependField];
    }
    return undefined;
  },
  (newVal) => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (
      dataSource?.type === 'dependent' &&
      dataSource.apiUrl &&
      newVal !== undefined &&
      newVal !== null &&
      newVal !== ''
    ) {
      const paramName = dataSource.dependParamName || 'parentId';
      loadApiOptions(dataSource, { [paramName]: newVal });
      // 清空当前字段值，因为依赖字段变化了（预览内 clearSelectFieldValue 会自行跳过）
      clearSelectFieldValue();
    } else if (
      dataSource?.type === 'dependent' &&
      (newVal === undefined || newVal === null || newVal === '')
    ) {
      dynamicOptions.value = [];
    }
  },
  { immediate: true },
);

// 监听表单数据过滤条件变化
watch(
  () => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (dataSource?.type === 'formData' && hasFormDataSourceFilters(dataSource)) {
      return getFormDataSourceFilterDepSignature(
        dataSource,
        getOptionsDataModel(),
      );
    }
    return undefined;
  },
  (newVal, oldVal) => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (dataSource?.type !== 'formData' || !dataSource.formCode || !newVal) {
      return;
    }

    const dataModel = getOptionsDataModel();

    if (!areFormDataSourceFilterDepsReady(dataSource, dataModel)) {
      dynamicOptions.value = [];
      if (oldVal !== undefined && newVal !== oldVal) {
        clearSelectFieldValue();
      }
      return;
    }

    if (oldVal !== undefined && newVal !== oldVal) {
      clearSelectFieldValue();
    }
    loadFormDataOptions(dataSource);
  },
  { immediate: true },
);

// 监听数据源参数中 field 类型参数对应的表单字段变化
watch(
  () => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (dataSource?.type === 'dataSource' && dataSource.dataSourceParams?.length) {
      const fieldParams = dataSource.dataSourceParams.filter(
        (p) => p.valueSource === 'field' && p.sourceField,
      );
      if (fieldParams.length > 0) {
        return getDataSourceFieldDepSignature(dataSource, getOptionsDataModel());
      }
    }
    return undefined;
  },
  (newVal, oldVal) => {
    const dataSource = props.item.dataSource as DataSourceConfig | undefined;
    if (
      dataSource?.type !== 'dataSource' ||
      !dataSource.dataSourceCode ||
      newVal === undefined
    ) {
      return;
    }

    const dataModel = getOptionsDataModel();

    if (!areDataSourceFieldDepsReady(dataSource, dataModel)) {
      dynamicOptions.value = [];
      if (oldVal !== undefined && newVal !== oldVal) {
        clearSelectFieldValue();
      }
      return;
    }

    if (oldVal !== undefined && newVal !== oldVal) {
      clearSelectFieldValue();
    }
    loadDataSourceOptions(dataSource);
  },
  { immediate: true },
);

// 值关联：监听源字段值和源字段的 _selectedItem 变化，自动填充关联值
// 同时监听 _selectedItem 是因为 user-selector 等组件先 emit modelValue（字符串ID），
// 再 emit select-item（完整对象），如果只监听字段值，取 _selectedItem 时它还没写入
watch(
  () => {
    const itemProps = props.item.props;
    if (itemProps?.enableValueLink && itemProps?.valueSourceField) {
      const sourceField = itemProps.valueSourceField;
      return {
        value: props.modelValue[sourceField],
        selectedItem: props.modelValue[`${sourceField}_selectedItem`],
      };
    }
    return undefined;
  },
  (newObj, oldObj) => {
    if (isDesignPreviewMode.value) return;
    const itemProps = props.item.props;
    if (
      !itemProps?.enableValueLink ||
      !itemProps?.valueSourceField ||
      !itemProps?.valueDisplayField
    ) {
      return;
    }

    // 表单选择器 / select（表单数据源）若已启用关联自动填充，不走值关联（互斥）
    if (hasReverseAutoFillEnabled(props.item)) {
      return;
    }

    const newVal = newObj?.value;
    const oldVal = oldObj?.value;
    const newSelectedItem = newObj?.selectedItem;
    const oldSelectedItem = oldObj?.selectedItem;

    // 跳过初始化赋值（源字段值从 undefined 变为有值）
    if (oldVal === undefined && newVal !== undefined && !oldObj) {
      return;
    }

    if (!newVal) {
      return;
    }

    // 如果源字段值没变且 selectedItem 也没变，不重复处理
    if (newVal === oldVal && newSelectedItem === oldSelectedItem) {
      return;
    }

    // 获取关联值
    let linkedValue: any = '';

    if (
      typeof newVal === 'object' &&
      newVal !== null &&
      !Array.isArray(newVal)
    ) {
      linkedValue = newVal[itemProps.valueDisplayField] ?? '';
    }

    if (Array.isArray(newVal) && newVal.length > 0) {
      const firstItem = newVal[0];
      if (typeof firstItem === 'object' && firstItem !== null) {
        linkedValue = firstItem[itemProps.valueDisplayField] ?? '';
      }
    }

    if (!linkedValue) {
      const selectedItemKey = `${itemProps.valueSourceField}_selectedItem`;
      const selectedItem = props.modelValue[selectedItemKey];
      if (selectedItem && typeof selectedItem === 'object') {
        linkedValue = selectedItem[itemProps.valueDisplayField] ?? '';
      }
    }

    if (!linkedValue) {
      const selectedItemsKey = `${itemProps.valueSourceField}_selectedItems`;
      const selectedItems = props.modelValue[selectedItemsKey];
      if (Array.isArray(selectedItems) && selectedItems.length > 0) {
        const firstItem = selectedItems[0];
        if (typeof firstItem === 'object' && firstItem !== null) {
          linkedValue = firstItem[itemProps.valueDisplayField] ?? '';
        }
      }
    }

    if (
      linkedValue !== '' &&
      linkedValue !== undefined &&
      linkedValue !== null
    ) {
      props.modelValue[props.item.field] = linkedValue;
    }
  },
  { deep: true },
);

// 表单选择器弹窗过滤（字段联动模式兼容 initialFilters）
const formSelectorInitialFilters = computed(() => {
  if (props.item.type !== 'form-selector') return undefined;
  const cfg = props.item.formSelectorConfig;
  if (!cfg?.formFilters?.length) return undefined;
  if (getEffectiveFormFilterMode(cfg) !== 'fieldMapping') return undefined;
  return buildFormSelectorInitialFilters(cfg.formFilters, getOptionsDataModel());
});

// 表单选择器：联动过滤依赖是否就绪。
// 未就绪（主表联动字段未填）时不加载列表，避免全表拉取（大数据表单性能坑）。
const formSelectorFiltersState = computed<{ hint: string; ready: boolean }>(
  () => {
    if (props.item.type !== 'form-selector') return { hint: '', ready: true };
    const filters = props.item.formSelectorConfig?.formFilters;
    if (!filters?.length) return { hint: '', ready: true };

    const dataModel = getOptionsDataModel();
    if (areFormDataFilterDepsReady(filters as any, dataModel)) {
      return { hint: '', ready: true };
    }

    const missing = [
      ...new Set(
        filters
          .filter(
            (f) =>
              (f as any).valueSource !== 'fixed' &&
              (f as any).sourceField &&
              (dataModel?.[(f as any).sourceField] === undefined ||
                dataModel?.[(f as any).sourceField] === null ||
                dataModel?.[(f as any).sourceField] === ''),
          )
          .map((f) => String((f as any).sourceField)),
      ),
    ];
    return {
      hint: missing.length
        ? `请先填写 ${missing.join('、')} 后再选择数据`
        : '过滤条件未就绪，暂不可选择数据',
      ready: false,
    };
  },
);

const formSelectorSourceFilterParams = computed(() => {
  if (props.item.type !== 'form-selector') return undefined;
  const cfg = props.item.formSelectorConfig;
  if (!cfg || !hasFormDataSourceFilters(cfg)) return undefined;
  if (getEffectiveFormFilterMode(cfg) === 'fieldMapping') return undefined;
  if (!areFormDataSourceFilterDepsReady(cfg, getOptionsDataModel())) return undefined;
  return buildFormDataSourceFilterParams(
    cfg,
    getOptionsDataModel(),
    getFilterBuildContext(),
  );
});

const formSelectorFiltersBlocked = computed(() => {
  if (props.item.type !== 'form-selector') return false;
  const cfg = props.item.formSelectorConfig;
  if (!cfg || !hasFormDataSourceFilters(cfg)) return false;
  return !areFormDataSourceFilterDepsReady(cfg, getOptionsDataModel());
});

// 表格选择器：表单数据过滤参数
const tableSelectorFilterState = computed(() => {
  if (props.item.type !== 'table-selector') {
    return { ready: true, params: {} as Record<string, any>, hasFilters: false };
  }
  const ds = props.item.dataSource as DataSourceConfig | undefined;
  if (ds?.type !== 'formData') {
    return { ready: true, params: {} as Record<string, any>, hasFilters: false };
  }
  return getFormDataFilterState(ds);
});

const tableSelectorDataSourceExecuteParams = computed(() => {
  if (props.item.type !== 'table-selector') return undefined;
  const ds = props.item.dataSource as DataSourceConfig | undefined;
  if (ds?.type !== 'dataSource' || !ds.dataSourceCode) return undefined;
  return buildRuntimeDataSourceParams(
    ds.dataSourceParams?.filter((p) => p.valueSource !== 'search'),
    getOptionsDataModel(),
  );
});

const tableSelectorDataSourceBlocked = computed(() => {
  if (props.item.type !== 'table-selector') return false;
  const ds = props.item.dataSource as DataSourceConfig | undefined;
  if (ds?.type !== 'dataSource' || !ds.dataSourceCode) return false;
  if (
    !ds.dataSourceParams?.some(
      (p) => p.valueSource === 'field' && p.sourceField,
    )
  ) {
    return false;
  }
  return !areDataSourceFieldDepsReady(ds, getOptionsDataModel());
});

const tableSelectorFormModel = computed(() =>
  props.item.type === 'table-selector' ? getOptionsDataModel() : undefined,
);

function clearSelectorFieldValue() {
  if (isDesignPreviewMode.value) return;
  const field = props.item.field;
  props.modelValue[field] = emptySelectableFieldValue(props.item);
  props.modelValue[`${field}_selectedItem`] = undefined;
  props.modelValue[`${field}_selectedItems`] = [];
  if (props.item.type === 'form-selector' || props.item.type === 'table-selector') {
    handleSelectItem(field, undefined);
  }
}

// 表单选择器 / 表格选择器：过滤依赖变化时清空已选
watch(
  () => {
    if (!['form-selector', 'table-selector'].includes(props.item.type)) {
      return undefined;
    }
    const settings =
      props.item.type === 'form-selector'
        ? props.item.formSelectorConfig
        : props.item.dataSource;
    if (!settings || !hasFormDataSourceFilters(settings)) return undefined;
    return getFormDataSourceFilterDepSignature(settings, getOptionsDataModel());
  },
  (newVal, oldVal) => {
    if (isDesignPreviewMode.value) return;
    if (!['form-selector', 'table-selector'].includes(props.item.type)) return;

    const settings =
      props.item.type === 'form-selector'
        ? props.item.formSelectorConfig
        : props.item.dataSource;
    if (!settings || !hasFormDataSourceFilters(settings) || !newVal) return;

    const dataModel = getOptionsDataModel();
    if (!areFormDataSourceFilterDepsReady(settings, dataModel)) {
      if (oldVal !== undefined && newVal !== oldVal) {
        clearSelectorFieldValue();
      }
      return;
    }
    if (oldVal !== undefined && newVal !== oldVal) {
      clearSelectorFieldValue();
    }
  },
  { immediate: true },
);

// 表格选择器：数据源 field 参数依赖变化时清空已选
watch(
  () => {
    if (props.item.type !== 'table-selector') return undefined;
    const ds = props.item.dataSource as DataSourceConfig | undefined;
    if (ds?.type !== 'dataSource' || !ds.dataSourceParams?.length) {
      return undefined;
    }
    return getDataSourceFieldDepSignature(ds, getOptionsDataModel());
  },
  (newVal, oldVal) => {
    if (isDesignPreviewMode.value) return;
    if (props.item.type !== 'table-selector') return;
    const ds = props.item.dataSource as DataSourceConfig | undefined;
    if (ds?.type !== 'dataSource' || newVal === undefined) return;
    const dataModel = getOptionsDataModel();
    if (!areDataSourceFieldDepsReady(ds, dataModel)) {
      if (oldVal !== undefined && newVal !== oldVal) {
        clearSelectorFieldValue();
      }
      return;
    }
    if (oldVal !== undefined && newVal !== oldVal) {
      clearSelectorFieldValue();
    }
  },
  { immediate: true },
);

// 关联自动填充：源字段 B 变化 → 反查关联表单 → 写入 form-selector / select（表单数据源）
let reverseFillSeq = 0;
watch(
  () => {
    const ctx = getReverseAutoFillContext(props.item);
    if (!ctx) return undefined;
    const dataModel = props.rootModel || props.modelValue;
    return dataModel[ctx.cfg.sourceField];
  },
  async (newVal, oldVal) => {
    const ctx = getReverseAutoFillContext(props.item);
    if (!ctx || !ctx.cfg.targetField) return;

    const { cfg, formCode, valueField, kind } = ctx;
    const field = props.item.field;
    if (!formCode || !field) return;

    const dataModel = props.rootModel || props.modelValue;
    const clearWhenEmpty = cfg.clearWhenEmpty !== false;
    const isMultiple = !!props.item.props?.multiple;
    const expandToRows = !!props.item.props?.expandMultipleToRows;

    const clearTargetField = () => {
      props.modelValue[field] = emptySelectableFieldValue(props.item);
      props.modelValue[`${field}_selectedItem`] = undefined;
      props.modelValue[`${field}_selectedItems`] = [];
      if (kind === 'form-selector') {
        handleSelectItem(field, undefined);
      }
    };

    // 编辑态初次加载：源字段与目标字段均已有值时不覆盖
    if (oldVal === undefined && newVal !== undefined) {
      const existingTarget = props.modelValue[field];
      const hasExisting =
        existingTarget !== undefined &&
        existingTarget !== null &&
        existingTarget !== '' &&
        !(Array.isArray(existingTarget) && existingTarget.length === 0);
      if (hasExisting) return;
    }

    if (newVal === oldVal) return;

    if (!newVal || newVal === '') {
      if (clearWhenEmpty) clearTargetField();
      return;
    }

    const filters: FormDataFilter[] = [
      {
        sourceField: cfg.sourceField,
        targetField: cfg.targetField,
        filterType: cfg.filterType || 'eq',
      },
    ];
    const filterParams = buildFormDataFilterParams(filters, dataModel);
    const pageSize = cfg.pageSize ?? 500;
    const seq = ++reverseFillSeq;

    try {
      const allItems = await fetchAllFormDataPages(
        formCode,
        filterParams,
        pageSize,
      );

      if (seq !== reverseFillSeq) return;

      if (allItems.length === 0) {
        clearTargetField();
        ElMessage.info($t('form-design.message.reverseAutoFillNoData'));
        return;
      }

      const values = allItems.map((row) => row[valueField]);
      if (expandToRows) {
        // 不把 id 数组写入当前格，交给 expandSelectedItemsToRows 拆行
        handleSelectItem(field, allItems);
        return;
      }

      props.modelValue[field] = isMultiple ? values : values[0];
      props.modelValue[`${field}_selectedItems`] = allItems;
      props.modelValue[`${field}_selectedItem`] = allItems[0];

      if (kind === 'form-selector') {
        handleSelectItem(field, isMultiple ? allItems : allItems[0]);
      } else {
        const dataSource = props.item.dataSource as DataSourceConfig;
        const newOpts = allItems.map((item) => ({
          label: formatFormDataRecordLabel(item, dataSource, ''),
          value: item[valueField] ?? '',
          desc: dataSource.formDescField
            ? (item[dataSource.formDescField] ?? '')
            : '',
          _raw: item,
        }));
        const optMap = new Map(
          dynamicOptions.value.map((o: any) => [String(o.value), o]),
        );
        newOpts.forEach((o) => optMap.set(String(o.value), o));
        dynamicOptions.value = [...optMap.values()];
        if (dataSource.formCode) {
          loadFormDataOptions(dataSource);
        }
      }
    } catch (error) {
      console.warn(`Reverse auto fill error for field ${field}:`, error);
      ElMessage.error($t('form-design.message.reverseAutoFillFailed'));
    }
  },
);

// 公式计算：支持普通字段 {field} 和子表单聚合 SUM{subTable.field} 等
// 聚合函数：SUM, AVG, MAX, MIN, COUNT
// 日期函数：DATEDIFF{end, start} / DATEDIFF{end, start, unit}
const AGGREGATE_REGEX = /(?:(SUM|AVG|MAX|MIN|COUNT)\{([^}]+)\})/g;
const DATEDIFF_REGEX =
  /DATEDIFF\{\s*([^,}]+)\s*,\s*([^,}]+)\s*(?:,\s*(days|hours|minutes)\s*)?\}/g;
const SIMPLE_FIELD_REGEX = /\B\{([^}]+)\}/g;

// 计算子表单聚合值
const computeAggregate = (
  fn: string,
  subTableField: string,
  childField: string,
  data: Record<string, any>,
): null | number => {
  const rows = data[subTableField];
  if (!Array.isArray(rows) || rows.length === 0) {
    return fn === 'COUNT' ? 0 : null;
  }
  const values: number[] = [];
  for (const row of rows) {
    const v = row[childField];
    const num = typeof v === 'number' ? v : Number.parseFloat(v);
    if (!Number.isNaN(num)) {
      values.push(num);
    }
  }
  if (fn === 'COUNT') return values.length;
  if (values.length === 0) return null;
  switch (fn) {
    case 'AVG': {
      return values.reduce((a, b) => a + b, 0) / values.length;
    }
    case 'MAX': {
      return Math.max(...values);
    }
    case 'MIN': {
      return Math.min(...values);
    }
    case 'SUM': {
      return values.reduce((a, b) => a + b, 0);
    }
    default: {
      return null;
    }
  }
};

// 解析日期值为 Date 对象
const parseDateValue = (value: any): Date | null => {
  if (!value) return null;
  if (value instanceof Date) return value;
  if (typeof value === 'string' || typeof value === 'number') {
    const d = new Date(value);
    if (!Number.isNaN(d.getTime())) return d;
  }
  return null;
};

// 计算两个日期的差值
const computeDateDiff = (
  endField: string,
  startField: string,
  unit: string,
  data: Record<string, any>,
): null | number => {
  const endVal = parseDateValue(data[endField.trim()]);
  const startVal = parseDateValue(data[startField.trim()]);
  if (!endVal || !startVal) return null;
  const diffMs = endVal.getTime() - startVal.getTime();
  switch (unit) {
    case 'hours': {
      return diffMs / (1000 * 60 * 60);
    }
    case 'minutes': {
      return diffMs / (1000 * 60);
    }
    case 'days':
    default: {
      return diffMs / (1000 * 60 * 60 * 24);
    }
  }
};

const evaluateFormulaExpr = (
  formula: string,
  data: Record<string, any>,
): null | number => {
  if (!formula || !data) return null;
  try {
    let expression = formula;
    // 先替换 DATEDIFF{end, start, unit} -> 数值
    expression = expression.replaceAll(
      new RegExp(DATEDIFF_REGEX.source, 'g'),
      (_match, endField, startField, unit) => {
        const result = computeDateDiff(
          endField,
          startField,
          unit || 'days',
          data,
        );
        return result === null ? 'NaN' : result.toString();
      },
    );
    // 替换聚合函数 SUM{subTable.field} -> 数值
    expression = expression.replaceAll(
      new RegExp(AGGREGATE_REGEX.source, 'g'),
      (_match, fn, path) => {
        const dotIdx = path.indexOf('.');
        if (dotIdx === -1) return 'NaN';
        const subTableField = path.slice(0, dotIdx);
        const childField = path.slice(dotIdx + 1);
        const result = computeAggregate(fn, subTableField, childField, data);
        return result === null ? 'NaN' : result.toString();
      },
    );
    // 再替换普通字段 {field} -> 数值
    expression = expression.replaceAll(
      new RegExp(SIMPLE_FIELD_REGEX.source, 'g'),
      (_match, field) => {
        const value = data[field];
        const numValue =
          typeof value === 'number' ? value : Number.parseFloat(value);
        return Number.isNaN(numValue) ? 'NaN' : numValue.toString();
      },
    );
    // 如果包含 NaN，说明有字段值缺失
    if (expression.includes('NaN')) return null;
    // 清理非法字符，只保留数字和运算符
    expression = expression.replaceAll(/[^0-9+\-*/().]/g, '');
    if (!expression) return null;
    const result = new Function(`return ${expression}`)();
    if (
      typeof result === 'number' &&
      !Number.isNaN(result) &&
      Number.isFinite(result)
    ) {
      return result;
    }
    return null;
  } catch {
    return null;
  }
};

// 收集公式中引用的所有依赖（用于 watch）
const collectFormulaDeps = (
  formula: string,
  data: Record<string, any>,
): any[] => {
  const deps: any[] = [];
  // DATEDIFF 引用：监听日期字段
  let match;
  const dateDiffRe = new RegExp(DATEDIFF_REGEX.source, 'g');
  while ((match = dateDiffRe.exec(formula)) !== null) {
    const endField = (match[1] || '').trim();
    const startField = (match[2] || '').trim();
    deps.push(data[endField], data[startField]);
  }
  // 聚合引用：深度监听子表单数组
  const aggRe = new RegExp(AGGREGATE_REGEX.source, 'g');
  while ((match = aggRe.exec(formula)) !== null) {
    const path = match[2] || '';
    const dotIdx = path.indexOf('.');
    if (dotIdx !== -1) {
      const subTableField = path.slice(0, dotIdx);
      deps.push(JSON.stringify(data[subTableField]));
    }
  }
  // 普通字段引用
  const simpleRe = new RegExp(SIMPLE_FIELD_REGEX.source, 'g');
  while ((match = simpleRe.exec(formula)) !== null) {
    const fieldName = match[1] || '';
    deps.push(data[fieldName]);
  }
  return deps;
};

watch(
  () => {
    const itemProps = props.item.props;
    if (!itemProps?.enableFormula || !itemProps?.formula) return undefined;
    return collectFormulaDeps(itemProps.formula, props.modelValue);
  },
  () => {
    if (isDesignPreviewMode.value) return;
    const itemProps = props.item.props;
    if (!itemProps?.enableFormula || !itemProps?.formula) return;
    const result = evaluateFormulaExpr(itemProps.formula, props.modelValue);
    if (result !== null) {
      const precision = itemProps.formulaPrecision ?? 2;
      props.modelValue[props.item.field] = Number(result.toFixed(precision));
    }
  },
  { immediate: true, deep: true },
);

// 字段状态控制（显示/隐藏/禁用）- 使用 formData 上的特殊 key 存储
const FIELD_STATES_KEY = '__fieldStates__';

function getFieldStates(root: any): Record<string, { hidden?: boolean; disabled?: boolean }> {
  if (!root) return {};
  if (isDesignPreviewMode.value) {
    return root[FIELD_STATES_KEY] || {};
  }
  if (!root[FIELD_STATES_KEY]) {
    root[FIELD_STATES_KEY] = {};
  }
  return root[FIELD_STATES_KEY];
}

const scriptHidden = computed(() => {
  const rootData = props.rootModel || props.modelValue;
  const states = rootData?.[FIELD_STATES_KEY];
  if (!states || !props.item.field) return false;
  return states[props.item.field]?.hidden === true;
});

const scriptDisabled = computed(() => {
  const rootData = props.rootModel || props.modelValue;
  const states = rootData?.[FIELD_STATES_KEY];
  if (!states || !props.item.field) return false;
  return states[props.item.field]?.disabled === true;
});

/**
 * 支持真正 readonly 的组件：只读态用 readonly，保持正常观感且可复制文本。
 * 其余组件不设 disabled（避免灰态），改用 pointer-events 拦截交互。
 */
const NATIVE_READONLY_TYPES = new Set([
  'input',
  'textarea',
  'input-number',
  'date',
  'time',
  'money-input',
  'scan-input',
  'code-editor',
  'json-visual-editor',
  'rich-text',
  'zq-mark',
  'code-generator',
  'formula-input',
  'linked-field',
  'current-user',
  'current-datetime',
  'transfer',
  'signature-pad',
  'user-selector',
  'qrcode-generator',
  'barcode-generator',
]);

/** 字段只读（含表单只读 / 字段权限），用于交互拦截与展示 */
const fieldControlReadonly = computed(
  () => !!(isFieldReadonly.value || effectiveProps.value?.readonly),
);

/** 仅 schema/脚本禁用或自动行驱动列走 disabled；字段只读不再强制 disabled */
const fieldControlDisabled = computed(
  () =>
    !!(
      effectiveProps.value?.disabled ||
      scriptDisabled.value ||
      isAutoRowsDriverColumn.value
    ),
);

/** 无可靠 readonly 的组件：只读态用 pointer-events 拦截，避免灰态 disabled */
const useReadonlyPointerGuard = computed(
  () =>
    !NATIVE_READONLY_TYPES.has(props.item.type) &&
    (isFieldReadonly.value || !!effectiveProps.value?.readonly),
);

// 构建安全代理：null 转空字符串，undefined（属性不存在）保持原样
const createSafeProxy = (obj: any) => {
  if (!obj || typeof obj !== 'object') return obj;
  return new Proxy(obj, {
    get(target, prop) {
      if (typeof prop === 'symbol') return target[prop];
      const val = target[prop];
      if (val === null) return '';
      return val;
    },
  });
};

// 按钮点击处理
const showGenerateDocumentDialog = ref(false);
const generateDocumentTemplateIds = ref<string[] | undefined>();
const generateDocumentAutoRefresh = ref(true);
const {
  buttonWorkflowLoading,
  isDropdownMenuItemLoading,
  setWorkflowLoading,
} = useButtonWorkflowLoading();

const buildButtonActionContext = (menuItemId?: string) => ({
  model: props.modelValue,
  rootModel: props.rootModel || props.modelValue,
  formCode: props.formCode,
  editId: props.editId,
  formItems: resolveFormItemsList(),
  onGenerateDocument: (config: {
    actionAutoRefresh: boolean;
    actionTemplateIds?: string[];
  }) => {
    generateDocumentTemplateIds.value = config.actionTemplateIds;
    generateDocumentAutoRefresh.value = config.actionAutoRefresh;
    showGenerateDocumentDialog.value = true;
  },
  setWorkflowLoading: (loading: boolean) =>
    setWorkflowLoading(loading, menuItemId),
});

const handleButtonClick = (item: any) => {
  executeButtonAction(item, buildButtonActionContext());
};

const handleDropdownMenuClick = (menuItem: any) => {
  executeButtonAction(
    wrapMenuItemAsButton(menuItem),
    buildButtonActionContext(menuItem.id),
  );
};

// 自定义 JS 代码执行
let _scriptRunning = false;
const executeCustomScript = async () => {
  if (isDesignPreviewMode.value) return;
  if (_scriptRunning) return;
  const itemProps = props.item.props;
  if (!itemProps?.enableCustomScript || !itemProps?.customScript) return;
  try {
    _scriptRunning = true;
    const safeModel = createSafeProxy(props.modelValue);
    const rootData = props.rootModel || props.modelValue;
    const safeRoot = createSafeProxy(rootData);
    const fieldCtrl = createFieldControlHelpers(rootData, {
      formItems: resolveFormItemsList(),
    });
    const helpers = createButtonScriptHelpers(rootData, {
      formItems: resolveFormItemsList(),
      tableConfigs: resolveTableConfigsList(),
    });
    const { $runDataSource, $runWorkflow } =
      createDataSourceWorkflowScriptHelpers({
        model: props.modelValue,
        rootModel: rootData,
      });
    const $request = createScriptRequestHelper();
    let scriptBody = itemProps.customScript.trim();
    const hasReturn = scriptBody.includes('return ') || scriptBody.includes('return;');
    const hasStatement = /\b(if|for|while|switch|try|const|let|var)\b/.test(scriptBody);
    if (!hasReturn && !hasStatement) {
      scriptBody = `return (${scriptBody})`;
    }
    const argNames = [
      'model', 'field', 'value', '$options', '$root', '$rows',
      '$setValue', '$setValues', '$getValue',
      '$getSubTable', '$setSubTable', '$addRow', '$removeRow', '$updateRow', '$clearSubTable',
      '$show', '$hide', '$disable', '$enable',
    ];
    const argValues: any[] = [
      safeModel,
      props.item.field,
      props.modelValue[props.item.field] ?? '',
      effectiveOptions.value,
      safeRoot,
      props.subTableRows || [],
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
    argNames.push('$runDataSource', '$runWorkflow', '$request', 'ElMessage', 'ElMessageBox');
    argValues.push(
      $runDataSource,
      $runWorkflow,
      $request,
      scriptRuntimeElMessage,
      scriptRuntimeElMessageBox,
    );
    const fn = new Function(...argNames, wrapScriptBodyAsAsync(scriptBody));
    const result = await resolveScriptResult(fn(...argValues));
    if (result !== undefined) {
      const oldValue = props.modelValue[props.item.field];
      if (JSON.stringify(oldValue) !== JSON.stringify(result)) {
        props.modelValue[props.item.field] = result;
      }
    }
  } catch (e) {
    console.warn(`Custom script error for field ${props.item.field}:`, e);
  } finally {
    _scriptRunning = false;
  }
};

watch(
  () => {
    const itemProps = props.item.props;
    if (!itemProps?.enableCustomScript || !itemProps?.customScript) return undefined;
    const triggerMode = itemProps.scriptTrigger === 'any' ? 'any' : 'deps';
    if (triggerMode === 'deps') {
      if (!itemProps.scriptDeps?.length) return undefined;
      return resolveScriptDependencyWatchValues(
        itemProps.scriptDeps,
        props.modelValue,
        props.rootModel || props.modelValue,
      );
    }
    // "any" 模式：返回 modelValue 本身以触发 deep watch
    return props.modelValue;
  },
  executeCustomScript,
  { immediate: true, deep: true },
);

// 分页逻辑
const currentPage = ref(1);
const pageSize = computed(() => props.item.props.pageSize || 10);
const hasPagination = computed(
  () => props.item.props.pagination && props.item.type === 'sub-table',
);

const displayData = computed({
  get: () => {
    ensureSubTableData();
    const list = props.modelValue[props.item.field] || [];
    if (!hasPagination.value) return list;
    const start = (currentPage.value - 1) * pageSize.value;
    return list.slice(start, start + pageSize.value);
  },
  set: (val) => {
    if (!hasPagination.value) {
      props.modelValue[props.item.field] = val;
      return;
    }
    const list = [...(props.modelValue[props.item.field] || [])];
    const start = (currentPage.value - 1) * pageSize.value;
    list.splice(start, pageSize.value, ...val);
    props.modelValue[props.item.field] = list;
  },
});

const handleCurrentChange = (val: number) => {
  currentPage.value = val;
};

const getRealIndex = (index: number) => {
  if (!hasPagination.value) return index;
  return (currentPage.value - 1) * pageSize.value + index;
};

// 监听数据变化，修正当前页
watchEffect(() => {
  if (!hasPagination.value) return;
  const total = (props.modelValue[props.item.field] || []).length;
  const maxPage = Math.ceil(total / pageSize.value) || 1;
  if (currentPage.value > maxPage) {
    currentPage.value = maxPage;
  }
});

function createSubTableRow(item: any): Record<string, any> {
  const newRow: Record<string, any> = {
    _id: `${Date.now()}_${Math.random()}`,
    _isEditing: true,
  };
  const rootData = props.rootModel || props.modelValue;
  const fillSet = getAutoFillSet(item);
  item.children?.forEach((col: any) => {
    newRow[col.field] = resolveSubTableRowValue(col, rootData, fillSet);
  });
  return newRow;
}

// 确保子表单数据已初始化
const ensureSubTableData = () => {
  if (props.item.type !== 'sub-table') {
    return true;
  }
  if (isDesignPreviewMode.value) {
    return true;
  }
  if (!props.modelValue[props.item.field]) {
    props.modelValue[props.item.field] = [];
  }
  if (props.item.props?.autoRowsFromField) {
    return true;
  }
  const initialCount = getSubTableInitialRowCount(props.item.props);
  if (
    !props.isEdit &&
    initialCount > 0 &&
    props.modelValue[props.item.field].length < initialCount
  ) {
    while (props.modelValue[props.item.field].length < initialCount) {
      props.modelValue[props.item.field].push(createSubTableRow(props.item));
    }
  }
  return true;
};

/** 子表：按指定 select 列的选项自动生成行 */
const autoRowsFromField = computed(() =>
  props.item.type === 'sub-table'
    ? (props.item.props?.autoRowsFromField as string | undefined)
    : undefined,
);

const autoRowsDriverColumn = computed(() => {
  const field = autoRowsFromField.value;
  if (!field) return null;
  return (
    props.item.children?.find(
      (c: any) =>
        c.field === field &&
        ['checkbox', 'radio', 'select'].includes(c.type),
    ) ?? null
  );
});

const isSubTableAutoRows = computed(
  () => props.item.type === 'sub-table' && !!autoRowsFromField.value,
);

const autoRowsLastDepSig = ref('');
const autoRowsSyncing = ref(false);
const subTableAutoRowOptionsCache = ref<
  Array<{ label?: any; value: any; _raw?: any }>
>([]);

provide(
  SUB_TABLE_AUTO_ROWS_KEY,
  computed(() =>
    autoRowsFromField.value
      ? {
          driverField: autoRowsFromField.value,
          options: subTableAutoRowOptionsCache.value,
        }
      : null,
  ),
);

function applyAutoRowsDriverSelectState() {
  if (isDesignPreviewMode.value) return;
  const options = resolvedAutoRowDriverOptions.value;
  if (!isAutoRowsDriverColumn.value || !options.length) return;

  dynamicOptions.value = options;
  const field = props.item.field;
  if (!field) return;

  const currentVal = props.modelValue[field];
  if (currentVal === undefined || currentVal === null || currentVal === '') {
    return;
  }

  handleSelectChange(field, currentVal);
}

async function refreshSubTableAutoRows(force = false) {
  if (isDesignPreviewMode.value) return;
  if (props.item.type !== 'sub-table' || !autoRowsDriverColumn.value) return;
  const subField = props.item.field;
  if (!subField) return;

  const col = autoRowsDriverColumn.value;
  const dataModel = getOptionsDataModel();
  const depSig = getSelectColumnOptionsDepSignature(col, dataModel);

  if (!force && depSig === autoRowsLastDepSig.value) {
    const rows = props.modelValue[subField] || [];
    if (!subTableRowsNeedAutoRowSync(rows, col.field)) {
      return;
    }
  }

  const currentRows = props.modelValue[subField] || [];
  const applyAutoRowsResult = (nextRows: any[]) => {
    if (nestedChildTables.value.length > 0) {
      const pkField = getCurrentSubTablePkField();
      for (const row of nextRows) {
        ensureSubTableRowAutoUuid(row, pkField);
      }
      cascadeNestedChildrenAfterParentReplace(
        rootFormModel.value,
        currentRows,
        nextRows,
        nestedChildTables.value,
        pkField,
      );
    }
    props.modelValue[subField] = nextRows;
  };

  if (
    !force &&
    props.isEdit &&
    autoRowsLastDepSig.value === '' &&
    currentRows.length > 0
  ) {
    const options = await loadSelectColumnOptions(col, dataModel, getFilterBuildContext());
    subTableAutoRowOptionsCache.value = options;
    if (subTableRowsNeedAutoRowSync(currentRows, col.field)) {
      applyAutoRowsResult(
        syncSubTableRowsFromColumnOptions({
          subTableItem: props.item,
          columnField: col.field,
          options,
          rows: currentRows,
          getColumnDefaultValue,
        }),
      );
    }
    autoRowsLastDepSig.value = depSig;
    await nextTick();
    return;
  }

  autoRowsSyncing.value = true;
  try {
    const options = await loadSelectColumnOptions(col, dataModel, getFilterBuildContext());
    subTableAutoRowOptionsCache.value = options;
    applyAutoRowsResult(
      syncSubTableRowsFromColumnOptions({
        subTableItem: props.item,
        columnField: col.field,
        options,
        rows: currentRows,
        getColumnDefaultValue,
      }),
    );
    autoRowsLastDepSig.value = depSig;
    await nextTick();
  } catch (error) {
    console.error('子表按选项自动行同步失败:', error);
  } finally {
    autoRowsSyncing.value = false;
  }
}

watch(
  () => {
    if (props.item.type !== 'sub-table' || !autoRowsDriverColumn.value) {
      return undefined;
    }
    return getSelectColumnOptionsDepSignature(
      autoRowsDriverColumn.value,
      getOptionsDataModel(),
    );
  },
  () => {
    void refreshSubTableAutoRows();
  },
  { immediate: true },
);

watch(autoRowsFromField, () => {
  autoRowsLastDepSig.value = '';
  void refreshSubTableAutoRows(true);
});

function getEffectiveRequired(item: any = props.item) {
  return resolveEffectiveRequired(
    item,
    props.rootModel || props.modelValue,
    props.modelValue,
  );
}

watch(
  () => getEffectiveRequired(effectiveItem.value),
  (required, prevRequired) => {
    if (prevRequired && !required && fieldProp.value) {
      const formRef =
        injectedFormRenderRef?.value ?? (injectedFormRenderRef as any);
      formRef?.clearValidate?.(fieldProp.value);
    }
  },
);

function getEffectiveSubTableMinRows(item: any) {
  return getSubTableMinRows({
    ...item.props,
    required: getEffectiveRequired(item),
  });
}

function getSubTableRules(item: any) {
  if (!getEffectiveRequired(item)) {
    return [];
  }
  return [
    {
      validator: (_rule: any, _value: any, callback: (error?: Error) => void) => {
        const rows = props.modelValue[item.field];
        if (!Array.isArray(rows) || rows.length === 0) {
          callback(
            new Error(`${item.label}${$t('form-design.attribute.requiredTip')}`),
          );
          return;
        }
        callback();
      },
      trigger: 'change',
    },
  ];
}

// 处理AI图片识别的字段填充
const handleAiOcrFillFields = (data: Record<string, any>) => {
  if (!data || typeof data !== 'object') return;

  Object.entries(data).forEach(([key, value]) => {
    if (value === undefined || value === null) return;
    props.modelValue[key] = value;
  });
};

const onComponentFillFields = (data: Record<string, any>) => {
  if (props.item.type !== 'ai-image-ocr') return;
  handleAiOcrFillFields(data);
};

// 处理表格选择器选中项，存储完整数据供关联字段使用
const handleSelectItem = (
  field: string,
  item: Record<string, any> | Record<string, any>[] | undefined,
) => {
  // expandMultipleToRows：确认时一次性展开为多行
  if (
    Array.isArray(item) &&
    item.length > 0 &&
    props.item.props?.expandMultipleToRows &&
    props.subTableRows &&
    props.subTableItem
  ) {
    expandSelectedItemsToRows(field, item);
    return;
  }

  if (Array.isArray(item)) {
    props.modelValue[`${field}_selectedItems`] = item;
    props.modelValue[`${field}_selectedItem`] = item[0] || undefined;
  } else {
    props.modelValue[`${field}_selectedItem`] = item;
    props.modelValue[`${field}_selectedItems`] = item ? [item] : [];
  }
};

// 收集子表中所有行该字段的已有值（排除当前行），用于弹窗打开时自动勾选
function getExternalSelectedValues(field: string): string[] {
  if (!props.subTableRows) return [];
  const currentRow = props.modelValue;
  const values: string[] = [];
  for (const row of props.subTableRows) {
    if (row === currentRow) continue;
    values.push(...collectSubTableCellIds(row[field]));
  }
  return values;
}

// 从选中项数据中提取值关联字段的值，填充到目标行
function fillLinkedFieldsFromItem(
  subItem: any,
  sourceField: string,
  selectedItem: Record<string, any>,
  targetRow: Record<string, any>,
) {
  if (!subItem.children) return;
  subItem.children.forEach((col: any) => {
    const colProps = col.props;
    if (
      colProps?.enableValueLink &&
      colProps?.valueSourceField === sourceField &&
      colProps?.valueDisplayField
    ) {
      const linkedValue = selectedItem[colProps.valueDisplayField];
      if (linkedValue !== undefined && linkedValue !== null) {
        targetRow[col.field] = linkedValue;
      }
    }
  });
}

// 多选展开为多行：点击确认后，仅新增不存在的选中项
function expandSelectedItemsToRows(
  field: string,
  selectedItems: Record<string, any>[],
) {
  const rows = props.subTableRows!;
  const subItem = props.subTableItem!;
  const valueField = props.item.formSelectorConfig?.valueField || 'id';
  const currentRow = props.modelValue;
  let currentIndex = rows.indexOf(currentRow);
  if (currentIndex === -1 && currentRow?._id) {
    currentIndex = rows.findIndex((row) => row && row._id === currentRow._id);
  }
  if (currentIndex === -1) return;
  const targetRow = rows[currentIndex]!;

  // 当前单元格若是历史数组 / JSON，先纠正为单个 id
  const currentScalar = coerceExpandMultipleToRowsCellValue(targetRow[field]);
  targetRow[field] = currentScalar;

  const existingValues = new Set<string>();
  for (const row of rows) {
    for (const id of collectSubTableCellIds(row[field])) {
      existingValues.add(id);
    }
  }

  const newItems = selectedItems.filter((item) => {
    const id = item?.[valueField];
    if (id === undefined || id === null || String(id).trim() === '') {
      return false;
    }
    return !existingValues.has(String(id));
  });

  if (currentScalar) {
    const currentItem = selectedItems.find(
      (item) => String(item?.[valueField]) === currentScalar,
    );
    if (currentItem) {
      targetRow[`${field}_selectedItem`] = currentItem;
      targetRow[`${field}_selectedItems`] = [currentItem];
      fillLinkedFieldsFromItem(subItem, field, currentItem, targetRow);
    }
  }

  if (newItems.length === 0) return;

  // 当前行还没有值时，第一个新项赋给当前行
  const currentHasValue = !!currentScalar;
  let startIndex = 0;
  if (!currentHasValue) {
    const firstItem = newItems[0]!;
    targetRow[field] = String(firstItem[valueField]);
    targetRow[`${field}_selectedItem`] = firstItem;
    targetRow[`${field}_selectedItems`] = [firstItem];
    // 主动填充当前行的值关联字段
    fillLinkedFieldsFromItem(subItem, field, firstItem, targetRow);
    startIndex = 1;
  }

  // 剩余新项创建新行，插入到当前行之后
  const parentCfg = resolveTableConfigsList().find(
    (t: any) => t?.type === 'sub' && t.tableName === subItem?.field,
  );
  const parentPkField = resolveTablePkField(parentCfg, 'id');
  const parentNested = normalizeNestedChildTables(
    subItem?.props?.nestedChildTables,
  );
  const parentPkStrategy = parentCfg?.pkStrategy || 'auto_uuid';
  const newRows: any[] = [];
  for (let i = startIndex; i < newItems.length; i++) {
    const selectedItem = newItems[i]!;
    const newRow: any = {
      _id: `${Date.now()}_${Math.random().toString(36).slice(2)}`,
      _isEditing: true,
    };
    if (subItem.children) {
      const rootData = props.rootModel || props.modelValue;
      const fillSet = getAutoFillSet(subItem);
      subItem.children.forEach((col: any) => {
        newRow[col.field] = resolveSubTableRowValue(col, rootData, fillSet);
      });
    }
    newRow[field] = String(selectedItem[valueField]);
    newRow[`${field}_selectedItem`] = selectedItem;
    newRow[`${field}_selectedItems`] = [selectedItem];
    // 主动填充值关联字段
    fillLinkedFieldsFromItem(subItem, field, selectedItem, newRow);
    if (parentNested.length > 0 || parentPkStrategy === 'auto_uuid') {
      ensureSubTableRowAutoUuid(newRow, parentPkField);
    }
    newRows.push(newRow);
  }

  if (newRows.length > 0) {
    const insertIndex = rows.indexOf(targetRow) + 1;
    rows.splice(insertIndex, 0, ...newRows);
  }
}

// 处理 select 组件选择变化，存储完整选项对象供值关联使用
const handleSelectChange = (field: string, value: any) => {
  const options = effectiveOptions.value;
  const findOpt = (v: any) =>
    options.find((o: any) => String(o.value) === String(v));

  if (Array.isArray(value)) {
    const selectedItems = value.map((v) => {
      const opt = findOpt(v);
      return opt?._raw || opt || { value: v, label: v };
    });
    props.modelValue[`${field}_selectedItems`] = selectedItems;
    props.modelValue[`${field}_selectedItem`] = selectedItems[0] || undefined;
  } else {
    const opt = findOpt(value);
    const selectedItem =
      opt?._raw || opt || (value ? { value, label: value } : undefined);
    props.modelValue[`${field}_selectedItem`] = selectedItem;
    props.modelValue[`${field}_selectedItems`] = selectedItem
      ? [selectedItem]
      : [];
  }
};

function handleInputBlur(item: any) {
  if (item.type !== 'input' || !item.field) {
    return;
  }

  const mode = item.props?.trimSpace;
  if (!mode || mode === 'none') {
    return;
  }

  const current = props.modelValue[item.field];
  const transformed = transformInputValue(current, item.props, 'blur');
  if (transformed !== current) {
    props.modelValue[item.field] = transformed;
  }
}

watch(
  () => subTableAutoRowsCtx.value,
  () => {
    applyAutoRowsDriverSelectState();
  },
  { deep: true, immediate: true },
);

watch(
  () => props.subTableAutoRowOptions,
  () => {
    applyAutoRowsDriverSelectState();
  },
  { deep: true },
);

watch(
  () =>
    isAutoRowsDriverColumn.value
      ? props.modelValue[props.item.field]
      : undefined,
  () => {
    applyAutoRowsDriverSelectState();
  },
);

// 子表合计方法：基于全量数据（非分页数据）计算，支持 sum/avg/min/max/count
const getSubTableSummaryMethod = (subItem: any) => {
  return (param: { columns: any[]; data: any[] }) => {
    const { columns } = param;
    // 使用全量数据而非分页后的 displayData
    const allData = props.modelValue[subItem.field] || [];

    return columns.map((column, index) => {
      // 序号列显示"合计"
      if (index === 0) {
        return $t('form-design.attribute.subTable.summaryLabel');
      }

      // 操作列留空
      if (column.label === $t('common.action')) {
        return '';
      }

      // 查找对应的子表列配置
      const col = subItem.children?.find(
        (c: any) => c.field === column.property,
      );
      if (!col || !col.props?.enableSummary) {
        return '';
      }

      const summaryType = col.props.summaryType || 'sum';
      const values = allData
        .map((row: any) => Number(row[col.field]))
        .filter((v: number) => !Number.isNaN(v));

      if (values.length === 0) {
        return summaryType === 'count' ? '0' : '';
      }

      let result: number;
      switch (summaryType) {
        case 'avg': {
          result = values.reduce((a: number, b: number) => a + b, 0) / values.length;
          break;
        }
        case 'min': {
          result = Math.min(...values);
          break;
        }
        case 'max': {
          result = Math.max(...values);
          break;
        }
        case 'count': {
          return String(allData.length);
        }
        default: {
          result = values.reduce((a: number, b: number) => a + b, 0);
          break;
        }
      }

      // 保留两位小数，去除多余的零
      return Number.isInteger(result)
        ? String(result)
        : result.toFixed(2).replace(/\.?0+$/, '');
    });
  };
};

// 计算操作列宽度
const getOperationColumnWidth = (item: any) => {
  let width = 100; // 基础宽度（编辑/保存）
  if (item.props.showSortButtons) width += 70;
  if (item.props.copyable) width += 50;
  if (item.props.deletable !== false) width += 50;
  const nestedCount = normalizeNestedChildTables(
    item.props?.nestedChildTables,
  ).length;
  if (nestedCount > 0) width += nestedCount * 56;
  return Math.max(width, 120);
};

// 开始编辑行
const startRowEdit = (row: any) => {
  // 保存原始数据用于取消时恢复
  row._originalData = JSON.parse(JSON.stringify(row));
  row._isEditing = true;
};

// 保存行编辑
const saveRowEdit = (row: any) => {
  row._isEditing = false;
  delete row._originalData;
};

// 全部保存：将所有编辑中的行退出编辑模式
const saveAllRows = (field: string) => {
  const rows = props.modelValue[field];
  if (!Array.isArray(rows)) return;
  for (const row of rows) {
    if (row._isEditing) {
      row._isEditing = false;
      delete row._originalData;
    }
  }
};

// 取消行编辑
const cancelRowEdit = (row: any, field: string, index: number) => {
  if (row._originalData) {
    // 恢复原始数据
    const list = props.modelValue[field];
    if (list && list[index]) {
      Object.keys(row._originalData).forEach((key) => {
        if (!key.startsWith('_')) {
          row[key] = row._originalData[key];
        }
      });
    }
    delete row._originalData;
  }
  row._isEditing = false;
};

// 选择器 label 缓存：key = "formCode:valueField:labelField:id", value = label
const selectorLabelCache = ref<Map<string, string>>(new Map());
const selectorLabelLoading = ref<Set<string>>(new Set());

// 异步加载选择器 label（form-selector / table-selector）
function loadSelectorLabels(col: any, ids: string[]) {
  const kind = col.type === 'form-selector' ? 'form-selector' : 'table-selector';
  const config =
    col.type === 'form-selector' ? col.formSelectorConfig : col.dataSource;
  const labelFields = resolveRuntimeLabelFields(kind, config);
  const labelSeparator = resolveRuntimeLabelSeparator(kind, config);
  const labelFieldKey = labelFields.join(',');
  const valueField =
    col.type === 'form-selector'
      ? col.formSelectorConfig?.valueField || 'id'
      : resolveTableSelectorValueField(col.dataSource);
  const formCode =
    col.type === 'form-selector'
      ? col.formSelectorConfig?.formCode
      : col.dataSource?.formCode;
  const dataSourceType = col.dataSource?.type;
  const dictCode = col.dataSource?.dictCode;
  const dataSourceCode = col.dataSource?.dataSourceCode;

  // 生成缓存 key 前缀
  const cachePrefix = `${col.type}:${formCode || dictCode || dataSourceCode || 'static'}:${valueField}:${labelFieldKey}:${labelSeparator}`;

  // 过滤出未缓存且未在加载中的 id
  const missingIds = ids.filter((id) => {
    const cacheKey = `${cachePrefix}:${id}`;
    return (
      !selectorLabelCache.value.has(cacheKey) &&
      !selectorLabelLoading.value.has(cacheKey)
    );
  });
  if (missingIds.length === 0) return;

  // 标记为加载中
  missingIds.forEach((id) =>
    selectorLabelLoading.value.add(`${cachePrefix}:${id}`),
  );

  // 根据数据源类型加载
  const doLoad = async () => {
    try {
      let data: any[] = [];
      if (
        col.type === 'form-selector' ||
        (col.type === 'table-selector' && dataSourceType === 'formData')
      ) {
        if (!formCode) return;
        const idsStr = missingIds.join(',');
        const response = await requestClient.get(
          `/api/online_dev/form-data/${formCode}/list`,
          {
            params: {
              [`filter_${valueField}`]: idsStr,
              pageSize: missingIds.length,
            },
          },
        );
        data = response?.items || [];
      } else if (
        col.type === 'table-selector' &&
        dataSourceType === 'dict' &&
        dictCode
      ) {
        const response = await requestClient.get(
          `/api/core/dict_item/by/dict_code/${dictCode}`,
        );
        data = response || [];
      } else if (
        col.type === 'table-selector' &&
        dataSourceType === 'dataSource' &&
        dataSourceCode
      ) {
        const params = buildRuntimeDataSourceParams(
          col.dataSource?.dataSourceParams?.filter(
            (p: any) => p.valueSource !== 'search',
          ),
          getOptionsDataModel(),
        );
        const response = await requestClient.get(
          `/api/core/data-source/execute/${dataSourceCode}`,
          { params },
        );
        data = extractListRows(response);
      }
      for (const item of data) {
        const value = String(item[valueField] ?? '');
        const label = formatRuntimeRecordLabel(kind, item, config, value);
        if (value) {
          selectorLabelCache.value.set(`${cachePrefix}:${value}`, label);
        }
      }
    } catch (error) {
      console.error('加载选择器标签失败:', error);
    } finally {
      missingIds.forEach((id) =>
        selectorLabelLoading.value.delete(`${cachePrefix}:${id}`),
      );
    }
  };
  doLoad();
}

// 从缓存或 _selectedItems 中解析选择器显示值
function resolveSelectorLabel(val: any, col: any, row?: any): string {
  const kind = col.type === 'form-selector' ? 'form-selector' : 'table-selector';
  const config =
    col.type === 'form-selector' ? col.formSelectorConfig : col.dataSource;
  const labelFields = resolveRuntimeLabelFields(kind, config);
  const labelSeparator = resolveRuntimeLabelSeparator(kind, config);
  const labelFieldKey = labelFields.join(',');
  const valueField =
    col.type === 'form-selector'
      ? col.formSelectorConfig?.valueField || 'id'
      : resolveTableSelectorValueField(col.dataSource);
  const formCode =
    col.type === 'form-selector'
      ? col.formSelectorConfig?.formCode
      : col.dataSource?.formCode;
  const dataSourceType = col.dataSource?.type;
  const dictCode = col.dataSource?.dictCode;
  const dataSourceCode = col.dataSource?.dataSourceCode;

  const values = parseListLikeValue(val);
  const labels: string[] = [];

  // 优先从行数据的 _selectedItems 中读取
  const selectedItems = row?.[`${col.field}_selectedItems`] || [];

  const cachePrefix = `${col.type}:${formCode || dictCode || dataSourceCode || 'static'}:${valueField}:${labelFieldKey}:${labelSeparator}`;
  const uncachedIds: string[] = [];

  for (const v of values) {
    const strVal = String(v);
    // 1. 从 _selectedItems 查找
    const found = selectedItems.find(
      (item: any) => String(item[valueField]) === strVal,
    );
    if (found) {
      labels.push(formatRuntimeRecordLabel(kind, found, config, strVal));
      continue;
    }
    // 2. 从缓存查找
    const cached = selectorLabelCache.value.get(`${cachePrefix}:${strVal}`);
    if (cached !== undefined) {
      labels.push(cached);
      continue;
    }
    // 3. 未命中，标记需要加载
    uncachedIds.push(strVal);
  }

  // 触发异步加载未命中的 id
  if (uncachedIds.length > 0) {
    loadSelectorLabels(col, uncachedIds);
    return $t('common.loading');
  }

  return labels.join(', ');
}

// 子表图片列 URL 缓存
const subTableImageUrlCache = ref<Map<string, string>>(new Map());
const subTablePreviewImages = ref<string[]>([]);
const showSubTableImageViewer = ref(false);

function getFileIds(value: any): string[] {
  return parseListLikeValue(value);
}

function getImageUrl(fileId: string): string | undefined {
  if (!fileId) return undefined;
  const cached = subTableImageUrlCache.value.get(fileId);
  if (cached) return cached;
  getFileUrl(fileId).then((url) => {
    subTableImageUrlCache.value.set(fileId, url);
  });
  return undefined;
}

async function handleSubTableImagePreview(fileIds: string[]) {
  const urls = await Promise.all(
    fileIds.map(async (id) => {
      const cached = subTableImageUrlCache.value.get(id);
      if (cached) return cached;
      const url = await getFileUrl(id);
      subTableImageUrlCache.value.set(id, url);
      return url;
    }),
  );
  subTablePreviewImages.value = urls.filter(Boolean);
  showSubTableImageViewer.value = true;
}

// 子表里「以文件 ID 存图片」的组件类型（本地补丁 §065）
// 命中后查看态自动渲染缩略图 + 多图「+N」+ 点击弹大图查看器
const SUB_TABLE_IMAGE_TYPES = new Set([
  'image-compress-upload',
  'image-selector',
]);

// 判断是否为图片/文件类型列
function isImageColumn(col: any): boolean {
  return SUB_TABLE_IMAGE_TYPES.has(col.type);
}

function isFileColumn(col: any): boolean {
  return col.type === 'file-selector';
}

// ========== 子表列动态选项缓存（用于只读单元格的 value→label 映射） ==========
const subTableColOptionsCache = ref<Map<string, any[]>>(new Map());

async function loadSubTableColumnOptions() {
  if (props.item.type !== 'sub-table' || !props.item.children) return;

  const selectLikeTypes = new Set([
    'select', 'radio', 'checkbox', 'cascader', 'tree-select',
  ]);

  for (const col of props.item.children) {
    if (!selectLikeTypes.has(col.type)) continue;
    const ds = col.dataSource as DataSourceConfig | undefined;
    if (!ds || ds.type === 'static') {
      if (col.options?.length) {
        subTableColOptionsCache.value.set(col.field, col.options);
      }
      continue;
    }

    try {
      let options: any[] = [];
      if (ds.type === 'dict' && ds.dictCode) {
        const resp = await requestClient.get(
          `/api/core/dict_item/by/dict_code/${ds.dictCode}`,
        );
        options = (resp || []).map((item: any) => ({
          label: item.label,
          value: item.value,
        }));
      } else if (
        ds.type === 'formData' &&
        ds.formCode &&
        hasFormDataLabelFields(ds) &&
        ds.formValueField
      ) {
        const pageSize = ds.formPageSize || 100;
        const params: Record<string, any> = { page: 1, pageSize };
        const dataModel = getOptionsDataModel();
        if (
          hasFormDataSourceFilters(ds) &&
          !areFormDataSourceFilterDepsReady(ds, dataModel)
        ) {
          continue;
        }
        if (hasFormDataSourceFilters(ds)) {
          Object.assign(
            params,
            buildFormDataSourceFilterParams(
              ds,
              dataModel,
              getFilterBuildContext(),
            ),
          );
        }
        const resp = await requestClient.get(
          `/api/online_dev/form-data/${ds.formCode}/list`,
          { params },
        );
        const items = resp?.items || [];
        options = items.map((item: any) => ({
          label: formatFormDataRecordLabel(item, ds, ''),
          value: item[ds.formValueField!] ?? '',
        }));
      } else if (ds.type === 'api' && ds.apiUrl) {
        const resp = await (ds.apiMethod === 'POST'
          ? requestClient.post(ds.apiUrl, ds.apiParams || {})
          : requestClient.get(ds.apiUrl, { params: ds.apiParams || {} }));
        const data = Array.isArray(resp)
          ? resp
          : resp?.list || resp?.data || [];
        options = transformOptions(data, ds);
      } else if (ds.type === 'dataSource' && ds.dataSourceCode) {
        const resp = await requestClient.get(
          `/api/core/data-source/execute/${ds.dataSourceCode}`,
        );
        const data = Array.isArray(resp)
          ? resp
          : resp?.list || resp?.data || [];
        options = transformOptions(data, ds);
      }
      if (options.length > 0) {
        subTableColOptionsCache.value.set(col.field, options);
      }
    } catch (error) {
      console.error(`加载子表列 ${col.field} 的动态选项失败:`, error);
    }
  }
}

function getSubTableColOptions(col: any): any[] {
  return subTableColOptionsCache.value.get(col.field) || col.options || [];
}

function findOptionLabel(options: any[], val: any): string | null {
  for (const opt of options) {
    if (opt.value === val) return opt.label;
    if (opt.children?.length) {
      const found = findOptionLabel(opt.children, val);
      if (found) return found;
    }
  }
  return null;
}

function findOptionPath(options: any[], val: any, path: string[] = []): string[] | null {
  for (const opt of options) {
    const currentPath = [...path, opt.label];
    if (opt.value === val) return currentPath;
    if (opt.children?.length) {
      const found = findOptionPath(opt.children, val, currentPath);
      if (found) return found;
    }
  }
  return null;
}

// 格式化单元格内容
const formatCellContent = (val: any, col: any, row?: any) => {
  if (val === null || val === undefined || val === '') return '-';

  // 按选项自动行：驱动列优先用行内选中项展示
  if (
    isSubTableAutoRows.value &&
    col.field === autoRowsFromField.value &&
    row
  ) {
    const selected = row[`${col.field}_selectedItem`];
    if (selected) {
      const ds = col.dataSource as DataSourceConfig | undefined;
      if (hasFormDataLabelFields(ds)) {
        const label = formatFormDataRecordLabel(selected, ds, '');
        if (label) return label;
      }
      if (selected.label !== undefined && selected.label !== '') {
        return String(selected.label);
      }
    }
    const opt = subTableAutoRowOptionsCache.value.find(
      (o: any) => String(o.value) === String(val),
    );
    if (opt) {
      return resolveAutoRowOptionLabel(opt, val);
    }
  }

  // 日期格式化
  if (col.type === 'date') {
    return dayjs(val).format(col.props?.format || 'YYYY-MM-DD');
  }

  // 选择类组件 (Select/Radio/Checkbox)
  if (['radio', 'select', 'checkbox'].includes(col.type)) {
    const options = getSubTableColOptions(col);
    if (Array.isArray(val)) {
      return val
        .map((v) => findOptionLabel(options, v) ?? v)
        .join(', ');
    }
    return findOptionLabel(options, val) ?? val;
  }

  // 级联 / 树形选择
  if (['cascader', 'tree-select'].includes(col.type)) {
    const options = getSubTableColOptions(col);
    if (Array.isArray(val)) {
      if (col.props?.emitPath) {
        const path = val.map((v) => findOptionLabel(options, v) ?? v);
        return path.join(' / ');
      }
      return val
        .map((v) => {
          const p = findOptionPath(options, v);
          return p ? p.join(' / ') : v;
        })
        .join(', ');
    }
    const path = findOptionPath(options, val);
    return path ? path.join(' / ') : val;
  }

  // 开关
  if (col.type === 'switch') {
    return val ? $t('common.yes') : $t('common.no');
  }

  // 表单选择器 / 表格选择器
  if (['form-selector', 'table-selector'].includes(col.type)) {
    return resolveSelectorLabel(val, col, row);
  }

  return val;
};

// 子表单数据（用于卡片模式和行内模式的 draggable）
const subTableData = computed(() => {
  ensureSubTableData();
  return props.modelValue[props.item.field] || [];
});

function getSubTableCardsPerRow(subTableProps?: Record<string, any>) {
  const n = Number(subTableProps?.cardsPerRow ?? 1);
  return Math.min(4, Math.max(1, Number.isFinite(n) ? n : 1));
}

function getSubTableCardFieldsPerRow(subTableProps?: Record<string, any>) {
  const n = Number(subTableProps?.cardFieldsPerRow ?? 1);
  return Math.min(4, Math.max(1, Number.isFinite(n) ? n : 1));
}

const subTableCardCollapsible = computed(
  () =>
    props.item.type === 'sub-table' &&
    props.item.props?.displayMode === 'card' &&
    !!props.item.props?.cardCollapsible,
);

const subTableCardsPerRow = computed(() =>
  getSubTableCardsPerRow(props.item.props),
);

const subTableCardFieldsPerRow = computed(() =>
  getSubTableCardFieldsPerRow(props.item.props),
);

const subTableCardGridStyle = computed(() => ({
  display: 'grid',
  gridTemplateColumns: `repeat(${subTableCardsPerRow.value}, minmax(0, 1fr))`,
  alignItems: 'start',
  gap: '16px',
}));

const subTableCardFieldsGridStyle = computed(() => ({
  display: 'grid',
  gridTemplateColumns: `repeat(${subTableCardFieldsPerRow.value}, minmax(0, 1fr))`,
  alignItems: 'start',
  gap: '16px',
}));

const subTableCollapsedIds = ref<Set<string>>(new Set());
const subTableCollapseInitialized = ref<Set<string>>(new Set());

function isSubTableRowCollapsed(row: any) {
  if (!subTableCardCollapsible.value) return false;
  return subTableCollapsedIds.value.has(row._id);
}

function toggleSubTableRowCollapse(row: any) {
  if (!subTableCardCollapsible.value || !row._id) return;
  const next = new Set(subTableCollapsedIds.value);
  if (next.has(row._id)) {
    next.delete(row._id);
  } else {
    next.add(row._id);
  }
  subTableCollapsedIds.value = next;
}

function syncSubTableCollapsedRows(rows: any[]) {
  if (props.item.type !== 'sub-table' || props.item.props?.displayMode !== 'card') {
    return;
  }
  if (!subTableCardCollapsible.value) {
    subTableCollapsedIds.value = new Set();
    subTableCollapseInitialized.value = new Set();
    return;
  }

  const currentIds = new Set(
    rows.map((row) => row._id).filter((id: string) => !!id),
  );
  const nextCollapsed = new Set(
    [...subTableCollapsedIds.value].filter((id) => currentIds.has(id)),
  );
  const nextInitialized = new Set(
    [...subTableCollapseInitialized.value].filter((id) => currentIds.has(id)),
  );
  const defaultCollapsed = !!props.item.props?.cardDefaultCollapsed;

  for (const row of rows) {
    if (!row._id || nextInitialized.has(row._id)) continue;
    nextInitialized.add(row._id);
    if (defaultCollapsed) {
      nextCollapsed.add(row._id);
    }
  }

  subTableCollapsedIds.value = nextCollapsed;
  subTableCollapseInitialized.value = nextInitialized;
}

watch(
  () => [
    subTableData.value,
    subTableCardCollapsible.value,
    props.item.props?.cardDefaultCollapsed,
  ],
  ([rows]) => {
    syncSubTableCollapsedRows((rows as any[]) || []);
  },
  { deep: true, immediate: true },
);

// 获取子表列的默认值
function getColumnDefaultValue(col: any): any {
  const resolved = resolveItemDefaultValue(col, col.options);
  if (resolved !== undefined) {
    const cloned = JSON.parse(JSON.stringify(resolved));
    if (col.props?.expandMultipleToRows) {
      return coerceExpandMultipleToRowsCellValue(cloned);
    }
    return cloned;
  }
  // 多选类型默认空数组；展开为多行按关联单值处理
  if (col.props?.multiple && !col.props?.expandMultipleToRows) return [];
  if (col.type === 'json-visual-editor') {
    return col.props?.rootAsObject === false ? null : {};
  }
  if (col.type === 'code-editor' || col.type === 'zq-mark') return '';
  return null;
}

/**
 * 子表新行的列取值：字段在「同步名单」内则取主表同名字段的当前值，否则取列自身默认值。
 * 只在创建这一行的瞬间读取，之后该行与主表脱钩（主表后续变化由 syncAutoFillCells 负责）。
 */
function resolveSubTableRowValue(
  col: any,
  rootData: any,
  fillSet: Set<string>,
): any {
  if (col?.field && fillSet.has(col.field)) {
    const v = rootData?.[col.field];
    // 主表该字段尚未填写时回落到列默认值，避免写出空串
    if (v !== undefined && v !== null && v !== '') {
      // 深拷贝：避免新行与主表共享引用，后续编辑子表行会污染主表
      return JSON.parse(JSON.stringify(v));
    }
  }
  return getColumnDefaultValue(col);
}

/** 当前子表的同步字段名单（子表列字段名集合；未配置则为空 = 不自动填充） */
function getAutoFillSet(item: any): Set<string> {
  return new Set(getAutoFillFields(item).map((m: any) => m.target));
}

/** 主表清空时写进子表的归一空值：多选→[]、数字→null、其余→''（避免日期显示 1970） */
function getAutoFillEmptyValue(col: any): any {
  if (col?.props?.multiple) return [];
  if (col?.type === 'input-number') return null;
  return '';
}

/**
 * 覆盖型同步：主表「同步名单」字段 → 子表对应列的全部行，无条件写入（含写空值）。
 * 只读 / 查看态不写；名单为空 = 行为与开关关闭时完全一致。（本地补丁 §023）
 */
function syncAutoFillCells(item: any): void {
  if (item?.type !== 'sub-table') return;
  if (props.formReadonly) return;
  const rows = props.modelValue?.[item?.field];
  if (!Array.isArray(rows) || rows.length === 0) return;
  const fieldMap = getAutoFillFields(item);
  if (!fieldMap.length) return;
  const rootData = props.rootModel || props.modelValue;
  fieldMap.forEach(({ target, source }: any) => {
    const raw = rootData?.[source];
    const isEmpty = raw === undefined || raw === null || raw === '';
    const col = item.children?.find((c: any) => c?.field === target);
    rows.forEach((row: any) => {
      if (!row || typeof row !== 'object') return;
      row[target] = isEmpty
        ? getAutoFillEmptyValue(col)
        : JSON.parse(JSON.stringify(raw));
    });
  });
}

/**
 * 回显判别器（必须先于下面的主表 watch 创建，Vue 按创建顺序执行回调）。
 * 编辑页加载详情时先整批赋主表、再整体替换子表数组 → 子表数组引用变化
 * 代表「数据灌入」而不是用户改动 → 只标记不覆盖。
 */
let rowsPrimed = false;
let lastRowsRef: any;
let pendingEcho = false;
watch(
  () => (props.modelValue as any)?.[props.item?.field],
  (rows) => {
    if (!rowsPrimed) {
      rowsPrimed = true;
      lastRowsRef = rows;
      return;
    }
    if (rows === lastRowsRef) return; // push / splice：引用未变，不算数据灌入
    lastRowsRef = rows;
    pendingEcho = true;
    nextTick(() => {
      pendingEcho = false;
    });
  },
  { immediate: true },
);

/**
 * 只跟踪「同步名单里主表字段」的值 —— 子表自身改单元格不进这个依赖。
 * 不加 immediate：挂载时不动作，等第一个真实变化；是否回显由 pendingEcho 判定。
 */
watch(
  () => {
    const src = props.rootModel || props.modelValue;
    const snap: Record<string, any> = {};
    getAutoFillFields(props.item).forEach(({ source }: any) => {
      snap[source] = src?.[source];
    });
    return snap;
  },
  () => {
    if (pendingEcho) {
      pendingEcho = false;
      return;
    }
    syncAutoFillCells(props.item);
  },
  { deep: true },
);

function tryApplyIndexDefaultValue() {
  if (isDesignPreviewMode.value || props.isEdit) return;

  const field = props.item.field;
  if (!field) return;

  const opts = effectiveOptions.value;
  const current = props.modelValue[field];
  if (!shouldResolveIndexDefault(props.item, current, opts)) return;

  const resolved = resolveItemDefaultValue(props.item, opts);
  if (resolved === undefined) return;

  props.modelValue[field] = resolved;
}

watch(
  effectiveOptions,
  () => {
    tryApplyIndexDefaultValue();
  },
  { deep: true },
);

watch(
  () => [props.item.defaultValue, props.item.defaultValueMode, props.isEdit],
  () => {
    tryApplyIndexDefaultValue();
  },
);

onMounted(() => {
  nextTick(() => {
    tryApplyIndexDefaultValue();
  });
});

// 子表单操作
const addRow = (item: any) => {
  if (!props.modelValue[item.field]) {
    props.modelValue[item.field] = [];
  }
  const newRow: any = {
    _id: `${Date.now()}_${Math.random()}`,
    _isEditing: true,
  };
  const rootData = props.rootModel || props.modelValue;
  const fillSet = getAutoFillSet(item);
  if (item.children) {
    item.children.forEach((col: any) => {
      newRow[col.field] = resolveSubTableRowValue(col, rootData, fillSet);
    });
  }
  // 嵌套孙表或 auto_uuid：新增行立即写入稳定主键
  const itemNestedCount = normalizeNestedChildTables(
    item?.props?.nestedChildTables,
  ).length;
  if (
    item.type === 'sub-table' &&
    (itemNestedCount > 0 || getCurrentSubTablePkStrategy() === 'auto_uuid')
  ) {
    ensureSubTableRowAutoUuid(newRow, getCurrentSubTablePkField());
  }
  props.modelValue[item.field].push(newRow);
};

const removeRow = (field: string, index: number) => {
  if (props.modelValue[field]) {
    const row = props.modelValue[field][index];
    cascadeRemoveNestedChildrenForRow(row);
    props.modelValue[field].splice(index, 1);
  }
};

const copyRow = (item: any, index: number) => {
  const list = props.modelValue[item.field];
  if (list && list[index]) {
    const clone = JSON.parse(JSON.stringify(list[index]));
    clone._id = `${Date.now()}_${Math.random()}`; // 确保唯一键
    // 复制行需新主键，避免孙表外键冲突（不复制孙表行）
    const pkField = getCurrentSubTablePkField();
    if (pkField && clone[pkField] !== undefined) {
      delete clone[pkField];
    }
    const itemNestedCount = normalizeNestedChildTables(
      item?.props?.nestedChildTables,
    ).length;
    if (
      itemNestedCount > 0 ||
      getCurrentSubTablePkStrategy() === 'auto_uuid'
    ) {
      ensureSubTableRowAutoUuid(clone, pkField);
    }
    list.splice(index + 1, 0, clone);
  }
};

const moveRow = (field: string, index: number, step: number) => {
  const list = props.modelValue[field];
  if (!list) return;

  const targetIndex = index + step;
  if (targetIndex >= 0 && targetIndex < list.length) {
    const temp = list[index];
    list[index] = list[targetIndex];
    list[targetIndex] = temp;
  }
};

// 状态管理
const activeCollapse = ref<any>([]);
const activeTab = ref<string>('');
const activeStep = ref<number>(0);
const zqCollapseExpanded = ref(
  props.item.type === 'zq-collapse'
    ? isZqCollapseDefaultExpanded(props.item.props)
    : true,
);

watch(
  () => [props.item.id, props.item.type, props.item.props?.defaultExpanded] as const,
  () => {
    if (props.item.type === 'zq-collapse') {
      zqCollapseExpanded.value = isZqCollapseDefaultExpanded(props.item.props);
    }
  },
);

const zqTabItems = computed(() => {
  if (props.item.type !== 'zq-tabs') return [];
  return buildZqTabItems(props.item.items || []);
});

const stepsItemCount = computed(() =>
  props.item.type === 'steps' ? props.item.items?.length || 0 : 0,
);

const stepsProgressField = computed(() =>
  props.item.type === 'steps' ? props.item.props?.progressField : '',
);

function syncActiveStepFromProgressField() {
  if (props.item.type !== 'steps' || !stepsProgressField.value) return;
  activeStep.value = resolveStepsMaxAllowedIndex(
    props.item.props,
    props.modelValue,
    stepsItemCount.value,
  );
}

watch(
  () =>
    stepsProgressField.value
      ? props.modelValue[stepsProgressField.value]
      : undefined,
  () => syncActiveStepFromProgressField(),
  { immediate: true },
);

function handleStepsActiveChange(index: number) {
  if (!canActivateStepsIndex(index, props.item.props, props.modelValue, stepsItemCount.value)) {
    return;
  }
  activeStep.value = index;
  syncStepsProgressField(index, props.item.props, props.modelValue);
}

function handleStepsPrev() {
  if (activeStep.value > 0) {
    activeStep.value -= 1;
  }
}

function handleStepsNext() {
  const next = activeStep.value + 1;
  if (!canGoStepsNext(activeStep.value, props.item.props, props.modelValue, stepsItemCount.value)) {
    return;
  }
  activeStep.value = next;
  syncStepsProgressField(next, props.item.props, props.modelValue);
}

const showStepsNextButton = computed(() =>
  canGoStepsNext(activeStep.value, props.item.props, props.modelValue, stepsItemCount.value),
);

watchEffect(() => {
  if (props.item.type === 'collapse' && props.item.items?.length) {
    activeCollapse.value = props.item.props.accordion
      ? props.item.items[0].name
      : props.item.items.map((i: any) => i.name);
  } else if (props.item.type === 'tabs' && props.item.items?.length) {
    const tabItems = props.item.items;
    if (
      !activeTab.value ||
      !tabItems.some((i: any) => i.name === activeTab.value)
    ) {
      activeTab.value = tabItems[0].name;
    }
  } else if (props.item.type === 'zq-tabs' && props.item.items?.length) {
    const tabItems = props.item.items;
    const currentValid = tabItems.some((i: any) =>
      isZqTabActive(activeTab.value, i.name),
    );
    if (!activeTab.value || !currentValid) {
      activeTab.value = normalizeZqTabKey(tabItems[0].name);
    }
  }
});

const visible = computed(() => {
  // 仅作嵌套列定义的子表：不渲染任何运行时节点（避免落入普通字段分支）
  if (props.item?.type === 'sub-table' && props.item.props?.nestHostOnly) {
    return false;
  }
  // JS 脚本控制隐藏优先
  if (scriptHidden.value) return false;
  // 直接隐藏开关优先
  if (props.item.isHidden) return false;
  const evalModel = createConditionEvalModel(
    props.rootModel || props.modelValue,
    props.modelValue,
  );
  // 隐藏条件：如果 hideCondition 为真，则隐藏
  if (props.item.hideCondition) {
    try {
      if (evaluateFormCondition(props.item.hideCondition, evalModel)) {
        return false;
      }
    } catch (error) {
      console.warn(`Hide condition error for field ${props.item.field}:`, error);
    }
  }
  // 显示条件
  if (!props.item.showCondition) return true;
  try {
    return evaluateFormCondition(props.item.showCondition, evalModel);
  } catch (error) {
    console.warn(`Show condition error for field ${props.item.field}:`, error);
    return true;
  }
});

// 组件映射
const COMPONENT_MAP: Record<string, any> = {
  input: ElInput,
  textarea: ElInput,
  select: ElSelect,
  radio: ElRadioGroup,
  checkbox: ElCheckboxGroup,
  date: ElDatePicker,
  'input-number': ElInputNumber,
  time: ElTimePicker,
  switch: ElSwitch,
  slider: ElSlider,
  rate: ElRate,
  color: ElColorPicker,
  cascader: ElCascader,
  'tree-select': ElTreeSelect,
  'dept-selector': DeptSelector,
  'user-selector': UserSelector,
  'role-selector': RoleSelector,
  'post-selector': PostSelector,
  'cron-selector': CronSelector,
  'image-compress-upload': ImageCompressUpload,
  'image-selector': ImageSelector,
  'file-selector': FileSelector,
  'rich-text': RichTextEditor,
  'zq-mark': ZqMarkEditorForm,
  'current-user': CurrentUser,
  'current-datetime': CurrentDatetime,
  'code-generator': CodeGenerator,
  'money-input': MoneyInput,
  'formula-input': FormulaInput,
  'linked-field': LinkedField,
  'region-selector': RegionSelector,
  'ai-image-ocr': AiImageOcr,
  'table-selector': TableSelector,
  transfer: Transfer,
  'form-selector': FormSelector,
  'signature-pad': SignaturePad,
  'qrcode-generator': QRCodeGenerator,
  'barcode-generator': BarcodeGenerator,
  'scan-input': ScanInput,
  'code-editor': CodeEditor,
  'json-visual-editor': JsonVisualEditor,
};

function getComponentMap(type: string) {
  return COMPONENT_MAP[type] || ElInput;
}

/**
 * 固有尺寸组件：不要写 CSS width。
 * 例如 switch 的 props.width 是 ElSwitch 轨道宽度，不是样式宽度；
 * 若再套 width:100% 会被拉成整行。
 */
const INTRINSIC_WIDTH_COMPONENT_TYPES = new Set([
  'switch',
  'rate',
  'color',
]);

function getComponentWidthStyle(item: {
  type?: string;
  props?: { width?: number | string };
}) {
  if (item.type === 'code-editor' || item.type === 'json-visual-editor' || item.type === 'zq-mark') {
    return { width: '100%' };
  }
  if (INTRINSIC_WIDTH_COMPONENT_TYPES.has(String(item.type || ''))) {
    return undefined;
  }
  return { width: item.props?.width || '100%' };
}

// 日期关联：根据配置动态生成 disabledDate 函数
const dateDisabledDate = computed(() => {
  if (props.item.type !== 'date') return undefined;
  const linkedField = props.item.props?.dateLinkedField;
  const linkedRule = props.item.props?.dateLinkedRule;
  if (!linkedField || !linkedRule) return undefined;

  return (date: Date) => {
    const linkedValue = props.modelValue?.[linkedField];
    if (!linkedValue) return false;
    const linkedDate = dayjs(linkedValue);
    if (!linkedDate.isValid()) return false;
    const d = dayjs(date);
    switch (linkedRule) {
      case 'gt': {
        // 晚于关联字段 → 禁用关联字段当天及之前
        return !d.isAfter(linkedDate, 'day');
      }
      case 'gte': {
        // 不早于关联字段 → 禁用关联字段之前
        return d.isBefore(linkedDate, 'day');
      }
      case 'lt': {
        // 早于关联字段 → 禁用关联字段当天及之后
        return !d.isBefore(linkedDate, 'day');
      }
      case 'lte': {
        // 不晚于关联字段 → 禁用关联字段之后
        return d.isAfter(linkedDate, 'day');
      }
      default: {
        return false;
      }
    }
  };
});

function getRules(item: any) {
  const itemRules: any[] = [];

  const schemaRules = normalizeSchemaRules(item.rules, item);
  const effectivelyRequired = getEffectiveRequired(item);
  const hasRequiredInSchemaRules = schemaRules.some((rule) => rule.required);

  // 必填校验
  if (effectivelyRequired && !hasRequiredInSchemaRules) {
    const inputTypes = [
      'input',
      'input-number',
      'textarea',
      'money-input',
      'code-editor',
      'zq-mark',
    ];
    const trigger = inputTypes.includes(item.type)
      ? 'blur'
      : ['change', 'blur'];
    if (item.type === 'transfer') {
      itemRules.push({
        type: 'array',
        required: true,
        min: 1,
        message: `${item.label}${$t('form-design.attribute.requiredTip')}`,
        trigger: 'change',
      });
    } else if (item.type === 'json-visual-editor') {
      itemRules.push({
        validator: (_rule: any, value: any, callback: any) => {
          const emptyObject =
            item.props?.rootAsObject !== false &&
            value &&
            typeof value === 'object' &&
            !Array.isArray(value) &&
            Object.keys(value).length === 0;
          const emptyArray = Array.isArray(value) && value.length === 0;
          if (
            value === undefined ||
            value === null ||
            value === '' ||
            emptyObject ||
            emptyArray
          ) {
            callback(
              new Error(
                `${item.label}${$t('form-design.attribute.requiredTip')}`,
              ),
            );
            return;
          }
          callback();
        },
        trigger: 'change',
      });
    } else {
      itemRules.push({
        required: true,
        message: `${item.label}${$t('form-design.attribute.requiredTip')}`,
        trigger,
      });
    }
  }

  if (item.type === 'transfer') {
    const minSelected = item.transferConfig?.minSelected;
    const maxSelected = item.transferConfig?.maxSelected;
    if (minSelected !== undefined && minSelected > 0) {
      itemRules.push({
        validator: (_rule: any, value: any, callback: any) => {
          if (parseListLikeValue(value).length < minSelected) {
            callback(
              new Error(
                $t('form-design.message.transferMinSelected', {
                  min: minSelected,
                  label: item.label,
                }),
              ),
            );
            return;
          }
          callback();
        },
        trigger: 'change',
      });
    }
    if (maxSelected !== undefined && maxSelected > 0) {
      itemRules.push({
        validator: (_rule: any, value: any, callback: any) => {
          if (parseListLikeValue(value).length > maxSelected) {
            callback(
              new Error(
                $t('form-design.message.transferMaxSelected', {
                  max: maxSelected,
                }),
              ),
            );
            return;
          }
          callback();
        },
        trigger: 'change',
      });
    }
  }

  // 正则校验
  if (item.regList && item.regList.length > 0) {
    item.regList.forEach((reg: any) => {
      if (reg.pattern && reg.message) {
        try {
          // 解析正则字符串，例如 "/^...$/"
          const match = reg.pattern.match(/^\/(.+)\/([gim]*)$/);
          let regex;
          if (match) {
            regex = new RegExp(match[1], match[2]);
          } else {
            // 尝试直接创建（兼容不带斜杠的情况）
            regex = new RegExp(reg.pattern);
          }

          itemRules.push({
            pattern: regex,
            message: reg.message,
            trigger: 'blur',
          });
        } catch {
          console.error('Invalid regex:', reg.pattern);
        }
      }
    });
  }

  // 跨字段校验
  if (item.props.crossValidations && item.props.crossValidations.length > 0) {
    const dateTypes = new Set(['current-datetime', 'date']);
    const isDate = dateTypes.has(item.type);

    item.props.crossValidations.forEach((cv: any) => {
      if (!cv.targetField || !cv.operator) return;
      itemRules.push({
        validator: (_rule: any, value: any, callback: any) => {
          if (value === null || value === undefined || value === '') {
            callback();
            return;
          }
          const targetValue = props.modelValue?.[cv.targetField];
          if (
            targetValue === null ||
            targetValue === undefined ||
            targetValue === ''
          ) {
            callback();
            return;
          }

          let current: number;
          let target: number;

          if (isDate) {
            current = dayjs(value).valueOf();
            target = dayjs(targetValue).valueOf();
            if (Number.isNaN(current) || Number.isNaN(target)) {
              callback();
              return;
            }
          } else {
            current = Number(value);
            target = Number(targetValue);
            if (Number.isNaN(current) || Number.isNaN(target)) {
              callback();
              return;
            }
          }

          let pass = true;
          switch (cv.operator) {
            case 'eq': {
              pass = current === target;
              break;
            }
            case 'gt': {
              pass = current > target;
              break;
            }
            case 'gte': {
              pass = current >= target;
              break;
            }
            case 'lt': {
              pass = current < target;
              break;
            }
            case 'lte': {
              pass = current <= target;
              break;
            }
            case 'ne': {
              pass = current !== target;
              break;
            }
          }

          if (pass) {
            callback();
          } else {
            callback(
              new Error(
                cv.message ||
                  $t('form-design.attribute.crossValidation.defaultError'),
              ),
            );
          }
        },
        trigger: 'change',
      });
    });
  }

  // 唯一性校验（异步，调用后端 API）
  if (item.props.uniqueCheck && props.formCode) {
    let uniqueCheckTimer: null | ReturnType<typeof setTimeout> = null;
    itemRules.push({
      validator: (_rule: any, value: any, callback: any) => {
        if (value === null || value === undefined || value === '') {
          callback();
          return;
        }
        // 防抖：避免每次按键都请求
        if (uniqueCheckTimer) clearTimeout(uniqueCheckTimer);
        uniqueCheckTimer = setTimeout(async () => {
          try {
            const res = await checkFormDataUniqueApi(props.formCode!, {
              field: item.field,
              value: String(value),
              excludeId: props.editId,
            });
            if (res.unique) {
              callback();
            } else {
              callback(
                new Error(
                  item.props.uniqueCheckMessage ||
                    $t('form-design.attribute.uniqueCheck.defaultMessage'),
                ),
              );
            }
          } catch {
            // 接口异常时不阻塞提交
            callback();
          }
        }, 500);
      },
      trigger: 'blur',
    });
  }

  if (schemaRules.length) {
    itemRules.push(
      ...(effectivelyRequired
        ? schemaRules
        : schemaRules.map((rule) =>
            rule.required ? { ...rule, required: false } : rule,
          )),
    );
  }

  return itemRules;
}
</script>

<template>
  <!-- 栅格布局渲染 -->
  <ElRow
    v-if="item.type === 'grid' && visible"
    :gutter="normalizeGridGutter(item.props?.gutter)"
    :style="
      normalizeGridRowGap(item.props?.gutter)
        ? { rowGap: `${normalizeGridRowGap(item.props?.gutter)}px` }
        : undefined
    "
    :justify="item.props?.justify"
    :align="item.props?.align"
    class="w-full"
  >
    <ElCol v-for="(col, index) in item.columns" :key="index" :span="col.span">
      <PreviewItem
        v-for="child in col.children"
        :key="child.id"
        :item="child"
        :model-value="modelValue"
        :is-edit="isEdit"
        :form-readonly="formReadonly"
        :field-permissions="fieldPermissions"
        :preview-mode="previewMode"
        :form-code="formCode"
        :edit-id="editId"
      />
    </ElCol>
  </ElRow>

  <!-- 间距占位 -->
  <div
    v-else-if="item.type === 'spacer' && visible"
    :style="{ height: `${item.props?.height || 24}px` }"
  ></div>

  <!-- 标题组件 -->
  <div
    v-else-if="item.type === 'title' && visible"
    class="mb-3 flex items-center gap-2 rounded-[8px] py-2.5"
    :style="{
      backgroundColor: `var(--el-color-${item.props?.theme || 'primary'}-light-9)`,
      borderBottom: item.props?.showBorder
        ? `1px solid var(--el-color-${item.props?.theme || 'primary'}-light-5)`
        : 'none',
    }"
  >
    <div
      v-if="item.props?.showBar"
      class="h-4 w-1 rounded-sm"
      :style="{
        backgroundColor: `var(--el-color-${item.props?.theme || 'primary'})`,
      }"
    ></div>
    <span
      class="font-bold"
      :style="{
        fontSize: `${item.props?.fontSize || 15}px`,
        color: `var(--el-color-${item.props?.theme || 'primary'})`,
      }"
      >{{ item.props?.text || item.label }}</span>
  </div>

  <!-- 分割线 -->
  <div v-else-if="item.type === 'divider' && visible" class="py-2">
    <ElDivider v-bind="item.props">
      {{
        item.label !== $t('form-design.material.components.divider')
          ? item.label
          : ''
      }}
    </ElDivider>
  </div>

  <!-- 折叠面板 -->
  <div v-else-if="item.type === 'collapse' && visible" class="mb-4">
    <ElCollapse v-bind="item.props" v-model="activeCollapse">
      <ElCollapseItem
        v-for="(subItem, index) in item.items"
        :key="index"
        :title="subItem.title"
        :name="subItem.name"
      >
        <PreviewItem
          v-for="child in subItem.children"
          :key="child.id"
          :item="child"
          :model-value="modelValue"
          :is-edit="isEdit"
          :form-readonly="formReadonly"
          :field-permissions="fieldPermissions"
          :preview-mode="previewMode"
        :form-code="formCode"
          :edit-id="editId"
        />
      </ElCollapseItem>
    </ElCollapse>
  </div>

  <!-- ZQ 折叠面板 -->
  <div v-else-if="item.type === 'zq-collapse' && visible" class="mb-4">
    <ZqCollapsePanel
      v-model="zqCollapseExpanded"
      :title="item.props?.title || $t('form-design.material.components.zqCollapse')"
      :variant="item.props?.variant || 'border'"
      :arrow-position="item.props?.arrowPosition || 'left'"
    >
      <PreviewItem
        v-for="child in item.children || []"
        :key="child.id"
        :item="child"
        :model-value="modelValue"
        :is-edit="isEdit"
        :form-readonly="formReadonly"
        :field-permissions="fieldPermissions"
        :preview-mode="previewMode"
        :form-code="formCode"
        :edit-id="editId"
      />
    </ZqCollapsePanel>
  </div>

  <!-- 标签页 -->
  <div v-else-if="item.type === 'tabs' && visible" class="mb-4">
    <ElTabs v-bind="item.props" v-model="activeTab">
      <ElTabPane
        v-for="(subItem, index) in item.items"
        :key="index"
        :label="subItem.label"
        :name="subItem.name"
      >
        <PreviewItem
          v-for="child in subItem.children"
          :key="child.id"
          :item="child"
          :model-value="modelValue"
          :is-edit="isEdit"
          :form-readonly="formReadonly"
          :field-permissions="fieldPermissions"
          :preview-mode="previewMode"
        :form-code="formCode"
          :edit-id="editId"
        />
      </ElTabPane>
    </ElTabs>
  </div>

  <!-- ZQ 标签页 -->
  <div
    v-else-if="item.type === 'zq-tabs' && visible"
    class="mb-4"
    :class="item.props?.vertical ? 'flex items-start gap-4' : ''"
  >
    <ZqTabs
      v-model="activeTab"
      :items="zqTabItems"
      :vertical="item.props?.vertical"
      :width="item.props?.width"
      :item-width="item.props?.itemWidth"
      class="flex-shrink-0"
      :class="item.props?.vertical ? '' : 'mb-3'"
    />
    <div class="min-w-0 flex-1">
      <div
        v-for="(subItem, index) in item.items"
        v-show="isZqTabActive(activeTab, subItem.name)"
        :key="index"
      >
        <PreviewItem
          v-for="child in subItem.children"
          :key="child.id"
          :item="child"
          :model-value="modelValue"
          :is-edit="isEdit"
          :form-readonly="formReadonly"
          :field-permissions="fieldPermissions"
          :preview-mode="previewMode"
          :form-code="formCode"
          :edit-id="editId"
        />
      </div>
    </div>
  </div>

  <!-- 步骤组件 -->
  <div
    v-else-if="item.type === 'steps' && visible"
    class="mb-4"
    :class="{ 'flex items-start gap-6': item.props?.direction === 'vertical' }"
    :style="getStepsContainerStyle(item.props)"
  >
    <ElSteps
      :active="activeStep"
      :direction="item.props?.direction || 'horizontal'"
      :space="getStepsSpace(item.props)"
      :align-center="item.props?.alignCenter"
      :simple="item.props?.simple"
      :finish-status="item.props?.finishStatus || 'success'"
      :process-status="item.props?.processStatus || 'process'"
      :class="
        item.props?.direction === 'vertical' ? 'flex-shrink-0 !mb-0' : 'mb-4'
      "
      @change="handleStepsActiveChange"
    >
      <ElStep
        v-for="(subItem, index) in item.items"
        :key="index"
        :title="subItem.title"
        :description="subItem.description"
        :class="{
          'cursor-pointer': canActivateStepsIndex(
            index,
            item.props,
            modelValue,
            item.items?.length || 0,
          ),
          'cursor-not-allowed opacity-60': !canActivateStepsIndex(
            index,
            item.props,
            modelValue,
            item.items?.length || 0,
          ),
        }"
      />
    </ElSteps>
    <div
      class="min-w-0"
      :class="item.props?.direction === 'vertical' ? 'flex-1' : 'w-full'"
    >
      <div
        v-for="(subItem, index) in item.items"
        :key="subItem.name"
        v-show="activeStep === index"
      >
        <PreviewItem
          v-for="child in subItem.children"
          :key="child.id"
          :item="child"
          :model-value="modelValue"
          :is-edit="isEdit"
          :form-readonly="formReadonly"
          :field-permissions="fieldPermissions"
          :preview-mode="previewMode"
        :form-code="formCode"
          :edit-id="editId"
        />
      </div>
      <div class="mt-4 flex justify-end gap-2">
        <ElButton v-if="activeStep > 0" @click="handleStepsPrev">
          {{ $t('form-design.attribute.layout.prevStep') }}
        </ElButton>
        <ElButton v-if="showStepsNextButton" type="primary" @click="handleStepsNext">
          {{ $t('form-design.attribute.layout.nextStep') }}
        </ElButton>
      </div>
    </div>
  </div>

  <!-- 警告提示 -->
  <div v-else-if="item.type === 'alert' && visible" class="mb-4">
    <ElAlert v-bind="item.props" />
  </div>

  <!-- 自定义区块 -->
  <div v-else-if="item.type === 'custom-block' && visible" class="mb-4">
    <CustomBlockHost
      :item="item"
      :model-value="modelValue"
      :root-model="rootModel"
      :form-code="formCode"
      :edit-id="editId"
      :form-readonly="formReadonly"
      :preview-mode="previewMode"
      :field-permissions="fieldPermissions"
      :is-edit="isEdit"
    />
  </div>

  <!-- 下拉按钮 -->
  <div
    v-else-if="item.type === 'button-dropdown' && visible"
    class="form-button-dropdown mb-4"
    :class="{ 'form-button-dropdown--block': item.props.block }"
  >
    <ElDropdown
      :trigger="item.props.trigger || 'click'"
      :placement="item.props.placement || 'bottom-start'"
      :disabled="
        item.props.disabled || isDropdownDisabledInReadonly(item.items)
      "
      class="form-button-dropdown__dropdown"
    >
      <ElButton
        :type="item.props.buttonType || 'primary'"
        :size="item.props.size || 'default'"
        :plain="item.props.plain"
        :disabled="
          item.props.disabled || isDropdownDisabledInReadonly(item.items)
        "
        class="form-button-dropdown__trigger"
      >
        {{ item.props.triggerText || item.label }}
      </ElButton>
      <template #dropdown>
        <ElDropdownMenu>
          <ElDropdownItem
            v-for="menuItem in item.items || []"
            :key="menuItem.id"
            :divided="menuItem.divided"
            :disabled="
              menuItem.disabled ||
              isButtonDisabledInReadonly(menuItem.actionType) ||
              (menuItem.actionType === 'workflow' &&
                isDropdownMenuItemLoading(menuItem.id))
            "
            @click="handleDropdownMenuClick(menuItem)"
          >
            {{ menuItem.label }}
          </ElDropdownItem>
        </ElDropdownMenu>
      </template>
    </ElDropdown>
  </div>

  <!-- 按钮 -->
  <div
    v-else-if="item.type === 'button' && visible"
    class="mb-4"
    :class="{ 'w-full': item.props.block }"
  >
    <ElButton
      :type="item.props.buttonType || 'primary'"
      :size="item.props.size || 'default'"
      :plain="item.props.plain"
      :round="item.props.round"
      :circle="item.props.circle"
      :disabled="
        item.props.disabled ||
        scriptDisabled ||
        isButtonDisabledInReadonly(item.props.actionType)
      "
      :loading="
        item.props.actionType === 'workflow' ? buttonWorkflowLoading : false
      "
      :class="{ 'w-full': item.props.block }"
      @click="handleButtonClick(item)"
    >
      {{ item.props.buttonText || item.label }}
    </ElButton>
  </div>

  <!-- 时间线 -->
  <div v-else-if="item.type === 'timeline' && visible" class="mb-4">
    <ElTimeline v-bind="item.props">
      <ElTimelineItem
        v-for="(subItem, index) in item.items"
        :key="index"
        :timestamp="subItem.timestamp"
        :type="subItem.type"
        :icon="subItem.icon"
        :color="subItem.color"
      >
        {{ subItem.content }}
      </ElTimelineItem>
    </ElTimeline>
  </div>

  <!-- 子表单 -->
  <ElFormItem
    v-else-if="item.type === 'sub-table' && visible && !isSubTableContainerHidden"
    :prop="item.field"
    :rules="getSubTableRules(item)"
    :label-width="0"
    class="sub-table-form-item !mb-4 block"
  >
  <div class="w-full">
    <div
      v-if="!item.hideLabel"
      class="mb-2 flex items-center justify-between text-sm font-bold text-gray-700"
    >
      <span>{{ item.label }}</span>
      <span v-if="item.props.maxRows" class="text-xs font-normal text-gray-400">
        ({{ $t('form-design.attribute.maxRows') }}: {{ item.props.maxRows }})
      </span>
    </div>

    <!-- 表格模式 -->
    <template
      v-if="!item.props.displayMode || item.props.displayMode === 'table'"
    >
      <ElTable
        :data="displayData"
        border
        :stripe="item.props.stripe !== false"
        :style="{ width: '100%' }"
        :show-summary="item.props.summary"
        :summary-method="item.props.summary ? getSubTableSummaryMethod(item) : undefined"
      >
        <ElTableColumn
          type="index"
          width="50"
          v-if="item.props.showIndex"
          align="center"
          fixed="left"
        >
          <template #default="scope">
            {{ getRealIndex(scope.$index) + 1 }}
          </template>
        </ElTableColumn>

        <ElTableColumn
          v-for="col in visibleSubTableColumns"
          :key="col.field"
          :prop="col.field"
          :label="col.label"
          :width="col.props.columnWidth"
          :min-width="150"
          :align="col.props.columnAlign || 'left'"
          :fixed="col.props.columnFixed"
        >
          <template #default="scope">
            <!-- 编辑模式：显示组件（须可写，避免仅 _isEditing 绕过字段只读） -->
            <PreviewItem
              v-if="scope.row._isEditing && isSubTableMutable"
              :item="col"
              :model-value="scope.row"
              :is-table="true"
              :is-edit="isEdit"
              :form-readonly="formReadonly"
              :field-permissions="fieldPermissions"
              :preview-mode="previewMode"
        :form-code="formCode"
              :edit-id="editId"
              :prop-prefix="`${item.field}.${getRealIndex(scope.$index)}.`"
              :root-model="rootModel || modelValue"
              :sub-table-rows="modelValue[item.field]"
              :sub-table-item="item"
              :sub-table-auto-row-options="
                col.field === autoRowsFromField
                  ? subTableAutoRowOptionsCache
                  : undefined
              "
            />
            <!-- 查看模式：图片类型 -->
            <template v-else-if="isImageColumn(col)">
              <div
                v-if="getFileIds(scope.row[col.field]).length > 0"
                class="flex items-center gap-1"
              >
                <template
                  v-for="fileId in getFileIds(scope.row[col.field]).slice(0, 1)"
                  :key="fileId"
                >
                  <ElImage
                    v-if="getImageUrl(fileId)"
                    :src="getImageUrl(fileId)"
                    fit="cover"
                    :style="{
                      width: '32px',
                      height: '32px',
                      cursor: 'pointer',
                      borderRadius: '4px',
                    }"
                    :preview-src-list="[]"
                    @click="
                      handleSubTableImagePreview(
                        getFileIds(scope.row[col.field]),
                      )
                    "
                  />
                  <div
                    v-else
                    class="flex items-center justify-center"
                    :style="{
                      width: '32px',
                      height: '32px',
                      borderRadius: '4px',
                      backgroundColor: 'var(--el-fill-color-light)',
                      animation: 'el-skeleton-loading 1.4s ease infinite',
                    }"
                  />
                </template>
                <ElTooltip
                  v-if="getFileIds(scope.row[col.field]).length > 1"
                  :content="`共 ${getFileIds(scope.row[col.field]).length} 张图片`"
                  placement="top"
                >
                  <span class="text-xs text-gray-400">
                    +{{ getFileIds(scope.row[col.field]).length - 1 }}
                  </span>
                </ElTooltip>
              </div>
              <span v-else>-</span>
            </template>
            <!-- 查看模式：文件类型 -->
            <template v-else-if="isFileColumn(col)">
              <FileListCell
                v-if="getFileIds(scope.row[col.field]).length > 0"
                :file-ids="getFileIds(scope.row[col.field])"
              />
              <span v-else>-</span>
            </template>
            <!-- 查看模式：显示格式化后的值 -->
            <span
              v-else
              class="block truncate"
              :title="formatCellContent(scope.row[col.field], col, scope.row)"
            >
              {{ formatCellContent(scope.row[col.field], col, scope.row) }}
            </span>
          </template>
        </ElTableColumn>

        <ElTableColumn
          v-if="isSubTableMutable || nestedChildTables.length > 0"
          :label="$t('common.action')"
          :width="getOperationColumnWidth(item)"
          fixed="right"
          align="center"
        >
          <template #default="scope">
            <div class="flex items-center justify-center gap-1">
              <!-- 编辑模式下显示保存和取消 -->
              <template v-if="isSubTableMutable && scope.row._isEditing">
                <ElButton
                  type="success"
                  link
                  size="small"
                  @click="saveRowEdit(scope.row)"
                >
                  {{ $t('common.save') }}
                </ElButton>
                <ElButton
                  type="info"
                  link
                  size="small"
                  @click="
                    cancelRowEdit(
                      scope.row,
                      item.field,
                      getRealIndex(scope.$index),
                    )
                  "
                >
                  {{ $t('common.cancel') }}
                </ElButton>
              </template>

              <!-- 查看模式下显示编辑和其他操作 -->
              <template v-else-if="isSubTableMutable">
                <ElButton
                  type="primary"
                  link
                  size="small"
                  @click="startRowEdit(scope.row)"
                >
                  {{ $t('common.edit') }}
                </ElButton>

                <template v-if="item.props.showSortButtons">
                  <ElButton
                    circle
                    size="small"
                    :disabled="getRealIndex(scope.$index) === 0"
                    @click="moveRow(item.field, getRealIndex(scope.$index), -1)"
                  >
                    <ElIcon><Top /></ElIcon>
                  </ElButton>
                  <ElButton
                    circle
                    size="small"
                    :disabled="
                      getRealIndex(scope.$index) ===
                      (modelValue[item.field] || []).length - 1
                    "
                    @click="moveRow(item.field, getRealIndex(scope.$index), 1)"
                  >
                    <ElIcon><Bottom /></ElIcon>
                  </ElButton>
                </template>

                <ElButton
                  v-if="item.props.copyable"
                  type="primary"
                  link
                  size="small"
                  @click="copyRow(item, getRealIndex(scope.$index))"
                >
                  {{ $t('common.copy') }}
                </ElButton>

                <ElButton
                  type="danger"
                  link
                  size="small"
                  v-if="item.props.deletable !== false"
                  :disabled="
                    (modelValue[item.field] || []).length <=
                    getEffectiveSubTableMinRows(item)
                  "
                  @click="removeRow(item.field, getRealIndex(scope.$index))"
                >
                  {{ $t('common.delete') }}
                </ElButton>
              </template>

              <ElButton
                v-for="nested in nestedChildTables"
                :key="nested.id"
                type="primary"
                link
                size="small"
                @click="openNestedChildDialog(nested, scope.row)"
              >
                {{
                  nested.buttonText ||
                  $t('form-design.attribute.subTable.nestedDialogTitle')
                }}
              </ElButton>
            </div>
          </template>
        </ElTableColumn>
      </ElTable>
    </template>

    <!-- 卡片模式 -->
    <template v-else-if="item.props.displayMode === 'card'">
      <draggable
        class="sub-table-card-grid"
        :style="subTableCardGridStyle"
        :list="subTableData"
        item-key="_id"
        handle=".drag-handle"
        :disabled="!item.props.sortable || !isSubTableMutable"
        :animation="200"
      >
        <template #item="{ element: row, index }">
          <div
            class="group relative rounded-lg border bg-gray-50 p-4 transition-shadow hover:shadow-sm"
          >
            <div
              class="flex items-center justify-between border-b pb-2"
              :class="
                isSubTableRowCollapsed(row) && subTableCardCollapsible
                  ? 'mb-0 border-b-0 pb-0'
                  : 'mb-4'
              "
            >
              <div
                class="flex items-center gap-2"
                :class="{ 'cursor-pointer select-none': subTableCardCollapsible }"
                @click="toggleSubTableRowCollapse(row)"
              >
                <ElIcon
                  v-if="subTableCardCollapsible"
                  class="text-gray-400 transition-transform duration-200"
                  :class="{ '-rotate-90': isSubTableRowCollapsed(row) }"
                >
                  <ArrowDown />
                </ElIcon>
                <ElIcon
                  v-if="item.props.sortable"
                  class="drag-handle cursor-move text-gray-400 hover:text-blue-500"
                  @click.stop
                >
                  <Rank />
                </ElIcon>
                <span class="font-bold text-gray-600"
                  >#{{ getRealIndex(index) + 1 }}</span
                >
              </div>
              <div
                v-if="isSubTableMutable || nestedChildTables.length > 0"
                class="flex gap-2"
                @click.stop
              >
                  <!-- 编辑模式下显示保存和取消 -->
                  <template v-if="isSubTableMutable && row._isEditing">
                    <ElButton
                      type="success"
                      link
                      size="small"
                      @click="saveRowEdit(row)"
                    >
                      {{ $t('common.save') }}
                    </ElButton>
                    <ElButton
                      type="info"
                      link
                      size="small"
                      @click="
                        cancelRowEdit(row, item.field, getRealIndex(index))
                      "
                    >
                      {{ $t('common.cancel') }}
                    </ElButton>
                  </template>

                  <!-- 查看模式下显示编辑和其他操作 -->
                  <template v-else-if="isSubTableMutable">
                    <ElButton
                      type="primary"
                      link
                      size="small"
                      @click="startRowEdit(row)"
                    >
                      {{ $t('common.edit') }}
                    </ElButton>

                    <ElButton
                      type="primary"
                      link
                      size="small"
                      v-if="item.props.copyable"
                      @click="copyRow(item, getRealIndex(index))"
                    >
                      {{ $t('common.copy') }}
                    </ElButton>
                    <ElButton
                      type="danger"
                      link
                      size="small"
                      v-if="item.props.deletable !== false"
                      :disabled="
                        (modelValue[item.field] || []).length <=
                        getEffectiveSubTableMinRows(item)
                      "
                      @click="removeRow(item.field, getRealIndex(index))"
                    >
                      {{ $t('common.delete') }}
                    </ElButton>
                  </template>

                  <ElButton
                    v-for="nested in nestedChildTables"
                    :key="nested.id"
                    type="primary"
                    link
                    size="small"
                    @click="openNestedChildDialog(nested, row)"
                  >
                    {{
                      nested.buttonText ||
                      $t('form-design.attribute.subTable.nestedDialogTitle')
                    }}
                  </ElButton>
              </div>
            </div>

            <div
              v-show="!isSubTableRowCollapsed(row)"
              class="sub-table-card-fields-grid"
              :style="subTableCardFieldsGridStyle"
            >
              <div
                v-for="col in visibleSubTableColumns"
                :key="col.field"
                class="min-w-0"
              >
                <div class="flex flex-col">
                  <!-- 查看模式由外层展示标题；编辑模式由 PreviewItem 自带 label -->
                  <span
                    v-if="!(row._isEditing && isSubTableMutable)"
                    class="mb-1 text-sm text-gray-500"
                    >{{ col.label }}</span
                  >
                  <!-- 编辑模式 -->
                  <PreviewItem
                    v-if="row._isEditing && isSubTableMutable"
                    :item="col"
                    :model-value="row"
                    :is-table="true"
                    :is-edit="isEdit"
                    :form-readonly="formReadonly"
                    :field-permissions="fieldPermissions"
                    :preview-mode="previewMode"
        :form-code="formCode"
                    :edit-id="editId"
                    :prop-prefix="`${item.field}.${getRealIndex(index)}.`"
                    :root-model="rootModel || modelValue"
                    :sub-table-rows="modelValue[item.field]"
                    :sub-table-item="item"
                    :sub-table-auto-row-options="
                col.field === autoRowsFromField
                  ? subTableAutoRowOptionsCache
                  : undefined
              "
                  />
                  <!-- 查看模式：图片类型 -->
                  <div
                    v-else-if="isImageColumn(col)"
                    class="min-h-[32px] rounded border border-gray-100 bg-gray-50 p-2 text-sm"
                  >
                    <template v-if="getFileIds(row[col.field]).length > 0">
                      <div class="flex items-center gap-1">
                        <template
                          v-for="fileId in getFileIds(row[col.field]).slice(0, 1)"
                          :key="fileId"
                        >
                          <ElImage
                            v-if="getImageUrl(fileId)"
                            :src="getImageUrl(fileId)"
                            fit="cover"
                            :style="{
                              width: '32px',
                              height: '32px',
                              cursor: 'pointer',
                              borderRadius: '4px',
                            }"
                            :preview-src-list="[]"
                            @click="
                              handleSubTableImagePreview(
                                getFileIds(row[col.field]),
                              )
                            "
                          />
                          <div
                            v-else
                            :style="{
                              width: '32px',
                              height: '32px',
                              borderRadius: '4px',
                              backgroundColor: 'var(--el-fill-color-light)',
                              animation: 'el-skeleton-loading 1.4s ease infinite',
                            }"
                          />
                        </template>
                        <span
                          v-if="getFileIds(row[col.field]).length > 1"
                          class="text-xs text-gray-400"
                        >
                          +{{ getFileIds(row[col.field]).length - 1 }}
                        </span>
                      </div>
                    </template>
                    <span v-else>-</span>
                  </div>
                  <!-- 查看模式：文件类型 -->
                  <div
                    v-else-if="isFileColumn(col)"
                    class="min-h-[32px] rounded border border-gray-100 bg-gray-50 p-2 text-sm"
                  >
                    <FileListCell
                      v-if="getFileIds(row[col.field]).length > 0"
                      :file-ids="getFileIds(row[col.field])"
                    />
                    <span v-else>-</span>
                  </div>
                  <!-- 查看模式 -->
                  <div
                    v-else
                    class="min-h-[32px] rounded border border-gray-100 bg-gray-50 p-2 text-sm"
                  >
                    {{ formatCellContent(row[col.field], col, row) }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>
      </draggable>
    </template>

    <!-- 行内模式 -->
    <template v-else-if="item.props.displayMode === 'inline'">
      <div class="flex flex-col gap-4">
        <draggable
          :list="subTableData"
          item-key="_id"
          handle=".drag-handle"
          :disabled="!item.props.sortable || !isSubTableMutable"
          :animation="200"
        >
          <template #item="{ element: row, index }">
            <div
              class="mb-4 flex items-center gap-4 rounded-lg border bg-white p-4 transition-shadow last:mb-0 hover:shadow-sm"
            >
              <div
                v-if="item.props.sortable"
                class="drag-handle flex-shrink-0 cursor-move text-gray-400 hover:text-blue-500"
              >
                <ElIcon size="16"><Rank /></ElIcon>
              </div>
              <span
                v-if="item.props.showIndex"
                class="flex h-6 w-8 flex-shrink-0 items-center justify-center rounded-full bg-gray-100 text-center text-xs font-medium text-gray-500"
                >{{ getRealIndex(index) + 1 }}</span
              >

              <div class="flex-1 overflow-x-auto">
                <div
                  class="grid items-center gap-4"
                  :style="{
                    gridTemplateColumns: `repeat(${visibleSubTableColumns.length}, auto)`,
                    minWidth: `${Math.max(visibleSubTableColumns.length * 180, 100)}px`,
                  }"
                >
                  <div
                    v-for="col in visibleSubTableColumns"
                    :key="col.field"
                    class="min-w-[160px]"
                  >
                    <PreviewItem
                      :item="col"
                      :model-value="row"
                      :is-table="true"
                      :is-edit="isEdit"
                      :form-readonly="formReadonly || !isSubTableMutable"
                      :field-permissions="fieldPermissions"
                      :preview-mode="previewMode"
        :form-code="formCode"
                      :edit-id="editId"
                      :prop-prefix="`${item.field}.${getRealIndex(index)}.`"
                      :root-model="rootModel || modelValue"
                      :sub-table-rows="modelValue[item.field]"
                      :sub-table-item="item"
                      :sub-table-auto-row-options="
                col.field === autoRowsFromField
                  ? subTableAutoRowOptionsCache
                  : undefined
              "
                    />
                  </div>
                </div>
              </div>

              <div
                class="ml-2 flex flex-shrink-0 flex-wrap items-center gap-2"
                v-if="
                  (isSubTableMutable &&
                    (item.props.deletable !== false || item.props.copyable)) ||
                  nestedChildTables.length > 0
                "
              >
                <ElButton
                  v-for="nested in nestedChildTables"
                  :key="nested.id"
                  type="primary"
                  link
                  size="small"
                  @click="openNestedChildDialog(nested, row)"
                >
                  {{
                    nested.buttonText ||
                    $t('form-design.attribute.subTable.nestedDialogTitle')
                  }}
                </ElButton>
                <ElButton
                  circle
                  size="small"
                  v-if="isSubTableMutable && item.props.copyable"
                  @click="copyRow(item, getRealIndex(index))"
                  :title="$t('common.copy')"
                >
                  <ElIcon><CopyDocument /></ElIcon>
                </ElButton>
                <ElButton
                  type="danger"
                  circle
                  size="small"
                  v-if="isSubTableMutable && item.props.deletable !== false"
                  :disabled="
                    (modelValue[item.field] || []).length <=
                    getEffectiveSubTableMinRows(item)
                  "
                  @click="removeRow(item.field, getRealIndex(index))"
                  :title="$t('common.delete')"
                >
                  <ElIcon><Delete /></ElIcon>
                </ElButton>
              </div>
            </div>
          </template>
        </draggable>
      </div>
    </template>

    <div
      class="mt-2 flex items-center justify-between"
      v-if="
        (isSubTableMutable && item.props.addable !== false) || hasPagination
      "
    >
      <div class="flex gap-2">
        <ElButton
          v-if="
            isSubTableMutable &&
            item.props.addable !== false &&
            !isSubTableAutoRows &&
            (!item.props.maxRows ||
              (modelValue[item.field] || []).length < item.props.maxRows)
          "
          type="primary"
          plain
          size="small"
          @click="addRow(item)"
        >
          <ElIcon class="mr-1"><Plus /></ElIcon>
          {{
            item.props.addButtonText || $t('form-design.attribute.addOption')
          }}
        </ElButton>
        <ElButton
          v-if="
            isSubTableMutable &&
            (modelValue[item.field] || []).some((r: any) => r._isEditing)
          "
          type="success"
          plain
          size="small"
          @click="saveAllRows(item.field)"
        >
          <ElIcon class="mr-1"><Check /></ElIcon>
          {{ $t('form-design.attribute.saveAll') }}
        </ElButton>
      </div>

      <!-- 分页组件：只读/字段只读时仍需可翻页以打开嵌套孙表 -->
      <ElPagination
        v-if="hasPagination"
        v-model:current-page="currentPage"
        v-model:page-size="item.props.pageSize"
        :page-sizes="[5, 10, 20, 50]"
        :total="(modelValue[item.field] || []).length"
        layout="total, sizes, prev, pager, next, jumper"
        background
        small
        @current-change="handleCurrentChange"
      />
    </div>

    <NestedSubTableDialog
      v-model="nestedDialogVisible"
      :nested-config="nestedDialogConfig"
      :child-schema="nestedDialogChildSchema"
      :root-model="rootFormModel"
      :parent-row-key="nestedDialogParentKey"
      :form-code="formCode"
      :edit-id="editId"
      :form-readonly="nestedDialogReadonly"
      :field-permissions="fieldPermissions"
      :preview-mode="previewMode"
      :is-edit="isEdit"
    />
  </div>
  </ElFormItem>

  <!-- 脱敏选择器组件：显示禁用的 input -->
  <ElFormItem
    v-else-if="visible && !isFieldHidden && isMaskedSelector"
    :label="shouldHideLabel ? undefined : item.label"
    :label-width="shouldHideLabel ? '0px' : undefined"
    :prop="fieldProp"
    :class="{ '!mb-0': isTable }"
  >
    <ElInput
      :model-value="maskedSelectorDisplayValue || undefined"
      disabled
      :placeholder="maskedSelectorDisplayValue ? '' : '脱敏字段禁止编辑'"
      :style="{ width: item.props?.width || '100%' }"
      class="w-full"
    />
  </ElFormItem>

  <!-- 普通组件渲染 -->
  <ElFormItem
    v-else-if="visible && !isFieldHidden"
    :label="
      item.props?.showHelp &&
      item.props?.helpDisplayMode === 'icon' &&
      item.props?.helpText
        ? undefined
        : shouldHideLabel
          ? undefined
          : item.label
    "
    :label-width="shouldHideLabel ? '0px' : undefined"
    :label-position="item.labelPosition || undefined"
    :prop="fieldProp"
    :required="getEffectiveRequired(effectiveItem)"
    :rules="fieldRules"
    :class="{ '!mb-0': isTable }"
  >
    <template
      v-if="
        item.props?.showHelp &&
        item.props?.helpDisplayMode === 'icon' &&
        item.props?.helpText &&
        !shouldHideLabel
      "
      #label
    >
      <span class="inline-flex items-center">
        {{ item.label }}
        <ElTooltip
          :content="item.props.helpText"
          placement="top"
          :show-after="200"
        >
          <CircleHelp
            class="ml-1 cursor-help text-[var(--el-text-color-placeholder)]"
            :size="14"
          />
        </ElTooltip>
      </span>
    </template>
    <span
      v-if="isAutoRowsDriverColumn"
      class="block truncate text-[var(--el-text-color-regular)]"
      :title="autoRowsDriverDisplayLabel"
    >
      {{ autoRowsDriverDisplayLabel || '-' }}
    </span>
    <div
      v-else
      class="min-w-0"
      :class="{
        'w-full': !INTRINSIC_WIDTH_COMPONENT_TYPES.has(String(item.type || '')),
        'field-readonly-guard': useReadonlyPointerGuard,
      }"
    >
    <component
      :is="getComponentMap(item.type)"
      :model-value="
        item.type === 'transfer'
          ? parseListLikeValue(modelValue[item.field])
          : item.type === 'select' && item.props?.multiple
            ? normalizeSelectModelValue(modelValue[item.field], true)
            : item.type === 'code-editor' || item.type === 'zq-mark'
              ? modelValue[item.field] ?? ''
              : item.type === 'json-visual-editor'
                ? modelValue[item.field] ?? (item.props?.rootAsObject === false ? null : {})
                : (item.type === 'qrcode-generator' || item.type === 'barcode-generator') &&
                    item.props?.dataSource === 'static'
                  ? modelValue[item.field] || item.defaultValue
                  : modelValue[item.field]
      "
      @update:model-value="
        (val: any) => {
          if (isFieldReadonly) return;
          // 工作流等场景写入的 props.readonly：对无原生 readonly 的组件拦截写入
          if (
            effectiveProps.value?.readonly &&
            !NATIVE_READONLY_TYPES.has(item.type)
          ) {
            return;
          }
          // expandMultipleToRows 模式：拦截数组赋值，由 select-item 事件展开为多行
          if (
            item.type === 'form-selector' &&
            item.props?.expandMultipleToRows &&
            Array.isArray(val)
          ) {
            return;
          }
          if (item.type === 'transfer') {
            handleTransferChange(item.field, val);
            return;
          }
          let finalVal = val;
          if (item.type === 'input') {
            finalVal = transformInputValue(val, item.props, 'update');
          }
          if (item.type === 'select' && item.props?.multiple) {
            finalVal = normalizeSelectModelValue(val, true);
          }
          modelValue[item.field] = finalVal;
          if (item.type === 'select') {
            handleSelectChange(item.field, finalVal);
          }
        }
      "
      @blur="item.type === 'input' ? handleInputBlur(item) : undefined"
      v-bind="getComponentBindProps(item.type, effectiveProps)"
      :options="
        ['cascader'].includes(item.type)
          ? effectiveOptions
          : item.type === 'table-selector'
            ? item.options
            : undefined
      "
      :props="item.type === 'cascader' && cascaderElProps ? cascaderElProps : undefined"
      :data="
        item.type === 'transfer'
          ? transferData
          : item.type === 'tree-select'
            ? effectiveOptions
            : undefined
      "
      :lazy="item.type === 'tree-select' && isTreeSelectLazy ? true : undefined"
      :load="item.type === 'tree-select' && isTreeSelectLazy ? treeSelectLoadFn : undefined"
      :node-key="item.type === 'tree-select' ? 'value' : undefined"
      :loading="isLoadingOptions || isPreloadingLabels"
      :filterable="item.type === 'select' ? ((hasSearchParam || hasFormDataSearch) ? true : effectiveProps?.filterable) : effectiveProps?.filterable"
      :remote="item.type === 'select' && (hasSearchParam || hasFormDataSearch) ? true : undefined"
      :remote-method="item.type === 'select' ? (hasSearchParam ? handleRemoteSearch : (hasFormDataSearch ? handleFormDataRemoteSearch : undefined)) : undefined"
      :is-edit="item.type === 'code-generator' ? isEdit : undefined"
      :preview-mode="item.type === 'code-generator' ? isCodeGeneratorPreviewMode : undefined"
      :disabled="fieldControlDisabled"
      :readonly="fieldControlReadonly"
      :style="getComponentWidthStyle(item)"
      :ai-ocr-config="
        item.type === 'ai-image-ocr' ? item.aiOcrConfig : undefined
      "
      :form-data="
        [
          'ai-image-ocr',
          'formula-input',
          'linked-field',
          'qrcode-generator',
          'barcode-generator',
          'dept-selector',
          'user-selector',
          'code-generator',
        ].includes(item.type)
          ? modelValue
          : undefined
      "
      :form-code="
        [
          'file-selector',
          'image-selector',
          'signature-pad',
          'ai-image-ocr',
          'code-generator',
        ].includes(item.type)
          ? formCode
          : item.type === 'table-selector'
            ? item.dataSource?.formCode
            : item.type === 'form-selector'
              ? item.formSelectorConfig?.formCode
              : undefined
      "
      :record-pk="
        [
          'file-selector',
          'image-selector',
          'signature-pad',
          'ai-image-ocr',
        ].includes(item.type)
          ? editId
          : undefined
      "
      :vcard-info="
        item.type === 'qrcode-generator' ? item.props?.vcardInfo : undefined
      "
      :wifi-info="
        item.type === 'qrcode-generator' ? item.props?.wifiInfo : undefined
      "
      :formula="item.type === 'formula-input' ? item.props?.formula : undefined"
      :source-field="
        item.type === 'linked-field' ? item.props?.sourceField : undefined
      "
      :display-field="
        item.type === 'linked-field' ? item.props?.displayField : undefined
      "
      :auto-current-user="
        item.type === 'user-selector' ? item.props?.autoCurrentUser : undefined
      "
      :allowed-user-ids="
        item.type === 'user-selector' ? userSelectorAllowedUserIds : undefined
      "
      :auto-current-dept="
        item.type === 'dept-selector' ? item.props?.autoCurrentDept : undefined
      "
      :disabled-date="item.type === 'date' ? dateDisabledDate : undefined"
      :data-source-type="
        item.type === 'table-selector' ? item.dataSource?.type : undefined
      "
      :dict-code="
        item.type === 'table-selector' ? item.dataSource?.dictCode : undefined
      "
      :data-source-code="
        item.type === 'table-selector'
          ? item.dataSource?.dataSourceCode
          : undefined
      "
      :api-url="
        item.type === 'table-selector' ? item.dataSource?.apiUrl : undefined
      "
      :api-method="
        item.type === 'table-selector' ? item.dataSource?.apiMethod : undefined
      "
      :api-params="
        item.type === 'table-selector' ? item.dataSource?.apiParams : undefined
      "
      :data-source-execute-params="
        item.type === 'table-selector'
          ? tableSelectorDataSourceExecuteParams
          : undefined
      "
      :data-source-param-configs="
        item.type === 'table-selector'
          ? item.dataSource?.dataSourceParams
          : undefined
      "
      :form-model="tableSelectorFormModel"
      :data-source-blocked="
        item.type === 'table-selector' ? tableSelectorDataSourceBlocked : undefined
      "
      :view-id="
        item.type === 'form-selector'
          ? item.formSelectorConfig?.viewId
          : undefined
      "
      :field-code="item.type === 'code-generator' ? item.field : undefined"
      :label-field="
        item.type === 'table-selector'
          ? getFormDataLabelFields(item.dataSource)[0] ||
            resolveTableSelectorLabelField(item.dataSource)
          : item.type === 'form-selector'
            ? getSelectorLabelFields(item.formSelectorConfig)[0] ||
              item.formSelectorConfig?.labelField
            : undefined
      "
      :label-fields="
        item.type === 'table-selector'
          ? getFormDataLabelFields(item.dataSource)
          : item.type === 'form-selector'
            ? getSelectorLabelFields(item.formSelectorConfig)
            : undefined
      "
      :label-separator="
        item.type === 'table-selector'
          ? getFormDataLabelSeparator(item.dataSource)
          : item.type === 'form-selector'
            ? getSelectorLabelSeparator(item.formSelectorConfig)
            : undefined
      "
      :value-field="
        item.type === 'table-selector'
          ? resolveTableSelectorValueField(item.dataSource)
          : item.type === 'form-selector'
            ? item.formSelectorConfig?.valueField
            : undefined
      "
      :dialog-title="
        item.type === 'table-selector'
          ? item.tableSelectorConfig?.dialogTitle
          : item.type === 'form-selector'
            ? item.props?.dialogTitle
            : undefined
      "
      :dialog-width="
        item.type === 'table-selector'
          ? item.tableSelectorConfig?.dialogWidth
          : item.type === 'form-selector'
            ? item.props?.dialogWidth
            : undefined
      "
      :columns="
        item.type === 'table-selector'
          ? item.tableSelectorConfig?.columns
          : item.type === 'form-selector'
            ? item.formSelectorConfig?.columns
            : undefined
      "
      :search-fields="
        item.type === 'table-selector'
          ? item.tableSelectorConfig?.searchFields
          : item.type === 'form-selector'
            ? item.formSelectorConfig?.searchFields
            : undefined
      "
      :collapse-tags="
        item.type === 'table-selector'
          ? item.tableSelectorConfig?.collapseTags
          : undefined
      "
      :expand-multiple-to-rows="
        item.type === 'form-selector' && !!item.props?.expandMultipleToRows
      "
      :external-selected-values="
        item.type === 'form-selector' && item.props?.expandMultipleToRows && subTableRows
          ? getExternalSelectedValues(item.field)
          : undefined
      "
      :initial-filters="
        item.type === 'form-selector' ? formSelectorInitialFilters : undefined
      "
      :source-filter-params="
        item.type === 'form-selector' ? formSelectorSourceFilterParams : undefined
      "
      :source-filters-blocked="
        item.type === 'form-selector' ? formSelectorFiltersBlocked : undefined
      "
      :display-mode="
        item.type === 'form-selector' ? item.props?.displayMode : undefined
      "
      :grid-columns="
        item.type === 'form-selector' ? item.props?.gridColumns : undefined
      "
      :appearance-scheme="
        item.type === 'form-selector' ? item.props?.appearanceScheme : undefined
      "
      :card-title-field="
        item.type === 'form-selector' ? item.props?.cardTitleField : undefined
      "
      :card-fields="
        item.type === 'form-selector' ? item.props?.cardFields : undefined
      "
      :selectable-field="
        item.type === 'form-selector' ? item.props?.selectableField : undefined
      "
      :selectable-values="
        item.type === 'form-selector' ? item.props?.selectableValues : undefined
      "
      :empty-selectable="
        item.type === 'form-selector' ? item.props?.emptySelectable : undefined
      "
      :filters-ready="
        item.type === 'form-selector'
          ? formSelectorFiltersState.ready
          : undefined
      "
      :filters-hint="
        item.type === 'form-selector'
          ? formSelectorFiltersState.hint
          : undefined
      "
      :filter-params="
        item.type === 'table-selector'
          ? tableSelectorFilterState.params
          : undefined
      "
      :filters-blocked="
        item.type === 'table-selector' &&
        tableSelectorFilterState.hasFilters &&
        !tableSelectorFilterState.ready
      "
      class="w-full"
      @fill-fields="onComponentFillFields"
      @select-item="
        ['dept-selector', 'form-selector', 'post-selector', 'role-selector', 'table-selector', 'user-selector'].includes(item.type)
          ? handleSelectItem(item.field, $event)
          : undefined
      "
    >
      <!-- 前缀后缀 (input 类型使用 prepend/append) -->
      <template
        v-if="
          item.type === 'input' &&
          item.props?.showAddon &&
          item.props?.addonBefore
        "
        #prepend
      >
        {{ item.props.addonBefore }}
      </template>
      <template
        v-if="
          item.type === 'input' &&
          item.props?.showAddon &&
          item.props?.addonAfter
        "
        #append
      >
        {{ item.props.addonAfter }}
      </template>
      <!-- 前缀后缀 (input-number 类型使用 prefix/suffix) -->
      <template
        v-if="
          item.type === 'input-number' &&
          item.props?.showAddon &&
          item.props?.addonBefore
        "
        #prefix
      >
        {{ item.props.addonBefore }}
      </template>
      <template
        v-if="
          item.type === 'input-number' &&
          item.props?.showAddon &&
          item.props?.addonAfter
        "
        #suffix
      >
        {{ item.props.addonAfter }}
      </template>
      <!-- 特殊处理选项 -->
      <template v-if="['select', 'radio', 'checkbox'].includes(item.type)">
        <template v-if="item.type === 'select'">
          <ElOption
            v-for="opt in effectiveOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          >
            <div class="flex w-full items-center justify-between">
              <span>{{ opt.label }}</span>
              <span
                v-if="opt.desc"
                class="ml-2 text-xs text-[var(--el-text-color-secondary)]"
                >{{ opt.desc }}</span
              >
            </div>
          </ElOption>
        </template>

        <template v-else-if="item.type === 'radio'">
          <template v-if="item.props?.buttonStyle">
            <ElRadioButton
              v-for="opt in effectiveOptions"
              :key="opt.value"
              :value="opt.value"
            >
              {{ opt.label }}
            </ElRadioButton>
          </template>
          <template v-else>
            <ElRadio
              v-for="opt in effectiveOptions"
              :key="opt.value"
              :label="opt.value"
            >
              {{ opt.label }}
            </ElRadio>
          </template>
        </template>

        <template v-else-if="item.type === 'checkbox'">
          <ElCheckbox
            v-for="opt in effectiveOptions"
            :key="opt.value"
            :label="opt.value"
          >
            {{ opt.label }}
          </ElCheckbox>
        </template>
      </template>
    </component>
    </div>
    <div
      v-if="
        item.props?.showHelp &&
        item.props?.helpText &&
        (!item.props?.helpDisplayMode || item.props?.helpDisplayMode === 'text')
      "
      class="mt-1 text-xs leading-normal text-[var(--el-text-color-placeholder)]"
    >
      {{ item.props.helpText }}
    </div>
  </ElFormItem>

  <!-- 子表图片预览 -->
  <Teleport to="body">
    <ElImageViewer
      v-if="showSubTableImageViewer"
      :url-list="subTablePreviewImages"
      :z-index="IMAGE_PREVIEW_Z_INDEX"
      @close="showSubTableImageViewer = false"
    />
  </Teleport>

  <!-- 表单按钮：生成单据 -->
  <GenerateDocumentDialog
    v-if="item.type === 'button' || item.type === 'button-dropdown'"
    v-model="showGenerateDocumentDialog"
    :form-code="formCode || ''"
    :form-data-id="editId || ''"
    :template-ids="generateDocumentTemplateIds"
    :auto-refresh="generateDocumentAutoRefresh"
  />
</template>

<style scoped>
.form-button-dropdown--block {
  width: 100%;
}

.form-button-dropdown--block .form-button-dropdown__dropdown {
  display: block;
  width: 100%;
}

.form-button-dropdown--block :deep(.el-tooltip__trigger) {
  display: block;
  width: 100%;
}

.form-button-dropdown--block .form-button-dropdown__trigger {
  width: 100%;
}

/* 无原生 readonly 的组件：只读态拦截交互，保持正常（非灰）观感 */
.field-readonly-guard {
  cursor: default;
}

.field-readonly-guard :deep(*) {
  pointer-events: none !important;
}

.sub-table-card-grid,
.sub-table-card-fields-grid {
  align-items: start;
}

@media (max-width: 768px) {
  .sub-table-card-grid,
  .sub-table-card-fields-grid {
    grid-template-columns: 1fr !important;
  }
}
</style>
