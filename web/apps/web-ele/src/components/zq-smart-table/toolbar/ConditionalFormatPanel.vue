<script setup lang="ts">
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FilterOperator, type ConditionalFormatRule } from '#/types/zq-smart-table/table'
import { Plus, Delete } from '@element-plus/icons-vue'

const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const tableStore = useTableStore()

const operatorOptions = [
  { value: FilterOperator.Equals, label: () => t('filter.equals') },
  { value: FilterOperator.NotEquals, label: () => t('filter.notEquals') },
  { value: FilterOperator.Contains, label: () => t('filter.contains') },
  { value: FilterOperator.IsEmpty, label: () => t('filter.isEmpty') },
  { value: FilterOperator.IsNotEmpty, label: () => t('filter.isNotEmpty') },
  { value: FilterOperator.GreaterThan, label: () => t('filter.greaterThan') },
  { value: FilterOperator.LessThan, label: () => t('filter.lessThan') },
]

const bgPresets = ['#fff3cd', '#d1ecf1', '#d4edda', '#f8d7da', '#e2d9f3', '#fde2e1', '#e8f5e9', '#fff8e1']
const textPresets = ['#1f2329', '#f54a45', '#34c724', '#4e83fd', '#ff7d00', '#8777d9', '#ffffff']

function uid() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
}

function addRule() {
  const view = tableStore.activeView
  const table = tableStore.activeTable
  if (!view || !table || table.fields.length === 0) return
  if (!view.conditionalFormats) view.conditionalFormats = []
  view.conditionalFormats.push({
    id: uid(),
    fieldId: table.fields[0].id,
    operator: FilterOperator.IsNotEmpty,
    value: '',
    bgColor: '#fff3cd',
    textColor: '#1f2329',
    applyToRow: false,
  })
  tableStore.saveActiveViewConfig()
}

function removeRule(index: number) {
  const view = tableStore.activeView
  if (!view?.conditionalFormats) return
  view.conditionalFormats.splice(index, 1)
  tableStore.saveActiveViewConfig()
}

function needsValue(op: FilterOperator): boolean {
  return op !== FilterOperator.IsEmpty && op !== FilterOperator.IsNotEmpty
}
</script>

<template>
  <div v-if="tableStore.activeView && tableStore.activeTable" style="min-width: 380px;">
    <div class="text-sm font-medium mb-3" style="color: var(--zq-text-primary);">{{ t('toolbar.conditionalFormat') }}</div>

    <div v-if="!tableStore.activeView.conditionalFormats?.length" class="text-xs mb-3" style="color: var(--zq-text-placeholder);">
      {{ t('toolbar.noConditionalFormats') }}
    </div>

    <div class="space-y-4 mb-3">
      <div
        v-for="(rule, index) in (tableStore.activeView.conditionalFormats ?? [])"
        :key="rule.id"
        class="rounded-lg p-3"
        style="background: var(--zq-bg-secondary); border: 1px solid var(--zq-border-color-light);"
      >
        <!-- Rule header -->
        <div class="flex items-center justify-between mb-2">
          <span class="text-xs font-medium" style="color: var(--zq-text-secondary);">{{ t('toolbar.rule') }} {{ index + 1 }}</span>
          <div class="flex items-center gap-2">
            <el-switch v-model="rule.applyToRow" size="small" />
            <span class="text-xs" style="color: var(--zq-text-secondary);">{{ t('toolbar.applyToRow') }}</span>
            <el-button size="small" text type="danger" @click="removeRule(index)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </div>

        <!-- Condition -->
        <div class="flex items-center gap-2 mb-2 flex-wrap">
          <el-select v-model="rule.fieldId" size="small" style="width: 110px;">
            <el-option v-for="f in tableStore.activeTable!.fields" :key="f.id" :label="f.name" :value="f.id" />
          </el-select>
          <el-select v-model="rule.operator" size="small" style="width: 110px;">
            <el-option v-for="op in operatorOptions" :key="op.value" :label="op.label()" :value="op.value" />
          </el-select>
          <el-input v-if="needsValue(rule.operator)" v-model="rule.value as string" size="small" style="width: 90px;" />
        </div>

        <!-- Colors -->
        <div class="flex items-center gap-3">
          <div>
            <div class="text-[10px] mb-1" style="color: var(--zq-text-placeholder);">{{ t('toolbar.bgColor') }}</div>
            <div class="flex gap-1 flex-wrap">
              <span
                v-for="color in bgPresets" :key="color"
                class="w-5 h-5 rounded cursor-pointer ring-offset-1 transition-all"
                :style="{ background: color, outline: rule.bgColor === color ? '2px solid var(--zq-brand-color)' : 'none' }"
                @click="rule.bgColor = color"
              />
              <el-color-picker v-model="rule.bgColor" size="small" />
            </div>
          </div>
          <div>
            <div class="text-[10px] mb-1" style="color: var(--zq-text-placeholder);">{{ t('toolbar.textColor') }}</div>
            <div class="flex gap-1 flex-wrap">
              <span
                v-for="color in textPresets" :key="color"
                class="w-5 h-5 rounded cursor-pointer ring-offset-1 transition-all border"
                :style="{ background: color, outline: rule.textColor === color ? '2px solid var(--zq-brand-color)' : 'none', borderColor: 'var(--zq-border-color-light)' }"
                @click="rule.textColor = color"
              />
              <el-color-picker v-model="rule.textColor" size="small" />
            </div>
          </div>
        </div>

        <!-- Preview -->
        <div class="mt-2 px-2 py-1 rounded text-xs" :style="{ background: rule.bgColor, color: rule.textColor }">
          {{ t('toolbar.preview') }}: {{ t('table.noTitle') }}
        </div>
      </div>
    </div>

    <el-button size="small" text type="primary" @click="addRule">
      <el-icon class="mr-1"><Plus /></el-icon>
      {{ t('toolbar.addRule') }}
    </el-button>
  </div>
</template>
