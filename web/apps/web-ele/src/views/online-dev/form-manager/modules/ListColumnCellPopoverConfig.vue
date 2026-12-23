<script lang="ts" setup>
/**
 * 列表列「单元格数据源 Popover」配置面板
 */
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTag,
} from 'element-plus';

import type { DataSourceParamConfig } from '#/components/form-design/store/formDesignStore';
import { extractFieldsFromSqlSelect } from '#/components/form-design/utils/table-selector-field-probe';
import {
  executeDataSourceGetApi,
  getAllDataSourceApi,
  getDataSourceByCodeApi,
  type DataSourceSimple,
  type ParamDefinition,
  type ResultType,
} from '#/api/core/data-source';
import { useAppContextStore } from '#/store/app-context';

import type { ListCellPopoverConfig } from '../types/list-column';
import {
  createDefaultListCellPopoverConfig,
  normalizeListCellPopoverConfig,
} from '../types/list-column';
import {
  parsePopoverExecuteResult,
  type PopoverFieldOption,
} from '../utils/list-cell-popover';

/** 模块级缓存，避免每个列配置面板重复请求 */
const dataSourceCache = new Map<string, DataSourceSimple[]>();
const dataSourceLoading = new Map<string, Promise<DataSourceSimple[]>>();

async function loadAllDataSourcesCached(
  applicationId?: string,
): Promise<DataSourceSimple[]> {
  const key = applicationId || '__all__';
  const cached = dataSourceCache.get(key);
  if (cached) return cached;
  const pending = dataSourceLoading.get(key);
  if (pending) return pending;

  const task = getAllDataSourceApi(applicationId)
    .then((list) => {
      const result = list || [];
      dataSourceCache.set(key, result);
      return result;
    })
    .catch((error) => {
      console.error(error);
      return [] as DataSourceSimple[];
    })
    .finally(() => {
      dataSourceLoading.delete(key);
    });

  dataSourceLoading.set(key, task);
  return task;
}

const model = defineModel<ListCellPopoverConfig | undefined>('modelValue');

const props = withDefaults(
  defineProps<{
    availableFields?: Array<{ field: string; label: string }>;
  }>(),
  {
    availableFields: () => [],
  },
);

const appContextStore = useAppContextStore();
const dataSourceOptions = ref<DataSourceSimple[]>([]);
const loadingSources = ref(false);
const loadingDetail = ref(false);
const probingFields = ref(false);
const probedFieldOptions = ref<PopoverFieldOption[]>([]);
const sourcesLoaded = ref(false);
const currentResultType = ref<ResultType | ''>('');
const currentFieldMapping = ref<Record<string, string>>({});
/** 数据源 SQL，空结果时用于推断字段 */
const currentSqlContent = ref('');
/** 最近一次拉取的数据源参数默认值（以接口为准，避免配置缓存过期） */
const latestParamDefaults = ref<Record<string, any>>({});
/** 上次探测参数（再次打开弹窗时回填） */
const probeSamples = ref<Record<string, string>>({});
const probeDialogVisible = ref(false);
const probeForm = ref<Record<string, string>>({});

const probeDialogParams = computed(
  () => config.value.dataSourceParams || [],
);

const RESULT_TYPE_LABEL_KEYS: Record<string, string> = {
  list: 'data-source.resultTypeList',
  paged: 'data-source.resultTypePaged',
  tree: 'data-source.resultTypeTree',
  object: 'data-source.resultTypeSingleObject',
  value: 'data-source.resultTypeSingleValue',
  'chart-table': 'data-source.resultTypeScrollTable',
  'chart-axis': 'data-source.resultTypeAxisChart',
  'chart-pie': 'data-source.resultTypePieChart',
  'chart-gauge': 'data-source.resultTypeGauge',
  'chart-radar': 'data-source.resultTypeRadarChart',
  'chart-scatter': 'data-source.resultTypeScatterChart',
  'chart-heatmap': 'data-source.resultTypeHeatmap',
};

const currentResultTypeLabel = computed(() => {
  const type = currentResultType.value;
  if (!type) return '';
  const key = RESULT_TYPE_LABEL_KEYS[type];
  return key ? $t(key) : type;
});

const supportsDisplayFields = computed(() => {
  const type = currentResultType.value;
  return type !== 'value' && !isUnsupportedChartType.value;
});

