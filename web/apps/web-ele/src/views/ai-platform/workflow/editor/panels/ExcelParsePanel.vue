<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { Plus, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCollapse,
  ElCollapseItem,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTabs,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import { excelParsePreviewApi } from '#/api/ai-platform/ai-platform';
import FileSelector from '#/components/zq-form/file-selector/file-selector.vue';

import SmartInput from '../components/SmartInput.vue';

const props = defineProps<{ data: any; nodeId: string }>();
const emit = defineEmits(['update']);

const DEFAULT_COLUMN_TYPES = [
  'string',
  'integer',
  'decimal',
  'number',
  'boolean',
  'date',
  'datetime',
];

function buildFormState(data: Record<string, any> = {}) {
  return {
    ...data,
    label: data.label || $t('ai-platform.workflow.panels.excel_parse.label'),
    file_source: data.file_source || 'file_id',
    file_id: data.file_id || '',
    file_url: data.file_url || '',
    file_variable: data.file_variable || '',
    sample_file_id: data.sample_file_id || '',
    parse_mode: data.parse_mode || 'table',
    sheet: data.sheet ?? 'first',
    multi_sheet_strategy: data.multi_sheet_strategy || 'separate',
    header_row: data.header_row ?? 1,
    data_start_row: data.data_start_row ?? null,
    header_mode: data.header_mode || 'first_row',
    key_column: data.key_column ?? 0,
    value_column: data.value_column ?? 1,
    skip_empty_rows: data.skip_empty_rows !== false,
    trim_cells: data.trim_cells !== false,
    data_only: data.data_only !== false,
    max_rows: data.max_rows ?? 10000,
    column_mappings: data.column_mappings?.length
      ? [...data.column_mappings]
      : [],
    ranges: data.ranges?.length ? [...data.ranges] : [],
    validate: {
      min_rows: data.validate?.min_rows ?? null,
      max_rows: data.validate?.max_rows ?? null,
      required_columns: data.validate?.required_columns || [],
      fail_on_empty: data.validate?.fail_on_empty || false,
      fail_on_error_row: data.validate?.fail_on_error_row || false,
    },
    output_mode: data.output_mode || 'rows',
    text_format: data.text_format || 'markdown',
    include_meta: data.include_meta !== false,
    include_errors: data.include_errors !== false,
    output_variable: data.output_variable || 'excel_parse_result',
    meta_variable: data.meta_variable || '',
    timeout: data.timeout ?? 60,
  };
}

const form = ref(buildFormState(props.data || {}));
const activeTab = ref('parse');
const parseCollapse = ref<string[]>([]);
const outputCollapse = ref<string[]>([]);
const previewLoading = ref(false);
const previewResult = ref<any>(null);

watch(
  form,
  (val) => {
    const payload = { ...val };
    delete payload.parse_template_id;
    emit('update', payload);
  },
  { deep: true },
);

const parseModeOptions = computed(() => [
  { value: 'table', label: $t('ai-platform.workflow.panels.excel_parse.parseModes.table') },
  { value: 'column_mapping', label: $t('ai-platform.workflow.panels.excel_parse.parseModes.column_mapping') },
  { value: 'range', label: $t('ai-platform.workflow.panels.excel_parse.parseModes.range') },
  { value: 'grid', label: $t('ai-platform.workflow.panels.excel_parse.parseModes.grid') },
  { value: 'key_value', label: $t('ai-platform.workflow.panels.excel_parse.parseModes.key_value') },
]);

const outputModeOptions = computed(() => [
  { value: 'rows', label: $t('ai-platform.workflow.panels.excel_parse.outputModes.rows') },
  { value: 'grid', label: $t('ai-platform.workflow.panels.excel_parse.outputModes.grid') },
  { value: 'text', label: $t('ai-platform.workflow.panels.excel_parse.outputModes.text') },
  { value: 'full', label: $t('ai-platform.workflow.panels.excel_parse.outputModes.full') },
]);

const columnTypeOptions = computed(() =>
  DEFAULT_COLUMN_TYPES.map((t) => ({
    value: t,
    label: $t(`ai-platform.workflow.panels.excel_parse.columnTypes.${t}`),
  })),
);

const fileSourceOptions = computed(() => [
  { value: 'file_id', label: $t('ai-platform.workflow.panels.excel_parse.fileSourceFileId') },
  { value: 'file_url', label: $t('ai-platform.workflow.panels.excel_parse.fileSourceUrl') },
  { value: 'bytes', label: $t('ai-platform.workflow.panels.excel_parse.fileSourceBytes') },
]);

const previewFileId = computed(() => {
  const sample = form.value.sample_file_id;
  const sampleId = Array.isArray(sample) ? sample[0] : sample;
  return (sampleId || form.value.file_id || '').toString().trim();
});

function addColumnMapping() {
  form.value.column_mappings.push({
    source: '',
    target: '',
    type: 'string',
    required: false,
  });
}

function removeColumnMapping(index: number) {
  form.value.column_mappings.splice(index, 1);
}

function addRange() {
  form.value.ranges.push({
    name: '',
    range: '',
    type: 'string',
    has_header: false,
    column_mappings: [],
  });
}

function removeRange(index: number) {
  form.value.ranges.splice(index, 1);
}

function addRangeColumnMapping(rangeIndex: number) {
  form.value.ranges[rangeIndex].column_mappings.push({
    source: '',
    target: '',
    type: 'string',
    required: false,
  });
}

function buildParseConfig() {
  const cfg: Record<string, any> = {
    parse_mode: form.value.parse_mode,
    sheet: form.value.sheet,
    multi_sheet_strategy: form.value.multi_sheet_strategy,
    header_row: form.value.header_row,
    header_mode: form.value.header_mode,
    key_column: form.value.key_column,
    value_column: form.value.value_column,
    skip_empty_rows: form.value.skip_empty_rows,
    trim_cells: form.value.trim_cells,
    data_only: form.value.data_only,
    max_rows: form.value.max_rows,
    column_mappings: form.value.column_mappings,
    ranges: form.value.ranges,
    validate: form.value.validate,
    output_mode: form.value.output_mode,
    text_format: form.value.text_format,
    include_meta: form.value.include_meta,
    include_errors: form.value.include_errors,
  };
  if (form.value.data_start_row != null) {
    cfg.data_start_row = form.value.data_start_row;
  }
  return cfg;
}

async function handlePreview() {
  previewLoading.value = true;
  try {
    const payload: Record<string, any> = {
      file_source: form.value.file_source || 'file_id',
      parse_config: buildParseConfig(),
    };

    if (form.value.file_source === 'file_url') {
      const url = (form.value.file_url || '').trim();
      if (!url) {
        ElMessage.warning($t('ai-platform.workflow.panels.excel_parse.previewNeedUrl'));
        return;
      }
      payload.file_url = url;
    } else if (form.value.file_source === 'bytes') {
      ElMessage.warning($t('ai-platform.workflow.panels.excel_parse.previewBytesHint'));
      return;
    } else {
      const fileId = previewFileId.value;
      if (!fileId) {
        ElMessage.warning($t('ai-platform.workflow.panels.excel_parse.previewNeedFile'));
        return;
      }
      payload.file_id = fileId;
    }

    const res = await excelParsePreviewApi(payload as any);
    previewResult.value = res;
    activeTab.value = 'preview';
    if (!res.success) {
      ElMessage.error(res.error_message || $t('ai-platform.workflow.panels.excel_parse.previewFailed'));
    }
  } catch (error: any) {
    ElMessage.error(error?.message || $t('ai-platform.workflow.panels.excel_parse.previewFailed'));
  } finally {
    previewLoading.value = false;
  }
}
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.excel_parse.label')"
      />
    </ElFormItem>

    <!-- 输入区：文件来源 -->
    <div class="border-border bg-muted/40 space-y-3 rounded-lg border p-3">
      <div class="text-foreground text-sm font-medium">
        {{ $t('ai-platform.workflow.panels.excel_parse.inputSection') }}
      </div>

      <ElFormItem
        :label="$t('ai-platform.workflow.panels.excel_parse.fileSource')"
        class="!mb-0"
      >
        <ElSelect v-model="form.file_source" class="w-full">
          <ElOption
            v-for="opt in fileSourceOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>
      </ElFormItem>

      <ElFormItem
        v-if="form.file_source === 'file_id'"
        :label="$t('ai-platform.workflow.panels.excel_parse.fileId')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.file_id"
          :current-node-id="nodeId"
          :placeholder="$t('ai-platform.workflow.panels.excel_parse.fileIdPlaceholder')"
        />
      </ElFormItem>

      <ElFormItem
        v-if="form.file_source === 'file_url'"
        :label="$t('ai-platform.workflow.panels.excel_parse.fileUrl')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.file_url"
          :current-node-id="nodeId"
          :placeholder="$t('ai-platform.workflow.panels.excel_parse.fileUrlPlaceholder')"
        />
        <div class="text-muted-foreground mt-1.5 text-xs leading-relaxed">
          {{ $t('ai-platform.workflow.panels.excel_parse.fileUrlHint') }}
        </div>
      </ElFormItem>

      <ElFormItem
        v-if="form.file_source === 'bytes'"
        :label="$t('ai-platform.workflow.panels.excel_parse.fileVariable')"
        class="!mb-0"
      >
        <SmartInput
          v-model="form.file_variable"
          :current-node-id="nodeId"
          :placeholder="$t('ai-platform.workflow.panels.excel_parse.fileVariablePlaceholder')"
        />
        <div class="text-muted-foreground mt-1.5 text-xs leading-relaxed">
          {{ $t('ai-platform.workflow.panels.excel_parse.fileVariableHint') }}
        </div>
      </ElFormItem>

      <div
        v-if="form.file_source === 'file_id'"
        class="border-border bg-card space-y-2 rounded-md border p-2.5"
      >
        <div class="text-foreground text-xs font-medium">
          {{ $t('ai-platform.workflow.panels.excel_parse.sampleFile') }}
        </div>
        <FileSelector
          v-model="form.sample_file_id"
          trigger="button"
          :accept="['.xlsx']"
        />
        <div class="text-muted-foreground text-xs leading-relaxed">
          {{ $t('ai-platform.workflow.panels.excel_parse.sampleFileHint') }}
        </div>
      </div>
    </div>

    <ElTabs v-model="activeTab" type="border-card" class="excel-parse-tabs">
      <!-- 解析 -->
      <ElTabPane
        :label="$t('ai-platform.workflow.panels.excel_parse.tabParse')"
        name="parse"
      >
        <div class="space-y-4">
          <div class="grid grid-cols-2 gap-3">
            <ElFormItem
              :label="$t('ai-platform.workflow.panels.excel_parse.parseMode')"
              class="!mb-0"
            >
              <ElSelect v-model="form.parse_mode" class="w-full">
                <ElOption
                  v-for="opt in parseModeOptions"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>
            <ElFormItem
              v-if="form.parse_mode !== 'grid'"
              :label="$t('ai-platform.workflow.panels.excel_parse.sheet')"
              class="!mb-0"
            >
              <ElInput
                v-model="form.sheet"
                :placeholder="$t('ai-platform.workflow.panels.excel_parse.sheetPlaceholder')"
              />
            </ElFormItem>
          </div>

          <ElFormItem
            v-if="form.sheet === 'all' && ['table', 'column_mapping', 'key_value'].includes(form.parse_mode)"
            :label="$t('ai-platform.workflow.panels.excel_parse.multiSheetStrategy')"
            class="!mb-0"
          >
            <ElSelect v-model="form.multi_sheet_strategy" class="w-full">
              <ElOption value="separate" :label="$t('ai-platform.workflow.panels.excel_parse.multiSheetSeparate')" />
              <ElOption value="merge_by_header" :label="$t('ai-platform.workflow.panels.excel_parse.multiSheetMerge')" />
              <ElOption value="first_only" :label="$t('ai-platform.workflow.panels.excel_parse.multiSheetFirstOnly')" />
            </ElSelect>
          </ElFormItem>

          <!-- table / column_mapping 通用选项 -->
          <template v-if="['table', 'column_mapping'].includes(form.parse_mode)">
            <div class="grid grid-cols-2 gap-3">
              <ElFormItem
                :label="$t('ai-platform.workflow.panels.excel_parse.headerRow')"
                class="!mb-0"
              >
                <ElInputNumber v-model="form.header_row" :min="1" class="!w-full" />
              </ElFormItem>
              <ElFormItem
                :label="$t('ai-platform.workflow.panels.excel_parse.dataStartRow')"
                class="!mb-0"
              >
                <ElInputNumber v-model="form.data_start_row" :min="1" class="!w-full" />
              </ElFormItem>
            </div>

            <ElFormItem
              :label="$t('ai-platform.workflow.panels.excel_parse.headerMode')"
              class="!mb-0"
            >
              <ElSelect v-model="form.header_mode" class="w-full">
                <ElOption value="first_row" :label="$t('ai-platform.workflow.panels.excel_parse.headerModeFirstRow')" />
                <ElOption value="none" :label="$t('ai-platform.workflow.panels.excel_parse.headerModeNone')" />
              </ElSelect>
            </ElFormItem>

            <ElCollapse v-model="parseCollapse">
              <ElCollapseItem
                :title="$t('ai-platform.workflow.panels.common.advancedSettings')"
                name="table-advanced"
              >
                <div class="space-y-3 pt-1">
                  <ElFormItem
                    :label="$t('ai-platform.workflow.panels.excel_parse.maxRows')"
                    class="!mb-0"
                  >
                    <ElInputNumber
                      v-model="form.max_rows"
                      :min="1"
                      :max="100000"
                      class="!w-full"
                    />
                  </ElFormItem>
                  <div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
                    <div class="border-border flex items-center justify-between rounded border px-2 py-1.5">
                      <span class="text-muted-foreground text-xs">
                        {{ $t('ai-platform.workflow.panels.excel_parse.skipEmptyRows') }}
                      </span>
                      <ElSwitch v-model="form.skip_empty_rows" size="small" />
                    </div>
                    <div class="border-border flex items-center justify-between rounded border px-2 py-1.5">
                      <span class="text-muted-foreground text-xs">
                        {{ $t('ai-platform.workflow.panels.excel_parse.trimCells') }}
                      </span>
                      <ElSwitch v-model="form.trim_cells" size="small" />
                    </div>
                    <div class="border-border flex items-center justify-between rounded border px-2 py-1.5">
                      <span class="text-muted-foreground text-xs">
                        {{ $t('ai-platform.workflow.panels.excel_parse.dataOnly') }}
                      </span>
                      <ElSwitch v-model="form.data_only" size="small" />
                    </div>
                  </div>
                </div>
              </ElCollapseItem>
            </ElCollapse>
          </template>

          <!-- 列映射 -->
          <template v-if="form.parse_mode === 'column_mapping'">
            <div class="mb-1 flex items-center justify-between">
              <span class="text-foreground text-sm font-medium">
                {{ $t('ai-platform.workflow.panels.excel_parse.columnMappings') }}
              </span>
              <ElButton
                link
                type="primary"
                size="small"
                :icon="Plus"
                @click="addColumnMapping"
              >
                {{ $t('ai-platform.workflow.panels.excel_parse.addMapping') }}
              </ElButton>
            </div>
            <div
              v-if="!form.column_mappings.length"
              class="border-border bg-muted text-muted-foreground rounded border border-dashed p-4 text-center text-xs"
            >
              {{ $t('ai-platform.workflow.panels.excel_parse.emptyMappings') }}
            </div>
            <div
              v-for="(mapping, index) in form.column_mappings"
              :key="index"
              class="border-border bg-muted/30 mb-2 space-y-2 rounded-lg border p-3"
            >
              <div class="grid grid-cols-2 gap-2">
                <ElInput
                  v-model="mapping.source"
                  size="small"
                  :placeholder="$t('ai-platform.workflow.panels.excel_parse.sourceColumnPlaceholder')"
                />
                <ElInput
                  v-model="mapping.target"
                  size="small"
                  :placeholder="$t('ai-platform.workflow.panels.excel_parse.targetField')"
                />
              </div>
              <div class="flex items-center gap-2">
                <ElSelect v-model="mapping.type" size="small" class="flex-1">
                  <ElOption
                    v-for="opt in columnTypeOptions"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </ElSelect>
                <div class="border-border flex shrink-0 items-center gap-1 rounded border px-2 py-1">
                  <span class="text-muted-foreground text-xs">
                    {{ $t('ai-platform.workflow.panels.excel_parse.required') }}
                  </span>
                  <ElSwitch v-model="mapping.required" size="small" />
                </div>
                <ElButton
                  link
                  type="danger"
                  size="small"
                  :icon="Trash2"
                  @click="removeColumnMapping(index)"
                />
              </div>
            </div>
          </template>

          <!-- 区域模板 -->
          <template v-if="form.parse_mode === 'range'">
            <div class="mb-1 flex items-center justify-between">
              <span class="text-foreground text-sm font-medium">
                {{ $t('ai-platform.workflow.panels.excel_parse.ranges') }}
              </span>
              <ElButton link type="primary" size="small" :icon="Plus" @click="addRange">
                {{ $t('ai-platform.workflow.panels.excel_parse.addRange') }}
              </ElButton>
            </div>
            <div
              v-for="(rangeItem, rIndex) in form.ranges"
              :key="rIndex"
              class="border-border bg-muted/30 mb-2 space-y-2 rounded-lg border p-3"
            >
              <div class="grid grid-cols-2 gap-2">
                <ElInput
                  v-model="rangeItem.name"
                  size="small"
                  :placeholder="$t('ai-platform.workflow.panels.excel_parse.rangeName')"
                />
                <ElInput
                  v-model="rangeItem.range"
                  size="small"
                  placeholder="B2 / A5:F500"
                />
              </div>
              <div class="flex items-center gap-2">
                <ElSelect v-model="rangeItem.type" size="small" class="flex-1">
                  <ElOption
                    v-for="opt in columnTypeOptions"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </ElSelect>
                <div class="border-border flex shrink-0 items-center gap-1 rounded border px-2 py-1">
                  <span class="text-muted-foreground text-xs">
                    {{ $t('ai-platform.workflow.panels.excel_parse.hasHeader') }}
                  </span>
                  <ElSwitch v-model="rangeItem.has_header" size="small" />
                </div>
                <ElButton
                  link
                  type="danger"
                  size="small"
                  :icon="Trash2"
                  @click="removeRange(rIndex)"
                />
              </div>
            </div>
          </template>

          <!-- 键值对 -->
          <template v-if="form.parse_mode === 'key_value'">
            <div class="grid grid-cols-2 gap-3">
              <ElFormItem
                :label="$t('ai-platform.workflow.panels.excel_parse.keyColumn')"
                class="!mb-0"
              >
                <ElInputNumber v-model="form.key_column" :min="0" class="!w-full" />
              </ElFormItem>
              <ElFormItem
                :label="$t('ai-platform.workflow.panels.excel_parse.valueColumn')"
                class="!mb-0"
              >
                <ElInputNumber v-model="form.value_column" :min="0" class="!w-full" />
              </ElFormItem>
            </div>
          </template>
        </div>
      </ElTabPane>

      <!-- 输出 -->
      <ElTabPane
        :label="$t('ai-platform.workflow.panels.excel_parse.tabOutput')"
        name="output"
      >
        <div class="space-y-4">
          <ElFormItem
            :label="$t('ai-platform.workflow.panels.excel_parse.outputMode')"
            class="!mb-0"
          >
            <ElSelect v-model="form.output_mode" class="w-full">
              <ElOption
                v-for="opt in outputModeOptions"
                :key="opt.value"
                :label="opt.label"
                :value="opt.value"
              />
            </ElSelect>
          </ElFormItem>

          <ElFormItem
            v-if="form.output_mode === 'text'"
            :label="$t('ai-platform.workflow.panels.excel_parse.textFormat')"
            class="!mb-0"
          >
            <ElSelect v-model="form.text_format" class="w-full">
              <ElOption value="markdown" label="Markdown" />
              <ElOption value="csv" label="CSV" />
              <ElOption value="json" label="JSON" />
            </ElSelect>
          </ElFormItem>

          <ElFormItem
            :label="$t('ai-platform.workflow.panels.excel_parse.outputVariable')"
            class="!mb-0"
          >
            <ElInput v-model="form.output_variable" placeholder="excel_parse_result" />
          </ElFormItem>

          <ElFormItem
            :label="$t('ai-platform.workflow.panels.excel_parse.metaVariable')"
            class="!mb-0"
          >
            <ElInput
              v-model="form.meta_variable"
              :placeholder="$t('ai-platform.workflow.panels.excel_parse.metaVariablePlaceholder')"
            />
          </ElFormItem>

          <ElFormItem
            :label="$t('ai-platform.workflow.panels.excel_parse.timeout')"
            class="!mb-0"
          >
            <ElInputNumber v-model="form.timeout" :min="5" :max="600" class="!w-full" />
          </ElFormItem>

          <ElCollapse v-model="outputCollapse">
            <ElCollapseItem
              :title="$t('ai-platform.workflow.panels.excel_parse.validateSection')"
              name="validate"
            >
              <div class="space-y-3 pt-1">
                <ElFormItem
                  :label="$t('ai-platform.workflow.panels.excel_parse.minRows')"
                  class="!mb-0"
                >
                  <ElInputNumber
                    v-model="form.validate.min_rows"
                    :min="0"
                    class="!w-full"
                  />
                </ElFormItem>
                <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <div class="border-border flex items-center justify-between rounded border px-2 py-1.5">
                    <span class="text-muted-foreground text-xs">
                      {{ $t('ai-platform.workflow.panels.excel_parse.failOnEmpty') }}
                    </span>
                    <ElSwitch v-model="form.validate.fail_on_empty" size="small" />
                  </div>
                  <div class="border-border flex items-center justify-between rounded border px-2 py-1.5">
                    <span class="text-muted-foreground text-xs">
                      {{ $t('ai-platform.workflow.panels.excel_parse.failOnErrorRow') }}
                    </span>
                    <ElSwitch v-model="form.validate.fail_on_error_row" size="small" />
                  </div>
                </div>
              </div>
            </ElCollapseItem>
          </ElCollapse>
        </div>
      </ElTabPane>

      <!-- 预览 -->
      <ElTabPane
        :label="$t('ai-platform.workflow.panels.excel_parse.tabPreview')"
        name="preview"
      >
        <div class="space-y-3">
          <ElButton
            type="primary"
            class="w-full"
            :loading="previewLoading"
            @click="handlePreview"
          >
            {{ $t('ai-platform.workflow.panels.excel_parse.previewBtn') }}
          </ElButton>

          <div
            v-if="previewResult"
            class="border-border bg-muted/30 space-y-2 rounded-lg border p-3"
          >
            <div class="text-muted-foreground text-xs">
              {{ $t('ai-platform.workflow.panels.excel_parse.previewMeta') }}:
              {{ previewResult.meta?.row_count ?? 0 }}
              {{ $t('ai-platform.workflow.panels.excel_parse.rowsUnit') }}
            </div>
            <ElTable
              v-if="previewResult.preview_rows?.length"
              :data="previewResult.preview_rows"
              size="small"
              border
              max-height="280"
            >
              <ElTableColumn
                v-for="col in previewResult.headers || []"
                :key="col"
                :prop="col"
                :label="col"
                min-width="100"
                show-overflow-tooltip
              />
            </ElTable>
            <div
              v-else-if="previewResult.grid_preview"
              class="text-muted-foreground text-xs"
            >
              Grid: {{ previewResult.grid_preview.rowsCount }} ×
              {{ previewResult.grid_preview.colsCount }}
            </div>
            <pre
              v-else-if="previewResult.scalar"
              class="bg-card text-muted-foreground max-h-40 overflow-auto rounded p-2 text-xs"
            >{{ JSON.stringify(previewResult.scalar, null, 2) }}</pre>
            <div
              v-if="previewResult.errors?.length"
              class="text-destructive text-xs"
            >
              {{ $t('ai-platform.workflow.panels.excel_parse.previewErrors') }}:
              {{ previewResult.errors.length }}
            </div>
          </div>
          <div
            v-else
            class="border-border text-muted-foreground rounded border border-dashed p-6 text-center text-xs"
          >
            {{ $t('ai-platform.workflow.panels.excel_parse.sampleFileHint') }}
          </div>
        </div>
      </ElTabPane>
    </ElTabs>
  </ElForm>
</template>

<style scoped>
:deep(.excel-parse-tabs .el-tabs__content) {
  padding: 12px;
}

:deep(.excel-parse-tabs .el-form-item) {
  margin-bottom: 0;
}

:deep(.excel-parse-tabs .el-form-item__label) {
  padding-bottom: 4px;
}
</style>
