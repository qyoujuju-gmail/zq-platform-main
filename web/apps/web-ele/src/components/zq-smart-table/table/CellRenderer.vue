<script setup lang="ts">
import { computed, defineAsyncComponent, nextTick, ref, watch } from 'vue'
import { FieldType, type FieldConfig, type LinkedRecordItem } from '#/types/zq-smart-table/field'
import type { CellValue } from '#/types/zq-smart-table/table'
import dayjs from 'dayjs'
import { Link as LinkIcon, Message, PhoneFilled, ArrowRight } from '@element-plus/icons-vue'
import { $t } from '@vben/locales';
import {
  ElDatePicker,
  ElIcon,
  ElInput,
  ElOption,
  ElPopover,
  ElProgress,
  ElRate,
  ElSelect,
  ElSlider,
  ElSwitch,
  ElTag,
  ElTooltip,
} from 'element-plus'

const UserSelector = defineAsyncComponent(() => import('#/components/zq-form/user-selector/user-selector.vue'))
const DeptSelector = defineAsyncComponent(() => import('#/components/zq-form/dept-selector/dept-selector.vue'))
const RegionSelector = defineAsyncComponent(() => import('#/components/zq-form/region-selector/region-selector.vue'))
const ImageSelector = defineAsyncComponent(() => import('#/components/zq-form/image-selector/image-selector.vue'))
const FileSelector = defineAsyncComponent(() => import('#/components/zq-form/file-selector/file-selector.vue'))
const AttachmentFileDisplay = defineAsyncComponent(() => import('./AttachmentFileDisplay.vue'))
const LinkRecordSelector = defineAsyncComponent(() => import('#/components/zq-smart-table/table/LinkRecordSelector.vue'))
const RichTextEditor = defineAsyncComponent(() => import('#/components/zq-form/rich-text-editor/rich-text-editor.vue'))

function formatRelativeDate(val: string): string {
  if (!val) return ''
  const d = dayjs(val)
  if (!d.isValid()) return val
  const today = dayjs().startOf('day')
  const diff = d.startOf('day').diff(today, 'day')
  if (diff === 0) return `${$t('cellRenderer.today')} ${val}`
  if (diff === -1) return `${$t('cellRenderer.yesterday')} ${val}`
  if (diff === 1) return `${$t('cellRenderer.tomorrow')} ${val}`
  return val
}

const props = defineProps<{
  field: FieldConfig
  value: CellValue
  recordId: string
  editing: boolean
}>()

const emit = defineEmits<{
  update: [value: CellValue]
  startEdit: []
  endEdit: []
  expandLink: [recordId: string, linkedTableId: string]
  openLinkSelector: []
}>()

// --- Local edit buffer: avoid store updates per keystroke ---
const localValue = ref<CellValue>(props.value)

/**
 * Guards against double flush: Enter/Tab via keydown handler unmounts the
 * input, which triggers blur -> another commitEndEdit(). This flag prevents
 * writing the same change twice to the undo stack.
 */
let editingDirty = false
/** Track whether we've seen editing=true at least once. Prevents mount-time
 *  false triggers from the { immediate: true } watcher wiping store data. */
let hasEnteredEdit = false

watch(() => props.editing, (isEditing, wasEditing) => {
  if (isEditing) {
    hasEnteredEdit = true
    localValue.value = props.value
    editingDirty = false
    // Focus the input after DOM renders the editing template
    nextTick(focusEditingInput)
  } else if (wasEditing !== undefined && hasEnteredEdit && !editingDirty && localValue.value !== props.value) {
    // Only flush on a genuine editing=true→false transition, never on mount
    editingDirty = true
    emit('update', localValue.value)
  }
}, { immediate: true })

function focusEditingInput() {
  const cell = document.querySelector<HTMLElement>('.zq-cell-editing')
  if (!cell) return
  const input = cell.querySelector<HTMLElement>('input, textarea, [contenteditable]')
  input?.focus()
}

function commitEdit(val: CellValue) {
  localValue.value = val
  emit('update', val)
}

function commitEndEdit() {
  if (editingDirty) return
  editingDirty = true
  if (localValue.value !== props.value) {
    emit('update', localValue.value)
  }
  emit('endEdit')
}

function getOptionLabel(optionId: string): string {
  const opt = props.field.options?.find((o) => o.id === optionId)
  return opt?.label ?? String(optionId)
}

function getOptionColor(optionId: string): string {
  const opt = props.field.options?.find((o) => o.id === optionId)
  return opt?.color ?? '#bbbfc4'
}