const isUnsupportedChartType = computed(() => {
  const type = currentResultType.value;
  return !!type && type.startsWith('chart-') && type !== 'chart-table';
});

const displayFieldsTip = computed(() => {
  switch (currentResultType.value) {
    case 'paged':
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTipPaged');
    case 'chart-table':
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTipScrollTable');
    case 'object':
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTipObject');
    case 'list':
    case 'tree':
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTipList');
    case 'value':
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTipValue');
    default:
      return $t('form-manager.listDesign.cellPopoverDisplayFieldsTip');
  }
});

const config = computed({
  get: () => normalizeListCellPopoverConfig(model.value),
  set: (value: ListCellPopoverConfig) => {
    model.value = normalizeListCellPopoverConfig(value);
  },
});

function patchConfig(partial: Partial<ListCellPopoverConfig>) {
  ensureConfig();
  config.value = {
    ...config.value,
    ...partial,
  };
}

function ensureConfig() {
  if (!model.value) {
    model.value = createDefaultListCellPopoverConfig();
  }
}

function updateParam(
  name: string,
  partial: Partial<DataSourceParamConfig>,
) {
  const nextParams = (config.value.dataSourceParams || []).map((param) =>
    param.name === name ? { ...param, ...partial } : { ...param },
  );
  patchConfig({ dataSourceParams: nextParams });
}

async function loadDataSources() {
  if (sourcesLoaded.value && dataSourceOptions.value.length > 0) return;
  loadingSources.value = true;
  try {
    dataSourceOptions.value = await loadAllDataSourcesCached(
      appContextStore.currentApp?.id,
    );
    sourcesLoaded.value = true;
  } finally {
    loadingSources.value = false;
  }
}

function initDataSourceParams(paramDefs: ParamDefinition[]) {
  const defaults: Record<string, any> = {};
  for (const def of paramDefs) {
    if (!def?.name) continue;
    if (def.default !== undefined && def.default !== null && def.default !== '') {
      defaults[def.name] = def.default;
    }
  }
  latestParamDefaults.value = defaults;

  const existing = config.value.dataSourceParams || [];
  const existingMap = new Map(existing.map((p) => [p.name, p]));
  const nextParams: DataSourceParamConfig[] = paramDefs.map((def) => {
    const prev = existingMap.get(def.name);
    const nextDefault =
      def.default !== undefined && def.default !== null
        ? def.default
        : prev?.default;
    if (prev) {
      const keepFixed =
        prev.valueSource === 'fixed' &&
        prev.fixedValue !== undefined &&
        prev.fixedValue !== null &&
        String(prev.fixedValue) !== '';
      return {
        ...prev,
        label: def.label || prev.label,
        type: (def.type as DataSourceParamConfig['type']) || prev.type,
        required: def.required ?? prev.required,
        default: nextDefault,
        valueSource:
          prev.valueSource === 'field' || prev.valueSource === 'fixed'
            ? prev.valueSource
            : 'fixed',
        // 固定值为空时，用数据源默认值回填，便于探测弹窗带出
        fixedValue:
          prev.valueSource === 'field'
            ? prev.fixedValue
            : keepFixed
              ? prev.fixedValue
              : nextDefault !== undefined && nextDefault !== null
                ? nextDefault
                : '',
      };
    }
    return {
      name: def.name,
      label: def.label,
      type: def.type as DataSourceParamConfig['type'],
      required: def.required,
      default: nextDefault,
      valueSource: 'fixed' as const,
      fixedValue:
        nextDefault !== undefined && nextDefault !== null ? nextDefault : '',
      sourceField: '',
    };
  });
  patchConfig({ dataSourceParams: nextParams });
}

