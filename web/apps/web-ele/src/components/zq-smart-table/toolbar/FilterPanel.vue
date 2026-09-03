<script setup lang="ts">
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FilterOperator, type FieldConfig } from '#/types/zq-smart-table/table'
import { FieldType } from '#/types/zq-smart-table/field'
import { Plus, Delete } from '@element-plus/icons-vue'

const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const tableStore = useTableStore()

const operatorOptions = [
  { value: FilterOperator.Contains, label: () => t('filter.contains') },
  { value: FilterOperator.NotContains, label: () => t('filter.notContains') },
  { value: FilterOperator.Equals, label: () => t('filter.equals') },
  { value: FilterOperator.NotEquals, label: () => t('filter.notEquals') },
  { value: FilterOperator.IsEmpty, label: () => t('filter.isEmpty') },
  { value: FilterOperator.IsNotEmpty, label: () => t('filter.isNotEmpty') },
  { value: FilterOperator.GreaterThan, label: () => t('filter.greaterThan') },
  { value: FilterOperator.LessThan, label: () => t('filter.lessThan') },
]

function addFilter() {
  const view = tableStore.activeView
  const table = tableStore.activeTable
  if (!view || !table || table.fields.length === 0) return
  view.filters.push({
    fieldId: table.fields[0].id,
    operator: FilterOperator.Contains,
    value: '',
  })
  tableStore.saveActiveViewConfig()
}

function removeFilter(index: number) {
  const view = tableStore.activeView
  if (!view) return
  view.filters.splice(index, 1)
  tableStore.saveActiveViewConfigAndReload()
}

function toggleLogic() {
  const view = tableStore.activeView
  if (!view) return
  view.filterLogic = view.filterLogic === 'or' ? 'and' : 'or'
  tableStore.saveActiveViewConfigAndReload()
}

function getField(fieldId: string): FieldConfig | undefined {
  return tableStore.activeTable?.fields.find((f) => f.id === fieldId)
}

/** 判断字段类型是否应使用下拉选而非自由输入 */
function isSelectFieldType(fieldType: FieldType): boolean {
  return fieldType === FieldType.SingleSelect || fieldType === FieldType.MultiSelect
}

function getSelectOptions(field: FieldConfig): { id: string; label: string }[] {
  return field.options ?? []
}

/** 字段/运算符变更时仅保存配置，不触发 reload（避免弹窗关闭） */
function onFieldChange() {
  tableStore.saveActiveViewConfig()
}

/** 筛选值变更后保存并刷新数据 */
function onValueChange() {
  tableStore.saveActiveViewConfigAndReload()
}
</script>

<template>
  <div v-if="tableStore.activeView && tableStore.activeTable">
    <div class="text-sm font-medium mb-3" style="color: var(--zq-text-primary);">{{ t('toolbar.filter') }}</div>

    <div v-if="tableStore.activeView.filters.length > 0" class="space-y-2 mb-2">
      <div
        v-for="(filter, index) in tableStore.activeView.filters"
        :key="index"
        class="flex items-center gap-2"
      >
        <!-- AND/OR logic badge -->
        <div class="w-10 flex-shrink-0 flex items-center justify-center">
          <span
            v-if="index === 0"
            class="text-xs"
            style="color: var(--zq-text-placeholder);"
          >{{ t('filter.where') }}</span>
          <button
            v-else
            class="text-xs font-semibold px-1.5 py-0.5 rounded cursor-pointer transition-colors"
            :style="{ background: 'var(--zq-brand-color-light)', color: 'var(--zq-brand-color)', border: 'none' }"
            @click="toggleLogic"
          >
            {{ tableStore.activeView.filterLogic === 'and' ? t('filter.and') : t('filter.or') }}
          </button>
        </div>

        <el-select v-model="filter.fieldId" size="small" style="width: 110px;" @change="onFieldChange">
          <el-option
            v-for="field in tableStore.activeTable.fields"
            :key="field.id"
            :label="field.name"
            :value="field.id"
          />
        </el-select>

        <el-select v-model="filter.operator" size="small" style="width: 100px;" @change="onFieldChange">
          <el-option
            v-for="op in operatorOptions"
            :key="op.value"
            :label="op.label()"
            :value="op.value"
          />
        </el-select>

        <!-- 字段类型感知的筛选值输入 -->
        <template v-if="filter.operator !== FilterOperator.IsEmpty && filter.operator !== FilterOperator.IsNotEmpty">
          <!-- 单选/多选用下拉选项 (选标签作为筛选值,后端自动解析为ID) -->
          <el-select
            v-if="getField(filter.fieldId) && isSelectFieldType(getField(filter.fieldId)!.type)"
            v-model="filter.value"
            size="small"
            style="width: 110px;"
            clearable
            :placeholder="t('filter.selectValue')"
            @change="onValueChange"
          >
            <el-option
              v-for="opt in getSelectOptions(getField(filter.fieldId)!)"
              :key="opt.id"
              :label="opt.label"
              :value="opt.label"
            />
          </el-select>

          <!-- 普通字段用自由输入 -->
          <el-input
            v-else
            v-model="filter.value as string"
            size="small"
            style="width: 90px;"
            @change="onValueChange"
          />
        </template>
        <div v-else style="width: 90px;" />

        <el-button size="small" text type="danger" @click="removeFilter(index)">
          <el-icon><Delete /></el-icon>
        </el-button>
      </div>
    </div>

    <div v-else class="text-xs mb-3" style="color: var(--zq-text-placeholder);">
      {{ t('filter.noFilters') }}
    </div>

    <el-button size="small" text type="primary" @click="addFilter">
      <el-icon class="mr-1"><Plus /></el-icon>
      {{ t('toolbar.addFilter') }}
    </el-button>
  </div>
</template>
