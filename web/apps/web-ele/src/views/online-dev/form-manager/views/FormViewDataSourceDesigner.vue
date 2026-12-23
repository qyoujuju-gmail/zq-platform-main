<script lang="ts" setup>
import { ZqCollapsePanel, ZqTabs, type ZqTabItem } from '@zq/ui';
import type {
  FormViewDataSourceConfig,
  FormViewDataSourceFieldCatalogItem,
  FormViewDataSourceQueryField,
} from './types';
import type { ListColumnLeaf } from '../types/list-column';
import { isListColumnGroup } from '../types/list-column';
import type { ViewFormSettings } from '../utils/view-form-settings';

import { computed, onMounted, ref, watch } from 'vue';

import { RefreshCw } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElSwitch,
  ElTag,
} from 'element-plus';

import {
  executeDataSourceGetApi,
  executeDataSourcePostApi,
  getAllDataSourceApi,
  getDataSourceByCodeApi,
  type DataSourceSimple,
  type ParamDefinition,
} from '#/api/core/data-source';


import { useAppContextStore } from '#/store/app-context';
import { flattenListColumns } from '#/utils/list-column-tree';
import { extractFieldCatalogFromExecuteResult } from '#/views/online-dev/form-render/utils/data-source-view-loader';
import { normalizeListButtonHooks } from '../types/list-button-hook';
import {
  applyViewFormSettingsToListSettings,
  extractViewFormSettingsFromListConfig,
} from '../utils/view-form-settings';
import {
  createDataSourceListColumn,
  createDataSourceQueryField,
  createDefaultDataSourceButtons,
  createDefaultDataSourceCardFields,
  createDefaultDataSourceCardSettings,
  createDefaultDataSourceSplitSettings,
  createDefaultDataSourceTableSettings,
  createDefaultDataSourceTreeSettings,
  createDefaultDataSourceViewConfig,
  normalizeDataSourceViewConfig,
  type FormViewDataSourceStaticParam,
} from '../utils/data-source-view-config';

import ListButtonHooksPanel from '../modules/ListButtonHooksPanel.vue';
import SharedCardBlocksDesigner from '../modules/card-blocks/SharedCardBlocksDesigner.vue';
import ListFieldDisplayPropsPanel from '../modules/ListFieldDisplayPropsPanel.vue';
import ListColumnsConfigPanel from '../modules/ListColumnsConfigPanel.vue';
import ListDisplaySettingsPanel from '../modules/ListDisplaySettingsPanel.vue';
import ListQueryFieldsConfigPanel from '../modules/ListQueryFieldsConfigPanel.vue';
import ViewFormSettingsPanel from '../modules/ViewFormSettingsPanel.vue';
import {
  buildLegacyFixedCardFields,
  hasAssignedCardBlockContent,
  hasLegacyFixedCardContent,
  hasValidCardBlocks,
  normalizeListCardBlocks,
} from '../utils/card-blocks';
import {
  isUserSelectorComponent,
  kanbanFieldPropsToListColumnPatch,
  listColumnToKanbanFieldProps,
} from '../utils/list-column-field-props';

const props = withDefaults(
  defineProps<{
    embedded?: boolean;
    modelValue?: FormViewDataSourceConfig | Record<string, any>;
  }>(),
  {
    embedded: false,
    modelValue: () => createDefaultDataSourceViewConfig(),
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: FormViewDataSourceConfig];
}>();

const appContextStore = useAppContextStore();
const activeLeftTab = ref('datasource');
const activeFieldTab = ref('query');
const loadingSources = ref(false);
const loadingFields = ref(false);
const loadingParamDetail = ref(false);
const dataSourceOptions = ref<DataSourceSimple[]>([]);
const probeDialogVisible = ref(false);
const probeForm = ref<Record<string, string>>({});
const probeSamples = ref<Record<string, string>>({});
/** 打开探测弹窗前是否展示成功 toast（手动刷新为 true） */
const probeShowToast = ref(true);

const leftTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'datasource',
    label: $t('form-manager.views.dataSourceDesigner.datasourceTab'),
  },
  {
    key: 'properties',
    label: $t('form-manager.listDesign.propertyTab'),
  },
]);

const fieldTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'query',
    label: $t('form-manager.listDesign.queryTab'),
  },
  {
    key: 'columns',
    label: $t('form-manager.listDesign.listTab'),
  },
]);