function handleSwitchChange(val: boolean | string | number) {
  const newVal = !!val
  localValue.value = newVal
  editingDirty = true
  emit('update', newVal)
}

function handleSelectChange(val: string | number | boolean | undefined) {
  const newVal = val as CellValue
  localValue.value = newVal
  editingDirty = true
  emit('update', newVal)
}

function handleMultiSelectChange(val: string[]) {
  localValue.value = val
  editingDirty = true
  emit('update', val)
}

function handleRatingChange(val: number) {
  emit('update', val)
}

function handleNumberInput(v: string) {
  const num = v === '' ? '' : Number(v)
  emit('update', num as CellValue)
}

const AVATAR_COLORS = ['#4e83fd', '#36b37e', '#ff991f', '#f54a45', '#8777d9', '#00b8d9', '#ff6b6b', '#6554c0']
function avatarColor(name: string): string {
  let hash = 0
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash)
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length]
}

function formatNumber(val: unknown): string {
  if (val == null || val === '') return ''
  const num = Number(val)
  if (isNaN(num)) return String(val)
  const fmt = props.field.numberFormat ?? 'number'
  const precision = props.field.precision ?? 2
  switch (fmt) {
    case 'currency':
      return `¥${num.toLocaleString('zh-CN', { minimumFractionDigits: precision, maximumFractionDigits: precision })}`
    case 'percent':
      return `${num.toLocaleString('zh-CN', { minimumFractionDigits: precision, maximumFractionDigits: precision })}%`
    case 'yuan':
      return `${num.toLocaleString('zh-CN', { minimumFractionDigits: precision, maximumFractionDigits: precision })} ${$t('cellRenderer.yuan')}`
    default:
      return num.toLocaleString('zh-CN', { minimumFractionDigits: 0, maximumFractionDigits: precision })
  }
}

function formatCurrency(val: unknown, symbol: string): string {
  if (val == null || val === '') return ''
  const num = Number(val)
  if (isNaN(num)) return String(val)
  const precision = props.field.precision ?? 2
  return `${symbol}${num.toLocaleString('zh-CN', { minimumFractionDigits: precision, maximumFractionDigits: precision })}`
}

function progressColor(val: number): string {
  if (val >= 90) return '#34c724'
  if (val >= 60) return '#4e83fd'
  if (val >= 30) return '#ff7d00'
  return '#f54a45'
}

const REGION_LEVEL_MAP: Record<string, 1 | 2 | 3> = { province: 1, city: 2, district: 3 }
function toRegionLevel(level?: string): 1 | 2 | 3 {
  return REGION_LEVEL_MAP[level ?? 'district'] ?? 3
}

function cellFileIds(val: CellValue): string | string[] | undefined {
  if (!val) return undefined
  if (Array.isArray(val)) return val.map(String)
  return String(val)
}

function formatFormulaValue(val: unknown, resultType?: string): string {
  if (val == null || val === '') return ''
  switch (resultType) {
    case 'number': {
      const num = Number(val)
      return isNaN(num) ? String(val) : num.toLocaleString('zh-CN')
    }
    case 'date': {
      const d = dayjs(String(val))
      return d.isValid() ? d.format('YYYY-MM-DD') : String(val)
    }
    case 'boolean':
      return val === true || val === 'true' || val === 1 ? '✓' : '✗'
    default:
      return String(val)
  }
}

function isValidUrl(str: string): boolean {
  try { new URL(str); return true } catch { return false }
}

function isValidEmail(str: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(str)
}

function isValidPhone(str: string): boolean {
  return /^[\d\s\-+()]{5,20}$/.test(str)
}

function getUrlDomain(url: string): string {
  try { return new URL(url).hostname } catch { return url }
}

function stripHtml(html: string): string {
  const tmp = document.createElement('div')
  tmp.innerHTML = html
  return tmp.textContent || tmp.innerText || ''
}

// ============ Link field helpers ============

/** Normalize link value: supports string[], LinkedRecordItem[], or mixed */
function normalizeLinkItems(val: CellValue): LinkedRecordItem[] {
  if (!val) return []
  if (!Array.isArray(val)) return []
  return val.map((r: any) => {
    if (typeof r === 'string') return { id: r, title: r }
    if (r && typeof r === 'object' && r.id) return { id: r.id, title: r.title || r.id }
    return { id: String(r), title: String(r) }
  })
}

const linkItems = computed<LinkedRecordItem[]>(() => normalizeLinkItems(props.value))

const isSingleCardinality = computed(() => {
  const lt = (props.field as any).linkType
  return lt === 'oneToOne' || lt === 'oneToMany'
})

