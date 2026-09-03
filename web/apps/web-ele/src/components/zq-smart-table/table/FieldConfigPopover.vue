<script setup lang="ts">
import { reactive, computed, watch, nextTick, ref } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType, FIELD_TYPE_LABELS, SELECT_COLORS, type FieldConfig, type SelectOption, type NumberFormat, type CurrencySymbol, type RollupAggregation, type FieldValidation } from '#/types/zq-smart-table/field'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import { Plus, Delete, ArrowDown } from '@element-plus/icons-vue'
import { getFieldListApi } from '#/api/smart-table'

const props = defineProps<{
  /** null = add mode, FieldConfig = edit mode */
  field?: FieldConfig | null
  anchorFieldId?: string | null
  insertPosition?: 'left' | 'right'
}>()

const emit = defineEmits<{
  close: []
  saved: []
}>()

const { t } = useI18n()
const tableStore = useTableStore()
const nameInputRef = ref<InstanceType<typeof import('element-plus')['ElInput']> | null>(null)

const isEditMode = computed(() => !!props.field)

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

const linkedTablePreviewColumns = ref<{ id: string; name: string; type: string }[]>([])

watch(
  () => form.linkedTableId,
  async (newVal) => {
    if (!newVal) {
      linkedTablePreviewColumns.value = []
      return
    }
    try {
      const fields = await getFieldListApi(newVal)
      linkedTablePreviewColumns.value = fields
        .filter((f: any) => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
        .map((f: any) => ({ id: f.id, name: f.name, type: f.type }))
    } catch {
      linkedTablePreviewColumns.value = []
    }
  },
  { immediate: true },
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
      form.linkFieldId = f.linkFieldId ?? ''
      form.lookupFieldId = f.lookupFieldId ?? ''
      form.rollupFieldId = f.rollupFieldId ?? ''
      form.aggregation = f.aggregation ?? 'COUNT'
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

const fieldTypeGroups = computed(() => [
  {
    label: t('table.fieldGroupBasic'),
    types: [FieldType.Text, FieldType.RichText, FieldType.Number, FieldType.SingleSelect, FieldType.MultiSelect, FieldType.Date, FieldType.Checkbox],
  },
  {
    label: t('table.fieldGroupAdvanced'),
    types: [FieldType.Person, FieldType.User, FieldType.Department, FieldType.URL, FieldType.Email, FieldType.Phone, FieldType.Rating, FieldType.Progress, FieldType.Currency, FieldType.Attachment, FieldType.Image, FieldType.Location, FieldType.Region, FieldType.Formula, FieldType.Link, FieldType.Lookup, FieldType.Rollup],
  },
  {
    label: t('table.fieldGroupSystem'),
    types: [FieldType.CreatedTime, FieldType.ModifiedTime, FieldType.CreatedBy, FieldType.ModifiedBy, FieldType.AutoNumber],
  },
])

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

// Formula editor helpers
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

const VALIDATABLE_TYPES = new Set([
  FieldType.Text, FieldType.Number, FieldType.URL, FieldType.Email,
  FieldType.Phone, FieldType.Currency, FieldType.Progress,
  FieldType.Location,
])

const isNumericField = computed(() =>
  [FieldType.Number, FieldType.Currency, FieldType.Progress].includes(form.type)
)

const isTextLikeField = computed(() =>
  [FieldType.Text, FieldType.URL, FieldType.Email, FieldType.Phone, FieldType.Location].includes(form.type)
)

function insertFieldRef(fieldName: string) {
  form.formula += `{${fieldName}}`
}

function insertFunction(funcName: string) {
  form.formula += `${funcName}()`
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
    if (needsOptions.value) {
      updates.options = [...form.options]
    }
    if (form.type === FieldType.Rating) {
      updates.maxRating = form.maxRating
    }
    if (form.type === FieldType.Number) {
      updates.numberFormat = form.numberFormat
      updates.precision = form.precision
    }
    if (form.type === FieldType.Date) {
      updates.includeTime = form.includeTime
    }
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
    if (form.type === FieldType.Region) {
      updates.regionLevel = form.regionLevel
    }
    if (form.type === FieldType.Image) {
      updates.maxImageCount = form.maxImageCount
    }
    if (form.type === FieldType.Link) {
      updates.linkedTableId = form.linkedTableId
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
    const field: FieldConfig = {
      id: uid(),
      name,
      type: form.type,
      width: 150,
      visible: true,
      required: false,
      description: form.description || undefined,
    }
    if (needsOptions.value) {
      field.options = [...form.options]
    }
    if (form.type === FieldType.Rating) {
      field.maxRating = form.maxRating
    }
    if (form.type === FieldType.Number) {
      field.numberFormat = form.numberFormat
      field.precision = form.precision
    }
    if (form.type === FieldType.Date) {
      field.includeTime = form.includeTime
    }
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
    if (form.type === FieldType.Region) {
      field.regionLevel = form.regionLevel
    }
    if (form.type === FieldType.Image) {
      field.maxImageCount = form.maxImageCount
    }
    if (form.type === FieldType.Link) {
      field.linkedTableId = form.linkedTableId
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
    if (props.anchorFieldId && props.insertPosition) {
      tableStore.insertField(field, props.anchorFieldId, props.insertPosition)
    } else {
      tableStore.addField(field)
    }
  }

  emit('saved')
  emit('close')
}

const configAreaRef = ref<HTMLElement | null>(null)

function selectType(type: FieldType) {
  form.type = type
  const typesWithConfig = [
    FieldType.SingleSelect, FieldType.MultiSelect, FieldType.Number, FieldType.Date,
    FieldType.Rating, FieldType.Currency, FieldType.Formula,
    FieldType.User, FieldType.Department, FieldType.Region, FieldType.Image,
    FieldType.Link, FieldType.Lookup, FieldType.Rollup,
  ]
  if (typesWithConfig.includes(type)) {
    nextTick(() => configAreaRef.value?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
  }
}
</script>

<template>
  <div class="zq-field-config-popover" style="width: 320px;">
    <!-- Header -->
    <div class="px-4 pt-3 pb-2 text-xs font-semibold" style="color: var(--zq-text-secondary);">
      {{ isEditMode ? t('table.editField') : t('table.addField') }}
    </div>

    <!-- Field Name -->
    <div class="px-4 pb-2">
      <el-input
        ref="nameInputRef"
        v-model="form.name"
        size="small"
        :placeholder="t('table.fieldName')"
        @keyup.enter="handleConfirm"
      />
    </div>

    <!-- Field Type Selector -->
    <div class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.fieldType') }}
      </div>
      <div v-for="group in fieldTypeGroups" :key="group.label" class="mb-2">
        <div class="text-[10px] mb-1 px-1" style="color: var(--zq-text-placeholder);">{{ group.label }}</div>
        <div class="flex flex-wrap gap-1">
          <div
            v-for="type in group.types"
            :key="type"
            class="flex items-center gap-1 px-2 py-1 rounded cursor-pointer text-[11px] transition-colors"
            :class="form.type === type ? 'zq-field-type-active' : 'hover:bg-black/4 dark:hover:bg-white/6'"
            :style="form.type === type ? { background: 'var(--zq-brand-color-light)', color: 'var(--zq-brand-color)' } : { color: 'var(--zq-text-primary)' }"
            @click="selectType(type)"
          >
            <FieldIcon :type="type" :size="12" />
            <span class="truncate">{{ t(FIELD_TYPE_LABELS[type]) }}</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Type-specific config area -->
    <div ref="configAreaRef" />

    <!-- Options for Select types -->
    <div v-if="needsOptions" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.fieldOptions') }}
      </div>
      <div v-for="(opt, idx) in form.options" :key="opt.id" class="flex items-center gap-1.5 mb-1.5">
        <el-popover trigger="click" :width="196" placement="bottom-start">
          <template #reference>
            <span
              class="w-3.5 h-3.5 rounded-full flex-shrink-0 cursor-pointer border"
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
        <el-input v-model="opt.label" size="small" :placeholder="`${t('table.fieldOptions')} ${idx + 1}`" class="flex-1" />
        <el-icon class="cursor-pointer flex-shrink-0 hover:opacity-70" :size="14" style="color: var(--zq-text-placeholder);" @click="removeOption(idx)">
          <Delete />
        </el-icon>
      </div>
      <div
        class="flex items-center gap-1 text-[11px] cursor-pointer py-1 hover:opacity-70"
        style="color: var(--zq-brand-color);"
        @click="addOption"
      >
        <el-icon :size="12"><Plus /></el-icon>
        {{ t('common.add') }}
      </div>
    </div>

    <!-- Number format config -->
    <div v-if="form.type === FieldType.Number" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.numberFormat') }}
      </div>
      <el-select v-model="form.numberFormat" size="small" class="w-full" popper-class="zq-field-popover-select">
        <el-option value="number" :label="t('table.numberFormatNumber')" />
        <el-option value="currency" :label="t('table.numberFormatCurrency')" />
        <el-option value="percent" :label="t('table.numberFormatPercent')" />
        <el-option value="yuan" :label="t('table.numberFormatYuan')" />
      </el-select>
      <div class="text-[11px] font-medium mb-1.5 mt-2" style="color: var(--zq-text-placeholder);">
        {{ t('table.precision') }}
      </div>
      <el-input-number v-model="form.precision" :min="0" :max="8" size="small" controls-position="right" class="w-full" />
    </div>

    <!-- Date config -->
    <div v-if="form.type === FieldType.Date" class="px-4 pb-2">
      <div class="flex items-center justify-between">
        <span class="text-[11px] font-medium" style="color: var(--zq-text-placeholder);">
          {{ t('table.includeTime') }}
        </span>
        <el-switch v-model="form.includeTime" size="small" />
      </div>
    </div>

    <!-- Rating max -->
    <div v-if="form.type === FieldType.Rating" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.maxRating') }}
      </div>
      <el-input-number v-model="form.maxRating" :min="1" :max="10" size="small" controls-position="right" />
    </div>

    <!-- Currency config -->
    <div v-if="form.type === FieldType.Currency" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.currencySymbol') }}
      </div>
      <el-select v-model="form.currencySymbol" size="small" class="w-full" popper-class="zq-field-popover-select">
        <el-option value="¥" :label="t('table.currencyCNY')" />
        <el-option value="$" :label="t('table.currencyUSD')" />
        <el-option value="€" :label="t('table.currencyEUR')" />
        <el-option value="£" :label="t('table.currencyGBP')" />
        <el-option value="₩" :label="t('table.currencyKRW')" />
      </el-select>
      <div class="text-[11px] font-medium mb-1.5 mt-2" style="color: var(--zq-text-placeholder);">
        {{ t('table.precision') }}
      </div>
      <el-input-number v-model="form.precision" :min="0" :max="8" size="small" controls-position="right" class="w-full" />
    </div>

    <!-- Formula config -->
    <div v-if="form.type === FieldType.Formula" class="px-4 pb-2 space-y-2">
      <!-- Available fields -->
      <div>
        <div class="text-[11px] font-medium mb-1" style="color: var(--zq-text-placeholder);">
          {{ t('formula.availableFields') }}
        </div>
        <div class="flex flex-wrap gap-1 max-h-[80px] overflow-auto">
          <span
            v-for="f in insertableFields"
            :key="f.id"
            class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] cursor-pointer transition-colors hover:opacity-80"
            style="background: var(--zq-brand-color-light); color: var(--zq-brand-color);"
            @click="insertFieldRef(f.name)"
          >
            {{ f.name }}
          </span>
        </div>
      </div>
      <!-- Formula input -->
      <div>
        <div class="text-[11px] font-medium mb-1" style="color: var(--zq-text-placeholder);">
          {{ t('table.formulaExpression') }}
        </div>
        <el-input
          ref="formulaInputRef"
          v-model="form.formula"
          size="small"
          type="textarea"
          :rows="3"
          :placeholder="t('formula.placeholder')"
          style="font-family: monospace;"
        />
      </div>
      <!-- Function reference -->
      <div>
        <div
          class="text-[11px] font-medium cursor-pointer flex items-center gap-1"
          style="color: var(--zq-text-placeholder);"
          @click="showFormulaFunctions = !showFormulaFunctions"
        >
          <el-icon :size="10"><ArrowDown /></el-icon>
          {{ t('formula.functionReference') }}
        </div>
        <div
          v-if="showFormulaFunctions"
          class="mt-1 max-h-[150px] overflow-auto rounded p-2 space-y-0.5"
          style="background: var(--zq-bg-secondary);"
        >
          <div
            v-for="fn in FORMULA_FUNCTIONS"
            :key="fn.name"
            class="flex items-center text-[10px] py-0.5 cursor-pointer rounded px-1 hover:bg-[var(--zq-bg-cell-hover)] transition-colors"
            @click="insertFunction(fn.name)"
          >
            <code class="font-mono" style="color: var(--zq-brand-color);">{{ fn.syntax }}</code>
          </div>
        </div>
      </div>
      <!-- Result type -->
      <div>
        <div class="text-[11px] font-medium mb-1" style="color: var(--zq-text-placeholder);">
          {{ t('table.formulaResultType') }}
        </div>
        <el-select v-model="form.formulaResultType" size="small" class="w-full" popper-class="zq-field-popover-select">
          <el-option value="text" :label="t('formula.resultText')" />
          <el-option value="number" :label="t('formula.resultNumber')" />
          <el-option value="date" :label="t('formula.resultDate')" />
          <el-option value="boolean" :label="t('formula.resultBoolean')" />
        </el-select>
      </div>
    </div>

    <!-- User / Department: multiple toggle -->
    <div v-if="form.type === FieldType.User || form.type === FieldType.Department" class="px-4 pb-2">
      <div class="flex items-center justify-between">
        <span class="text-[11px] font-medium" style="color: var(--zq-text-placeholder);">
          {{ t('table.multipleSelect') }}
        </span>
        <el-switch v-model="form.multiple" size="small" />
      </div>
    </div>

    <!-- Region: level config -->
    <div v-if="form.type === FieldType.Region" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.regionLevel') }}
      </div>
      <el-select v-model="form.regionLevel" size="small" class="w-full" popper-class="zq-field-popover-select">
        <el-option value="province" :label="t('table.regionProvince')" />
        <el-option value="city" :label="t('table.regionCity')" />
        <el-option value="district" :label="t('table.regionDistrict')" />
      </el-select>
    </div>

    <!-- Image: max count config -->
    <div v-if="form.type === FieldType.Image" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.maxImageCount') }}
      </div>
      <el-input-number v-model="form.maxImageCount" :min="1" :max="50" size="small" controls-position="right" class="w-full" />
    </div>

    <!-- Link config: select target table + display field -->
    <div v-if="form.type === FieldType.Link" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('link.targetTable') }}
      </div>
      <el-select v-model="form.linkedTableId" size="small" class="w-full" :placeholder="t('link.selectTable')" filterable popper-class="zq-field-popover-select">
        <el-option v-for="tb in allTables" :key="tb.id" :label="tb.name" :value="tb.id" />
      </el-select>
      <div v-if="form.linkedTableId" class="mt-2">
        <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
          {{ t('link.displayField') }}
        </div>
        <el-select v-model="form.displayFieldId" size="small" class="w-full" :placeholder="t('link.displayFieldPlaceholder')" clearable filterable popper-class="zq-field-popover-select">
          <el-option
            v-for="f in linkedTablePreviewColumns"
            :key="f.id" :label="f.name" :value="f.id"
          />
        </el-select>
      </div>
    </div>

    <!-- Lookup config: select link field + lookup field -->
    <div v-if="form.type === FieldType.Lookup" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('link.linkField') }}
      </div>
      <el-select v-model="form.linkFieldId" size="small" class="w-full" :placeholder="t('link.selectLinkField')" popper-class="zq-field-popover-select">
        <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
      </el-select>
      <template v-if="form.linkFieldId">
        <div class="text-[11px] font-medium mb-1.5 mt-2" style="color: var(--zq-text-placeholder);">
          {{ t('link.lookupField') }}
        </div>
        <el-select v-model="form.lookupFieldId" size="small" class="w-full" :placeholder="t('link.selectField')" popper-class="zq-field-popover-select">
          <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
        </el-select>
      </template>
    </div>

    <!-- Rollup config: select link field + rollup field + aggregation -->
    <div v-if="form.type === FieldType.Rollup" class="px-4 pb-2">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('link.linkField') }}
      </div>
      <el-select v-model="form.linkFieldId" size="small" class="w-full" :placeholder="t('link.selectLinkField')" popper-class="zq-field-popover-select">
        <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
      </el-select>
      <template v-if="form.linkFieldId">
        <div class="text-[11px] font-medium mb-1.5 mt-2" style="color: var(--zq-text-placeholder);">
          {{ t('link.rollupField') }}
        </div>
        <el-select v-model="form.rollupFieldId" size="small" class="w-full" :placeholder="t('link.selectField')" popper-class="zq-field-popover-select">
          <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
        </el-select>
        <div class="text-[11px] font-medium mb-1.5 mt-2" style="color: var(--zq-text-placeholder);">
          {{ t('link.aggregation') }}
        </div>
        <el-select v-model="form.aggregation" size="small" class="w-full" popper-class="zq-field-popover-select">
          <el-option v-for="agg in AGGREGATION_OPTIONS" :key="agg.value" :label="t(agg.labelKey)" :value="agg.value" />
        </el-select>
      </template>
    </div>

    <!-- Validation Rules -->
    <div v-if="VALIDATABLE_TYPES.has(form.type)" class="px-4 pb-2">
      <div class="flex items-center justify-between mb-1.5">
        <span class="text-[11px] font-medium" style="color: var(--zq-text-placeholder);">
          {{ t('validation.title') }}
        </span>
        <el-switch v-model="form.validationEnabled" size="small" />
      </div>
      <div v-if="form.validationEnabled" class="space-y-2 rounded p-2" style="background: var(--zq-bg-secondary);">
        <!-- Min / Max for numeric fields -->
        <template v-if="isNumericField">
          <div class="flex items-center gap-2">
            <div class="flex-1">
              <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.min') }}</div>
              <el-input-number v-model="form.validationMin" size="small" controls-position="right" class="w-full" :placeholder="t('validation.noLimit')" />
            </div>
            <div class="flex-1">
              <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.max') }}</div>
              <el-input-number v-model="form.validationMax" size="small" controls-position="right" class="w-full" :placeholder="t('validation.noLimit')" />
            </div>
          </div>
        </template>
        <!-- MinLength / MaxLength for text-like fields -->
        <template v-if="isTextLikeField">
          <div class="flex items-center gap-2">
            <div class="flex-1">
              <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.minLength') }}</div>
              <el-input-number v-model="form.validationMinLength" :min="0" size="small" controls-position="right" class="w-full" />
            </div>
            <div class="flex-1">
              <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.maxLength') }}</div>
              <el-input-number v-model="form.validationMaxLength" :min="0" size="small" controls-position="right" class="w-full" />
            </div>
          </div>
        </template>
        <!-- Regex pattern -->
        <div v-if="isTextLikeField">
          <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.pattern') }}</div>
          <el-input v-model="form.validationPattern" size="small" :placeholder="t('validation.patternPlaceholder')" style="font-family: monospace;" />
        </div>
        <!-- Unique -->
        <div class="flex items-center justify-between">
          <span class="text-[10px]" style="color: var(--zq-text-placeholder);">{{ t('validation.unique') }}</span>
          <el-switch v-model="form.validationUnique" size="small" />
        </div>
        <!-- Custom error message -->
        <div>
          <div class="text-[10px] mb-0.5" style="color: var(--zq-text-placeholder);">{{ t('validation.customMessage') }}</div>
          <el-input v-model="form.validationMessage" size="small" :placeholder="t('validation.customMessagePlaceholder')" />
        </div>
      </div>
    </div>

    <!-- Description -->
    <div class="px-4 pb-3">
      <div class="text-[11px] font-medium mb-1.5" style="color: var(--zq-text-placeholder);">
        {{ t('table.fieldDescription') }}
      </div>
      <el-input
        v-model="form.description"
        size="small"
        type="textarea"
        :rows="2"
        :placeholder="t('table.fieldDescription')"
      />
    </div>

    <!-- Actions -->
    <div class="flex justify-end gap-2 px-4 pb-3">
      <el-button size="small" @click="emit('close')">{{ t('common.cancel') }}</el-button>
      <el-button size="small" type="primary" :disabled="!form.name.trim()" @click="handleConfirm">
        {{ t('common.confirm') }}
      </el-button>
    </div>
  </div>
</template>

<style>
.zq-field-popover-select {
  z-index: 10001 !important;
}
</style>
