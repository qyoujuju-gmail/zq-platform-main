<script setup lang="ts">
import type {
  FormDataFilter,
  FormDataFilterCondition,
  FormDataFilterMode,
  FormDataSourceFilterSettings,
} from '../store/formDesignStore';

import { computed, ref, watch } from 'vue';

import { Delete } from '@element-plus/icons-vue';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElFormItem,
  ElInput,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElSelect,
} from 'element-plus';

import { CodeEditor } from '#/components/zq-form/code-editor';
import DefaultFilterSqlEditorDialog from '#/views/online-dev/form-manager/components/DefaultFilterSqlEditorDialog.vue';

export interface FormDataSourceFilterTargetField {
  field: string;
  label: string;
  type?: string;
}

export interface FormDataSourceFilterFormField {
  label: string;
  value: string;
}

const props = withDefaults(
  defineProps<{
    settings: FormDataSourceFilterSettings;
    targetFields: FormDataSourceFilterTargetField[];
    formFields: FormDataSourceFilterFormField[];
    title?: string;
    tip?: string;
  }>(),
  {
    title: '',
    tip: '',
  },
);

const filterOperators = [
  { value: 'eq', labelKey: 'form-manager.listDesign.filterOperatorEq' },
  { value: 'ne', labelKey: 'form-manager.listDesign.filterOperatorNe' },
  { value: 'gt', labelKey: 'form-manager.listDesign.filterOperatorGt' },
  { value: 'gte', labelKey: 'form-manager.listDesign.filterOperatorGte' },
  { value: 'lt', labelKey: 'form-manager.listDesign.filterOperatorLt' },
  { value: 'lte', labelKey: 'form-manager.listDesign.filterOperatorLte' },
  { value: 'like', labelKey: 'form-manager.listDesign.filterOperatorLike' },
  { value: 'in', labelKey: 'form-manager.listDesign.filterOperatorIn' },
  { value: 'null', labelKey: 'form-manager.listDesign.filterOperatorNull' },
  {
    value: 'not_null',
    labelKey: 'form-manager.listDesign.filterOperatorNotNull',
  },
] as const;

const defaultFilterSqlEditorRef =
  ref<InstanceType<typeof DefaultFilterSqlEditorDialog>>();

function ensureSettings() {
  if (!props.settings.formFilterMode) {
    if (props.settings.formFilters?.length) {
      props.settings.formFilterMode = 'fieldMapping';
    } else if ((props.settings.formFilterSql || '').trim()) {
      props.settings.formFilterMode = 'sql';
    } else {
      props.settings.formFilterMode = 'conditions';
    }
  }
  if (!props.settings.formFilterLogic) {
    props.settings.formFilterLogic = 'and';
  }
  if (!props.settings.formFilterConditions) {
    props.settings.formFilterConditions = [];
  }
  if (!props.settings.formFilters) {
    props.settings.formFilters = [];
  }
  if (props.settings.formFilterSql === undefined) {
    props.settings.formFilterSql = '';
  }
}

watch(
  () => props.settings,
  () => ensureSettings(),
  { immediate: true, deep: true },
);

const filterMode = computed({
  get: () => {
    ensureSettings();
    return props.settings.formFilterMode || 'conditions';
  },
  set: (val: FormDataFilterMode) => {
    props.settings.formFilterMode = val;
  },
});

function operatorNeedsValue(operator: string): boolean {
  return !['null', 'not_null'].includes(operator);
}

// 过滤条件的取值是否来自固定值（本地补丁 §003）
const isFixedValueFilter = (filter?: FormDataFilter) =>
  filter?.valueSource === 'fixed';

// 过滤条件是否需要值（为空 / 不为空 不需要）
const filterNeedsValue = (filter?: FormDataFilter) =>
  !!filter && operatorNeedsValue(filter.filterType);

// 切换过滤条件的取值来源
function setFilterValueSource(filter: FormDataFilter, val: any) {
  filter.valueSource = val === 'fixed' ? 'fixed' : 'field';
}

function addConditionFilter() {
  ensureSettings();
  props.settings.formFilterConditions!.push({
    field: '',
    operator: 'eq',
    valueSource: 'fixed',
    value: '',
  });
}

function removeConditionFilter(index: number) {
  props.settings.formFilterConditions?.splice(index, 1);
}

function addFieldMappingFilter() {
  ensureSettings();
  props.settings.formFilters!.push({
    targetField: '',
    sourceField: '',
    filterType: 'eq',
    valueSource: 'field',
  } as FormDataFilter);
}

function removeFieldMappingFilter(index: number) {
  props.settings.formFilters?.splice(index, 1);
}

function getConditionValueSource(condition: FormDataFilterCondition): string {
  if (condition.valueSource === 'field') return 'field';
  if (condition.valueSource === 'variable' && condition.valueVariable) {
    return condition.valueVariable;
  }
  return 'fixed';
}