function removeLinkedItem(id: string) {
  const updated = linkItems.value.filter((r) => r.id !== id)
  emit('update', updated as CellValue)
}

function emitExpandRecord(recordId: string) {
  emit('expandLink', recordId, (props.field as any).linkedTableId || '')
}


const selectPopperOptions = {
  modifiers: [
    { name: 'offset', options: { offset: [0, 8] } },
  ],
}
</script>

<template>
  <!-- Text -->
  <template v-if="field.type === FieldType.Text">
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <el-tooltip v-else :content="String(value ?? '')" placement="top" :show-after="800" :disabled="!value || String(value).length < 20">
      <span class="block truncate min-h-[22px] leading-[22px]">{{ value ?? '' }}</span>
    </el-tooltip>
  </template>

  <!-- Number -->
  <template v-else-if="field.type === FieldType.Number">
    <el-input
      v-if="editing"
      :model-value="localValue != null && localValue !== '' ? String(localValue) : ''"
      size="small"
      type="number"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = (v === '' ? '' : Number(v) as CellValue) }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <span
      v-else
      class="block min-h-[22px] leading-[22px] text-right"
      :style="{ color: value != null && Number(value) > 0 ? 'var(--zq-success-color, #67c23a)' : value != null && Number(value) < 0 ? 'var(--zq-danger-color, #f56c6c)' : undefined }"
    >{{ formatNumber(value) }}</span>
  </template>

  <!-- Single Select -->
  <template v-else-if="field.type === FieldType.SingleSelect">
    <el-select
      v-if="editing"
      :model-value="value ? String(value) : undefined"
      size="small"
      :placeholder="field.name"
      clearable
      placement="bottom-start"
      popper-class="zq-select-popper"
      :teleported="true"
      :popper-options="selectPopperOptions"
      @change="(val) => { handleSelectChange(val); emit('endEdit'); }"
    >
      <el-option
        v-for="opt in field.options"
        :key="opt.id"
        :label="opt.label"
        :value="opt.id"
      >
        <div class="flex items-center gap-2">
          <span class="w-2.5 h-2.5 rounded-full inline-block" :style="{ background: opt.color }" />
          {{ opt.label }}
        </div>
      </el-option>
    </el-select>
    <div v-else class="min-h-[22px] flex items-center">
      <el-tag
        v-if="value"
        size="small"
        :color="getOptionColor(String(value))"
        effect="dark"
        round
        style="border: none; color: #fff;"
      >
        {{ getOptionLabel(String(value)) }}
      </el-tag>
    </div>
  </template>

  <!-- Multi Select -->
  <template v-else-if="field.type === FieldType.MultiSelect">
    <el-select
      v-if="editing"
      :model-value="(value as string[]) ?? []"
      size="small"
      :placeholder="field.name"
      multiple
      clearable
      placement="bottom-start"
      popper-class="zq-select-popper"
      :teleported="true"
      :popper-options="selectPopperOptions"
      @change="(val) => { handleMultiSelectChange(val); emit('endEdit'); }"
    >
      <el-option
        v-for="opt in field.options"
        :key="opt.id"
        :label="opt.label"
        :value="opt.id"
      >
        <div class="flex items-center gap-2">
          <span class="w-2.5 h-2.5 rounded-full inline-block" :style="{ background: opt.color }" />
          {{ opt.label }}
        </div>
      </el-option>
    </el-select>
    <div v-else class="flex flex-wrap gap-1 min-h-[22px] items-center">
      <el-tag
        v-for="v in ((value as string[]) ?? [])"
        :key="v"
        size="small"
        :color="getOptionColor(v)"
        effect="dark"
        round
        style="border: none; color: #fff;"
      >
        {{ getOptionLabel(v) }}
      </el-tag>
    </div>
  </template>

  <!-- Date -->
  <template v-else-if="field.type === FieldType.Date">
    <el-date-picker
      v-if="editing"
      :model-value="value ? String(value) : ''"
      :type="field.includeTime ? 'datetime' : 'date'"
      size="small"
      :placeholder="field.name"
      :value-format="field.includeTime ? 'YYYY-MM-DD HH:mm' : 'YYYY-MM-DD'"
      :format="field.includeTime ? 'YYYY-MM-DD HH:mm' : (field.dateFormat ?? 'YYYY-MM-DD')"
      @update:model-value="(v: any) => { emit('update', v); emit('endEdit') }"
    />
    <el-tooltip v-else :content="String(value ?? '')" placement="top" :show-after="800" :disabled="!value">
      <span class="block min-h-[22px] leading-[22px]">{{ value ? formatRelativeDate(String(value)) : '' }}</span>
    </el-tooltip>
  </template>

  <!-- Checkbox (rendered as switch) -->
  <template v-else-if="field.type === FieldType.Checkbox">
    <el-switch
      :model-value="!!value"
      size="small"
      @change="handleSwitchChange"
    />
  </template>

  <!-- Rating -->
  <template v-else-if="field.type === FieldType.Rating">
    <el-rate
      :model-value="Number(value ?? 0)"
      :max="field.maxRating ?? 5"
      size="small"
      :colors="['#f7ba2a', '#f7ba2a', '#f7ba2a']"
      @update:model-value="handleRatingChange"
    />
  </template>

  <!-- Progress -->
  <template v-else-if="field.type === FieldType.Progress">
    <div v-if="editing" class="w-full flex items-center gap-2">
      <el-slider
        :model-value="Number(value ?? 0)"
        :min="0"
        :max="100"
        size="small"
        style="flex: 1;"
        @update:model-value="(v: number) => { localValue = v; emit('update', v) }"
      />
      <span class="text-xs whitespace-nowrap" style="color: var(--zq-text-secondary);">{{ value ?? 0 }}%</span>
    </div>
    <div v-else class="flex items-center gap-2 w-full min-h-[22px]">
      <el-progress :percentage="Number(value ?? 0)" :stroke-width="6" :color="progressColor(Number(value ?? 0))" style="flex: 1;" :show-text="false" />
      <span class="text-xs whitespace-nowrap" style="color: var(--zq-text-secondary);">{{ value ?? 0 }}%</span>
    </div>
  </template>

  <!-- Person / User -->
  <template v-else-if="field.type === FieldType.Person || field.type === FieldType.User">
    <div v-if="editing" class="w-full" @click.stop>
      <UserSelector
        :model-value="value as string | string[] | undefined"
        :multiple="field.multiple"
        :placeholder="field.name"
        display-mode="select"
        @update:model-value="(v: any) => { localValue = v; emit('update', v) }"
      />
    </div>
    <div v-else-if="value && (Array.isArray(value) ? value.length > 0 : true)" class="w-full zq-cell-selector-readonly">
      <UserSelector
        :model-value="value as string | string[] | undefined"
        :multiple="field.multiple"
        placeholder=""
        display-mode="select"
        readonly
      />
    </div>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- Department (zq-form dept-selector) -->
  <template v-else-if="field.type === FieldType.Department">
    <div v-if="editing" class="w-full" @click.stop>
      <DeptSelector
        :model-value="value as string | string[] | undefined"
        :multiple="field.multiple"
        :placeholder="field.name"
        @update:model-value="(v: any) => { localValue = v; emit('update', v) }"
      />
    </div>
    <div v-else-if="value && (Array.isArray(value) ? value.length > 0 : true)" class="w-full zq-cell-selector-readonly">
      <DeptSelector
        :model-value="value as string | string[] | undefined"
        :multiple="field.multiple"
        placeholder=""
      />
    </div>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- Region (zq-form region-selector) -->
  <template v-else-if="field.type === FieldType.Region">
    <div v-if="editing" class="w-full" @click.stop>
      <RegionSelector
        :model-value="value as string[] | undefined"
        :level="toRegionLevel(field.regionLevel)"
        :placeholder="field.name"
        @update:model-value="(v: any) => { localValue = v; emit('update', v) }"
      />
    </div>
    <div v-else-if="value && (Array.isArray(value) ? value.length > 0 : true)" class="w-full zq-cell-selector-readonly">
      <RegionSelector
        :model-value="value as string[] | undefined"
        :level="toRegionLevel(field.regionLevel)"
        placeholder=" "
        disabled
      />
    </div>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- URL (enhanced with domain display and favicon) -->
  <template v-else-if="field.type === FieldType.URL">
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <a
      v-else-if="value && isValidUrl(String(value))"
      :href="String(value)"
      target="_blank"
      class="flex items-center gap-1.5 text-xs truncate min-h-[22px] leading-[22px]"
      style="color: var(--zq-brand-color);"
      @click.stop
    >
      <img
        :src="`https://www.google.com/s2/favicons?domain=${getUrlDomain(String(value))}&sz=16`"
        class="w-3.5 h-3.5 flex-shrink-0 rounded-sm"
        @error="(e: Event) => (e.target as HTMLImageElement).style.display = 'none'"
      />
      <span class="truncate">{{ getUrlDomain(String(value)) }}</span>
      <el-icon :size="10" class="flex-shrink-0 opacity-60"><LinkIcon /></el-icon>
    </a>
    <span v-else-if="value" class="block text-xs truncate min-h-[22px] leading-[22px]" style="color: var(--zq-text-secondary);">{{ value }}</span>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- CreatedTime / ModifiedTime -->
  <template v-else-if="field.type === FieldType.CreatedTime || field.type === FieldType.ModifiedTime">
    <span class="block truncate min-h-[22px] leading-[22px]" style="color: var(--zq-text-secondary);">{{ value ? formatRelativeDate(String(value)) : '' }}</span>
  </template>

  <!-- Email (enhanced with validation indicator) -->
  <template v-else-if="field.type === FieldType.Email">
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      :class="{ 'is-error': localValue && !isValidEmail(String(localValue)) }"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <a
      v-else-if="value && isValidEmail(String(value))"
      :href="`mailto:${value}`"
      class="flex items-center gap-1 text-xs truncate min-h-[22px] leading-[22px]"
      style="color: var(--zq-brand-color);"
      @click.stop
    >
      <el-icon :size="12" class="flex-shrink-0"><Message /></el-icon>
      <span class="truncate">{{ value }}</span>
    </a>
    <span v-else-if="value" class="block text-xs truncate min-h-[22px] leading-[22px]" style="color: var(--zq-danger-color, #f56c6c);">{{ value }}</span>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- Phone (enhanced with validation and call icon) -->
  <template v-else-if="field.type === FieldType.Phone">
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <a
      v-else-if="value && isValidPhone(String(value))"
      :href="`tel:${value}`"
      class="flex items-center gap-1 text-xs truncate min-h-[22px] leading-[22px]"
      style="color: var(--zq-brand-color);"
      @click.stop
    >
      <el-icon :size="12" class="flex-shrink-0"><PhoneFilled /></el-icon>
      <span class="truncate">{{ value }}</span>
    </a>
    <span v-else-if="value" class="block text-xs truncate min-h-[22px] leading-[22px]">{{ value }}</span>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- Currency -->
  <template v-else-if="field.type === FieldType.Currency">
    <el-input
      v-if="editing"
      :model-value="localValue != null && localValue !== '' ? String(localValue) : ''"
      size="small"
      type="number"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = (v === '' ? '' : Number(v) as CellValue) }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <span v-else class="block min-h-[22px] leading-[22px] text-right">
      {{ formatCurrency(value, field.currencySymbol ?? '¥') }}
    </span>
  </template>

  <!-- AutoNumber (read-only, auto-generated) -->
  <template v-else-if="field.type === FieldType.AutoNumber">
    <span class="block truncate min-h-[22px] leading-[22px] tabular-nums" style="color: var(--zq-text-secondary);">
      {{ value ?? '' }}
    </span>
  </template>

  <!-- Location -->
  <template v-else-if="field.type === FieldType.Location">
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <div v-else-if="value" class="flex items-center gap-1 min-h-[22px] text-xs truncate">
      <span style="color: var(--zq-brand-color);">📍</span>
      <span class="truncate">{{ value }}</span>
    </div>
    <span v-else class="block min-h-[22px]" />
  </template>

  <!-- CreatedBy / ModifiedBy (read-only) -->
  <template v-else-if="field.type === FieldType.CreatedBy || field.type === FieldType.ModifiedBy">
    <div class="flex items-center gap-1.5 min-h-[22px]">
      <span
        v-if="value"
        class="inline-flex items-center justify-center rounded-full text-white text-[10px] font-medium flex-shrink-0"
        :style="{ width: '20px', height: '20px', background: avatarColor(String(value)) }"
      >{{ String(value).charAt(0) }}</span>
      <span class="text-xs truncate" style="color: var(--zq-text-secondary);">{{ value ?? '' }}</span>
    </div>
  </template>

  <!-- Attachment (FileSelector) -->
  <template v-else-if="field.type === FieldType.Attachment">
    <div v-if="editing" class="zq-cell-file-selector" @click.stop>
      <FileSelector
        :model-value="cellFileIds(value)"
        multiple
        display-mode="popover"
        placeholder=""
        source="smart-table"
        :show-server-files="true"
        @update:model-value="(v: any) => { localValue = v; emit('update', v) }"
      />
    </div>
    <AttachmentFileDisplay
      v-else-if="value && (Array.isArray(value) ? value.length > 0 : true)"
      :file-ids="(Array.isArray(value) ? value.map(String) : [String(value)])"
    />
    <span v-else class="min-h-[22px]"></span>
  </template>

  <!-- Image (ImageSelector) -->
  <template v-else-if="field.type === FieldType.Image">
    <div v-if="editing" class="zq-cell-image-selector" @click.stop>
      <ImageSelector
        :model-value="cellFileIds(value)"
        multiple
        :size="24"
        :show-image-info="false"
        placeholder=""
        :clearable="true"
        source="smart-table"
        @update:model-value="(v: any) => { localValue = v; emit('update', v) }"
      />
    </div>
    <div v-else-if="value && (Array.isArray(value) ? value.length > 0 : true)" class="zq-cell-image-selector zq-cell-image-readonly">
      <ImageSelector
        :model-value="cellFileIds(value)"
        multiple
        :size="24"
        :show-image-info="false"
        placeholder=""
        disabled
      />
    </div>
    <span v-else class="min-h-[22px]"></span>
  </template>

  <!-- RichText (WYSIWYG editor in popover) -->
  <template v-else-if="field.type === FieldType.RichText">
    <el-popover
      v-if="editing"
      :visible="true"
      placement="bottom-start"
      :width="420"
      trigger="manual"
      popper-class="zq-richtext-cell-popover"
      :teleported="true"
      @hide="commitEndEdit()"
    >
      <template #reference>
        <span class="block truncate min-h-[22px] leading-[22px]">{{ stripHtml(String(value ?? '')) || field.name }}</span>
      </template>
      <div class="zq-richtext-cell-editor" @click.stop @mousedown.stop>
        <RichTextEditor
          :model-value="String(localValue ?? '')"
          :placeholder="field.name"
          min-height="80"
          max-height="240"
          :toolbar-config="{ groups: ['format', 'list', 'insert'], insert: { link: true, image: false, table: false, attachment: false, video: false } }"
          @update:model-value="(v: string) => { localValue = v }"
        />
        <div class="flex justify-end mt-2">
          <button class="zq-richtext-cell-done" @click="commitEndEdit()">{{ $t('common.confirm') }}</button>
        </div>
      </div>
    </el-popover>
    <el-tooltip v-else :content="stripHtml(String(value ?? ''))" placement="top" :show-after="800" :disabled="!value || stripHtml(String(value)).length < 20">
      <span class="block truncate min-h-[22px] leading-[22px]">{{ stripHtml(String(value ?? '')) }}</span>
    </el-tooltip>
  </template>

  <!-- Link -->
  <template v-else-if="field.type === FieldType.Link">
    <div v-if="editing" class="w-full min-h-[22px]" @click.stop>
      <div class="flex flex-wrap gap-1 items-center">
        <template v-for="item in linkItems" :key="item.id">
          <el-tag
            size="small"
            type="info"
            round
            closable
            @close="removeLinkedItem(item.id)"
          >
            {{ item.title }}
            <span
              class="inline-flex items-center justify-center ml-1 rounded-full cursor-pointer hover:opacity-70"
              @click.stop="emitExpandRecord(item.id)"
            >
              <el-icon :size="12"><ArrowRight /></el-icon>
            </span>
          </el-tag>
        </template>
        <el-button size="small" text @click.stop="emit('openLinkSelector')">
          {{ $t('link.selectRecords') }}
        </el-button>
      </div>
    </div>
    <div v-else class="flex flex-wrap gap-1 min-h-[22px] items-center">
      <template v-if="linkItems.length > 0">
        <ElPopover
          placement="bottom"
          :width="240"
          trigger="hover"
          popper-class="zq-link-popover-popper"
        >
          <template #reference>
            <span class="zq-link-trigger">
              <!-- oneToOne / oneToMany (single cardinality) -->
              <template v-if="isSingleCardinality">
                <ElTag size="small" type="info" round>
                  {{ linkItems[0].title }}
                </ElTag>
              </template>
              <!-- manyToOne / manyToMany (multi) -->
              <template v-else>
                <ElTag size="small" type="info" round>
                  {{ linkItems[0].title }}
                  <span
                    class="inline-flex items-center justify-center ml-1 rounded-full cursor-pointer hover:opacity-70"
                    @click.stop="emitExpandRecord(linkItems[0].id)"
                  >
                    <ElIcon :size="12"><ArrowRight /></ElIcon>
                  </span>
                </ElTag>
                <ElTag v-if="linkItems.length > 1" size="small" type="info" round class="cursor-pointer" @click.stop="emit('openLinkSelector')">
                  +{{ linkItems.length - 1 }}
                </ElTag>
              </template>
            </span>
          </template>
          <div class="zq-link-popover-list">
            <div
              v-for="item in linkItems"
              :key="item.id"
              class="zq-link-popover-item"
              @click.stop="emitExpandRecord(item.id)"
            >
              <span class="zq-link-popover-title">{{ item.title }}</span>
              <ElIcon :size="12" class="zq-link-popover-arrow"><ArrowRight /></ElIcon>
            </div>
          </div>
        </ElPopover>
      </template>
      <span v-else class="block min-h-[22px]" />
    </div>
  </template>

  <!-- Lookup (read-only) -->
  <template v-else-if="field.type === FieldType.Lookup">
    <div class="flex flex-wrap gap-1 min-h-[22px] items-center">
      <template v-if="Array.isArray(value) && value.length > 0">
        <el-tag v-for="(v, i) in (value as any[])" :key="i" size="small" type="info" round>
          {{ v ?? '' }}
        </el-tag>
      </template>
      <span v-else class="block min-h-[22px]" />
    </div>
  </template>

  <!-- Rollup (read-only) -->
  <template v-else-if="field.type === FieldType.Rollup">
    <span
      class="block truncate min-h-[22px] leading-[22px] text-right tabular-nums"
      style="color: var(--zq-text-secondary);"
    >
      {{ value ?? '' }}
    </span>
  </template>

  <!-- Formula (enhanced: format by result type) -->
  <template v-else-if="field.type === FieldType.Formula">
    <span
      class="block truncate min-h-[22px] leading-[22px]"
      :style="{
        color: field.formulaResultType === 'boolean' ? (value === true || value === 'true' || value === 1 ? 'var(--zq-success-color, #67c23a)' : 'var(--zq-danger-color, #f56c6c)') : 'var(--zq-text-secondary)',
        fontStyle: field.formulaResultType ? 'normal' : 'italic',
        textAlign: field.formulaResultType === 'number' ? 'right' : undefined,
      }"
    >
      {{ formatFormulaValue(value, field.formulaResultType) }}
    </span>
  </template>

  <!-- Default text -->
  <template v-else>
    <el-input
      v-if="editing"
      :model-value="String(localValue ?? '')"
      size="small"
      autofocus
      :placeholder="field.name"
      @update:model-value="(v: string) => { localValue = v }"
      @blur="commitEndEdit()"
      @keydown.enter.prevent="commitEndEdit()"
    />
    <span v-else class="block truncate min-h-[22px] leading-[22px]">{{ value ?? '' }}</span>
  </template>
