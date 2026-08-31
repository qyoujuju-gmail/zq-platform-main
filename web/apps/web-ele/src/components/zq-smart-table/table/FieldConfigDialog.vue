<script setup lang="ts">
import { reactive, computed, watch, nextTick, ref } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import {
  FieldType, FIELD_TYPE_LABELS, SELECT_COLORS,
  type FieldConfig, type SelectOption, type NumberFormat,
  type CurrencySymbol, type RollupAggregation, type FieldValidation,
  type LinkType,
} from '#/types/zq-smart-table/field'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import { Plus, Delete, ArrowDown } from '@element-plus/icons-vue'
import { getFieldListApi, getRecordListApi } from '#/api/smart-table'

const props = defineProps<{
  visible: boolean
  field?: FieldConfig | null
  anchorFieldId?: string | null
  insertPosition?: 'left' | 'right'
}>()

const emit = defineEmits<{
  'update:visible': [val: boolean]
  saved: []
}>()

const { t } = useI18n()
const tableStore = useTableStore()
const nameInputRef = ref<InstanceType<typeof import('element-plus')['ElInput']> | null>(null)

const isEditMode = computed(() => !!props.field)

// --- Data sources for Link/Lookup/Rollup ---
const allTables = computed(() =>
  tableStore.tables.map((t) => ({ id: t.id, name: t.name })),
)

const currentTableLinkFields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter((f) => f.type === FieldType.Link)
})

const selectedLinkField = computed(() =>
  currentTableLinkFields.value.find((f) => f.id === form.linkFieldId),
)

const linkedTableFields = ref<{ id: string; name: string; type: string }[]>([])

// Preview data for linked table selector
const linkedTablePreviewData = ref<Record<string, any>[]>([])
const linkedTablePreviewColumns = ref<{ id: string; name: string; type: string }[]>([])