function setConditionValueSource(
  condition: FormDataFilterCondition,
  source: string,
) {
  if (source === 'fixed') {
    condition.valueSource = 'fixed';
    condition.valueVariable = undefined;
    condition.sourceField = undefined;
    return;
  }
  if (source === 'field') {
    condition.valueSource = 'field';
    condition.valueVariable = undefined;
    condition.value = '';
    return;
  }
  condition.valueSource = 'variable';
  condition.valueVariable = source as 'currentDeptId' | 'currentUserId';
  condition.sourceField = undefined;
  condition.value = '';
}

function openSqlEditor() {
  defaultFilterSqlEditorRef.value?.open();
}

const sqlDialogFields = computed(() =>
  props.targetFields.map((field) => ({
    field: field.field,
    label: field.label,
    type: field.type,
  })),
);
</script>

<template>
  <div class="form-data-source-filter-editor">
    <div
      v-if="title || tip"
      class="mb-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
    >
      {{ title || $t('form-design.attribute.formDataFilters') }}
    </div>
    <div
      v-if="tip"
      class="mb-2 text-xs text-[var(--el-text-color-secondary)]"
    >
      {{ tip }}
    </div>

    <ElRadioGroup v-model="filterMode" size="small" class="mb-3 flex flex-wrap">
      <ElRadioButton label="conditions">
        {{ $t('form-manager.listDesign.defaultFilterModeConditions') }}
      </ElRadioButton>
      <ElRadioButton label="fieldMapping">
        {{ $t('form-design.attribute.formFilterModeFieldMapping') }}
      </ElRadioButton>
      <ElRadioButton label="sql">
        {{ $t('form-manager.listDesign.defaultFilterModeSql') }}
      </ElRadioButton>
    </ElRadioGroup>

    <!-- SQL 模式 -->
    <template v-if="filterMode === 'sql'">
      <div
        class="mb-2 w-full cursor-pointer transition-colors"
        @dblclick="openSqlEditor"
      >
        <CodeEditor
          v-model="settings.formFilterSql!"
          language="sql"
          :line-numbers="false"
          :fold-gutter="false"
          :highlight-active-line="false"
          readonly
          :placeholder="$t('form-manager.listDesign.defaultFilterSqlOpenEditor')"
          min-height="80px"
          max-height="140px"
        />
      </div>
      <div class="mb-2 flex items-center justify-between gap-2">
        <span class="text-xs text-[var(--el-text-color-placeholder)]">
          {{ $t('form-manager.listDesign.defaultFilterSqlOpenEditor') }}
        </span>
        <ElButton type="primary" size="small" @click="openSqlEditor">
          {{ $t('form-manager.listDesign.defaultFilterSqlEdit') }}
        </ElButton>
      </div>
      <DefaultFilterSqlEditorDialog
        ref="defaultFilterSqlEditorRef"
        v-model="settings.formFilterSql!"
        :fields="sqlDialogFields"
      />
    </template>

    <!-- 字段联动模式（旧版兼容） -->
    <template v-else-if="filterMode === 'fieldMapping'">
      <div class="mb-2 flex items-center justify-between">
        <span class="text-xs text-[var(--el-text-color-secondary)]">
          {{ $t('form-design.attribute.formFilterModeFieldMappingTip') }}
        </span>
        <ElButton type="primary" link size="small" @click="addFieldMappingFilter">
          {{ $t('form-design.attribute.addFilter') }}
        </ElButton>
      </div>
      <div
        v-for="(filter, filterIndex) in settings.formFilters || []"
        :key="`mapping-${filterIndex}`"
        class="mb-2 rounded border border-[var(--el-border-color)] p-2"
      >
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs text-[var(--el-text-color-secondary)]">
            {{ $t('form-design.attribute.filterCondition') }}
            {{ Number(filterIndex) + 1 }}
          </span>
          <ElButton
            type="danger"
            link
            size="small"
            :icon="Delete"
            @click="removeFieldMappingFilter(Number(filterIndex))"
          />
        </div>
        <ElFormItem
          v-if="filterNeedsValue(filter)"
          :label="$t('form-design.attribute.filterValueSource')"
          class="mb-2"
        >
          <ElSelect
            :model-value="filter.valueSource || 'field'"
            class="w-full"
            size="small"
            @change="setFilterValueSource(filter, $event)"
          >
            <ElOption
              :label="$t('form-design.attribute.filterValueSourceField')"
              value="field"
            />
            <ElOption
              :label="$t('form-design.attribute.filterValueSourceFixed')"
              value="fixed"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem
          v-if="filterNeedsValue(filter) && isFixedValueFilter(filter)"
          :label="$t('form-design.attribute.filterFixedValue')"
          class="mb-2"
        >
          <ElInput
            v-model="filter.fixedValue"
            :placeholder="
              $t('form-design.attribute.filterFixedValuePlaceholder')
            "
            clearable
            class="w-full"
            size="small"
          />
        </ElFormItem>
        <ElFormItem
          v-if="
            filterNeedsValue(filter) && !isFixedValueFilter(filter)
          "
          :label="$t('form-design.attribute.filterSourceField')"
          class="mb-2"
        >
          <ElSelect
            v-model="filter.sourceField"
            :placeholder="$t('form-design.attribute.selectSourceField')"
            filterable
            class="w-full"
            size="small"
          >
            <ElOption
              v-for="field in formFields"
              :key="field.value"
              :label="field.label"
              :value="field.value"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem
          :label="$t('form-design.attribute.filterTargetField')"
          class="mb-2"
        >
          <ElSelect
            v-model="filter.targetField"
            :placeholder="$t('form-design.attribute.selectTargetField')"
            filterable
            class="w-full"
            size="small"
            :disabled="targetFields.length === 0"
          >
            <ElOption
              v-for="field in targetFields"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('form-design.attribute.filterType')">
          <ElSelect v-model="filter.filterType" class="w-full" size="small">
            <ElOption
              v-for="op in filterOperators"
              :key="op.value"
              :label="$t(op.labelKey)"
              :value="op.value"
            />
          </ElSelect>
        </ElFormItem>
      </div>
    </template>

    <!-- 条件模式（对齐列表默认过滤） -->
    <template v-else>
      <ElRadioGroup
        v-if="(settings.formFilterConditions || []).length > 1"
        v-model="settings.formFilterLogic"
        size="small"
        class="mb-2"
      >
        <ElRadioButton label="and">
          {{ $t('form-manager.listDesign.filterLogicAnd') }}
        </ElRadioButton>
        <ElRadioButton label="or">
          {{ $t('form-manager.listDesign.filterLogicOr') }}
        </ElRadioButton>
      </ElRadioGroup>

      <div class="mb-2 flex items-center justify-between">
        <span class="text-xs text-[var(--el-text-color-secondary)]">
          {{ $t('form-design.attribute.formFilterModeConditionsTip') }}
        </span>
        <ElButton type="primary" link size="small" @click="addConditionFilter">
          {{ $t('form-design.attribute.addFilter') }}
        </ElButton>
      </div>

      <div
        v-for="(condition, index) in settings.formFilterConditions || []"
        :key="`condition-${index}`"
        class="mb-2 rounded border border-[var(--el-border-color)] p-2"
      >
        <div class="mb-2 flex items-center justify-between">
          <span class="text-xs text-[var(--el-text-color-secondary)]">
            {{ $t('form-design.attribute.filterCondition') }}
            {{ Number(index) + 1 }}
          </span>
          <ElButton
            type="danger"
            link
            size="small"
            :icon="Delete"
            @click="removeConditionFilter(Number(index))"
          />
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <ElSelect
            v-model="condition.field"
            size="small"
            class="min-w-[130px] flex-1"
            filterable
            :placeholder="$t('form-manager.listDesign.selectFilterField')"
            :disabled="targetFields.length === 0"
          >
            <ElOption
              v-for="field in targetFields"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>

          <ElSelect
            v-model="condition.operator"
            size="small"
            class="w-[110px]"
          >
            <ElOption
              v-for="op in filterOperators"
              :key="op.value"
              :label="$t(op.labelKey)"
              :value="op.value"
            />
          </ElSelect>

          <template
            v-if="operatorNeedsValue(condition.operator) && condition.field"
          >
            <ElSelect
              :model-value="getConditionValueSource(condition)"
              size="small"
              class="w-[120px]"
              @update:model-value="
                (val: string) => setConditionValueSource(condition, val)
              "
            >
              <ElOption
                :label="$t('form-manager.listDesign.filterValueTypeFixed')"
                value="fixed"
              />
              <ElOption
                :label="$t('form-design.attribute.formFilterValueSourceField')"
                value="field"
              />
              <ElOption
                :label="
                  $t('form-manager.listDesign.filterValueTypeCurrentUserId')
                "
                value="currentUserId"
              />
              <ElOption
                :label="
                  $t('form-manager.listDesign.filterValueTypeCurrentDeptId')
                "
                value="currentDeptId"
              />
            </ElSelect>

            <ElSelect
              v-if="getConditionValueSource(condition) === 'field'"
              v-model="condition.sourceField"
              size="small"
              class="min-w-[120px] flex-1"
              filterable
              :placeholder="$t('form-design.attribute.selectSourceField')"
            >
              <ElOption
                v-for="field in formFields"
                :key="field.value"
                :label="field.label"
                :value="field.value"
              />
            </ElSelect>

            <ElInput
              v-else-if="getConditionValueSource(condition) === 'fixed'"
              v-model="condition.value"
              size="small"
              class="min-w-[120px] flex-1"
              :placeholder="
                $t('form-manager.listDesign.filterValuePlaceholder')
              "
            />
          </template>
        </div>
      </div>
    </template>
  </div>
</template>