const config = computed<FormViewDataSourceConfig>({
  get: () => {
    const raw = props.modelValue as FormViewDataSourceConfig | Record<string, any>;
    if (!raw || typeof raw !== 'object') {
      return createDefaultDataSourceViewConfig();
    }
    // 仅补齐缺失字段，避免在 computed get 中调用完整 normalize（防副作用/循环）
    if (!Array.isArray(raw.fieldCatalog)) raw.fieldCatalog = [];
    if (!Array.isArray(raw.selectedQueryFields)) raw.selectedQueryFields = [];
    if (!Array.isArray(raw.selectedListFields)) raw.selectedListFields = [];
    if (!Array.isArray(raw.queryFields)) raw.queryFields = [];
    if (!Array.isArray(raw.columns)) raw.columns = [];
    if (!Array.isArray(raw.sidebarFilterFields)) raw.sidebarFilterFields = [];
    if (!Array.isArray(raw.staticParams)) raw.staticParams = [];
    if (!Array.isArray(raw.buttonHooks)) raw.buttonHooks = [];
    if (!Array.isArray(raw.customButtons)) raw.customButtons = [];
    if (!raw.filterParamMapping || typeof raw.filterParamMapping !== 'object') {
      raw.filterParamMapping = {};
    }
    if (!raw.listType) raw.listType = 'table';
    if (!raw.executeMethod) raw.executeMethod = 'get';
    if (raw.dataSourceCode == null) raw.dataSourceCode = '';
    if (!raw.table || typeof raw.table !== 'object') {
      raw.table = createDefaultDataSourceTableSettings();
    }
    if (!raw.split || typeof raw.split !== 'object') {
      raw.split = createDefaultDataSourceSplitSettings();
    }
    if (!raw.card || typeof raw.card !== 'object') {
      raw.card = createDefaultDataSourceCardSettings();
    }
    if (!raw.cardFields || typeof raw.cardFields !== 'object') {
      raw.cardFields = createDefaultDataSourceCardFields();
    }
    const needsCardMigrate =
      !hasValidCardBlocks(raw) ||
      (!hasAssignedCardBlockContent(
        Array.isArray(raw.cardBlocks) ? raw.cardBlocks : [],
        '',
      ) &&
        hasLegacyFixedCardContent(raw.cardFields));
    if (needsCardMigrate) {
      const normalizedCard = normalizeListCardBlocks(raw);
      raw.cardBlocks = normalizedCard.cardBlocks;
      raw.cardTitleField =
        normalizedCard.cardTitleField || raw.cardTitleField || '';
      raw.cardFields = normalizedCard.cardFields;
    } else if (typeof raw.cardTitleField !== 'string') {
      raw.cardTitleField = '';
    }
    if (!raw.buttons || typeof raw.buttons !== 'object') {
      raw.buttons = createDefaultDataSourceButtons();
    }
    if (!raw.tree || typeof raw.tree !== 'object') {
      raw.tree = createDefaultDataSourceTreeSettings();
    }
    if (!raw.containerType) raw.containerType = 'drawer';
    if (!raw.dialog || typeof raw.dialog !== 'object') {
      raw.dialog = createDefaultDataSourceViewConfig().dialog;
    }
    if (!raw.drawer || typeof raw.drawer !== 'object') {
      raw.drawer = createDefaultDataSourceViewConfig().drawer;
    }
    if (!raw.page || typeof raw.page !== 'object') {
      raw.page = createDefaultDataSourceViewConfig().page;
    }
    if (!raw.layout || typeof raw.layout !== 'object') {
      raw.layout = createDefaultDataSourceViewConfig().layout;
    }
    if (raw.showConfirmButton === undefined) raw.showConfirmButton = true;
    if (!raw.afterSaveAction) raw.afterSaveAction = 'close';
    return raw as FormViewDataSourceConfig;
  },
  set: (value) =>
    emit('update:modelValue', normalizeDataSourceViewConfig(value)),
});

function patchConfig(partial: Partial<FormViewDataSourceConfig>) {
  const raw = props.modelValue as Record<string, any> | undefined;
  const next = normalizeDataSourceViewConfig({
    ...(raw && typeof raw === 'object' ? raw : {}),
    ...partial,
  });
  if (raw && typeof raw === 'object') {
    Object.assign(raw, next);
    emit('update:modelValue', raw as FormViewDataSourceConfig);
    return;
  }
  emit('update:modelValue', next);
}

function patchButton(
  key: keyof FormViewDataSourceConfig['buttons'],
  value: boolean,
) {
  patchConfig({
    buttons: {
      ...config.value.buttons,
      [key]: value,
    },
  });
}

const pagedDataSources = computed(() =>
  dataSourceOptions.value.filter((item) => item.result_type === 'paged'),
);

const hasNonPagedSources = computed(
  () =>
    dataSourceOptions.value.length > 0 && pagedDataSources.value.length === 0,
);

const catalogOptions = computed(() => config.value.fieldCatalog || []);