async function loadDataSourceDetail(code: string) {
  if (!code) {
    patchConfig({ dataSourceParams: [], dataSourceCode: '' });
    probedFieldOptions.value = [];
    currentResultType.value = '';
    currentFieldMapping.value = {};
    currentSqlContent.value = '';
    latestParamDefaults.value = {};
    probeSamples.value = {};
    return;
  }
  loadingDetail.value = true;
  try {
    const detail = await getDataSourceByCodeApi(code);
    const resultType = (detail?.result_type || '') as ResultType | '';
    currentResultType.value = resultType;
    currentFieldMapping.value =
      detail?.field_mapping && typeof detail.field_mapping === 'object'
        ? { ...detail.field_mapping }
        : {};
    currentSqlContent.value = String(detail?.sql_content || '');
    initDataSourceParams(detail?.params || []);
    // 持久化 resultType，供运行态 preferredKind 使用
    if (resultType === 'value') {
      probedFieldOptions.value = [];
      patchConfig({
        resultType: resultType || '',
        displayFields: [],
        titleField: '',
        displayMode: 'auto',
      });
    } else if (config.value.resultType !== (resultType || '')) {
      patchConfig({ resultType: resultType || '' });
    }
  } catch (error) {
    console.error(error);
  } finally {
    loadingDetail.value = false;
  }
}

function optionsFromFieldMapping(): PopoverFieldOption[] {
  const mapping = currentFieldMapping.value || {};
  return Object.entries(mapping)
    .map(([field, label]) => ({
      field: String(field).trim(),
      label: String(label || field).trim() || field,
    }))
    .filter((item) => !!item.field)
    .sort((a, b) => a.field.localeCompare(b.field));
}

function optionsFromSql(): PopoverFieldOption[] {
  return extractFieldsFromSqlSelect(currentSqlContent.value).map((item) => ({
    field: item.field,
    label: currentFieldMapping.value[item.field] || item.label,
  }));
}

function mergeFieldOptions(
  ...lists: PopoverFieldOption[][]
): PopoverFieldOption[] {
  const map = new Map<string, PopoverFieldOption>();
  for (const list of lists) {
    for (const item of list) {
      if (!item.field || map.has(item.field)) continue;
      map.set(item.field, item);
    }
  }
  return Array.from(map.values()).sort((a, b) =>
    a.field.localeCompare(b.field),
  );
}

async function executeProbeRaw(
  code: string,
  params: Record<string, any>,
): Promise<unknown> {
  return executeDataSourceGetApi(code, {
    ...params,
    page: 1,
    pageSize: 5,
    page_size: 5,
    limit: 5,
  });
}

function parseProbeOptions(raw: unknown): PopoverFieldOption[] {
  const parsed = parsePopoverExecuteResult(raw, {
    preferredKind: currentResultType.value || undefined,
    fieldMapping: currentFieldMapping.value,
  });
  if (parsed.fields.length > 0) return parsed.fields;
  if (parsed.rows.length > 0) {
    return Object.keys(parsed.rows[0] || {}).map((field) => ({
      field,
      label: currentFieldMapping.value[field] || field,
    }));
  }
  return [];
}

let probeSeq = 0;

function isPresentParamValue(value: unknown): boolean {
  return value !== undefined && value !== null && String(value).trim() !== '';
}

/** 解析探测默认值：配置固定值 / 参数 default / 最近一次数据源详情 */
function resolveParamDefaultValue(param: DataSourceParamConfig): unknown {
  if (
    param.valueSource === 'fixed' &&
    isPresentParamValue(param.fixedValue)
  ) {
    return param.fixedValue;
  }
  if (isPresentParamValue(param.default)) {
    return param.default;
  }
  const fromSource = latestParamDefaults.value[param.name];
  if (isPresentParamValue(fromSource)) {
    return fromSource;
  }
  return undefined;
}

/** 自动探测用参数：固定值 > 数据源默认值（不弹窗） */
function buildAutoProbeParamsFromConfig(): Record<string, any> {
  const params: Record<string, any> = {};
  for (const param of config.value.dataSourceParams || []) {
    const name = param.name;
    if (!name) continue;
    const value = resolveParamDefaultValue(param);
    if (isPresentParamValue(value)) {
      params[name] = value;
    }
  }
  return params;
}

/** 初始化探测弹窗表单：上次探测值 > 固定值 / 数据源默认值 */
function initProbeForm() {
  const form: Record<string, string> = {};
  for (const param of config.value.dataSourceParams || []) {
    const name = param.name;
    if (!name) continue;
    const last = probeSamples.value[name];
    if (isPresentParamValue(last)) {
      form[name] = String(last);
      continue;
    }
    const fallback = resolveParamDefaultValue(param);
    form[name] = isPresentParamValue(fallback) ? String(fallback) : '';
  }
  probeForm.value = form;
}