</template>

<style>
.zq-cell-selector-readonly {
  pointer-events: none;
}
.zq-cell-selector-readonly .el-select,
.zq-cell-selector-readonly .el-cascader {
  width: 100%;
}
.zq-cell-selector-readonly .el-select .el-select__wrapper,
.zq-cell-selector-readonly .el-select .el-input__wrapper {
  box-shadow: none !important;
  background: transparent !important;
  border: none !important;
  cursor: default;
  padding: 0 !important;
  min-height: 22px !important;
  height: auto !important;
}
.zq-cell-selector-readonly .el-select .el-select__suffix,
.zq-cell-selector-readonly .el-select .el-select__caret,
.zq-cell-selector-readonly .el-select .el-input__suffix,
.zq-cell-selector-readonly .el-select .el-input__prefix {
  display: none !important;
}
.zq-cell-selector-readonly .el-select .el-select__placeholder.is-transparent,
.zq-cell-selector-readonly .el-select .el-input__inner::placeholder {
  color: transparent !important;
}
.zq-cell-selector-readonly .el-cascader .el-input__wrapper {
  box-shadow: none !important;
  background: transparent !important;
  border: none !important;
  cursor: default;
  padding: 0 !important;
  min-height: 22px !important;
}
.zq-cell-selector-readonly .el-cascader .el-input__suffix {
  display: none !important;
}
.zq-cell-selector-readonly .el-cascader .el-input__inner::placeholder {
  color: transparent !important;
}
.zq-cell-selector-readonly .el-cascader.is-disabled .el-input__inner,
.zq-cell-selector-readonly .el-cascader.is-disabled .el-cascader__label {
  color: var(--el-text-color-regular) !important;
  -webkit-text-fill-color: var(--el-text-color-regular) !important;
  cursor: default;
}
.zq-cell-selector-readonly .el-select .el-select__selected-item,
.zq-cell-selector-readonly .el-select .el-tag {
  margin: 0 2px 0 0 !important;
}
.zq-cell-selector-readonly .el-select .el-tag .el-tag__close {
  display: none !important;
}
.zq-cell-selector-readonly .dept-selector-input {
  cursor: default;
}