const displaySettings = computed({
  get: () => ({
    listType: config.value.listType,
    split: config.value.split,
    table: config.value.table,
    card: config.value.card,
    tree: config.value.tree,
  }),
  set: (value) => {
    patchConfig({
      listType: value.listType,
      split: value.split,
      table: {
        ...config.value.table,
        ...value.table,
        defaultSort: value.table?.defaultSort ?? config.value.table.defaultSort,
        defaultFilters:
          value.table?.defaultFilters ?? config.value.table.defaultFilters,
        defaultFilterMode:
          value.table?.defaultFilterMode ?? config.value.table.defaultFilterMode,
        defaultFilterLogic:
          value.table?.defaultFilterLogic ??
          config.value.table.defaultFilterLogic,
        defaultFilterSql:
          value.table?.defaultFilterSql ?? config.value.table.defaultFilterSql,
      },
      card: value.card,
      tree: value.tree,
    });
  },
});

const viewFormSettings = computed({
  get: () => extractViewFormSettingsFromListConfig(config.value),
  set: (value: ViewFormSettings) => {
    const raw = props.modelValue as Record<string, any>;
    if (!raw || typeof raw !== 'object') return;
    applyViewFormSettingsToListSettings(raw, value);
    emit('update:modelValue', raw as FormViewDataSourceConfig);
  },
});

const queryFieldsModel = computed({
  get: () => config.value.queryFields || [],
  set: (val: FormViewDataSourceQueryField[]) => {
    const mapping: Record<string, string> = {};
    for (const item of val) {
      mapping[item.field] = item.paramName || item.field;
      item.paramName = item.paramName || item.field;
    }
    patchConfig({
      queryFields: val,
      selectedQueryFields: val.map((item) => item.field),
      filterParamMapping: mapping,
    });
  },
});

const columnsModel = computed({
  get: () => config.value.columns || [],
  set: (val) => {
    const leaves = flattenListColumns(val || []);
    patchConfig({
      columns: val,
      selectedListFields: leaves.map((c) => c.field).filter(Boolean),
    });
  },
});

const selectedQueryKeys = computed({
  get: () => config.value.selectedQueryFields || [],
  set: (selected: string[]) => syncQueryFields(selected),
});

const selectedListKeys = computed({
  get: () => config.value.selectedListFields || [],
  set: (selected: string[]) => syncListFields(selected),
});

function buildDataSourceCardFieldMeta() {
  const meta: Record<string, { label?: string; component?: string }> = {};
  for (const item of config.value.fieldCatalog || []) {
    if (item?.field) {
      meta[item.field] = {
        label: item.label,
        component: 'input',
      };
    }
  }
  for (const col of flattenListColumns(config.value.columns || [])) {
    if (col?.field && !isListColumnGroup(col as any)) {
      meta[col.field] = {
        label: col.label || meta[col.field]?.label,
        component:
          (col as any).component ||
          (col as any).originalComponent ||
          meta[col.field]?.component ||
          'input',
      };
    }
  }
  return meta;
}

const selectedCardFieldKey = ref<string | null>(null);

const selectedCardColumn = computed(() => {
  if (!selectedCardFieldKey.value) return null;
  return (
    leafColumnsForHooks.value.find(
      (c) => c.field === selectedCardFieldKey.value,
    ) || null
  );
});

const selectedCardFieldProps = computed(() => {
  const col = selectedCardColumn.value;
  if (!col) return {};
  return listColumnToKanbanFieldProps(col);
});

function onDataSourceCardSelectField(field: string | null) {
  selectedCardFieldKey.value = field;
}

function onDataSourceCardAssignField(payload: {
  field: { field: string; label: string; component?: string };
  slot: { slot: string };
}) {
  const key = payload.field.field;
  selectedCardFieldKey.value = key;
  const isUser = isUserSelectorComponent(payload.field.component);
  // 确保列存在，便于配置展示属性
  const exists = leafColumnsForHooks.value.some((c) => c.field === key);
  if (!exists) {
    const catalog = (config.value.fieldCatalog || []).find(
      (item) => item.field === key,
    );
    const newCol = catalog
      ? createDataSourceListColumn(catalog, {
          label: payload.field.label || catalog.label,
          component: payload.field.component || 'input',
          originalComponent: payload.field.component || 'input',
          isUserSelector: isUser,
          showAsAvatar: isUser ? true : undefined,
        })
      : ({
          field: key,
          label: payload.field.label || key,
          component: payload.field.component || 'input',
          originalComponent: payload.field.component || 'input',
          isUserSelector: isUser,
          showAsAvatar: isUser ? true : undefined,
        } as ListColumnLeaf);
    const nextColumns = [...(config.value.columns || []), newCol];
    patchConfig({
      columns: nextColumns,
      selectedListFields: [
        ...new Set([...(config.value.selectedListFields || []), key]),
      ],
    });
  } else if (payload.slot.slot === 'cover' && isUser) {
    const columns = (config.value.columns || []).map((node: any) => {
      if (node?.field === key) {
        return {
          ...node,
          showAsAvatar: true,
          isUserSelector: true,
          component: node.component || payload.field.component,
          originalComponent:
            node.originalComponent || payload.field.component || 'input',
        };
      }
      return node;
    });
    patchConfig({ columns });
  }
}