watch(
  () => selectedLinkField.value?.linkedTableId,
  async (ltId) => {
    if (!ltId) {
      linkedTableFields.value = []
      return
    }
    try {
      const fields = await getFieldListApi(ltId)
      linkedTableFields.value = fields
        .filter((f: any) => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
        .map((f: any) => ({ id: f.id, name: f.name, type: f.type }))
    } catch {
      linkedTableFields.value = []
    }
  },
  { immediate: true },
)

/** Load preview columns and data for the linked table */
async function loadLinkPreview(tableId: string) {
  if (!tableId) {
    linkedTablePreviewColumns.value = []
    linkedTablePreviewData.value = []
    return
  }
  try {
    const fields = await getFieldListApi(tableId)
    linkedTablePreviewColumns.value = fields
      .filter((f: any) => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
      .map((f: any) => ({ id: f.id, name: f.name, type: f.type }))
    const res = await getRecordListApi(tableId, null, 3)
    linkedTablePreviewData.value = res.records?.slice(0, 3).map((r: any) => r.values) ?? []
  } catch {
    linkedTablePreviewColumns.value = []
    linkedTablePreviewData.value = []
  }
}

// Watcher for Link table selection: load preview data
watch(
  () => form.linkedTableId,
  (newVal) => {
    loadLinkPreview(newVal ?? '')
    if (!newVal) {
      form.linkType = 'manyToMany'
      form.displayFieldId = ''
    }
  },
)

watch(
  () => selectedLinkField.value?.linkedTableId,
  async (ltId) => {
    if (!ltId) {
      linkedTableFields.value = []
      return
    }
    try {
      const fields = await getFieldListApi(ltId)
      linkedTableFields.value = fields
        .filter((f: any) => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
        .map((f: any) => ({ id: f.id, name: f.name, type: f.type }))
    } catch {
      linkedTableFields.value = []
    }
  },
  { immediate: true },
)

const AGGREGATION_OPTIONS: { value: RollupAggregation; labelKey: string }[] = [
  { value: 'COUNT', labelKey: 'link.aggCount' },
  { value: 'COUNTA', labelKey: 'link.aggCounta' },
  { value: 'SUM', labelKey: 'link.aggSum' },
  { value: 'AVG', labelKey: 'link.aggAvg' },
  { value: 'MIN', labelKey: 'link.aggMin' },
  { value: 'MAX', labelKey: 'link.aggMax' },
]

function uid(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
}

// --- Form state ---
const form = reactive({
  name: '',
  type: FieldType.Text as FieldType,
  options: [] as SelectOption[],
  maxRating: 5,
  description: '',
  numberFormat: 'number' as NumberFormat,
  precision: 2,
  includeTime: false,
  currencySymbol: '¥' as CurrencySymbol,
  formula: '',
  formulaResultType: 'text' as 'text' | 'number' | 'date' | 'boolean',
  multiple: false,
  regionLevel: 'district' as 'province' | 'city' | 'district',
  maxImageCount: 9,
  linkedTableId: '' as string,
  linkFieldId: '' as string,
  lookupFieldId: '' as string,
  rollupFieldId: '' as string,
  aggregation: 'COUNT' as RollupAggregation,
  linkType: 'manyToMany' as LinkType,
  displayFieldId: '' as string,
  validationEnabled: false,
  validationMin: null as number | null,
  validationMax: null as number | null,
  validationMinLength: null as number | null,
  validationMaxLength: null as number | null,
  validationPattern: '' as string,
  validationUnique: false,
  validationMessage: '' as string,
})

// Populate form when editing existing field
watch(
  () => props.field,
  (f) => {
    if (f) {
      form.name = f.name
      form.type = f.type
      form.options = f.options ? JSON.parse(JSON.stringify(f.options)) : []
      form.maxRating = f.maxRating ?? 5
      form.description = f.description ?? ''
      form.numberFormat = (f.numberFormat ?? 'number') as NumberFormat
      form.precision = f.precision ?? 2
      form.includeTime = f.includeTime ?? false
      form.currencySymbol = (f.currencySymbol ?? '¥') as CurrencySymbol
      form.formula = f.formula ?? ''
      form.formulaResultType = f.formulaResultType ?? 'text'
      form.multiple = f.multiple ?? false
      form.regionLevel = f.regionLevel ?? 'district'
      form.maxImageCount = f.maxImageCount ?? 9
      form.linkedTableId = f.linkedTableId ?? ''
      // 显式加载 Link 目标表的字段和预览数据
      if (f.linkedTableId) loadLinkPreview(f.linkedTableId)
      form.linkFieldId = f.linkFieldId ?? ''
      form.lookupFieldId = f.lookupFieldId ?? ''
      form.rollupFieldId = f.rollupFieldId ?? ''
      form.aggregation = f.aggregation ?? 'COUNT'
      form.linkType = (f as any).linkType ?? 'manyToMany'
      form.displayFieldId = (f as any).displayFieldId ?? ''
      const v = f.validation
      form.validationEnabled = !!v
      form.validationMin = v?.min ?? null
      form.validationMax = v?.max ?? null
      form.validationMinLength = v?.minLength ?? null
      form.validationMaxLength = v?.maxLength ?? null
      form.validationPattern = v?.pattern ?? ''
      form.validationUnique = v?.unique ?? false
      form.validationMessage = v?.message ?? ''
    } else {
      form.name = ''
      form.type = FieldType.Text
      form.options = []
      form.maxRating = 5
      form.description = ''
      form.numberFormat = 'number'
      form.precision = 2
      form.includeTime = false
      form.currencySymbol = '¥'
      form.formula = ''
      form.formulaResultType = 'text'
      form.multiple = false
      form.regionLevel = 'district'
      form.maxImageCount = 9
      form.linkedTableId = ''
      form.linkFieldId = ''
      form.lookupFieldId = ''
      form.rollupFieldId = ''
      form.aggregation = 'COUNT'
      form.validationEnabled = false
      form.validationMin = null
      form.validationMax = null
      form.validationMinLength = null
      form.validationMaxLength = null
      form.validationPattern = ''
      form.validationUnique = false
      form.validationMessage = ''
    }
    nextTick(() => nameInputRef.value?.focus())
  },
  { immediate: true },
)

// Reset form when dialog opens
watch(() => props.visible, (v) => {
  if (v) {
    nextTick(() => nameInputRef.value?.focus())
  }
})

// --- Field type groups ---
const fieldTypeGroups = computed(() => [
  {
    label: t('table.fieldGroupBasic'),
    types: [
      FieldType.Text, FieldType.RichText, FieldType.Number,
      FieldType.SingleSelect, FieldType.MultiSelect, FieldType.Date, FieldType.Checkbox,
    ],
  },
  {
    label: t('table.fieldGroupAdvanced'),
    types: [
      FieldType.Person, FieldType.User, FieldType.Department,
      FieldType.URL, FieldType.Email, FieldType.Phone,
      FieldType.Rating, FieldType.Progress, FieldType.Currency,
      FieldType.Attachment, FieldType.Image, FieldType.Location,
      FieldType.Region, FieldType.Formula, FieldType.Link,
      FieldType.Lookup, FieldType.Rollup,
    ],
  },
  {
    label: t('table.fieldGroupSystem'),
    types: [
      FieldType.CreatedTime, FieldType.ModifiedTime,
      FieldType.CreatedBy, FieldType.ModifiedBy, FieldType.AutoNumber,
    ],
  },
])

const linkTypeOptions = [
  { value: 'oneToOne' as const, labelKey: 'link.type_oneToOne', descKey: 'link.typeOneToOneDesc' },
  { value: 'oneToMany' as const, labelKey: 'link.type_oneToMany', descKey: 'link.typeOneToManyDesc' },
  { value: 'manyToOne' as const, labelKey: 'link.type_manyToOne', descKey: 'link.typeManyToOneDesc' },
  { value: 'manyToMany' as const, labelKey: 'link.type_manyToMany', descKey: 'link.typeManyToManyDesc' },
]

// --- Type-specific config helpers ---
const needsOptions = computed(() =>
  form.type === FieldType.SingleSelect || form.type === FieldType.MultiSelect,
)

function addOption() {
  form.options.push({
    id: uid(),
    label: '',
    color: SELECT_COLORS[form.options.length % SELECT_COLORS.length],
  })
}

function removeOption(index: number) {
  form.options.splice(index, 1)
}

const VALIDATABLE_TYPES = new Set([
  FieldType.Text, FieldType.Number, FieldType.URL, FieldType.Email,
  FieldType.Phone, FieldType.Currency, FieldType.Progress,
  FieldType.Location,
])

const isNumericField = computed(() =>
  [FieldType.Number, FieldType.Currency, FieldType.Progress].includes(form.type),
)

const isTextLikeField = computed(() =>
  [FieldType.Text, FieldType.URL, FieldType.Email, FieldType.Phone, FieldType.Location].includes(form.type),
)

// Formula helpers
const formulaInputRef = ref<any>(null)
const showFormulaFunctions = ref(false)

const insertableFields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter(
    (f) => f.type !== FieldType.Formula && f.id !== props.field?.id,
  )
})

const FORMULA_FUNCTIONS = [
  { name: 'IF', syntax: 'IF(condition, value_if_true, value_if_false)', desc: '' },
  { name: 'AND', syntax: 'AND(expr1, expr2, ...)', desc: '' },
  { name: 'OR', syntax: 'OR(expr1, expr2, ...)', desc: '' },
  { name: 'NOT', syntax: 'NOT(expr)', desc: '' },
  { name: 'CONCATENATE', syntax: 'CONCATENATE(str1, str2, ...)', desc: '' },
  { name: 'ABS', syntax: 'ABS(number)', desc: '' },
  { name: 'ROUND', syntax: 'ROUND(number, digits)', desc: '' },
  { name: 'CEIL', syntax: 'CEIL(number)', desc: '' },
  { name: 'FLOOR', syntax: 'FLOOR(number)', desc: '' },
  { name: 'MOD', syntax: 'MOD(number, divisor)', desc: '' },
  { name: 'POWER', syntax: 'POWER(base, exp)', desc: '' },
  { name: 'SQRT', syntax: 'SQRT(number)', desc: '' },
  { name: 'UPPER', syntax: 'UPPER(text)', desc: '' },
  { name: 'LOWER', syntax: 'LOWER(text)', desc: '' },
  { name: 'LEN', syntax: 'LEN(text)', desc: '' },
  { name: 'LEFT', syntax: 'LEFT(text, count)', desc: '' },
  { name: 'RIGHT', syntax: 'RIGHT(text, count)', desc: '' },
  { name: 'MID', syntax: 'MID(text, start, length)', desc: '' },
  { name: 'TRIM', syntax: 'TRIM(text)', desc: '' },
  { name: 'NOW', syntax: 'NOW()', desc: '' },
  { name: 'TODAY', syntax: 'TODAY()', desc: '' },
  { name: 'DATEDIFF', syntax: 'DATEDIFF(date1, date2, unit)', desc: '' },
  { name: 'DATEADD', syntax: 'DATEADD(date, amount, unit)', desc: '' },
  { name: 'MIN', syntax: 'MIN(num1, num2, ...)', desc: '' },
  { name: 'MAX', syntax: 'MAX(num1, num2, ...)', desc: '' },
  { name: 'SUM', syntax: 'SUM(num1, num2, ...)', desc: '' },
  { name: 'AVERAGE', syntax: 'AVERAGE(num1, num2, ...)', desc: '' },
]

function insertFieldRef(fieldName: string) {
  form.formula += `{${fieldName}}`
}

function insertFunction(funcName: string) {
  form.formula += `${funcName}()`
}

function buildValidation(): FieldValidation | undefined {
  if (!form.validationEnabled) return undefined
  const v: FieldValidation = {}
  if (form.validationMin != null) v.min = form.validationMin
  if (form.validationMax != null) v.max = form.validationMax
  if (form.validationMinLength != null) v.minLength = form.validationMinLength
  if (form.validationMaxLength != null) v.maxLength = form.validationMaxLength
  if (form.validationPattern) v.pattern = form.validationPattern
  if (form.validationUnique) v.unique = true
  if (form.validationMessage) v.message = form.validationMessage
  if (Object.keys(v).length === 0) return undefined
  return v
}

function buildFieldConfig(): FieldConfig {
  const field: FieldConfig = {
    id: uid(),
    name: form.name,
    type: form.type,
    width: 150,
    visible: true,
    required: false,
    description: form.description || undefined,
  }
  if (needsOptions.value) field.options = [...form.options]
  if (form.type === FieldType.Rating) field.maxRating = form.maxRating
  if (form.type === FieldType.Number) {
    field.numberFormat = form.numberFormat
    field.precision = form.precision
  }
  if (form.type === FieldType.Date) field.includeTime = form.includeTime
  if (form.type === FieldType.Currency) {
    field.currencySymbol = form.currencySymbol
    field.precision = form.precision
  }
  if (form.type === FieldType.Formula) {
    field.formula = form.formula
    field.formulaResultType = form.formulaResultType
  }
  if (form.type === FieldType.User || form.type === FieldType.Department) {
    field.multiple = form.multiple
  }
  if (form.type === FieldType.Region) field.regionLevel = form.regionLevel
  if (form.type === FieldType.Image) field.maxImageCount = form.maxImageCount
  if (form.type === FieldType.Link) {
    field.linkedTableId = form.linkedTableId
    field.linkType = form.linkType
    if (form.displayFieldId) field.displayFieldId = form.displayFieldId
  }
  if (form.type === FieldType.Lookup) {
    field.linkFieldId = form.linkFieldId
    field.lookupFieldId = form.lookupFieldId
  }
  if (form.type === FieldType.Rollup) {
    field.linkFieldId = form.linkFieldId
    field.rollupFieldId = form.rollupFieldId
    field.aggregation = form.aggregation
  }
  field.validation = buildValidation()
  return field
}

function handleConfirm() {
  const name = form.name.trim()
  if (!name) return

  if (isEditMode.value && props.field) {
    const updates: Partial<FieldConfig> = {
      name,
      type: form.type,
      description: form.description || undefined,
    }
    if (needsOptions.value) updates.options = [...form.options]
    if (form.type === FieldType.Rating) updates.maxRating = form.maxRating
    if (form.type === FieldType.Number) {
      updates.numberFormat = form.numberFormat
      updates.precision = form.precision
    }
    if (form.type === FieldType.Date) updates.includeTime = form.includeTime
    if (form.type === FieldType.Currency) {
      updates.currencySymbol = form.currencySymbol
      updates.precision = form.precision
    }
    if (form.type === FieldType.Formula) {
      updates.formula = form.formula
      updates.formulaResultType = form.formulaResultType
    }
    if (form.type === FieldType.User || form.type === FieldType.Department) {
      updates.multiple = form.multiple
    }
    if (form.type === FieldType.Region) updates.regionLevel = form.regionLevel
    if (form.type === FieldType.Image) updates.maxImageCount = form.maxImageCount
    if (form.type === FieldType.Link) {
      updates.linkedTableId = form.linkedTableId
      ;(updates as any).linkType = form.linkType
      if (form.displayFieldId) (updates as any).displayFieldId = form.displayFieldId
    }
    if (form.type === FieldType.Lookup) {
      updates.linkFieldId = form.linkFieldId
      updates.lookupFieldId = form.lookupFieldId
    }
    if (form.type === FieldType.Rollup) {
      updates.linkFieldId = form.linkFieldId
      updates.rollupFieldId = form.rollupFieldId
      updates.aggregation = form.aggregation
    }
    updates.validation = buildValidation()
    tableStore.updateFieldFull(props.field.id, updates)
  } else {
    const field = buildFieldConfig()
    if (props.anchorFieldId && props.insertPosition) {
      tableStore.insertField(field, props.anchorFieldId, props.insertPosition)
    } else {
      tableStore.addField(field)
    }
  }

  emit('saved')
  emit('update:visible', false)
}

function handleClose() {
  emit('update:visible', false)
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="isEditMode ? t('table.editField') : t('table.addField')"
    width="680px"
    :close-on-click-modal="false"
    @update:model-value="handleClose"
  >
    <div class="zq-field-dialog-body">
      <!-- LEFT PANEL: Field Type Selector -->
      <div class="zq-field-dialog-types">
        <div class="zq-field-dialog-types-header">
          {{ t('table.fieldType') }}
        </div>
        <div class="zq-field-dialog-types-scroll">
          <div v-for="group in fieldTypeGroups" :key="group.label" class="mb-2">
            <div class="zq-field-dialog-group-label">{{ group.label }}</div>
            <div
              v-for="type in group.types"
              :key="type"
              class="zq-field-dialog-type-item"
              :class="{ 'is-active': form.type === type }"
              @click="form.type = type"
            >
              <FieldIcon :type="type" :size="16" />
              <span class="truncate">{{ t(FIELD_TYPE_LABELS[type]) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- RIGHT PANEL: Field Configuration -->
      <div class="zq-field-dialog-config">
        <div class="zq-field-dialog-config-scroll">
          <!-- Field Name -->
          <div class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.fieldName') }}</div>
            <el-input
              ref="nameInputRef"
              v-model="form.name"
              size="default"
              :placeholder="t('table.fieldName')"
              @keyup.enter="handleConfirm"
            />
          </div>

          <!-- Select Options -->
          <div v-if="needsOptions" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.fieldOptions') }}</div>
            <div v-for="(opt, idx) in form.options" :key="opt.id" class="zq-field-option-row">
              <el-popover trigger="click" :width="196" placement="bottom-start">
                <template #reference>
                  <span
                    class="w-4 h-4 rounded-full inline-block cursor-pointer border flex-shrink-0"
                    :style="{ background: opt.color, borderColor: opt.color }"
                  />
                </template>
                <div class="grid grid-cols-6 gap-1.5 p-1">
                  <span
                    v-for="c in SELECT_COLORS"
                    :key="c"
                    class="w-5 h-5 rounded-full cursor-pointer border-2 transition-transform hover:scale-110"
                    :style="{ background: c, borderColor: opt.color === c ? 'var(--zq-brand-color)' : 'transparent' }"
                    @click="opt.color = c"
                  />
                </div>
              </el-popover>
              <el-input v-model="opt.label" size="default" :placeholder="`${t('table.fieldOptions')} ${idx + 1}`" class="flex-1" />
              <el-button size="small" text type="danger" @click="removeOption(idx)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
            <el-button size="small" text type="primary" @click="addOption">
              <el-icon class="mr-1"><Plus /></el-icon>
              {{ t('common.add') }}
            </el-button>
          </div>

          <!-- Number format -->
          <div v-if="form.type === FieldType.Number" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.numberFormat') }}</div>
            <el-select v-model="form.numberFormat" size="default" class="w-full">
              <el-option value="number" :label="t('table.numberFormatNumber')" />
              <el-option value="currency" :label="t('table.numberFormatCurrency')" />
              <el-option value="percent" :label="t('table.numberFormatPercent')" />
              <el-option value="yuan" :label="t('table.numberFormatYuan')" />
            </el-select>
            <div class="zq-field-dialog-section-label mt-3">{{ t('table.precision') }}</div>
            <el-input-number v-model="form.precision" :min="0" :max="8" size="default" controls-position="right" class="w-full" />
          </div>

          <!-- Date -->
          <div v-if="form.type === FieldType.Date" class="zq-field-dialog-section">
            <div class="flex items-center justify-between">
              <span class="zq-field-dialog-section-label mb-0">{{ t('table.includeTime') }}</span>
              <el-switch v-model="form.includeTime" size="default" />
            </div>
          </div>

          <!-- Rating -->
          <div v-if="form.type === FieldType.Rating" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.maxRating') }}</div>
            <el-input-number v-model="form.maxRating" :min="1" :max="10" size="default" controls-position="right" />
          </div>

          <!-- Currency -->
          <div v-if="form.type === FieldType.Currency" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.currencySymbol') }}</div>
            <el-select v-model="form.currencySymbol" size="default" class="w-full">
              <el-option value="¥" :label="t('table.currencyCNY')" />
              <el-option value="$" :label="t('table.currencyUSD')" />
              <el-option value="€" :label="t('table.currencyEUR')" />
              <el-option value="£" :label="t('table.currencyGBP')" />
              <el-option value="₩" :label="t('table.currencyKRW')" />
            </el-select>
            <div class="zq-field-dialog-section-label mt-3">{{ t('table.precision') }}</div>
            <el-input-number v-model="form.precision" :min="0" :max="8" size="default" controls-position="right" class="w-full" />
          </div>

          <!-- Formula -->
          <div v-if="form.type === FieldType.Formula" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('formula.availableFields') }}</div>
            <div class="flex flex-wrap gap-1.5 mb-3">
              <span
                v-for="f in insertableFields"
                :key="f.id"
                class="inline-flex items-center px-2 py-0.5 rounded text-xs cursor-pointer transition-colors hover:opacity-80"
                style="background: var(--zq-brand-color-light); color: var(--zq-brand-color);"
                @click="insertFieldRef(f.name)"
              >
                {{ f.name }}
              </span>
            </div>
            <div class="zq-field-dialog-section-label">{{ t('table.formulaExpression') }}</div>
            <el-input
              ref="formulaInputRef"
              v-model="form.formula"
              size="default"
              type="textarea"
              :rows="3"
              :placeholder="t('formula.placeholder')"
              style="font-family: monospace;"
            />
            <div class="mt-2">
              <div
                class="zq-field-dialog-section-label cursor-pointer select-none flex items-center gap-1"
                @click="showFormulaFunctions = !showFormulaFunctions"
              >
                <el-icon :size="10" :class="{ 'rotate-90': showFormulaFunctions }" style="transition: transform 0.15s;"><ArrowDown /></el-icon>
                {{ t('formula.functionReference') }}
              </div>
              <div v-if="showFormulaFunctions" class="mt-1 max-h-[160px] overflow-auto rounded p-2 border" style="background: var(--zq-bg-secondary);">
                <div
                  v-for="fn in FORMULA_FUNCTIONS"
                  :key="fn.name"
                  class="text-xs py-0.5 cursor-pointer rounded px-1 hover:bg-black/5 dark:hover:bg-white/10 transition-colors"
                  @click="insertFunction(fn.name)"
                >
                  <code class="font-mono" style="color: var(--zq-brand-color);">{{ fn.syntax }}</code>
                </div>
              </div>
            </div>
            <div class="zq-field-dialog-section-label mt-3">{{ t('table.formulaResultType') }}</div>
            <el-select v-model="form.formulaResultType" size="default" class="w-full">
              <el-option value="text" :label="t('formula.resultText')" />
              <el-option value="number" :label="t('formula.resultNumber')" />
              <el-option value="date" :label="t('formula.resultDate')" />
              <el-option value="boolean" :label="t('formula.resultBoolean')" />
            </el-select>
          </div>

          <!-- User / Department: multiple toggle -->
          <div v-if="form.type === FieldType.User || form.type === FieldType.Department" class="zq-field-dialog-section">
            <div class="flex items-center justify-between">
              <span class="zq-field-dialog-section-label mb-0">{{ t('table.multipleSelect') }}</span>
              <el-switch v-model="form.multiple" size="default" />
            </div>
          </div>

          <!-- Region -->
          <div v-if="form.type === FieldType.Region" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.regionLevel') }}</div>
            <el-select v-model="form.regionLevel" size="default" class="w-full">
              <el-option value="province" :label="t('table.regionProvince')" />
              <el-option value="city" :label="t('table.regionCity')" />
              <el-option value="district" :label="t('table.regionDistrict')" />
            </el-select>
          </div>

          <!-- Image -->
          <div v-if="form.type === FieldType.Image" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.maxImageCount') }}</div>
            <el-input-number v-model="form.maxImageCount" :min="1" :max="50" size="default" controls-position="right" class="w-full" />
          </div>

          <!-- Link -->
          <div v-if="form.type === FieldType.Link" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('link.targetTable') }}</div>
            <el-select v-model="form.linkedTableId" size="default" class="w-full" :placeholder="t('link.selectTable')" filterable>
              <el-option
                v-for="tb in allTables.filter(t => t.id !== tableStore.activeTable?.id)"
                :key="tb.id" :label="tb.name" :value="tb.id"
              />
            </el-select>

            <!-- Linked table preview row -->
            <div v-if="linkedTablePreviewColumns.length > 0 && linkedTablePreviewData.length > 0" class="linked-table-preview mt-2">
              <div class="preview-table">
                <div class="preview-row preview-header-row">
                  <div
                    v-for="col in linkedTablePreviewColumns.slice(0, 5)"
                    :key="col.id"
                    class="preview-cell preview-header-cell"
                  >
                    {{ col.name }}
                  </div>
                </div>
                <div v-for="(row, ri) in linkedTablePreviewData.slice(0, 1)" :key="ri" class="preview-row">
                  <div
                    v-for="col in linkedTablePreviewColumns.slice(0, 5)"
                    :key="col.id"
                    class="preview-cell preview-data-cell"
                  >
                    {{ (row || {})[col.id] ?? '' }}
                  </div>
                </div>
              </div>
            </div>

            <!-- Link type: 2x2 card grid -->
            <div class="zq-field-dialog-section-label mt-4">{{ t('link.typeLabel') }}</div>
            <div class="link-type-grid">
              <div
                v-for="opt in linkTypeOptions"
                :key="opt.value"
                class="link-type-card"
                :class="{ 'is-active': form.linkType === opt.value }"
                @click="form.linkType = opt.value"
              >
                <div class="link-type-card-title">{{ t(opt.labelKey) }}</div>
                <div class="link-type-card-desc">{{ t(opt.descKey) }}</div>
              </div>
            </div>

            <!-- Display field selector -->
            <div class="zq-field-dialog-section-label mt-4">{{ t('link.displayField') }}</div>
            <el-select v-model="form.displayFieldId" size="default" class="w-full" :placeholder="t('link.displayFieldPlaceholder')" clearable filterable>
              <el-option
                v-for="f in linkedTablePreviewColumns"
                :key="f.id" :label="f.name" :value="f.id"
              />
            </el-select>
          </div>

          <!-- Lookup -->
          <div v-if="form.type === FieldType.Lookup" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('link.linkField') }}</div>
            <el-select v-model="form.linkFieldId" size="default" class="w-full" :placeholder="t('link.selectLinkField')">
              <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
            </el-select>
            <template v-if="form.linkFieldId">
              <div class="zq-field-dialog-section-label mt-3">{{ t('link.lookupField') }}</div>
              <el-select v-model="form.lookupFieldId" size="default" class="w-full" :placeholder="t('link.selectField')">
                <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
              </el-select>
            </template>
          </div>

          <!-- Rollup -->
          <div v-if="form.type === FieldType.Rollup" class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('link.linkField') }}</div>
            <el-select v-model="form.linkFieldId" size="default" class="w-full" :placeholder="t('link.selectLinkField')">
              <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
            </el-select>
            <template v-if="form.linkFieldId">
              <div class="zq-field-dialog-section-label mt-3">{{ t('link.rollupField') }}</div>
              <el-select v-model="form.rollupFieldId" size="default" class="w-full" :placeholder="t('link.selectField')">
                <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
              </el-select>
              <div class="zq-field-dialog-section-label mt-3">{{ t('link.aggregation') }}</div>
              <el-select v-model="form.aggregation" size="default" class="w-full">
                <el-option v-for="agg in AGGREGATION_OPTIONS" :key="agg.value" :label="t(agg.labelKey)" :value="agg.value" />
              </el-select>
            </template>
          </div>

          <!-- Validation Rules -->
          <div v-if="VALIDATABLE_TYPES.has(form.type)" class="zq-field-dialog-section">
            <div class="flex items-center justify-between">
              <span class="zq-field-dialog-section-label mb-0">{{ t('validation.title') }}</span>
              <el-switch v-model="form.validationEnabled" size="default" />
            </div>
            <div v-if="form.validationEnabled" class="space-y-3 rounded-lg p-3 mt-2" style="background: var(--zq-bg-secondary);">
              <template v-if="isNumericField">
                <div class="flex items-center gap-3">
                  <div class="flex-1">
                    <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.min') }}</div>
                    <el-input-number v-model="form.validationMin" size="default" controls-position="right" class="w-full" :placeholder="t('validation.noLimit')" />
                  </div>
                  <div class="flex-1">
                    <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.max') }}</div>
                    <el-input-number v-model="form.validationMax" size="default" controls-position="right" class="w-full" :placeholder="t('validation.noLimit')" />
                  </div>
                </div>
              </template>
              <template v-if="isTextLikeField">
                <div class="flex items-center gap-3">
                  <div class="flex-1">
                    <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.minLength') }}</div>
                    <el-input-number v-model="form.validationMinLength" :min="0" size="default" controls-position="right" class="w-full" />
                  </div>
                  <div class="flex-1">
                    <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.maxLength') }}</div>
                    <el-input-number v-model="form.validationMaxLength" :min="0" size="default" controls-position="right" class="w-full" />
                  </div>
                </div>
              </template>
              <div v-if="isTextLikeField">
                <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.pattern') }}</div>
                <el-input v-model="form.validationPattern" size="default" :placeholder="t('validation.patternPlaceholder')" style="font-family: monospace;" />
              </div>
              <div class="flex items-center justify-between">
                <span class="text-xs" style="color: var(--zq-text-placeholder);">{{ t('validation.unique') }}</span>
                <el-switch v-model="form.validationUnique" size="default" />
              </div>
              <div>
                <div class="text-xs mb-1" style="color: var(--zq-text-placeholder);">{{ t('validation.customMessage') }}</div>
                <el-input v-model="form.validationMessage" size="default" :placeholder="t('validation.customMessagePlaceholder')" />
              </div>
            </div>
          </div>

          <!-- Description -->
          <div class="zq-field-dialog-section">
            <div class="zq-field-dialog-section-label">{{ t('table.fieldDescription') }}</div>
            <el-input
              v-model="form.description"
              size="default"
              type="textarea"
              :rows="2"
              :placeholder="t('table.fieldDescription')"
            />
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <el-button @click="handleClose">{{ t('common.cancel') }}</el-button>
      <el-button type="primary" :disabled="!form.name.trim()" @click="handleConfirm">
        {{ isEditMode ? t('common.save') : t('table.createField') }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.zq-field-dialog-body {
  display: flex;
  gap: 0;
  height: 520px;
  border-top: 1px solid var(--zq-border-color-light);
  margin: 0 -20px;
}

/* Left panel: type selector */
.zq-field-dialog-types {
  width: 200px;
  flex-shrink: 0;
  border-right: 1px solid var(--zq-border-color-light);
  display: flex;
  flex-direction: column;
}

.zq-field-dialog-types-header {
  padding: 12px 16px 8px;
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--zq-text-placeholder);
  flex-shrink: 0;
}