/* ImageSelector cell compact — override scoped styles */
.zq-cell-image-selector {
  min-height: 22px;
  max-height: 32px;
  overflow: hidden;
  display: flex;
  align-items: center;
}
.zq-cell-image-selector .image-selector {
  width: auto !important;
}
.zq-cell-image-selector .image-selector-trigger-grid {
  gap: 4px !important;
  align-items: center;
}
.zq-cell-image-selector .image-grid-item,
.zq-cell-image-selector .image-selector-trigger-grid .image-grid-item {
  min-width: 24px !important;
  max-width: 24px !important;
  min-height: 24px !important;
  max-height: 24px !important;
  width: 24px !important;
  height: 24px !important;
  aspect-ratio: unset !important;
  border-width: 1px !important;
  border-radius: 4px !important;
}
.zq-cell-image-selector .image-grid-item.upload-placeholder,
.zq-cell-image-selector .image-selector-trigger-grid .image-grid-item.upload-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
}
.zq-cell-image-selector .image-grid-item .placeholder-icon {
  font-size: 14px !important;
  margin-top: 0 !important;
  position: static !important;
  transform: none !important;
}
.zq-cell-image-selector .image-grid-item .placeholder-text {
  display: none !important;
}
.zq-cell-image-selector .image-remove-btn {
  top: 1px !important;
  right: 1px !important;
  width: 14px !important;
  height: 14px !important;
  font-size: 8px !important;
}
.zq-cell-image-readonly {
  pointer-events: none;
}
.zq-cell-image-readonly .image-selector-trigger-grid,
.zq-cell-image-readonly .image-selector-trigger-grid.disabled {
  opacity: 1 !important;
}