function updateSelectedCardColumnProps(propsValue: Record<string, any>) {
  const field = selectedCardFieldKey.value;
  if (!field) return;
  const patch = kanbanFieldPropsToListColumnPatch(propsValue);
  const columns = (config.value.columns || []).map((node: any) => {
    if (node?.field === field) {
      return { ...node, ...patch };
    }
    return node;
  });
  patchConfig({ columns });
}

const cardBlocksModel = computed({
  get: () => config.value.cardBlocks || [],
  set: (val) => {
    const cardFields = buildLegacyFixedCardFields(
      val,
      config.value.cardTitleField || '',
      buildDataSourceCardFieldMeta(),
    );
    patchConfig({ cardBlocks: val, cardFields });
  },
});

const cardTitleFieldModel = computed({
  get: () => config.value.cardTitleField || '',
  set: (val) => {
    const cardFields = buildLegacyFixedCardFields(
      config.value.cardBlocks || [],
      val || '',
      buildDataSourceCardFieldMeta(),
    );
    patchConfig({ cardTitleField: val || '', cardFields });
  },
});

const buttonHooksModel = computed({
  get: () => normalizeListButtonHooks(config.value.buttonHooks),
  set: (val) => patchConfig({ buttonHooks: val }),
});

const leafColumnsForHooks = computed(
  () => flattenListColumns(config.value.columns || []) as ListColumnLeaf[],
);

const cardAvailableFields = computed(() =>
  leafColumnsForHooks.value.map((c) => ({
    field: c.field,
    label: c.label || c.field,
    component: c.component || c.originalComponent,
  })),
);

const isCardListMode = computed(
  () =>
    config.value.listType === 'card' ||
    (config.value.listType === 'split' &&
      config.value.split.rightListType === 'card'),
);

const isTableListMode = computed(
  () =>
    config.value.listType === 'table' ||
    (config.value.listType === 'split' &&
      config.value.split.rightListType === 'table'),
);

async function loadDataSources() {
  loadingSources.value = true;
  try {
    dataSourceOptions.value =
      (await getAllDataSourceApi(appContextStore.currentApp?.id)) || [];
  } catch (error) {
    console.error(error);
    ElMessage.error(
      $t('form-manager.views.dataSourceDesigner.loadSourcesFailed'),
    );
  } finally {
    loadingSources.value = false;
  }
}

function isPresentParamValue(value: unknown): boolean {
  return value !== undefined && value !== null && String(value).trim() !== '';
}

function buildStaticParamsRecord(
  list?: FormViewDataSourceStaticParam[],
): Record<string, any> {
  const params: Record<string, any> = {};
  for (const item of list || config.value.staticParams || []) {
    if (!item?.name) continue;
    if (isPresentParamValue(item.value)) {
      params[item.name] = item.value;
      continue;
    }
    if (isPresentParamValue(item.default)) {
      params[item.name] = item.default;
    }
  }
  return params;
}

/** 从数据源参数定义同步到 staticParams（保留已填值） */
function syncStaticParamsFromDefs(paramDefs: ParamDefinition[]) {
  const existing = new Map(
    (config.value.staticParams || []).map((item) => [item.name, item]),
  );
  const next: FormViewDataSourceStaticParam[] = (paramDefs || [])
    .filter((def) => !!def?.name)
    .map((def) => {
      const prev = existing.get(def.name);
      const nextDefault =
        def.default !== undefined && def.default !== null
          ? def.default
          : prev?.default;
      const keepValue = prev && isPresentParamValue(prev.value);
      return {
        name: def.name,
        label: def.label || prev?.label,
        type: def.type || prev?.type,
        required: def.required ?? prev?.required ?? false,
        default: nextDefault,
        value: keepValue
          ? prev!.value
          : isPresentParamValue(nextDefault)
            ? nextDefault
            : '',
      };
    });
  patchConfig({ staticParams: next });
}

async function loadAndSyncDataSourceParams(code: string) {
  if (!code) {
    patchConfig({ staticParams: [] });
    return;
  }
  loadingParamDetail.value = true;
  try {
    const detail = await getDataSourceByCodeApi(code);
    if (String(config.value.dataSourceCode || '').trim() !== code) return;
    syncStaticParamsFromDefs(detail?.params || []);
  } catch (error) {
    console.error(error);
  } finally {
    loadingParamDetail.value = false;
  }
}

function updateStaticParamValue(name: string, value: unknown) {
  const next = (config.value.staticParams || []).map((item) =>
    item.name === name ? { ...item, value } : { ...item },
  );
  patchConfig({ staticParams: next });
}

function initProbeForm() {
  const form: Record<string, string> = {};
  for (const param of config.value.staticParams || []) {
    const name = param.name;
    if (!name) continue;
    const last = probeSamples.value[name];
    if (isPresentParamValue(last)) {
      form[name] = String(last);
      continue;
    }
    if (isPresentParamValue(param.value)) {
      form[name] = String(param.value);
      continue;
    }
    if (isPresentParamValue(param.default)) {
      form[name] = String(param.default);
      continue;
    }
    form[name] = '';
  }
  probeForm.value = form;
}