/** 点击探测：有参数则弹窗，无参数直接探测 */
async function handleProbeClick() {
  const code = String(config.value.dataSourceCode || '').trim();
  if (!code) {
    probedFieldOptions.value = [];
    return;
  }
  if (currentResultType.value === 'value') {
    probedFieldOptions.value = [];
    return;
  }
  // 打开弹窗前刷新数据源，确保参数默认值是最新的
  if ((config.value.dataSourceParams || []).length > 0) {
    await loadDataSourceDetail(code);
    initProbeForm();
    probeDialogVisible.value = true;
    return;
  }
  // 无本地参数时仍尝试拉一次详情（可能刚配置了参数）
  await loadDataSourceDetail(code);
  if ((config.value.dataSourceParams || []).length > 0) {
    initProbeForm();
    probeDialogVisible.value = true;
    return;
  }
  void runProbeWithParams({});
}

function handleProbeDialogConfirm() {
  const missing = (config.value.dataSourceParams || []).filter((param) => {
    if (!param.required) return false;
    const val = probeForm.value[param.name];
    return val === undefined || val === null || String(val).trim() === '';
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
  for (const [name, raw] of Object.entries(probeForm.value)) {
    const value = raw == null ? '' : String(raw);
    saved[name] = value;
    if (value.trim() !== '') {
      params[name] = value.trim();
    }
  }
  probeSamples.value = saved;
  probeDialogVisible.value = false;
  void runProbeWithParams(params);
}

async function runProbeWithParams(params: Record<string, any>) {
  const code = String(config.value.dataSourceCode || '').trim();
  if (!code) {
    probedFieldOptions.value = [];
    return;
  }
  if (currentResultType.value === 'value') {
    probedFieldOptions.value = [];
    return;
  }
  const seq = ++probeSeq;
  probingFields.value = true;
  try {
    let options: PopoverFieldOption[] = [];
    try {
      const raw = await executeProbeRaw(code, params);
      if (seq !== probeSeq) return;
      options = parseProbeOptions(raw);
    } catch (error) {
      if (seq !== probeSeq) return;
      console.error(error);
    }

    if (options.length === 0) {
      options = mergeFieldOptions(optionsFromFieldMapping(), optionsFromSql());
    } else {
      options = mergeFieldOptions(
        options,
        optionsFromFieldMapping(),
        optionsFromSql(),
      );
    }

    if (seq !== probeSeq) return;
    probedFieldOptions.value = options;

    if (options.length === 0) {
      ElMessage.warning(
        $t('form-manager.listDesign.cellPopoverProbeEmptyHint'),
      );
    } else {
      ElMessage.success(
        $t('form-manager.listDesign.cellPopoverProbeSuccess', [options.length]),
      );
    }
  } catch (error) {
    if (seq !== probeSeq) return;
    console.error(error);
    probedFieldOptions.value = mergeFieldOptions(
      optionsFromFieldMapping(),
      optionsFromSql(),
    );
    if (probedFieldOptions.value.length === 0) {
      ElMessage.warning(
        $t('form-manager.listDesign.cellPopoverProbeEmptyHint'),
      );
    }
  } finally {
    if (seq === probeSeq) {
      probingFields.value = false;
    }
  }
}

async function handleDataSourceChange(code: string | null | undefined) {
  const nextCode = String(code || '').trim();
  // 切换数据源时作废进行中的字段探测
  probeSeq += 1;
  probingFields.value = false;
  patchConfig({
    dataSourceCode: nextCode,
    resultType: '',
    displayFields: [],
    titleField: '',
  });
  probedFieldOptions.value = [];
  currentResultType.value = '';
  currentFieldMapping.value = {};
  currentSqlContent.value = '';
  latestParamDefaults.value = {};
  probeSamples.value = {};
  probeDialogVisible.value = false;
  probeForm.value = {};
  await loadDataSourceDetail(nextCode);
  const resultType = currentResultType.value;
  if (nextCode && resultType && resultType !== 'value') {
    // 自动探测不弹窗，仅用固定值/默认值
    void runProbeWithParams(buildAutoProbeParamsFromConfig());
  }
}

function handleEnabledChange(enabled: string | number | boolean) {
  ensureConfig();
  patchConfig({ enabled: !!enabled });
  // 资源加载由 watch(enabled) 统一触发，避免重复请求
}

let ensureSeq = 0;

async function ensureEnabledResources() {
  const seq = ++ensureSeq;
  await loadDataSources();
  if (seq !== ensureSeq) return;

  const code = String(config.value.dataSourceCode || '').trim();
  if (!code) return;

  // 先用已落库的 resultType，详情返回后再覆盖
  if (config.value.resultType) {
    currentResultType.value = config.value.resultType as ResultType | '';
  }

  await loadDataSourceDetail(code);
  if (seq !== ensureSeq) return;

  if ((config.value.displayFields || []).length === 0) {
    void runProbeWithParams(buildAutoProbeParamsFromConfig());
    return;
  }

  if (probedFieldOptions.value.length === 0) {
    const options = (config.value.displayFields || []).map((f) => ({
      field: f.field,
      label: f.label || f.field,
    }));
    const titleField = String(config.value.titleField || '').trim();
    if (titleField && !options.some((f) => f.field === titleField)) {
      options.push({ field: titleField, label: titleField });
    }
    probedFieldOptions.value = options;
  }
}

const displayFieldCodes = computed({
  get: () => (config.value.displayFields || []).map((f) => f.field),
  set: (fields: string[]) => {
    const labelMap = new Map(
      probedFieldOptions.value.map((f) => [f.field, f.label]),
    );
    const existing = new Map(
      (config.value.displayFields || []).map((f) => [f.field, f.label]),
    );
    patchConfig({
      displayFields: fields.map((field) => ({
        field,
        label: existing.get(field) || labelMap.get(field) || field,
      })),
    });
  },
});

const fieldSelectOptions = computed(() => {
  if (props.availableFields?.length) {
    return props.availableFields;
  }
  return [];
});

watch(
  () => config.value.enabled,
  (enabled) => {
    if (enabled) {
      void ensureEnabledResources();
    }
  },
  { immediate: true },
);
</script>

<template>
  <div class="w-full space-y-2 rounded border border-[var(--el-border-color)] p-2">
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
      <div class="flex items-center gap-1">
        <ElSwitch
          :model-value="config.enabled"
          size="small"
          @update:model-value="handleEnabledChange"
        />
        <span class="text-xs font-medium">{{
          $t('form-manager.listDesign.cellPopover')
        }}</span>
      </div>

      <template v-if="config.enabled">
          <div class="flex items-center gap-1">
            <span class="text-muted-foreground text-xs">{{
              $t('form-manager.listDesign.cellPopoverTrigger')
            }}</span>
            <ElSelect
              :model-value="config.trigger || 'click'"
              size="small"
              class="!w-24"
              @update:model-value="(v: any) => patchConfig({ trigger: v })"
            >
              <ElOption
                :label="$t('form-manager.listDesign.cellPopoverTriggerClick')"
                value="click"
              />
              <ElOption
                :label="$t('form-manager.listDesign.cellPopoverTriggerHover')"
                value="hover"
                :disabled="config.overlayMode === 'dialog'"
              />
            </ElSelect>
          </div>

          <div class="flex items-center gap-1">
            <span class="text-muted-foreground text-xs">{{
              $t('form-manager.listDesign.cellPopoverOverlayMode')
            }}</span>
            <ElSelect
              :model-value="config.overlayMode || 'popover'"
              size="small"
              class="!w-28"
              @update:model-value="
                (v: any) =>
                  patchConfig({
                    overlayMode: v,
                    ...(v === 'dialog' && config.trigger === 'hover'
                      ? { trigger: 'click' as const }
                      : {}),
                  })
              "
            >
              <ElOption
                :label="$t('form-manager.listDesign.cellPopoverOverlayPopover')"
                value="popover"
              />
              <ElOption
                :label="$t('form-manager.listDesign.cellPopoverOverlayDialog')"
                value="dialog"
              />
            </ElSelect>
          </div>

        <div class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverWidth')
          }}</span>
          <ElInputNumber
            :model-value="config.width || 360"
            size="small"
            :min="240"
            :max="720"
            :step="20"
            controls-position="right"
            class="!w-28"
            @update:model-value="(v: any) => patchConfig({ width: Number(v) || 360 })"
          />
        </div>

        <div class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverMinHeight')
          }}</span>
          <ElInputNumber
            :model-value="config.minHeight || 80"
            size="small"
            :min="40"
            :max="config.maxHeight || 600"
            :step="10"
            controls-position="right"
            class="!w-28"
            @update:model-value="
              (v: any) => {
                const minHeight = Number(v) || 80;
                const maxHeight = config.maxHeight || 420;
                patchConfig(
                  minHeight > maxHeight
                    ? { minHeight, maxHeight: minHeight }
                    : { minHeight },
                );
              }
            "
          />
        </div>

        <div class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverMaxHeight')
          }}</span>
          <ElInputNumber
            :model-value="config.maxHeight || 420"
            size="small"
            :min="Math.max(120, config.minHeight || 80)"
            :max="800"
            :step="20"
            controls-position="right"
            class="!w-28"
            @update:model-value="
              (v: any) => {
                const maxHeight = Number(v) || 420;
                const minHeight = config.minHeight || 80;
                patchConfig(
                  minHeight > maxHeight
                    ? { maxHeight, minHeight: maxHeight }
                    : { maxHeight },
                );
              }
            "
          />
        </div>

        <div class="flex items-center gap-1">
          <ElSwitch
            :model-value="config.showArrow !== false"
            size="small"
            @update:model-value="(v: string | number | boolean) => patchConfig({ showArrow: !!v })"
          />
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverShowArrow')
          }}</span>
        </div>
      </template>
    </div>

    <template v-if="config.enabled">
      <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
        <div class="flex min-w-[220px] flex-1 items-center gap-1">
          <span class="text-muted-foreground shrink-0 text-xs">{{
            $t('form-manager.listDesign.cellPopoverDataSource')
          }}</span>
          <ElSelect
            :model-value="config.dataSourceCode || ''"
            size="small"
            filterable
            clearable
            class="min-w-0 flex-1"
            :loading="loadingSources || loadingDetail"
            :placeholder="$t('form-manager.listDesign.cellPopoverSelectDataSource')"
            @update:model-value="handleDataSourceChange"
          >
            <ElOption
              v-for="ds in dataSourceOptions"
              :key="ds.code"
              :label="`${ds.name} (${ds.code})`"
              :value="ds.code"
            />
          </ElSelect>
          <ElTag
            v-if="currentResultTypeLabel"
            size="small"
            type="success"
            effect="plain"
            class="shrink-0"
          >
            {{ currentResultTypeLabel }}
          </ElTag>
        </div>

        <div v-if="supportsDisplayFields" class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverDisplayMode')
          }}</span>
          <ElSelect
            :model-value="config.displayMode || 'auto'"
            size="small"
            class="!w-28"
            @update:model-value="(v: any) => patchConfig({ displayMode: v })"
          >
            <ElOption
              :label="$t('form-manager.listDesign.cellPopoverModeAuto')"
              value="auto"
            />
            <ElOption
              :label="$t('form-manager.listDesign.cellPopoverModeDescriptions')"
              value="descriptions"
            />
            <ElOption
              :label="$t('form-manager.listDesign.cellPopoverModeTable')"
              value="table"
            />
          </ElSelect>
        </div>

        <div
          v-if="
            supportsDisplayFields &&
            (config.displayMode === 'descriptions' ||
              config.displayMode === 'auto' ||
              !config.displayMode)
          "
          class="flex items-center gap-1"
        >
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverDescColumns')
          }}</span>
          <ElSelect
            :model-value="config.descColumns || 1"
            size="small"
            class="!w-24"
            @update:model-value="
              (v: any) => patchConfig({ descColumns: Number(v) || 1 })
            "
          >
            <ElOption :label="$t('form-manager.listDesign.cellPopoverDescColumns1')" :value="1" />
            <ElOption :label="$t('form-manager.listDesign.cellPopoverDescColumns2')" :value="2" />
            <ElOption :label="$t('form-manager.listDesign.cellPopoverDescColumns3')" :value="3" />
          </ElSelect>
        </div>
      </div>

      <div
        v-if="config.dataSourceParams?.length"
        class="space-y-1.5 pt-2"
      >
        <div class="text-xs font-medium">
          {{ $t('form-manager.listDesign.cellPopoverParamConfig') }}
        </div>
        <div
          v-for="param in config.dataSourceParams"
          :key="param.name"
          class="flex flex-nowrap items-center gap-2 rounded border border-[var(--el-border-color-lighter)] px-2 py-1.5"
        >
          <span
            class="min-w-0 max-w-[160px] shrink-0 truncate text-xs font-medium"
            :title="param.label && param.label !== param.name ? `${param.name} (${param.label})` : param.name"
          >
            {{ param.name }}
            <span
              v-if="param.label && param.label !== param.name"
              class="text-muted-foreground"
              >({{ param.label }})</span
            >
            <span v-if="param.required" class="text-[var(--el-color-danger)]"
              >*</span
            >
          </span>
          <ElTag size="small" type="info" class="shrink-0">{{
            param.type || 'string'
          }}</ElTag>
          <ElSelect
            :model-value="param.valueSource"
            size="small"
            class="!w-24 shrink-0"
            @update:model-value="
              (v: any) => updateParam(param.name, { valueSource: v })
            "
          >
            <ElOption
              :label="$t('form-manager.listDesign.cellPopoverParamFixed')"
              value="fixed"
            />
            <ElOption
              :label="$t('form-manager.listDesign.cellPopoverParamField')"
              value="field"
            />
          </ElSelect>
          <ElInput
            v-if="param.valueSource === 'fixed'"
            :model-value="param.fixedValue"
            size="small"
            class="min-w-[120px] flex-1"
            :placeholder="
              param.default !== undefined ? String(param.default) : ''
            "
            @update:model-value="
              (v: any) => updateParam(param.name, { fixedValue: v })
            "
          />
          <ElSelect
            v-else
            :model-value="param.sourceField || ''"
            size="small"
            filterable
            clearable
            class="min-w-[140px] flex-1"
            :placeholder="$t('form-manager.listDesign.cellPopoverSelectField')"
            @update:model-value="
              (v: any) => updateParam(param.name, { sourceField: v || '' })
            "
          >
            <ElOption
              v-for="field in fieldSelectOptions"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>
        </div>
      </div>

      <div
        v-if="supportsDisplayFields"
        class="flex flex-wrap items-start gap-x-4 gap-y-2 pt-2"
      >
        <div class="flex min-w-[220px] flex-1 flex-col gap-1">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-muted-foreground text-xs">{{
              $t('form-manager.listDesign.cellPopoverDisplayFields')
            }}</span>
            <ElButton
              link
              type="primary"
              size="small"
              :loading="probingFields || loadingDetail"
              :disabled="!config.dataSourceCode"
              @click="handleProbeClick"
            >
              {{ $t('form-manager.listDesign.cellPopoverProbeFields') }}
            </ElButton>
          </div>
          <ElSelect
            v-model="displayFieldCodes"
            size="small"
            multiple
            filterable
            clearable
            collapse-tags
            collapse-tags-tooltip
            class="w-full"
            :loading="probingFields"
            :placeholder="displayFieldsTip"
          >
            <ElOption
              v-for="field in probedFieldOptions"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>
        </div>

        <div class="flex items-center gap-1">
          <span class="text-muted-foreground text-xs">{{
            $t('form-manager.listDesign.cellPopoverTitleField')
          }}</span>
          <ElSelect
            :model-value="config.titleField || ''"
            size="small"
            filterable
            clearable
            class="!w-40"
            :placeholder="
              $t('form-manager.listDesign.cellPopoverTitleFieldPlaceholder')
            "
            @update:model-value="(v: any) => patchConfig({ titleField: v || '' })"
          >
            <ElOption
              v-for="field in probedFieldOptions"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>
        </div>
      </div>

      <div
        v-else-if="config.enabled && currentResultType === 'value'"
        class="text-muted-foreground border-t border-[var(--el-border-color)] pt-2 text-[11px]"
      >
        {{ $t('form-manager.listDesign.cellPopoverDisplayFieldsTipValue') }}
      </div>

      <div
        v-else-if="config.enabled && isUnsupportedChartType"
        class="border-t border-[var(--el-border-color)] pt-2 text-[11px] text-[var(--el-color-warning)]"
      >
        {{ $t('form-manager.listDesign.cellPopoverUnsupportedResultType') }}
      </div>
    </template>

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
      <ElForm label-width="80px" @submit.prevent>
        <ElFormItem
          v-for="param in probeDialogParams"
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
          :loading="probingFields"
          @click="handleProbeDialogConfirm"
        >
          {{ $t('form-manager.listDesign.cellPopoverProbeDialogConfirm') }}
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>