/* FileSelector cell compact — override scoped styles */
.zq-cell-file-selector {
  min-height: 22px;
  max-height: 32px;
  overflow: hidden;
  display: flex;
  align-items: center;
}
.zq-cell-file-selector .file-selector {
  width: 100%;
}
.zq-cell-file-selector .file-selector-trigger,
.zq-cell-file-selector .file-selector .file-selector-trigger {
  min-height: 24px !important;
  max-height: 28px !important;
  height: auto !important;
  padding: 2px 4px !important;
  border: none !important;
  border-radius: 4px !important;
  background: transparent !important;
  box-shadow: none !important;
  font-size: 12px !important;
}
.zq-cell-file-selector .trigger-content,
.zq-cell-file-selector .file-selector-trigger .trigger-content {
  gap: 4px !important;
}
.zq-cell-file-selector .trigger-icon,
.zq-cell-file-selector .file-selector-trigger .trigger-icon {
  width: 16px !important;
  height: 16px !important;
  font-size: 14px !important;
}
.zq-cell-file-selector .trigger-text,
.zq-cell-file-selector .file-selector-trigger .trigger-text {
  font-size: 12px !important;
  line-height: 20px !important;
}
.zq-cell-file-selector .trigger-actions,
.zq-cell-file-selector .file-selector-trigger .trigger-actions {
  gap: 2px !important;
}
.zq-cell-file-selector .trigger-arrow {
  font-size: 10px !important;
}
.zq-cell-file-selector .clear-btn,
.zq-cell-file-selector .file-selector-trigger .clear-btn {
  width: 16px !important;
  height: 16px !important;
  min-height: unset !important;
  padding: 0 !important;
}
.zq-cell-file-selector .file-badge .el-badge__content {
  font-size: 10px !important;
  height: 14px !important;
  line-height: 14px !important;
  padding: 0 4px !important;
}
.zq-richtext-cell-popover {
  padding: 0 !important;
}
.zq-richtext-cell-popover .el-popover__body {
  padding: 0 !important;
}
.zq-richtext-cell-editor {
  padding: 8px;
}
.zq-richtext-cell-done {
  padding: 4px 14px;
  font-size: 12px;
  border-radius: 4px;
  border: none;
  cursor: pointer;
  background: var(--el-color-primary);
  color: #fff;
  transition: opacity 0.15s;
}
.zq-richtext-cell-done:hover {
  opacity: 0.85;
}

/* Link hover popover */
.zq-link-trigger {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}

.zq-link-popover-list {
  max-height: 200px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.zq-link-popover-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.1s;
  font-size: 13px;
}

.zq-link-popover-item:hover {
  background: var(--zq-bg-cell-hover, rgba(0,0,0,0.04));
}

.zq-link-popover-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-link-popover-arrow {
  flex-shrink: 0;
  color: var(--zq-text-placeholder);
  opacity: 0;
  margin-left: 8px;
  transition: opacity 0.1s;
}

.zq-link-popover-item:hover .zq-link-popover-arrow {
  opacity: 1;
}
</style>