async function refreshFieldCatalog(
  showToast = true,
  codeOverride?: string,
  extraParams?: Record<string, any>,
) {
  const code = String(codeOverride ?? config.value.dataSourceCode ?? '').trim();
  if (!code) {
    patchConfig({ fieldCatalog: [] });
    return;
  }
  loadingFields.value = true;
  try {
    const method = config.value.executeMethod;
    const probeParams = {
      ...buildStaticParamsRecord(),
      ...(extraParams || {}),
      page: 1,
      pageSize: 1,
      page_size: 1,
      offset: 0,
      limit: 1,
    };
    const raw =
      method === 'post'
        ? await executeDataSourcePostApi(code, probeParams)
        : await executeDataSourceGetApi(code, probeParams);
    const catalog = extractFieldCatalogFromExecuteResult(raw);
    const merged = new Map<string, FormViewDataSourceFieldCatalogItem>();
    for (const item of config.value.fieldCatalog || []) {
      if (item.field) merged.set(item.field, item);
    }
    for (const item of catalog) {
      merged.set(item.field, item);
    }
    if (String(config.value.dataSourceCode || '').trim() !== code) {
      return;
    }
    patchConfig({ fieldCatalog: [...merged.values()] });
    if (showToast) {
      ElMessage.success(
        $t('form-manager.views.dataSourceDesigner.refreshFieldsSuccess', {
          count: catalog.length,
        }),
      );
    }
  } catch (error: any) {
    console.error(error);
    ElMessage.warning(
      error?.message ||
        $t('form-manager.views.dataSourceDesigner.refreshFieldsFailed'),
    );
  } finally {
    loadingFields.value = false;
  }
}

/** 手动刷新：有参数则弹窗（与弹层探测对齐） */
async function handleRefreshFieldsClick() {
  const code = String(config.value.dataSourceCode || '').trim();
  if (!code) return;
  await loadAndSyncDataSourceParams(code);
  if ((config.value.staticParams || []).length > 0) {
    probeShowToast.value = true;
    initProbeForm();
    probeDialogVisible.value = true;
    return;
  }
  await refreshFieldCatalog(true, code);
}

function handleProbeDialogConfirm() {
  const missing = (config.value.staticParams || []).filter((param) => {
    if (!param.required) return false;
    const val = probeForm.value[param.name];
    return !isPresentParamValue(val);
  });
  if (missing.length > 0) {
    ElMessage.warning(
      $t('form-manager.listDesign.cellPopoverProbeRequiredHint', [
        missing.map((p) => p.label || p.name).join(', '),
      ]),
    );
    return;
  }

  const params: Record<string, any> = {};
  const saved: Record<string, string> = {};
  const nextStatic = (config.value.staticParams || []).map((item) => {
    const raw = probeForm.value[item.name];
    const value = raw == null ? '' : String(raw).trim();
    saved[item.name] = value;
    if (value !== '') {
      params[item.name] = value;
    }
    return { ...item, value };
  });
  probeSamples.value = saved;
  patchConfig({ staticParams: nextStatic });
  probeDialogVisible.value = false;
  void refreshFieldCatalog(probeShowToast.value, undefined, params);
}

async function handleDataSourceChange(code: string | null | undefined) {
  const nextCode = String(code || '').trim();
  patchConfig({
    dataSourceCode: nextCode,
    selectedQueryFields: [],
    selectedListFields: [],
    queryFields: [],
    columns: [],
    sidebarFilterFields: [],
    filterParamMapping: {},
    fieldCatalog: [],
    staticParams: [],
  });
  probeSamples.value = {};
  probeDialogVisible.value = false;
  probeForm.value = {};
  if (nextCode) {
    await loadAndSyncDataSourceParams(nextCode);
    // 自动刷新不弹窗，仅用默认值/已填 staticParams
    void refreshFieldCatalog(false, nextCode);
  }
}

function syncQueryFields(selected: string[]) {
  const prevMap = new Map(
    (config.value.queryFields || []).map((item) => [item.field, item]),
  );
  const catalogMap = new Map(
    catalogOptions.value.map((item) => [item.field, item]),
  );
  const queryFields: FormViewDataSourceQueryField[] = selected.map((field) => {
    const prev = prevMap.get(field);
    if (prev) return prev;
    const catalog = catalogMap.get(field) || { field, label: field };
    const isSplit = config.value.listType === 'split';
    return createDataSourceQueryField(catalog, {
      filterPlacement: isSplit ? 'sidebar' : 'top',
      ...(isSplit
        ? {
            sidebarDisplayStyle: 'form',
          }
        : {}),
    });
  });
  const filterParamMapping: Record<string, string> = {};
  for (const item of queryFields) {
    filterParamMapping[item.field] = item.paramName || item.field;
  }
  patchConfig({
    selectedQueryFields: selected,
    queryFields,
    filterParamMapping,
  });
}

