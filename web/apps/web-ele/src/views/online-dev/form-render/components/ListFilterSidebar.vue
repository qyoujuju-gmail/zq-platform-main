<script lang="ts" setup>
import { computed, nextTick } from 'vue';

import { $t } from '@vben/locales';

import {
  ElDatePicker,
  ElForm,
  ElFormItem,
  ElInput,
  ElOption,
  ElSelect,
} from 'element-plus';

import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';

import {
  isQuerySelectFilterable,
  isSidebarFacetFillHeight,
  isSidebarOptionsTreeStyle,
  resolveFilterFieldsForDisplay,
} from '../utils/list-filter-fields';
import SidebarFilterFacet from './SidebarFilterFacet.vue';

export interface SplitSidebarConfig {
  width?: number;
  minWidth?: number;
  maxWidth?: number;
  collapsible?: boolean;
  defaultCollapsed?: boolean;
  submitMode?: 'auto' | 'manual';
  showReset?: boolean;
  showRightSearch?: boolean;
  title?: string;
}

const props = withDefaults(
  defineProps<{
    fields: any[];
    dynamicOptions?: Record<string, any[]>;
    config?: SplitSidebarConfig;
    modelValue?: Record<string, any>;
    formCode?: string;
    /** 侧栏重置时递增，用于清空选项组件内搜索框 */
    facetResetKey?: number;
    /** 嵌入 FuPage 左侧时仅渲染表单区，布局与折叠由 FuPage 负责 */
    embedded?: boolean;
  }>(),
  {
    dynamicOptions: () => ({}),
    config: () => ({}),
    modelValue: () => ({}),
    facetResetKey: 0,
    embedded: false,
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: Record<string, any>): void;
  (e: 'search'): void;
  (e: 'reset'): void;
}>();

const displayFields = computed(() =>
  resolveFilterFieldsForDisplay(props.fields, props.dynamicOptions),
);

const isAutoSubmit = computed(() => props.config?.submitMode === 'auto');

const hasFillHeightField = computed(() =>
  displayFields.value.some(
    (field) =>
      isSidebarOptionsTreeStyle(field.sidebarDisplayStyle) &&
      isSidebarFacetFillHeight(field),
  ),
);

function updateField(field: string, value: any) {
  emit('update:modelValue', { ...props.modelValue, [field]: value });
}

/** 变更即查询：字段变更后自动触发；点击查询：仅 header 查询按钮 / 回车 */
function onFieldChange() {
  if (isAutoSubmit.value) {
    nextTick(() => emit('search'));
  }
}

function handleSearch() {
  emit('search');
}
</script>

<template>
  <div
    :class="
      embedded
        ? 'flex h-full min-h-0 flex-col overflow-hidden'
        : 'border-border bg-card flex shrink-0 flex-col border-r'
    "
  >
    <div
      :class="
        embedded
          ? [
              'flex min-h-0 flex-col gap-4',
              hasFillHeightField
                ? 'h-full overflow-hidden'
                : 'h-full overflow-y-auto',
            ]
          : 'min-h-0 flex-1 overflow-auto px-3 py-3'
      "
    >
      <template v-for="field in displayFields" :key="field.field">
        <SidebarFilterFacet
          v-if="isSidebarOptionsTreeStyle(field.sidebarDisplayStyle)"
          :field="field"
          :form-code="formCode"
          :facet-reset-key="facetResetKey"
          :model-value="modelValue[field.field]"
          @update:model-value="updateField(field.field, $event)"
          @change="onFieldChange"
        />
        <ElForm
          v-else
          class="sidebar-filter-form shrink-0"
          label-position="top"
          size="default"
          @submit.prevent
        >
          <ElFormItem :label="field.label" class="sidebar-filter-form-item !mb-3">
            <ElInput
              v-if="!field.component || field.component === 'input'"
              :model-value="modelValue[field.field]"
              :placeholder="field.label"
              size="default"
              clearable
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
              @keyup.enter="handleSearch"
              @clear="onFieldChange"
            />
            <ElSelect
              v-else-if="field.component === 'select'"
              :model-value="modelValue[field.field]"
              :placeholder="field.label"
              size="default"
              clearable
              :filterable="isQuerySelectFilterable(field)"
              :multiple="field.multiple"
              collapse-tags
              collapse-tags-tooltip
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
              @clear="onFieldChange"
            >
              <ElOption
                v-for="opt in field.options"
                :key="String(opt.value)"
                :label="opt.label"
                :value="opt.value"
              />
            </ElSelect>
            <ElDatePicker
              v-else-if="
                field.component === 'date' || field.component === 'date-picker'
              "
              :model-value="modelValue[field.field]"
              size="default"
              :type="
                field.type === 'range'
                  ? field.showTime
                    ? 'datetimerange'
                    : 'daterange'
                  : field.showTime
                    ? 'datetime'
                    : 'date'
              "
              :placeholder="field.label"
              :start-placeholder="$t('common.startDate')"
              :end-placeholder="$t('common.endDate')"
              :format="field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'"
              :value-format="
                field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'
              "
              clearable
              class="w-full!"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
              @clear="onFieldChange"
            />
            <UserSelector
              v-else-if="
                field.component === 'user-selector' ||
                field.component === 'user-select'
              "
              :model-value="modelValue[field.field]"
              :placeholder="field.label"
              multiple
              clearable
              collapse-tags
              collapse-tags-tooltip
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
            />
            <DeptSelector
              v-else-if="
                field.component === 'dept-selector' ||
                field.component === 'dept-select' ||
                field.component === 'department-selector'
              "
              :model-value="modelValue[field.field]"
              :placeholder="field.label"
              multiple
              clearable
              collapse-tags
              collapse-tags-tooltip
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
            />
            <FormSelector
              v-else-if="
                field.component === 'form-selector' ||
                field.originalComponent === 'form-selector'
              "
              :model-value="modelValue[field.field]"
              :form-code="field.formCode"
              :value-field="field.valueField || 'id'"
              :label-field="field.labelField || 'name'"
              :placeholder="field.label"
              multiple
              clearable
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
            />
            <TableSelector
              v-else-if="
                field.component === 'table-selector' ||
                field.originalComponent === 'table-selector'
              "
              :model-value="modelValue[field.field]"
              :data-source-type="field.dataSourceType || 'static'"
              :form-code="field.formCode"
              :dict-code="field.dictCode"
              :data-source-code="field.dataSourceCode"
              :value-field="field.valueField || 'id'"
              :label-field="field.labelField || 'name'"
              :columns="field.columns"
              :search-fields="field.searchFields"
              :placeholder="field.label"
              multiple
              clearable
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
            />
            <ElInput
              v-else
              :model-value="modelValue[field.field]"
              :placeholder="field.label"
              size="default"
              clearable
              class="w-full"
              @update:model-value="updateField(field.field, $event)"
              @change="onFieldChange"
              @keyup.enter="handleSearch"
              @clear="onFieldChange"
            />
          </ElFormItem>
        </ElForm>
      </template>
    </div>
  </div>
</template>

<style scoped>
.sidebar-filter-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.sidebar-filter-form :deep(.el-form-item__label) {
  padding-left: 0;
  margin-bottom: 8px;
  line-height: 20px;
  font-size: 14px;
}

.sidebar-filter-form :deep(.el-form-item__content) {
  margin-left: 0 !important;
}
</style>