.zq-field-dialog-types-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 12px;
}

.zq-field-dialog-group-label {
  font-size: 10px;
  font-weight: 500;
  padding: 6px 8px 4px;
  color: var(--zq-text-placeholder);
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

.zq-field-dialog-type-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: var(--zq-text-primary);
  transition: all 0.12s;
  margin-bottom: 1px;
}

.zq-field-dialog-type-item:hover {
  background: var(--zq-bg-cell-hover, rgba(0,0,0,0.04));
}

.zq-field-dialog-type-item.is-active {
  background: var(--zq-brand-color-light, #e8f0fe);
  color: var(--zq-brand-color);
  font-weight: 500;
}

/* Right panel: configuration */
.zq-field-dialog-config {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.zq-field-dialog-config-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}

.zq-field-dialog-section {
  margin-bottom: 18px;
}

.zq-field-dialog-section:last-child {
  margin-bottom: 0;
}

.zq-field-dialog-section-label {
  font-size: 12px;
  font-weight: 500;
  margin-bottom: 6px;
  color: var(--zq-text-secondary);
}

.zq-field-option-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

/* Link type cards */
.link-type-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.link-type-card {
  border: 1px solid var(--zq-border-color-light, #e5e7eb);
  border-radius: 8px;
  padding: 10px 12px;
  cursor: pointer;
  transition: all 0.15s;
  background: var(--zq-bg-color, #fff);
}

.link-type-card:hover {
  border-color: var(--zq-brand-color, #4e83fd);
  background: var(--zq-brand-color-light, #eef3ff);
}

.link-type-card.is-active {
  border-color: var(--zq-brand-color, #4e83fd);
  background: var(--zq-brand-color-light, #eef3ff);
  box-shadow: 0 0 0 1px var(--zq-brand-color, #4e83fd);
}

.link-type-card-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--zq-text-primary, #1f2937);
  margin-bottom: 2px;
}

.link-type-card-desc {
  font-size: 11px;
  color: var(--zq-text-placeholder, #9ca3af);
  line-height: 1.3;
}

/* Linked table preview */
.linked-table-preview {
  border: 1px solid var(--zq-border-color-light, #e5e7eb);
  border-radius: 6px;
  overflow: hidden;
  font-size: 11px;
}

.preview-table {
  width: 100%;
}

.preview-row {
  display: flex;
  border-bottom: 1px solid var(--zq-border-color-light, #e5e7eb);
}

.preview-row:last-child {
  border-bottom: none;
}

.preview-header-row {
  background: var(--zq-bg-secondary, #f9fafb);
}

.preview-cell {
  flex: 1;
  min-width: 0;
  padding: 4px 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  border-right: 1px solid var(--zq-border-color-light, #e5e7eb);
}

.preview-cell:last-child {
  border-right: none;
}

.preview-header-cell {
  font-weight: 600;
  color: var(--zq-text-secondary, #6b7280);
}

.preview-data-cell {
  color: var(--zq-text-primary, #1f2937);
}

@media (prefers-color-scheme: dark) {
  .link-type-card {
    border-color: var(--zq-border-color-light, #374151);
    background: var(--zq-bg-color, #1f2937);
  }
  .link-type-card:hover,
  .link-type-card.is-active {
    background: rgba(78, 131, 253, 0.08);
  }
}
</style>
