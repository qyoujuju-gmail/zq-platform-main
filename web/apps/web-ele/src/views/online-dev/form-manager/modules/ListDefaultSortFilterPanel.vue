<script lang="ts" setup>
import type {
  DataQueryFilterCondition,
  FormViewDataQuerySettings,
} from '../utils/list-data-query-settings';

import { computed, ref } from 'vue';

import { GripVertical, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { Plus } from '@element-plus/icons-vue';
import {
  ElButton,
  ElDatePicker,
  ElInput,
  ElInputNumber,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElSelect,
} from 'element-plus';
import draggable from 'vuedraggable';

import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { RoleSelector } from '#/components/zq-form/role-selector';
import { UserSelector } from '#/components/zq-form/user-selector';
import { CodeEditor } from '#/components/zq-form/code-editor';
import { ZqCollapsePanel } from '@zq/ui';

import DefaultFilterSqlEditorDialog from '../components/DefaultFilterSqlEditorDialog.vue';
import {
  createDefaultDataQuerySettings,
  filterOperatorNeedsValue,
  getFilterValueSource,
  getFilterValueType,
  normalizeDataQuerySettings,
  setFilterValueSource,
} from '../utils/list-data-query-settings';

export interface ListDefaultSortFilterFieldOption {
  field: string;
  label: string;
  component?: string;
  options?: Array<{ label: string; value: any }>;
  formCode?: string;
  valueField?: string;
  labelField?: string;
}

const props = withDefaults(
  defineProps<{
    availableFields: ListDefaultSortFilterFieldOption[];
    /** 数据源视图隐藏 SQL 模式 */
    hideSqlMode?: boolean;
  }>(),
  {
    hideSqlMode: false,
  },
);

const settings = defineModel<FormViewDataQuerySettings>({
  default: () => createDefaultDataQuerySettings(),
});

const normalizedSettings = computed({
  get: () => normalizeDataQuerySettings(settings.value),
  set: (value) => {
    settings.value = value;
  },
});

const defaultFilterSqlEditorRef =
  ref<InstanceType<typeof DefaultFilterSqlEditorDialog>>();

const defaultFilterSqlDialogFields = computed(() =>
  props.availableFields.map((field) => ({
    field: field.field,
    label: field.label,
    type: field.component,
  })),
);

function patchSettings(partial: Partial<FormViewDataQuerySettings>) {
  normalizedSettings.value = {
    ...normalizedSettings.value,
    ...partial,
  };
}

function addSortField() {
  patchSettings({
    defaultSort: [
      ...normalizedSettings.value.defaultSort,
      { field: '', order: 'desc' },
    ],
  });
}

function removeSortField(index: number) {
  const next = [...normalizedSettings.value.defaultSort];
  next.splice(index, 1);
  patchSettings({ defaultSort: next });
}

function addFilterCondition() {
  patchSettings({
    defaultFilters: [
      ...normalizedSettings.value.defaultFilters,
      {
        field: '',
        operator: 'eq',
        value: '',
        valueType: 'fixed',
      },
    ],
  });
}

function removeFilterCondition(index: number) {
  const next = [...normalizedSettings.value.defaultFilters];
  next.splice(index, 1);
  patchSettings({ defaultFilters: next });
}

function openDefaultFilterSqlEditor() {
  defaultFilterSqlEditorRef.value?.open();
}

function getFilterFieldConfig(fieldName: string) {
  return props.availableFields.find((field) => field.field === fieldName);
}

function getFilterFieldOptions(fieldName: string) {
  return getFilterFieldConfig(fieldName)?.options || [];
}

function updateFilterCondition(
  index: number,
  patch: Partial<DataQueryFilterCondition>,
) {
  const next = normalizedSettings.value.defaultFilters.map((item, idx) =>
    idx === index ? { ...item, ...patch } : item,
  );
  patchSettings({ defaultFilters: next });
}
</script>

<template>
  <ZqCollapsePanel :default-expanded="false">
      <template #title="{ expanded }">
        <span class="flex w-full items-center justify-between gap-2">
          <span>{{ $t('form-manager.listDesign.defaultSortField') }}</span>
          <ElButton
            v-if="expanded"
            type="primary"
            link
            size="small"
            :icon="Plus"
            @click.stop="addSortField"
          >
            {{ $t('form-manager.listDesign.addSortField') }}
          </ElButton>
        </span>
      </template>
      <div
        v-if="normalizedSettings.defaultSort.length === 0"
        class="list-data-query-empty"
      >
        {{ $t('form-manager.listDesign.defaultSortEmpty') }}
      </div>
      <draggable
        v-else
        :model-value="normalizedSettings.defaultSort"
        item-key="field"
        handle=".drag-handle"
        class="space-y-2"
        @update:model-value="patchSettings({ defaultSort: $event })"
      >
        <template #item="{ element, index }">
          <div
            class="border-border bg-background flex items-center gap-2 rounded border p-2"
          >
            <div
              class="drag-handle text-muted-foreground hover:text-foreground cursor-move"
            >
              <GripVertical class="h-4 w-4" />
            </div>
            <ElSelect
              :model-value="element.field"
              size="small"
              style="width: 140px"
              :placeholder="$t('form-manager.listDesign.selectSortField')"
              @update:model-value="
                patchSettings({
                  defaultSort: normalizedSettings.defaultSort.map((item, idx) =>
                    idx === index ? { ...item, field: $event } : item,
                  ),
                })
              "
            >
              <ElOption
                v-for="field in availableFields"
                :key="field.field"
                :label="`${field.label} (${field.field})`"
                :value="field.field"
              />
            </ElSelect>
            <ElSelect
              :model-value="element.order"
              class="flex-1"
              size="small"
              @update:model-value="
                patchSettings({
                  defaultSort: normalizedSettings.defaultSort.map((item, idx) =>
                    idx === index
                      ? { ...item, order: $event as 'asc' | 'desc' }
                      : item,
                  ),
                })
              "
            >
              <ElOption
                :label="$t('form-manager.listDesign.ascending')"
                value="asc"
              />
              <ElOption
                :label="$t('form-manager.listDesign.descending')"
                value="desc"
              />
            </ElSelect>
            <ElButton
              type="danger"
              size="small"
              :icon="Trash2"
              circle
              @click="removeSortField(index)"
            />
          </div>
        </template>
      </draggable>
    </ZqCollapsePanel>

    <ZqCollapsePanel :default-expanded="false">
      <template #title="{ expanded }">
        <span class="flex w-full items-center justify-between gap-2">
          <span>{{ $t('form-manager.listDesign.defaultFilterConditions') }}</span>
          <span v-if="expanded" @click.stop>
            <ElRadioGroup
              v-if="!props.hideSqlMode"
              :model-value="normalizedSettings.defaultFilterMode"
              size="small"
              @update:model-value="
                patchSettings({ defaultFilterMode: $event as 'conditions' | 'sql' })
              "
            >
              <ElRadioButton label="conditions">
                {{ $t('form-manager.listDesign.defaultFilterModeConditions') }}
              </ElRadioButton>
              <ElRadioButton label="sql">
                {{ $t('form-manager.listDesign.defaultFilterModeSql') }}
              </ElRadioButton>
            </ElRadioGroup>
            <span v-else class="text-xs text-[var(--el-text-color-secondary)]">
              {{ $t('form-manager.listDesign.defaultFilterModeConditions') }}
            </span>
          </span>
        </span>
      </template>

      <template
        v-if="
          !props.hideSqlMode &&
          normalizedSettings.defaultFilterMode === 'sql'
        "
      >
        <div class="mb-2 flex items-center justify-between gap-2">
          <span class="text-xs text-[var(--el-text-color-secondary)]">
            {{ $t('form-manager.listDesign.defaultFilterSqlOpenEditor') }}
          </span>
          <ElButton
            type="primary"
            link
            size="small"
            :icon="Plus"
            @click="openDefaultFilterSqlEditor"
          >
            {{ $t('form-manager.listDesign.defaultFilterSqlEdit') }}
          </ElButton>
        </div>
        <div
          v-if="!normalizedSettings.defaultFilterSql?.trim()"
          class="list-data-query-empty cursor-pointer"
          @dblclick="openDefaultFilterSqlEditor"
        >
          {{ $t('form-manager.listDesign.defaultFilterSqlEmpty') }}
        </div>
        <div
          v-else
          class="w-full cursor-pointer transition-colors"
          @dblclick="openDefaultFilterSqlEditor"
        >
          <CodeEditor
            :model-value="normalizedSettings.defaultFilterSql"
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
      </template>

      <template v-else>
        <div class="mb-2 flex items-center justify-between gap-2">
          <ElRadioGroup
            v-if="normalizedSettings.defaultFilters.length > 1"
            :model-value="normalizedSettings.defaultFilterLogic"
            size="small"
            @update:model-value="
              patchSettings({ defaultFilterLogic: $event as 'and' | 'or' })
            "
          >
            <ElRadioButton label="and">
              {{ $t('form-manager.listDesign.filterLogicAnd') }}
            </ElRadioButton>
            <ElRadioButton label="or">
              {{ $t('form-manager.listDesign.filterLogicOr') }}
            </ElRadioButton>
          </ElRadioGroup>
          <span v-else />
          <ElButton
            type="primary"
            link
            size="small"
            :icon="Plus"
            @click="addFilterCondition"
          >
            {{ $t('form-manager.listDesign.addFilterCondition') }}
          </ElButton>
        </div>

        <div
          v-if="normalizedSettings.defaultFilters.length === 0"
          class="list-data-query-empty"
        >
          {{ $t('form-manager.listDesign.defaultFilterEmpty') }}
        </div>

        <div
          v-for="(condition, index) in normalizedSettings.defaultFilters"
          :key="index"
          class="border-border bg-background mb-2 flex flex-wrap items-center gap-2 rounded border p-2"
        >
          <ElSelect
            :model-value="condition.field"
            size="small"
            style="width: 130px"
            :placeholder="$t('form-manager.listDesign.selectFilterField')"
            @update:model-value="updateFilterCondition(index, { field: $event })"
          >
            <ElOption
              v-for="field in availableFields"
              :key="field.field"
              :label="`${field.label} (${field.field})`"
              :value="field.field"
            />
          </ElSelect>
          <ElSelect
            :model-value="condition.operator"
            size="small"
            style="width: 110px"
            @update:model-value="updateFilterCondition(index, { operator: $event })"
          >
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorEq')"
              value="eq"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorNe')"
              value="ne"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorGt')"
              value="gt"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorGte')"
              value="gte"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorLt')"
              value="lt"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorLte')"
              value="lte"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorLike')"
              value="like"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorIn')"
              value="in"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorNull')"
              value="null"
            />
            <ElOption
              :label="$t('form-manager.listDesign.filterOperatorNotNull')"
              value="not_null"
            />
          </ElSelect>

          <template
            v-if="filterOperatorNeedsValue(condition.operator) && condition.field"
          >
            <ElSelect
              :model-value="getFilterValueSource(condition)"
              size="small"
              style="width: 120px"
              @update:model-value="
                setFilterValueSource(condition, $event);
                updateFilterCondition(index, { ...condition });
              "
            >
              <ElOption
                :label="$t('form-manager.listDesign.filterValueTypeFixed')"
                value="fixed"
              />
              <ElOption
                :label="$t('form-manager.listDesign.filterValueTypeCurrentUserId')"
                value="currentUserId"
              />
              <ElOption
                :label="$t('form-manager.listDesign.filterValueTypeCurrentDeptId')"
                value="currentDeptId"
              />
            </ElSelect>

            <template v-if="getFilterValueSource(condition) === 'fixed'">
              <ElSelect
                v-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'boolean'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 80px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              >
                <ElOption label="true" value="true" />
                <ElOption label="false" value="false" />
              </ElSelect>
              <ElInputNumber
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'number'
                "
                :model-value="condition.value ? Number(condition.value) : undefined"
                size="small"
                class="flex-1"
                style="min-width: 100px"
                controls-position="right"
                @update:model-value="
                  updateFilterCondition(index, {
                    value:
                      $event !== undefined && $event !== null
                        ? String($event)
                        : '',
                  })
                "
              />
              <ElSelect
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'select'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 100px"
                clearable
                :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              >
                <ElOption
                  v-for="opt in getFilterFieldOptions(condition.field)"
                  :key="opt.value"
                  :label="opt.label"
                  :value="String(opt.value)"
                />
              </ElSelect>
              <ElDatePicker
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'date'
                "
                :model-value="condition.value"
                type="date"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                value-format="YYYY-MM-DD"
                :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
                @update:model-value="updateFilterCondition(index, { value: $event || '' })"
              />
              <ElDatePicker
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'datetime'
                "
                :model-value="condition.value"
                type="datetime"
                size="small"
                class="flex-1"
                style="min-width: 180px"
                value-format="YYYY-MM-DD HH:mm:ss"
                :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
                @update:model-value="updateFilterCondition(index, { value: $event || '' })"
              />
              <ElDatePicker
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'time'
                "
                :model-value="condition.value"
                type="datetime"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                value-format="HH:mm:ss"
                :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
                @update:model-value="updateFilterCondition(index, { value: $event || '' })"
              />
              <UserSelector
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'user'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
              <DeptSelector
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'dept'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
              <PostSelector
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'post'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
              <RoleSelector
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'role'
                "
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 140px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
              <FormSelector
                v-else-if="
                  getFilterValueType(getFilterFieldConfig(condition.field)) ===
                  'form-selector'
                "
                :model-value="condition.value"
                :form-code="getFilterFieldConfig(condition.field)?.formCode"
                :value-field="
                  getFilterFieldConfig(condition.field)?.valueField || 'id'
                "
                :label-field="
                  getFilterFieldConfig(condition.field)?.labelField || 'name'
                "
                size="small"
                class="flex-1"
                style="min-width: 140px"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
              <ElInput
                v-else
                :model-value="condition.value"
                size="small"
                class="flex-1"
                style="min-width: 100px"
                :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
                @update:model-value="updateFilterCondition(index, { value: $event })"
              />
            </template>
          </template>

          <ElInput
            v-else-if="filterOperatorNeedsValue(condition.operator)"
            :model-value="condition.value"
            size="small"
            class="flex-1"
            style="min-width: 100px"
            :placeholder="$t('form-manager.listDesign.filterValuePlaceholder')"
            @update:model-value="updateFilterCondition(index, { value: $event })"
          />

          <ElButton
            type="danger"
            size="small"
            :icon="Trash2"
            circle
            @click="removeFilterCondition(index)"
          />
        </div>
      </template>
    </ZqCollapsePanel>

    <DefaultFilterSqlEditorDialog
      ref="defaultFilterSqlEditorRef"
      :model-value="normalizedSettings.defaultFilterSql"
      :fields="defaultFilterSqlDialogFields"
      @update:model-value="patchSettings({ defaultFilterSql: $event })"
    />
</template>

<style scoped>
.list-data-query-empty {
  border: 1px dashed var(--el-border-color);
  border-radius: 4px;
  padding: 12px;
  text-align: center;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