function syncListFields(selected: string[]) {
  const prevLeaves = flattenListColumns(config.value.columns || []);
  const prevMap = new Map(prevLeaves.map((item) => [item.field, item]));
  const catalogMap = new Map(
    catalogOptions.value.map((item) => [item.field, item]),
  );
  const columns = selected.map((field) => {
    const prev = prevMap.get(field);
    if (prev) return prev;
    const catalog = catalogMap.get(field) || { field, label: field };
    return createDataSourceListColumn(catalog);
  });
  patchConfig({
    selectedListFields: selected,
    columns,
  });
}

watch(
  () => config.value.dataSourceCode,
  async (code, prev) => {
    if (
      code &&
      code !== prev &&
      catalogOptions.value.length === 0 &&
      !loadingFields.value
    ) {
      await loadAndSyncDataSourceParams(code);
      void refreshFieldCatalog(false, code);
    }
  },
);

onMounted(async () => {
  void loadDataSources();
  const code = String(config.value.dataSourceCode || '').trim();
  if (!code) return;
  await loadAndSyncDataSourceParams(code);
  if (catalogOptions.value.length === 0) {
    void refreshFieldCatalog(false);
  }
});
</script>

<template>
  <div class="dark:bg-background-deep flex h-full min-h-0 w-full overflow-hidden">
    <div
      class="bg-card flex h-[calc(100%-12px)] min-h-0 w-[320px] shrink-0 flex-col rounded-[8px]"
      :class="{ 'ml-4': !embedded }"
    >
      <div class="px-3 py-4 pb-0">
        <ZqTabs v-model="activeLeftTab" :items="leftTabItems" />
      </div>
      <div class="min-h-0 flex-1 overflow-hidden">
        <ElScrollbar class="h-full">
        <!-- 数据源 -->
        <div v-show="activeLeftTab === 'datasource'" class="space-y-4 p-3">
          <ElForm label-position="top" size="small">
            <ElFormItem
              :label="$t('form-manager.views.dataSourceDesigner.dataSource')"
              required
            >
              <ElSelect
                :model-value="config.dataSourceCode || undefined"
                filterable
                clearable
                class="w-full"
                :loading="loadingSources"
                :placeholder="
                  $t('form-manager.views.dataSourceDesigner.selectDataSource')
                "
                @change="handleDataSourceChange"
              >
                <ElOption
                  v-for="item in pagedDataSources"
                  :key="item.code"
                  :label="`${item.name} (${item.code})`"
                  :value="item.code"
                />
              </ElSelect>
              <div
                v-if="!loadingSources && hasNonPagedSources"
                class="text-muted-foreground mt-1 text-xs leading-snug"
              >
                {{
                  $t('form-manager.views.dataSourceDesigner.noPagedSourceTip')
                }}
              </div>
            </ElFormItem>

            <ElFormItem
              :label="$t('form-manager.views.dataSourceDesigner.executeMethod')"
            >
              <ElSelect
                :model-value="config.executeMethod"
                class="w-full"
                @update:model-value="
                  patchConfig({
                    executeMethod: $event === 'post' ? 'post' : 'get',
                  })
                "
              >
                <ElOption label="GET" value="get" />
                <ElOption label="POST" value="post" />
              </ElSelect>
            </ElFormItem>

            <div class="flex items-center gap-2">
              <ElButton
                size="small"
                :icon="RefreshCw"
                :loading="loadingFields || loadingParamDetail"
                :disabled="!config.dataSourceCode"
                @click="handleRefreshFieldsClick"
              >
                {{ $t('form-manager.views.dataSourceDesigner.refreshFields') }}
              </ElButton>
              <ElTag v-if="catalogOptions.length" size="small" type="info">
                {{
                  $t('form-manager.views.dataSourceDesigner.fieldCount', {
                    count: catalogOptions.length,
                  })
                }}
              </ElTag>
            </div>

            <div
              v-if="config.dataSourceCode && (config.staticParams || []).length"
              class="space-y-1.5 pt-2"
            >
              <div class="text-xs font-medium">
                {{
                  $t('form-manager.views.dataSourceDesigner.paramConfig')
                }}
              </div>
              <div
                v-for="param in config.staticParams"
                :key="param.name"
                class="flex flex-nowrap items-center gap-2 rounded border border-[var(--el-border-color-lighter)] px-2 py-1.5"
              >
                <span
                  class="min-w-0 max-w-[140px] shrink-0 truncate text-xs font-medium"
                  :title="
                    param.label && param.label !== param.name
                      ? `${param.name} (${param.label})`
                      : param.name
                  "
                >
                  {{ param.name }}
                  <span
                    v-if="param.label && param.label !== param.name"
                    class="text-muted-foreground"
                    >({{ param.label }})</span
                  >
                  <span
                    v-if="param.required"
                    class="text-[var(--el-color-danger)]"
                    >*</span
                  >
                </span>
                <ElTag size="small" type="info" class="shrink-0">{{
                  param.type || 'string'
                }}</ElTag>
                <ElInput
                  :model-value="
                    param.value === undefined || param.value === null
                      ? ''
                      : String(param.value)
                  "
                  size="small"
                  clearable
                  class="min-w-[120px] flex-1"
                  :placeholder="
                    param.default !== undefined && param.default !== null
                      ? String(param.default)
                      : param.name
                  "
                  @update:model-value="
                    (v: any) => updateStaticParamValue(param.name, v)
                  "
                />
              </div>
            </div>
          </ElForm>

          <template v-if="config.dataSourceCode">
            <div class="border-border border-t pt-2">
              <ZqTabs
                v-model="activeFieldTab"
                :items="fieldTabItems"
                class="px-0"
              />

              <div v-show="activeFieldTab === 'query'" class="space-y-2 pt-2">
                <div class="text-muted-foreground text-xs">
                  {{
                    $t('form-manager.views.dataSourceDesigner.selectQueryFields')
                  }}
                </div>
                <div
                  v-if="catalogOptions.length === 0"
                  class="text-muted-foreground text-xs"
                >
                  {{
                    $t('form-manager.views.dataSourceDesigner.refreshFieldsHint')
                  }}
                </div>
                <ElCheckboxGroup
                  v-else
                  v-model="selectedQueryKeys"
                  class="flex flex-col gap-2"
                >
                  <ElCheckbox
                    v-for="item in catalogOptions"
                    :key="`query-${item.field}`"
                    :label="item.field"
                    class="!mr-0"
                  >
                    <span class="text-sm">{{ item.label }}</span>
                    <span class="text-muted-foreground ml-1 text-xs">{{
                      item.field
                    }}</span>
                  </ElCheckbox>
                </ElCheckboxGroup>
              </div>

              <div v-show="activeFieldTab === 'columns'" class="space-y-2 pt-2">
                <div class="text-muted-foreground text-xs">
                  {{
                    $t('form-manager.views.dataSourceDesigner.selectListFields')
                  }}
                </div>
                <div
                  v-if="catalogOptions.length === 0"
                  class="text-muted-foreground text-xs"
                >
                  {{
                    $t('form-manager.views.dataSourceDesigner.refreshFieldsHint')
                  }}
                </div>
                <ElCheckboxGroup
                  v-else
                  v-model="selectedListKeys"
                  class="flex flex-col gap-2"
                >
                  <ElCheckbox
                    v-for="item in catalogOptions"
                    :key="`list-${item.field}`"
                    :label="item.field"
                    class="!mr-0"
                  >
                    <span class="text-sm">{{ item.label }}</span>
                    <span class="text-muted-foreground ml-1 text-xs">{{
                      item.field
                    }}</span>
                  </ElCheckbox>
                </ElCheckboxGroup>
              </div>
            </div>
          </template>
          <div
            v-else
            class="text-muted-foreground border-border border-t pt-4 text-xs"
          >
            {{ $t('form-manager.views.dataSourceDesigner.selectDataSourceTip') }}
          </div>
        </div>

        <!-- 列表属性 -->
        <div v-show="activeLeftTab === 'properties'" class="flex flex-col gap-3 p-3">
          <ListDisplaySettingsPanel
            v-model="displaySettings"
            :tree-field-options="catalogOptions"
          />

          <ViewFormSettingsPanel
            v-model="viewFormSettings"
            :available-fields="catalogOptions"
          />

          <ZqCollapsePanel
            :title="$t('form-manager.listDesign.buttonDisplay')"
            :default-expanded="false"
          >
            <div class="text-muted-foreground mb-2 text-xs">
              {{ $t('form-manager.listDesign.toolbarButtons') }}
            </div>
            <div class="flex flex-col gap-2">
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.addBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showAdd"
                  size="small"
                  @update:model-value="patchButton('showAdd', !!$event)"
                />
              </div>
              <ListButtonHooksPanel
                v-if="config.buttons.showAdd"
                v-model="buttonHooksModel"
                button="add"
                :columns="leafColumnsForHooks"
                :query-fields="queryFieldsModel"
              />
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.batchDeleteBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showBatchDelete"
                  size="small"
                  @update:model-value="patchButton('showBatchDelete', !!$event)"
                />
              </div>
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.exportBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showExport"
                  size="small"
                  @update:model-value="patchButton('showExport', !!$event)"
                />
              </div>
              <ListButtonHooksPanel
                v-if="config.buttons.showExport"
                v-model="buttonHooksModel"
                button="export"
                :columns="leafColumnsForHooks"
                :query-fields="queryFieldsModel"
              />
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.importBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showImport"
                  size="small"
                  @update:model-value="patchButton('showImport', !!$event)"
                />
              </div>
              <ListButtonHooksPanel
                v-if="config.buttons.showImport"
                v-model="buttonHooksModel"
                button="import"
                :columns="leafColumnsForHooks"
                :query-fields="queryFieldsModel"
              />
            </div>
            <div class="text-muted-foreground mb-2 mt-3 text-xs">
              {{ $t('form-manager.listDesign.rowActionButtons') }}
            </div>
            <div class="flex flex-col gap-2">
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.viewBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showView"
                  size="small"
                  @update:model-value="patchButton('showView', !!$event)"
                />
              </div>
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.editBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showEdit"
                  size="small"
                  @update:model-value="patchButton('showEdit', !!$event)"
                />
              </div>
              <div class="flex items-center justify-between">
                <span class="text-xs">{{
                  $t('form-manager.listDesign.deleteBtn')
                }}</span>
                <ElSwitch
                  :model-value="config.buttons.showDelete"
                  size="small"
                  @update:model-value="patchButton('showDelete', !!$event)"
                />
              </div>
            </div>
          </ZqCollapsePanel>
        </div>
        </ElScrollbar>
      </div>
    </div>

    <!-- 右侧配置 -->
    <main class="flex min-h-0 min-w-0 flex-1 flex-col gap-3 overflow-auto mx-3">
      <div
        v-if="!config.dataSourceCode"
        class="text-muted-foreground flex flex-1 items-center justify-center text-sm"
      >
        {{ $t('form-manager.views.dataSourceDesigner.emptyRightTip') }}
      </div>
      <template v-else>
        <ListQueryFieldsConfigPanel
          v-model:query-fields="queryFieldsModel"
          editable-component
          show-param-name
          :split-mode="config.listType === 'split'"
          :show-right-search="config.split.showRightSearch"
        />
        <ListColumnsConfigPanel
          v-if="isTableListMode"
          v-model:columns="columnsModel"
          mode="dataSource"
          :available-fields="catalogOptions"
        />
        <div
          v-if="isCardListMode"
          class="bg-card min-h-[350px] rounded-lg shadow-sm"
        >
          <div class="border-border border-b px-4 py-3">
            <h3 class="font-medium">
              {{ $t('form-manager.listDesign.cardFieldsConfig') }}
            </h3>
          </div>
          <div class="p-4">
            <SharedCardBlocksDesigner
              v-model:card-blocks="cardBlocksModel"
              v-model:title-field="cardTitleFieldModel"
              :available-fields="cardAvailableFields"
              preview-class="w-full xl:w-[420px]"
              @select-field="onDataSourceCardSelectField"
              @assign-field="onDataSourceCardAssignField"
            >
              <template #side>
                <div v-if="selectedCardColumn" class="mb-4">
                  <div
                    class="text-muted-foreground mb-2 flex items-center justify-between text-xs"
                  >
                    <span>{{ $t('form-manager.listDesign.fieldProperties') }}</span>
                    <span class="text-primary">
                      {{ selectedCardColumn.label }} ({{ selectedCardColumn.field }})
                    </span>
                  </div>
                  <ListFieldDisplayPropsPanel
                    :field-meta="{
                      ...selectedCardColumn,
                      component:
                        selectedCardColumn.component ||
                        selectedCardColumn.originalComponent,
                    }"
                    :field-props="selectedCardFieldProps"
                    @update:field-props="updateSelectedCardColumnProps"
                  />
                </div>
                <div
                  v-else
                  class="text-muted-foreground mb-4 rounded-lg border border-dashed px-3 py-4 text-center text-xs"
                >
                  {{ $t('form-manager.listDesign.selectCardFieldTip') }}
                </div>
              </template>
            </SharedCardBlocksDesigner>
          </div>
        </div>
      </template>
    </main>

    <ElDialog
      v-model="probeDialogVisible"
      :title="$t('form-manager.listDesign.cellPopoverProbeDialogTitle')"
      width="480px"
      append-to-body
      destroy-on-close
      :close-on-click-modal="false"
    >
      <p class="text-muted-foreground mb-3 text-xs">
        {{ $t('form-manager.listDesign.cellPopoverProbeDialogHint') }}
      </p>
      <ElForm label-width="120px" @submit.prevent>
        <ElFormItem
          v-for="param in config.staticParams || []"
          :key="param.name"
          :required="param.required"
        >
          <template #label>
            <span :title="param.name">{{ param.label || param.name }}</span>
          </template>
          <ElInput
            v-model="probeForm[param.name]"
            clearable
            :placeholder="param.label || param.name"
          />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="probeDialogVisible = false">
          {{ $t('common.cancel') }}
        </ElButton>
        <ElButton
          type="primary"
          :loading="loadingFields"
          @click="handleProbeDialogConfirm"
        >
          {{ $t('form-manager.listDesign.cellPopoverProbeDialogConfirm') }}
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>
