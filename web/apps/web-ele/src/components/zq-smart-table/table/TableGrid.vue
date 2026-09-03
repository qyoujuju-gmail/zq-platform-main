<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onUnmounted, watch } from 'vue'
import { useVirtualizer } from '@tanstack/vue-virtual'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType, type FieldConfig, type LinkedRecordItem } from '#/types/zq-smart-table/field'
import type { SummaryAggregation } from '#/types/zq-smart-table/table'
import { ElMessage, ElMessageBox } from 'element-plus'
import { reorderRecordsApi } from '#/api/smart-table'
import CellRenderer from './CellRenderer.vue'
import RecordDetailDrawer from './RecordDetailDrawer.vue'
import FieldConfigPopover from './FieldConfigPopover.vue'
import FieldConfigDialog from './FieldConfigDialog.vue'
import BatchEditDialog from './BatchEditDialog.vue'
import LinkRecordSelector from './LinkRecordSelector.vue'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import {
  Plus, Delete, Expand, ArrowLeft, ArrowRight, ArrowDown,
  CopyDocument, Hide, Edit, Filter, SortDown, SortUp, RemoveFilled,
  DocumentCopy, Top, Bottom, Rank, Lock, Unlock,
  Loading, CaretRight, InfoFilled,
} from '@element-plus/icons-vue'

const { t } = useI18n()
const tableStore = useTableStore()

const editingCell = ref<{ recordId: string; fieldId: string } | null>(null)
const hoveredRow = ref<string | null>(null)
const selectedRows = ref<Set<string>>(new Set())
const detailRecordId = ref<string | null>(null)
const detailLinkedTableId = ref<string>('')
const showDetail = ref(false)
const resizingField = ref<string | null>(null)
const resizeStartX = ref(0)
const resizeStartWidth = ref(0)
const tableRef = ref<HTMLElement | null>(null)
const summaryRowRef = ref<HTMLElement | null>(null)
const showShortcutHelp = ref(false)
const renamingFieldId = ref<string | null>(null)
const cellErrors = ref<Record<string, string>>({})  // "recordId:fieldId" -> error message
const renamingFieldValue = ref('')
const renameInputRef = ref<HTMLInputElement | null>(null)

// Row height from view config
const rowHeightMap: Record<string, number> = { short: 28, medium: 36, tall: 48, extraTall: 64 }

// Add/Edit field popover (legacy — replaced by dialog for add mode)
const showAddFieldPopover = ref(false)
const showFieldConfigDialog = ref(false)
const editingField = ref<FieldConfig | null>(null)
const addFieldAnchor = ref<string | null>(null)
const addFieldPosition = ref<'left' | 'right'>('right')
const addFieldBtnRef = ref<HTMLElement | null>(null)
const fieldPopoverPos = ref({ top: '50px', left: '12px', maxHeight: 'calc(100vh - 100px)' })

// Header context menu state
const contextMenuField = ref<FieldConfig | null>(null)
const contextMenuVisible = ref(false)
const contextMenuPos = ref({ x: 0, y: 0 })

// Row context menu state
const rowContextMenuRecord = ref<string | null>(null)
const rowContextMenuVisible = ref(false)
const rowContextMenuPos = ref({ x: 0, y: 0 })

// Focused cell for keyboard navigation (not editing, just focused)
const focusedCell = ref<{ recordId: string; fieldId: string } | null>(null)

// ==================== Region Selection ====================
const selectionAnchor = ref<{ rowIndex: number; colIndex: number } | null>(null)
const selectionEnd = ref<{ rowIndex: number; colIndex: number } | null>(null)
const isSelecting = ref(false)

const selectionRange = computed(() => {
  if (!selectionAnchor.value || !selectionEnd.value) return null
  return {
    startRow: Math.min(selectionAnchor.value.rowIndex, selectionEnd.value.rowIndex),
    endRow: Math.max(selectionAnchor.value.rowIndex, selectionEnd.value.rowIndex),
    startCol: Math.min(selectionAnchor.value.colIndex, selectionEnd.value.colIndex),
    endCol: Math.max(selectionAnchor.value.colIndex, selectionEnd.value.colIndex),
  }
})

const hasMultiCellSelection = computed(() => {
  const r = selectionRange.value
  return r !== null && (r.startRow !== r.endRow || r.startCol !== r.endCol)
})

function isCellInSelection(rowIndex: number, colIndex: number): boolean {
  const r = selectionRange.value
  if (!r) return false
  return rowIndex >= r.startRow && rowIndex <= r.endRow && colIndex >= r.startCol && colIndex <= r.endCol
}

function clearSelection() {
  selectionAnchor.value = null
  selectionEnd.value = null
  isSelecting.value = false
}

function getCellRowIndex(recordId: string): number {
  return records.value.findIndex(r => r.id === recordId)
}

function getCellColIndex(fieldId: string): number {
  return visibleFields.value.findIndex(f => f.id === fieldId)
}

function getSelectionBorderClasses(rowIndex: number, colIndex: number): Record<string, boolean> {
  const r = selectionRange.value
  if (!r || !isCellInSelection(rowIndex, colIndex)) return {}
  return {
    'zq-sel-top': rowIndex === r.startRow,
    'zq-sel-bottom': rowIndex === r.endRow,
    'zq-sel-left': colIndex === r.startCol,
    'zq-sel-right': colIndex === r.endCol,
  }
}

// Column drag reorder
const draggingFieldId = ref<string | null>(null)
const dragOverFieldId = ref<string | null>(null)

// Row drag reorder
const draggingRowId = ref<string | null>(null)
const dragOverRowId = ref<string | null>(null)

const records = computed(() => tableStore.getFilteredRecords())
const groupedRecords = computed(() => tableStore.getGroupedRecords())
const hasGroups = computed(() => {
  const v = tableStore.activeView
  return v && v.groups.length > 0
})

const groupGlobalOffsets = computed(() => {
  const offsets: number[] = []
  let sum = 0
  for (const g of groupedRecords.value) {
    offsets.push(sum)
    sum += g.records.length
  }
  return offsets
})

function fieldHasFilter(fieldId: string): boolean {
  const view = tableStore.activeView
  return !!view?.filters?.some((f) => f.fieldId === fieldId)
}

function quickFilterField(e: MouseEvent, field: FieldConfig) {
  e.stopPropagation()
  const view = tableStore.activeView
  if (!view) return
  if (fieldHasFilter(field.id)) {
    view.filters = view.filters.filter((f) => f.fieldId !== field.id)
  } else {
    view.filters.push({ fieldId: field.id, operator: 'isNotEmpty' as any, value: '' })
  }
}

const visibleFields = computed(() => {
  const table = tableStore.activeTable
  const view = tableStore.activeView
  if (!table || !view) return []
  return view.visibleFieldIds
    .map((id) => table.fields.find((f) => f.id === id))
    .filter((f) => f && f.visible) as FieldConfig[]
})

const allSelected = computed(() => {
  if (records.value.length === 0) return false
  return records.value.every((r) => selectedRows.value.has(r.id))
})

// Conditional formatting
import { FilterOperator, type ConditionalFormatRule } from '#/types/zq-smart-table/table'

function evalCondition(rule: ConditionalFormatRule, record: import('#/types/zq-smart-table/table').Record): boolean {
  const val = record.values[rule.fieldId]
  switch (rule.operator) {
    case FilterOperator.Equals: return val === rule.value
    case FilterOperator.NotEquals: return val !== rule.value
    case FilterOperator.Contains: return String(val ?? '').includes(String(rule.value ?? ''))
    case FilterOperator.NotContains: return !String(val ?? '').includes(String(rule.value ?? ''))
    case FilterOperator.IsEmpty: return val === null || val === undefined || val === ''
    case FilterOperator.IsNotEmpty: return val !== null && val !== undefined && val !== ''
    case FilterOperator.GreaterThan: return Number(val) > Number(rule.value)
    case FilterOperator.LessThan: return Number(val) < Number(rule.value)
    default: return false
  }
}

function getRowConditionalStyle(record: import('#/types/zq-smart-table/table').Record): { background?: string; color?: string } {
  const view = tableStore.activeView
  if (!view?.conditionalFormats?.length) return {}
  for (const rule of view.conditionalFormats) {
    if (rule.applyToRow && evalCondition(rule, record)) {
      return { background: rule.bgColor, color: rule.textColor }
    }
  }
  return {}
}

function getCellConditionalStyle(record: import('#/types/zq-smart-table/table').Record, fieldId: string): { background?: string; color?: string } {
  const view = tableStore.activeView
  if (!view?.conditionalFormats?.length) return {}
  for (const rule of view.conditionalFormats) {
    if (!rule.applyToRow && rule.fieldId === fieldId && evalCondition(rule, record)) {
      return { background: rule.bgColor, color: rule.textColor }
    }
  }
  return {}
}

function cellMatchesSearch(recordId: string, fieldId: string): boolean {
  const kw = tableStore.searchText?.trim().toLowerCase()
  if (!kw) return false
  const table = tableStore.activeTable
  if (!table) return false
  const record = table.records.find((r) => r.id === recordId)
  if (!record) return false
  const val = record.values[fieldId]
  if (val == null) return false
  return String(val).toLowerCase().includes(kw)
}

function isFrozenField(fieldId: string): boolean {
  const view = tableStore.activeView
  if (!view?.frozenFieldId) return false
  const frozenIdx = visibleFields.value.findIndex(f => f.id === view.frozenFieldId)
  if (frozenIdx < 0) return false
  const fieldIdx = visibleFields.value.findIndex(f => f.id === fieldId)
  return fieldIdx >= 0 && fieldIdx <= frozenIdx
}

function isLastFrozenField(fieldId: string): boolean {
  const view = tableStore.activeView
  return view?.frozenFieldId === fieldId
}

function getFrozenLeft(fieldId: string): number {
  const fieldIdx = visibleFields.value.findIndex(f => f.id === fieldId)
  if (fieldIdx < 0) return 52
  let left = 52 // row index column width
  for (let i = 0; i < fieldIdx; i++) {
    left += visibleFields.value[i].width
  }
  return left
}

function isTitleField(field: FieldConfig): boolean {
  return field.type === FieldType.Text && visibleFields.value.length > 0 && visibleFields.value[0].id === field.id
}

// ==================== Summary Row ====================
const NUMERIC_FIELD_TYPES = new Set([FieldType.Number, FieldType.Currency, FieldType.Progress, FieldType.Rating])

const SUMMARY_OPTIONS_NUMERIC: { value: SummaryAggregation; labelKey: string }[] = [
  { value: 'SUM', labelKey: 'summary.sum' },
  { value: 'AVG', labelKey: 'summary.avg' },
  { value: 'MIN', labelKey: 'summary.min' },
  { value: 'MAX', labelKey: 'summary.max' },
  { value: 'COUNT', labelKey: 'summary.count' },
  { value: 'COUNTA', labelKey: 'summary.counta' },
  { value: 'COUNT_EMPTY', labelKey: 'summary.countEmpty' },
  { value: 'PERCENT_EMPTY', labelKey: 'summary.percentEmpty' },
  { value: 'PERCENT_FILLED', labelKey: 'summary.percentFilled' },
]

const SUMMARY_OPTIONS_GENERAL: { value: SummaryAggregation; labelKey: string }[] = [
  { value: 'COUNT', labelKey: 'summary.count' },
  { value: 'COUNTA', labelKey: 'summary.counta' },
  { value: 'COUNT_EMPTY', labelKey: 'summary.countEmpty' },
  { value: 'PERCENT_EMPTY', labelKey: 'summary.percentEmpty' },
  { value: 'PERCENT_FILLED', labelKey: 'summary.percentFilled' },
]

const summaryPopoverFieldId = ref<string | null>(null)
const summaryPopoverPos = ref<{ top: number; left: number }>({ top: 0, left: 0 })

const hasSummaryConfig = computed(() => {
  const cfg = tableStore.activeView?.summaryConfig
  return cfg && Object.keys(cfg).length > 0
})

const showSummaryRow = computed(() => {
  return hasSummaryConfig.value || true
})

function getSummaryOptions(field?: FieldConfig | null) {
  if (!field) return SUMMARY_OPTIONS_GENERAL
  return NUMERIC_FIELD_TYPES.has(field.type) ? SUMMARY_OPTIONS_NUMERIC : SUMMARY_OPTIONS_GENERAL
}

function getFieldSummaryAgg(fieldId: string): SummaryAggregation | null {
  return tableStore.activeView?.summaryConfig?.[fieldId] ?? null
}

function summaryLabel(fieldId: string): string {
  const agg = getFieldSummaryAgg(fieldId)
  if (!agg) return ''
  const opt = [...SUMMARY_OPTIONS_NUMERIC].find((o) => o.value === agg)
  return opt ? t(opt.labelKey) : agg
}

function formatSummaryValue(fieldId: string): string {
  const val = tableStore.summaryData[fieldId]
  if (val === null || val === undefined) return '-'
  const agg = getFieldSummaryAgg(fieldId)
  if (agg === 'PERCENT_EMPTY' || agg === 'PERCENT_FILLED') return `${val}%`
  if (typeof val === 'number') {
    return Number.isInteger(val) ? String(val) : val.toFixed(2)
  }
  return String(val)
}

function formatGroupSubtotalValue(val: any, fieldId: string): string {
  if (val === null || val === undefined) return '-'
  const agg = getFieldSummaryAgg(fieldId)
  if (agg === 'PERCENT_EMPTY' || agg === 'PERCENT_FILLED') return `${val}%`
  if (typeof val === 'number') {
    return Number.isInteger(val) ? String(val) : val.toFixed(2)
  }
  return String(val)
}

function toggleSummaryPopover(fieldId: string, event?: MouseEvent) {
  if (summaryPopoverFieldId.value === fieldId) {
    summaryPopoverFieldId.value = null
    return
  }
  summaryPopoverFieldId.value = fieldId
  if (event) {
    const td = (event.currentTarget as HTMLElement)
    const rect = td.getBoundingClientRect()
    summaryPopoverPos.value = {
      top: rect.top,
      left: rect.left,
    }
  }
}

function selectSummaryAgg(fieldId: string, agg: SummaryAggregation | null) {
  tableStore.updateSummaryConfig(fieldId, agg)
  summaryPopoverFieldId.value = null
}


const scrollShadow = ref('')

// Computed row height in px (declared before virtualizer so estimateSize can reference it)
const currentRowHeight = computed(() => rowHeightMap[tableStore.activeView?.rowHeight ?? 'medium'])

// ==================== Virtual Scrolling (TanStack) ====================
const rowVirtualizer = useVirtualizer(computed(() => ({
  count: hasGroups.value ? 0 : records.value.length,
  getScrollElement: () => tableRef.value ?? null,
  estimateSize: () => currentRowHeight.value || 36,
  overscan: 10,
})))

const virtualRows = computed(() => rowVirtualizer.value.getVirtualItems())
const beforeVirtualHeight = computed(() => virtualRows.value[0]?.start ?? 0)
const afterVirtualHeight = computed(() => {
  const items = virtualRows.value
  if (items.length === 0) return 0
  return rowVirtualizer.value.getTotalSize() - items[items.length - 1].end
})

const virtualRecordRows = computed(() => {
  const recs = records.value
  return virtualRows.value
    .filter(vr => vr.index < recs.length)
    .map(vr => ({ record: recs[vr.index], index: vr.index }))
})

// ==================== Grouped Virtual Scrolling (TanStack) ====================
const groupFlatItems = computed(() => {
  const items: Array<{
    type: 'header' | 'data' | 'subtotal'
    key: string
    groupIdx: number
    group: any
    record?: any
    recordLocalIdx?: number
  }> = []
  if (!hasGroups.value) return items
  groupedRecords.value.forEach((group, gIdx) => {
    items.push({ type: 'header', key: `h-${group.key}`, groupIdx: gIdx, group })
    if (!tableStore.isGroupCollapsed(group.key)) {
      group.records.forEach((record: any, rIdx: number) => {
        items.push({ type: 'data', key: `d-${record.id}`, groupIdx: gIdx, group, record, recordLocalIdx: rIdx })
      })
      if (hasSummaryConfig.value) {
        items.push({ type: 'subtotal', key: `s-${group.key}`, groupIdx: gIdx, group })
      }
    }
  })
  return items
})

const groupVirtualizer = useVirtualizer(computed(() => ({
  count: hasGroups.value ? groupFlatItems.value.length : 0,
  getScrollElement: () => tableRef.value ?? null,
  estimateSize: (index: number) => {
    const item = groupFlatItems.value[index]
    if (!item) return 36
    if (item.type === 'header') return 36
    if (item.type === 'subtotal') return 30
    return currentRowHeight.value || 36
  },
  overscan: 10,
})))

const groupVirtualRows = computed(() => groupVirtualizer.value.getVirtualItems())
const beforeGroupHeight = computed(() => groupVirtualRows.value[0]?.start ?? 0)
const afterGroupHeight = computed(() => {
  const items = groupVirtualRows.value
  if (items.length === 0) return 0
  return groupVirtualizer.value.getTotalSize() - items[items.length - 1].end
})
const virtualGroupItems = computed(() => {
  const flat = groupFlatItems.value
  return groupVirtualRows.value
    .filter(vr => vr.index < flat.length)
    .map(vr => flat[vr.index]!)
})

const LOAD_MORE_THRESHOLD = 300

function handleTableScroll() {
  const el = tableRef.value
  if (!el) return

  if (summaryRowRef.value) {
    summaryRowRef.value.scrollLeft = el.scrollLeft
  }

  const left = el.scrollLeft > 0
  const right = el.scrollLeft + el.clientWidth < el.scrollWidth - 1
  if (left && right) scrollShadow.value = 'zq-scroll-shadow-both'
  else if (left) scrollShadow.value = 'zq-scroll-shadow-left'
  else if (right) scrollShadow.value = 'zq-scroll-shadow-right'
  else scrollShadow.value = ''

  // Infinite scroll: load more when near bottom
  const distanceToBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  if (distanceToBottom < LOAD_MORE_THRESHOLD && !tableStore.loadingMore) {
    tableStore.loadMoreRecords()
  }
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedRows.value.clear()
  } else {
    records.value.forEach((r) => selectedRows.value.add(r.id))
  }
}

const lastSelectedRowId = ref<string | null>(null)

function toggleSelect(id: string, event?: Event) {
  const e = event as MouseEvent | undefined
  if (e?.shiftKey && lastSelectedRowId.value) {
    // Range select
    const recs = records.value
    const startIdx = recs.findIndex((r) => r.id === lastSelectedRowId.value)
    const endIdx = recs.findIndex((r) => r.id === id)
    if (startIdx !== -1 && endIdx !== -1) {
      const [from, to] = startIdx < endIdx ? [startIdx, endIdx] : [endIdx, startIdx]
      for (let i = from; i <= to; i++) {
        selectedRows.value.add(recs[i].id)
      }
    }
  } else {
    if (selectedRows.value.has(id)) {
      selectedRows.value.delete(id)
    } else {
      selectedRows.value.add(id)
    }
  }
  lastSelectedRowId.value = id
}

// ==================== Batch operations ====================
const batchLoading = ref(false)
const batchEditVisible = ref(false)

// ==================== Link record selector dialog ====================
const linkSelectorVisible = ref(false)
const linkSelectorFieldId = ref<string>('')
const linkSelectorRecordId = ref<string>('')

function handleOpenLinkSelector(recordId: string, fieldId: string) {
  linkSelectorRecordId.value = recordId
  linkSelectorFieldId.value = fieldId
  linkSelectorVisible.value = true
}

const linkSelectorLinkValues = computed<LinkedRecordItem[]>(() => {
  if (!linkSelectorRecordId.value || !linkSelectorFieldId.value) return []
  const table = tableStore.activeTable
  if (!table) return []
  const record = table.records.find(r => r.id === linkSelectorRecordId.value)
  if (!record) return []
  return (record.values[linkSelectorFieldId.value] as LinkedRecordItem[] | undefined) ?? []
})

function handleLinkSelectorUpdate(selectedItems: LinkedRecordItem[]) {
  if (!linkSelectorRecordId.value || !linkSelectorFieldId.value) return
  tableStore.updateCellValue(linkSelectorRecordId.value, linkSelectorFieldId.value, selectedItems)
}

function handleLinkExpand(linkedRecordId: string, linkedTableId?: string) {
  detailRecordId.value = linkedRecordId
  detailLinkedTableId.value = linkedTableId || ''
  showDetail.value = true
}

function batchDelete() {
  const ids = [...selectedRows.value]
  if (ids.length === 0) return
  ElMessageBox.confirm(
    t('table.batchDeleteConfirm', { count: ids.length }),
    { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
  ).then(async () => {
    batchLoading.value = true
    let success = 0
    for (const id of ids) {
      try {
        await tableStore.deleteRecord(id)
        success++
      } catch (e) {
        console.error('[SmartTable] Batch delete failed for', id, e)
      }
    }
    selectedRows.value.clear()
    batchLoading.value = false
    if (success > 0) {
      ElMessage.success(t('table.batchDeleteSuccess', { count: success }))
    }
  }).catch(() => {})
}

function batchDuplicate() {
  const ids = [...selectedRows.value]
  if (ids.length === 0) return
  batchLoading.value = true
  let success = 0
  for (const id of ids) {
    try {
      tableStore.duplicateRecord(id)
      success++
    } catch (e) {
      console.error('[SmartTable] Batch duplicate failed for', id, e)
    }
  }
  selectedRows.value.clear()
  batchLoading.value = false
  if (success > 0) {
    ElMessage.success(t('table.batchDuplicateSuccess', { count: success }))
  }
}

function openBatchEdit() {
  if (selectedRows.value.size === 0) {
    ElMessage.warning(t('table.noRowsSelected'))
    return
  }
  batchEditVisible.value = true
}

function onBatchEditDone() {
  batchEditVisible.value = false
  selectedRows.value.clear()
}

const batchOperationCount = computed(() => selectedRows.value.size)
const showBatchBar = computed(() => selectedRows.value.size > 0)

function isEditing(recordId: string, fieldId: string) {
  return editingCell.value?.recordId === recordId && editingCell.value?.fieldId === fieldId
}

const READONLY_FIELD_TYPES = new Set([
  FieldType.CreatedTime, FieldType.ModifiedTime,
  FieldType.CreatedBy, FieldType.ModifiedBy,
  FieldType.AutoNumber, FieldType.Formula,
])

// 单击直接进入编辑的字段类型（select 类）
const SELECT_SINGLE_CLICK_TYPES = new Set([
  FieldType.SingleSelect,
  FieldType.MultiSelect,
])

function startEdit(recordId: string, fieldId: string) {
  const field = tableStore.activeTable?.fields.find((f) => f.id === fieldId)
  if (field && READONLY_FIELD_TYPES.has(field.type)) return
  editingCell.value = { recordId, fieldId }
}

function endEdit() {
  editingCell.value = null
}

const VALIDATION_I18N_MAP: Record<string, string> = {
  required: 'validation.required',
  min: 'validation.minError',
  max: 'validation.maxError',
  minLength: 'validation.minLengthError',
  maxLength: 'validation.maxLengthError',
  pattern: 'validation.patternError',
}

function handleCellUpdate(recordId: string, fieldId: string, value: unknown) {
  const field = tableStore.activeTable?.fields.find((f) => f.id === fieldId)
  const errKey = `${recordId}:${fieldId}`
  if (field) {
    const result = tableStore.validateCell(field, value)
    if (result) {
      const i18nKey = VALIDATION_I18N_MAP[result.rule] || `validation.${result.rule}`
      const msg = result.message || t(i18nKey, result.params)
      cellErrors.value[errKey] = msg
      ElMessage.warning(msg)
      return
    }
  }
  delete cellErrors.value[errKey]
  tableStore.updateCellValue(recordId, fieldId, value)
}

function handleCellClick(e: MouseEvent, recordId: string, fieldId: string) {
  e.stopPropagation()
  // 大多数字段统一使用双击编辑（类似 nocodb）
  // Checkbox 保留单击切换；select 类型单击直接进入编辑
  const field = tableStore.activeTable?.fields.find((f) => f.id === fieldId)
  if (!field) return
  if (field.type === FieldType.Checkbox && !isEditing(recordId, fieldId)) {
    startEdit(recordId, fieldId)
    focusedCell.value = null
    clearSelection()
  } else if (SELECT_SINGLE_CLICK_TYPES.has(field.type) && !isEditing(recordId, fieldId)) {
    startEdit(recordId, fieldId)
    focusedCell.value = null
    clearSelection()
  }
}

function handleCellDblClick(e: MouseEvent, recordId: string, fieldId: string) {
  e.stopPropagation()
  const field = tableStore.activeTable?.fields.find((f) => f.id === fieldId)
  if (!field || READONLY_FIELD_TYPES.has(field.type)) return
  // Double-click for complex types (RichText, Person, Link, etc.)
  if (!isEditing(recordId, fieldId)) {
    startEdit(recordId, fieldId)
    focusedCell.value = null
    clearSelection()
  }
}

function handleCellMouseDown(e: MouseEvent, recordId: string, fieldId: string) {
  if (e.button !== 0) return
  // Don't interfere if clicking inside the currently editing cell's interactive elements
  if (isEditing(recordId, fieldId)) return
  const target = e.target as HTMLElement
  if (target.closest('.el-select') || target.closest('.el-input') || target.closest('.el-checkbox') || target.closest('.el-switch') || target.closest('.el-rate') || target.closest('.el-slider') || target.closest('.el-date-editor')) return

  const ri = getCellRowIndex(recordId)
  const ci = getCellColIndex(fieldId)
  if (ri === -1 || ci === -1) return

  if (editingCell.value) {
    endEdit()
  }

  if (e.shiftKey && selectionAnchor.value) {
    selectionEnd.value = { rowIndex: ri, colIndex: ci }
    focusedCell.value = { recordId, fieldId }
  } else {
    selectionAnchor.value = { rowIndex: ri, colIndex: ci }
    selectionEnd.value = { rowIndex: ri, colIndex: ci }
    focusedCell.value = { recordId, fieldId }
    isSelecting.value = true
  }
}

const fieldIdSet = computed(() => new Set(visibleFields.value.map(f => f.id)))

function parseCellKey(cellKey: string): { recordId: string; fieldId: string } | null {
  const fids = fieldIdSet.value
  for (const f of fids) {
    const suffix = '-' + f
    if (cellKey.endsWith(suffix)) {
      const recordId = cellKey.substring(0, cellKey.length - suffix.length)
      return { recordId, fieldId: f }
    }
  }
  return null
}

function handleTableMouseMove(e: MouseEvent) {
  if (!isSelecting.value || !tableRef.value) return

  const target = document.elementFromPoint(e.clientX, e.clientY) as HTMLElement | null
  if (!target) return
  const td = target.closest('td[data-cell]') as HTMLElement | null
  if (!td) return

  const cellKey = td.getAttribute('data-cell')
  if (!cellKey) return
  const parsed = parseCellKey(cellKey)
  if (!parsed) return

  const ri = getCellRowIndex(parsed.recordId)
  const ci = getCellColIndex(parsed.fieldId)
  if (ri === -1 || ci === -1) return

  selectionEnd.value = { rowIndex: ri, colIndex: ci }
  focusedCell.value = { recordId: parsed.recordId, fieldId: parsed.fieldId }
}

function handleDocumentMouseUp() {
  if (isSelecting.value) {
    isSelecting.value = false
  }
}

function openDetail(recordId: string) {
  detailRecordId.value = recordId
  showDetail.value = true
}

function startResize(e: MouseEvent, field: FieldConfig) {
  e.preventDefault()
  e.stopPropagation()
  resizingField.value = field.id
  resizeStartX.value = e.clientX
  resizeStartWidth.value = field.width

  const onMouseMove = (ev: MouseEvent) => {
    const delta = ev.clientX - resizeStartX.value
    const f = tableStore.activeTable?.fields.find((ff) => ff.id === resizingField.value)
    if (f) f.width = Math.max(60, resizeStartWidth.value + delta)
  }
  const onMouseUp = () => {
    const fieldId = resizingField.value
    resizingField.value = null
    document.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseup', onMouseUp)
    if (fieldId) {
      const t = tableStore.activeTable
      if (t) {
        const f = t.fields.find(ff => ff.id === fieldId)
        if (f) tableStore.updateFieldFull(f.id, { width: f.width })
      }
    }
  }
  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

function autoFitColumnWidth(field: FieldConfig) {
  const table = tableStore.activeTable
  if (!table) return
  const recs = records.value
  // Measure the widest content
  const canvas = document.createElement('canvas')
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.font = '12px system-ui, -apple-system, sans-serif'
  let maxW = ctx.measureText(field.name).width + 40 // header with icon and padding
  for (const r of recs) {
    const val = r.values[field.id]
    if (val != null) {
      const w = ctx.measureText(String(val)).width + 32
      if (w > maxW) maxW = w
    }
  }
  field.width = Math.max(80, Math.min(500, Math.ceil(maxW)))
}

// Column drag reorder handlers
function handleColDragStart(e: DragEvent, fieldId: string) {
  draggingFieldId.value = fieldId
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', fieldId)
  }
}

function handleColDragOver(e: DragEvent, fieldId: string) {
  e.preventDefault()
  if (draggingFieldId.value && draggingFieldId.value !== fieldId) {
    dragOverFieldId.value = fieldId
  }
}

function handleColDrop(e: DragEvent, targetFieldId: string) {
  e.preventDefault()
  const srcId = draggingFieldId.value
  if (!srcId || srcId === targetFieldId) {
    draggingFieldId.value = null
    dragOverFieldId.value = null
    return
  }
  const view = tableStore.activeView
  if (!view) return
  const ids = [...view.visibleFieldIds]
  const srcIdx = ids.indexOf(srcId)
  const tgtIdx = ids.indexOf(targetFieldId)
  if (srcIdx === -1 || tgtIdx === -1) return
  ids.splice(srcIdx, 1)
  ids.splice(tgtIdx, 0, srcId)
  view.visibleFieldIds = ids
  draggingFieldId.value = null
  dragOverFieldId.value = null
  tableStore.saveActiveViewConfig()
}

function handleColDragEnd() {
  draggingFieldId.value = null
  dragOverFieldId.value = null
}

// Row drag reorder handlers
function handleRowDragStart(e: DragEvent, recordId: string) {
  draggingRowId.value = recordId
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', recordId)
  }
}

function handleRowDragOver(e: DragEvent, recordId: string) {
  e.preventDefault()
  if (draggingRowId.value && draggingRowId.value !== recordId) {
    dragOverRowId.value = recordId
  }
}

function handleRowDrop(e: DragEvent, targetId: string) {
  e.preventDefault()
  const srcId = draggingRowId.value
  if (!srcId || srcId === targetId) {
    draggingRowId.value = null
    dragOverRowId.value = null
    return
  }
  const table = tableStore.activeTable
  if (!table) return
  const recs = table.records
  const srcIdx = recs.findIndex((r) => r.id === srcId)
  const tgtIdx = recs.findIndex((r) => r.id === targetId)
  if (srcIdx === -1 || tgtIdx === -1) return
  const [moved] = recs.splice(srcIdx, 1)
  recs.splice(tgtIdx, 0, moved)
  draggingRowId.value = null
  dragOverRowId.value = null

  const orderedIds = recs.map((r) => r.id)
  reorderRecordsApi(table.id, orderedIds).catch((err) =>
    console.error('[SmartTable] Failed to persist row order', err),
  )
}

function handleRowDragEnd() {
  draggingRowId.value = null
  dragOverRowId.value = null
}

function handleClickOutside(e: MouseEvent) {
  const target = e.target as HTMLElement
  // Close header context menu
  if (contextMenuVisible.value && !target.closest('.zq-header-context-menu')) {
    contextMenuVisible.value = false
  }
  // Close row context menu
  if (rowContextMenuVisible.value && !target.closest('.zq-row-context-menu')) {
    rowContextMenuVisible.value = false
  }
  // Close summary popover
  if (summaryPopoverFieldId.value && !target.closest('.zq-summary-row') && !target.closest('.zq-summary-popover')) {
    summaryPopoverFieldId.value = null
  }
  // Close editing cell
  if (!editingCell.value) return
  if (
    target.closest('.el-popper') ||
    target.closest('.el-select-dropdown') ||
    target.closest('.el-picker-panel') ||
    target.closest('.el-date-picker') ||
    target.closest('.el-select__popper') ||
    target.closest('.zq-field-config-popover') ||
    target.closest('.el-dialog') ||
    target.closest('.el-overlay') ||
    target.closest('.el-dialog__wrapper') ||
    target.closest('.zq-dialog') ||
    target.closest('.el-cascader-panel') ||
    target.closest('.el-cascader__dropdown') ||
    target.closest('.el-image-viewer__wrapper')
  ) {
    return
  }
  if (tableRef.value && !tableRef.value.contains(target)) {
    editingCell.value = null
    focusedCell.value = null
    clearSelection()
  }
}

// Header right-click context menu
function handleHeaderContextMenu(e: MouseEvent, field: FieldConfig) {
  e.preventDefault()
  e.stopPropagation()
  contextMenuField.value = field
  contextMenuPos.value = { x: e.clientX, y: e.clientY }
  contextMenuVisible.value = true
}

// Header arrow click — reuse the same context menu, positioned below the arrow
function handleHeaderArrowClick(e: MouseEvent, field: FieldConfig) {
  const el = e.currentTarget as HTMLElement
  const rect = el.getBoundingClientRect()
  contextMenuField.value = field
  contextMenuPos.value = { x: rect.right - 180, y: rect.bottom + 4 }
  contextMenuVisible.value = true
}

function handleHeaderCommand(cmd: string, field: FieldConfig) {
  contextMenuVisible.value = false
  const view = tableStore.activeView
  if (!view) return

  switch (cmd) {
    case 'sortAsc':
      view.sorts = [{ fieldId: field.id, direction: 'asc' }]
      break
    case 'sortDesc':
      view.sorts = [{ fieldId: field.id, direction: 'desc' }]
      break
    case 'clearSort':
      view.sorts = view.sorts.filter((s) => s.fieldId !== field.id)
      break
    case 'filterByField':
      view.filters.push({ fieldId: field.id, operator: 'isNotEmpty' as any, value: '' })
      break
    case 'hide':
      field.visible = false
      break
    case 'rename':
      renamingFieldId.value = field.id
      renamingFieldValue.value = field.name
      nextTick(() => renameInputRef.value?.focus())
      break
    case 'editField': {
      editingField.value = field
      showFieldConfigDialog.value = true
      break
    }
    case 'duplicate':
      tableStore.duplicateField(field.id)
      break
    case 'insertLeft': {
      addFieldAnchor.value = field.id
      addFieldPosition.value = 'left'
      editingField.value = null
      showFieldConfigDialog.value = true
      break
    }
    case 'insertRight': {
      addFieldAnchor.value = field.id
      addFieldPosition.value = 'right'
      editingField.value = null
      showFieldConfigDialog.value = true
      break
    }
    case 'delete':
      ElMessageBox.confirm(
        `${t('table.deleteField')}: ${field.name}?`,
        { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
      ).then(() => tableStore.deleteField(field.id)).catch(() => {})
      break
    case 'freeze':
      view.frozenFieldId = field.id
      break
    case 'unfreeze':
      view.frozenFieldId = undefined
      break
    default:
      if (cmd.startsWith('filterByValue:')) {
        const optId = cmd.slice('filterByValue:'.length)
        view.filters = [{ fieldId: field.id, operator: 'equals' as any, value: optId }]
      }
      break
  }
}

const POPOVER_WIDTH = 320
const POPOVER_MARGIN = 12

function calcPopoverPos(rect: DOMRect, anchorSide: 'left' | 'right' = 'left') {
  const topPx = rect.bottom + 4
  let leftPx = anchorSide === 'right' ? rect.right : rect.left
  const maxLeft = window.innerWidth - POPOVER_WIDTH - POPOVER_MARGIN
  if (leftPx > maxLeft) leftPx = maxLeft
  if (leftPx < POPOVER_MARGIN) leftPx = POPOVER_MARGIN
  const availableHeight = window.innerHeight - topPx - 20
  const maxH = Math.max(300, availableHeight)
  return { top: topPx + 'px', left: leftPx + 'px', maxHeight: maxH + 'px' }
}

function openAddFieldPopover() {
  editingField.value = null
  addFieldAnchor.value = null
  showFieldConfigDialog.value = true
}

function closeFieldPopover() {
  showAddFieldPopover.value = false
  showFieldConfigDialog.value = false
  editingField.value = null
  addFieldAnchor.value = null
}

function confirmRename() {
  if (renamingFieldId.value && renamingFieldValue.value.trim()) {
    tableStore.renameField(renamingFieldId.value, renamingFieldValue.value.trim())
  }
  renamingFieldId.value = null
  renamingFieldValue.value = ''
}

function cancelRename() {
  renamingFieldId.value = null
  renamingFieldValue.value = ''
}

// Row context menu
function handleRowContextMenu(e: MouseEvent, recordId: string) {
  e.preventDefault()
  e.stopPropagation()
  rowContextMenuRecord.value = recordId
  rowContextMenuPos.value = { x: e.clientX, y: e.clientY }
  rowContextMenuVisible.value = true
}

function handleRowCommand(cmd: string) {
  const recordId = rowContextMenuRecord.value
  rowContextMenuVisible.value = false
  if (!recordId) return

  switch (cmd) {
    case 'expand':
      openDetail(recordId)
      break
    case 'insertAbove':
      tableStore.insertRecord(recordId, 'above')
      break
    case 'insertBelow':
      tableStore.insertRecord(recordId, 'below')
      break
    case 'duplicate':
      tableStore.duplicateRecord(recordId)
      break
    case 'delete':
      ElMessageBox.confirm(
        t('table.deleteRecordConfirm'),
        { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
      ).then(() => {
        tableStore.deleteRecord(recordId)
        selectedRows.value.delete(recordId)
      }).catch(() => {})
      break
    case 'copy':
      copyRecordToClipboard(recordId)
      break
  }
}

function copyRecordToClipboard(recordId: string) {
  const table = tableStore.activeTable
  if (!table) return
  const record = table.records.find((r) => r.id === recordId)
  if (!record) return
  const text = visibleFields.value
    .map((f) => `${f.name}: ${record.values[f.id] ?? ''}`)
    .join('\n')
  writeClipboard(text)
  ElMessage.success(t('table.copiedToClipboard'))
}

// ==================== Clipboard helpers ====================
function writeClipboard(text: string) {
  if (typeof navigator.clipboard?.writeText === 'function') {
    navigator.clipboard.writeText(text).catch(() => fallbackCopy(text))
  } else {
    fallbackCopy(text)
  }
}

function fallbackCopy(text: string) {
  const ta = document.createElement('textarea')
  ta.value = text
  ta.style.position = 'fixed'
  ta.style.top = '0'
  ta.style.left = '0'
  ta.style.opacity = '0'
  ta.style.pointerEvents = 'none'
  document.body.append(ta)
  ta.select()
  document.execCommand('copy')
  ta.remove()
}

// ==================== Cell value <-> text conversion ====================
function cellValueToText(val: unknown, field: FieldConfig): string {
  if (val == null) return ''
  if (field.type === FieldType.SingleSelect) {
    const opt = field.options?.find(o => o.id === val)
    return opt?.label ?? String(val)
  }
  if (field.type === FieldType.MultiSelect) {
    if (Array.isArray(val)) {
      return val.map(v => {
        const opt = field.options?.find(o => o.id === v)
        return opt?.label ?? String(v)
      }).join(',')
    }
    return String(val)
  }
  if (field.type === FieldType.Checkbox) return val ? 'TRUE' : 'FALSE'
  if (Array.isArray(val)) return val.join(',')
  return String(val)
}

function parseTextToValue(text: string, field: FieldConfig): unknown {
  const trimmed = text.trim()
  if (trimmed === '') return null
  switch (field.type) {
    case FieldType.Number:
    case FieldType.Progress:
    case FieldType.Rating:
    case FieldType.Currency: {
      const num = Number(trimmed)
      return isNaN(num) ? null : num
    }
    case FieldType.Checkbox:
      return trimmed.toLowerCase() === 'true' || trimmed === '1'
    case FieldType.SingleSelect: {
      const opt = field.options?.find(o => o.label === trimmed || o.id === trimmed)
      return opt?.id ?? null
    }
    case FieldType.MultiSelect: {
      const labels = trimmed.split(',').map(s => s.trim()).filter(Boolean)
      return labels.map(label => {
        const opt = field.options?.find(o => o.label === label || o.id === label)
        return opt?.id ?? label
      })
    }
    default:
      return trimmed
  }
}

// ==================== Copy / Paste / Clear range ====================
function copySelectionToClipboard() {
  const range = selectionRange.value
  if (!range) {
    if (focusedCell.value) {
      const ri = getCellRowIndex(focusedCell.value.recordId)
      const ci = getCellColIndex(focusedCell.value.fieldId)
      if (ri === -1 || ci === -1) return
      const val = records.value[ri]?.values[visibleFields.value[ci].id]
      const text = cellValueToText(val, visibleFields.value[ci])
      writeClipboard(text)
      ElMessage.success(t('table.copiedToClipboard'))
    }
    return
  }
  const recs = records.value
  const fields = visibleFields.value
  const lines: string[] = []
  for (let r = range.startRow; r <= range.endRow; r++) {
    if (r >= recs.length) break
    const row: string[] = []
    for (let c = range.startCol; c <= range.endCol; c++) {
      if (c >= fields.length) break
      row.push(cellValueToText(recs[r].values[fields[c].id], fields[c]))
    }
    lines.push(row.join('\t'))
  }
  const text = lines.join('\n')
  writeClipboard(text)
  const rowCount = range.endRow - range.startRow + 1
  const colCount = range.endCol - range.startCol + 1
  ElMessage.success(t('toolbar.copiedRowCol', { rows: rowCount, cols: colCount }))
}

function pasteFromClipboard() {
  const anchor = selectionAnchor.value ?? (focusedCell.value ? { rowIndex: getCellRowIndex(focusedCell.value.recordId), colIndex: getCellColIndex(focusedCell.value.fieldId) } : null)
  if (!anchor || anchor.rowIndex === -1 || anchor.colIndex === -1) return

  // Use hidden textarea to catch the native paste event; works in both HTTP and HTTPS.
  const ta = document.createElement('textarea')
  ta.style.position = 'fixed'
  ta.style.top = '0'
  ta.style.left = '0'
  ta.style.opacity = '0'
  ta.style.pointerEvents = 'none'
  document.body.append(ta)
  ta.focus()

  // One-shot paste listener: read data from the native event
  function onPaste(e: ClipboardEvent) {
    ta.remove()
    const text = e.clipboardData?.getData('text') ?? ''
    if (!text.trim()) return
    processPasteText(text, anchor)
  }

  ta.addEventListener('paste', onPaste, { once: true })

  // Fallback in case the paste event doesn't fire through the textarea
  // (e.g. if the browser blocks it). Try navigator.clipboard as backup.
  setTimeout(() => {
    ta.removeEventListener('paste', onPaste)
    if (!ta.isConnected) return // already handled via onPaste
    ta.remove()
    if (typeof navigator.clipboard?.readText === 'function') {
      navigator.clipboard.readText().then((text) => {
        if (text.trim()) processPasteText(text, anchor)
      }).catch(() => {})
    }
  }, 500)
}

async function processPasteText(text: string, anchor: { rowIndex: number; colIndex: number }) {
  const recs = records.value
  const fields = visibleFields.value
  const rows = text.split('\n').filter(line => line.length > 0)
  const data = rows.map(row => row.split('\t'))

  let pastedRows = 0
  let pastedCols = 0
  // 超出表格末尾、没有现成行可放的粘贴行 → 收集起来批量新建为记录
  const newRecordValues: Array<Record<string, unknown>> = []

  for (let r = 0; r < data.length; r++) {
    const targetRowIdx = anchor.rowIndex + r
    if (targetRowIdx >= recs.length) {
      // 末尾追加：跳过完全空白的行，避免粘贴出空记录
      if (!data[r].some(cell => cell.trim() !== '')) continue
      const values: Record<string, unknown> = {}
      for (let c = 0; c < data[r].length; c++) {
        const targetColIdx = anchor.colIndex + c
        if (targetColIdx >= fields.length) break
        const field = fields[targetColIdx]
        if (READONLY_FIELD_TYPES.has(field.type)) continue
        values[field.id] = parseTextToValue(data[r][c], field)
        if (c + 1 > pastedCols) pastedCols = c + 1
      }
      newRecordValues.push(values)
    } else {
      // 覆盖已有记录的单元格
      for (let c = 0; c < data[r].length; c++) {
        const targetColIdx = anchor.colIndex + c
        if (targetColIdx >= fields.length) break
        const field = fields[targetColIdx]
        if (READONLY_FIELD_TYPES.has(field.type)) continue
        const parsed = parseTextToValue(data[r][c], field)
        tableStore.updateCellValue(recs[targetRowIdx].id, field.id, parsed)
        if (c + 1 > pastedCols) pastedCols = c + 1
      }
    }
    pastedRows++
  }

  // 批量新建溢出的记录（追加到表格末尾）
  if (newRecordValues.length > 0) {
    await tableStore.batchAddRecords(newRecordValues)
  }

  if (pastedRows > 0) {
    const totalRows = tableStore.activeTable?.records.length ?? recs.length
    selectionAnchor.value = { rowIndex: anchor.rowIndex, colIndex: anchor.colIndex }
    selectionEnd.value = {
      rowIndex: Math.min(anchor.rowIndex + pastedRows - 1, totalRows - 1),
      colIndex: Math.min(anchor.colIndex + pastedCols - 1, fields.length - 1),
    }
    ElMessage.success(t('toolbar.pastedRowCol', { rows: pastedRows, cols: pastedCols }))
  }
}

function clearSelectionValues() {
  const range = selectionRange.value
  if (!range) {
    if (focusedCell.value) {
      const field = visibleFields.value.find(f => f.id === focusedCell.value!.fieldId)
      if (field && !READONLY_FIELD_TYPES.has(field.type)) {
        tableStore.updateCellValue(focusedCell.value.recordId, focusedCell.value.fieldId, null)
      }
    }
    return
  }
  const recs = records.value
  const fields = visibleFields.value
  for (let r = range.startRow; r <= range.endRow; r++) {
    if (r >= recs.length) break
    for (let c = range.startCol; c <= range.endCol; c++) {
      if (c >= fields.length) break
      if (READONLY_FIELD_TYPES.has(fields[c].type)) continue
      tableStore.updateCellValue(recs[r].id, fields[c].id, null)
    }
  }
}

// Keyboard navigation
function handleKeyDown(e: KeyboardEvent) {
  const target = e.target as HTMLElement
  const isInput = target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable

  // Tab in editing cell: end edit + move to next/prev cell
  if (isInput && editingCell.value && e.key === 'Tab') {
    e.preventDefault()
    const recs = records.value
    const fields = visibleFields.value
    if (!recs.length || !fields.length) return

    const current = editingCell.value
    const ri = recs.findIndex((r) => r.id === current.recordId)
    const fi = fields.findIndex((f) => f.id === current.fieldId)
    if (ri === -1 || fi === -1) return

    endEdit()
    clearSelection()

    if (e.shiftKey) {
      if (fi > 0) { focusedCell.value = { recordId: recs[ri].id, fieldId: fields[fi - 1].id } }
      else if (ri > 0) { focusedCell.value = { recordId: recs[ri - 1].id, fieldId: fields[fields.length - 1].id } }
    } else {
      if (fi < fields.length - 1) { focusedCell.value = { recordId: recs[ri].id, fieldId: fields[fi + 1].id } }
      else if (ri < recs.length - 1) { focusedCell.value = { recordId: recs[ri + 1].id, fieldId: fields[0].id } }
    }
    return
  }

  // Enter in editing cell: let CellRenderer flush localValue first via
  // @keydown.enter.prevent, then focus the cell below
  if (isInput && editingCell.value && e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    const recs = records.value
    const current = editingCell.value
    const ri = recs.findIndex((r) => r.id === current.recordId)
    const fi = visibleFields.value.findIndex((f) => f.id === current.fieldId)
    // CellRenderer's @keydown.enter.prevent fires in at-target phase (after
    // this capture handler). It calls commitEndEdit() -> emit('endEdit') ->
    // endEdit() -> editingCell.value = null. Use nextTick to move focus to
    // the next row after the edit state settles.
    nextTick(() => {
      if (ri >= 0 && fi >= 0 && ri < recs.length - 1) {
        focusedCell.value = { recordId: recs[ri + 1].id, fieldId: visibleFields.value[fi].id }
      }
    })
    return
  }

  // Escape in editing cell handled by CellRenderer internally
  // For all other keys, let inputs handle their own events
  if (isInput) return

  if ((e.ctrlKey || e.metaKey) && e.key === 'z') {
    e.preventDefault()
    if (e.shiftKey) tableStore.redo()
    else tableStore.undo()
    return
  }

  if ((e.ctrlKey || e.metaKey) && e.key === '/') {
    e.preventDefault()
    showShortcutHelp.value = !showShortcutHelp.value
    return
  }

  // Ctrl+A: select all cells
  if ((e.ctrlKey || e.metaKey) && e.key === 'a') {
    e.preventDefault()
    const recs = records.value
    const fields = visibleFields.value
    if (recs.length > 0 && fields.length > 0) {
      selectionAnchor.value = { rowIndex: 0, colIndex: 0 }
      selectionEnd.value = { rowIndex: recs.length - 1, colIndex: fields.length - 1 }
      focusedCell.value = { recordId: recs[0].id, fieldId: fields[0].id }
    }
    return
  }

  const recs = records.value
  const fields = visibleFields.value
  if (recs.length === 0 || fields.length === 0) return

  const current = focusedCell.value || editingCell.value
  if (!current) return

  const ri = recs.findIndex((r) => r.id === current.recordId)
  const fi = fields.findIndex((f) => f.id === current.fieldId)
  if (ri === -1 || fi === -1) return

  let newRi = ri
  let newFi = fi
  let handled = false

  switch (e.key) {
    case 'ArrowUp':
      if (!editingCell.value) { newRi = Math.max(0, ri - 1); handled = true }
      break
    case 'ArrowDown':
      if (!editingCell.value) { newRi = Math.min(recs.length - 1, ri + 1); handled = true }
      break
    case 'ArrowLeft':
      if (!editingCell.value) { newFi = Math.max(0, fi - 1); handled = true }
      break
    case 'ArrowRight':
      if (!editingCell.value) { newFi = Math.min(fields.length - 1, fi + 1); handled = true }
      break
    case 'Tab':
      e.preventDefault()
      if (e.shiftKey) {
        if (fi > 0) { newFi = fi - 1 }
        else if (ri > 0) { newRi = ri - 1; newFi = fields.length - 1 }
      } else {
        if (fi < fields.length - 1) { newFi = fi + 1 }
        else if (ri < recs.length - 1) { newRi = ri + 1; newFi = 0 }
      }
      handled = true
      break
    case 'Enter':
      if (editingCell.value) {
        endEdit()
        focusedCell.value = { recordId: current.recordId, fieldId: current.fieldId }
      } else if (focusedCell.value) {
        startEdit(focusedCell.value.recordId, focusedCell.value.fieldId)
        focusedCell.value = null
        clearSelection()
      }
      handled = true
      break
    case 'Escape':
      if (editingCell.value) {
        focusedCell.value = { recordId: current.recordId, fieldId: current.fieldId }
        endEdit()
      } else if (hasMultiCellSelection.value) {
        clearSelection()
        focusedCell.value = { recordId: current.recordId, fieldId: current.fieldId }
      } else if (focusedCell.value) {
        focusedCell.value = null
        clearSelection()
      }
      if (selectedRows.value.size > 0) selectedRows.value.clear()
      handled = true
      break
    case 'c':
      if ((e.ctrlKey || e.metaKey) && !editingCell.value) {
        copySelectionToClipboard()
        handled = true
      }
      break
    case 'v':
      if ((e.ctrlKey || e.metaKey) && !editingCell.value) {
        pasteFromClipboard()
        // Don't set handled — let the native paste event reach the
        // hidden textarea (used as HTTP fallback inside pasteFromClipboard).
        // e.preventDefault() on keydown can suppress the paste event.
        return
      }
      break
    case 'Delete':
    case 'Backspace':
      if (!editingCell.value) {
        clearSelectionValues()
        handled = true
      }
      break
    default:
      if (!editingCell.value && focusedCell.value && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const field = fields.find((f) => f.id === focusedCell.value!.fieldId)
        if (field && (field.type === FieldType.Text || field.type === FieldType.Number || field.type === FieldType.URL || field.type === FieldType.Email || field.type === FieldType.Phone || field.type === FieldType.Currency || field.type === FieldType.Location)) {
          tableStore.updateCellValue(focusedCell.value.recordId, focusedCell.value.fieldId, e.key)
          startEdit(focusedCell.value.recordId, focusedCell.value.fieldId)
          focusedCell.value = null
          clearSelection()
          handled = true
        }
      }
      if (!handled) return
  }

  if (handled) {
    e.preventDefault()
    if (newRi !== ri || newFi !== fi) {
      const newRecordId = recs[newRi].id
      const newFieldId = fields[newFi].id
      if (editingCell.value) endEdit()
      focusedCell.value = { recordId: newRecordId, fieldId: newFieldId }

      // Shift+Arrow: extend selection; otherwise reset to single cell
      if (e.shiftKey && (e.key.startsWith('Arrow'))) {
        if (!selectionAnchor.value) {
          selectionAnchor.value = { rowIndex: ri, colIndex: fi }
        }
        selectionEnd.value = { rowIndex: newRi, colIndex: newFi }
      } else {
        selectionAnchor.value = { rowIndex: newRi, colIndex: newFi }
        selectionEnd.value = { rowIndex: newRi, colIndex: newFi }
      }

      if (!hasGroups.value) {
        rowVirtualizer.value.scrollToIndex(newRi, { align: 'auto' })
      } else {
        const flatIdx = groupFlatItems.value.findIndex(
          item => item.type === 'data' && item.record?.id === newRecordId,
        )
        if (flatIdx !== -1) {
          groupVirtualizer.value.scrollToIndex(flatIdx, { align: 'auto' })
        }
      }
      nextTick(() => {
        const td = tableRef.value?.querySelector(`td[data-cell="${newRecordId}-${newFieldId}"]`) as HTMLElement | null
        td?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
      })
    }
  }
}

onMounted(() => {
  document.addEventListener('mousedown', handleClickOutside, true)
  document.addEventListener('keydown', handleKeyDown, true)
  document.addEventListener('mouseup', handleDocumentMouseUp)
})

onUnmounted(() => {
  document.removeEventListener('mousedown', handleClickOutside, true)
  document.removeEventListener('keydown', handleKeyDown, true)
  document.removeEventListener('mouseup', handleDocumentMouseUp)
})
</script>

<template>
  <div v-if="tableStore.activeTable" class="h-full flex flex-col overflow-hidden">
    <!-- Batch action bar -->
    <div
      v-if="selectedRows.size > 0"
      class="flex items-center gap-3 px-4 py-2"
      style="background: var(--zq-brand-color-light); border-bottom: 1px solid var(--zq-border-color-light);"
    >
      <el-checkbox :model-value="allSelected" @change="toggleSelectAll" size="small" />
      <span class="text-xs font-medium" style="color: var(--zq-brand-color);">
        {{ t('table.selectedCount', { count: selectedRows.size }) }}
      </span>
      <el-button size="small" plain @click="selectedRows.clear()">
        {{ t('common.cancel') }}
      </el-button>
      <el-button size="small" plain @click="batchDuplicate">
        <el-icon class="mr-1"><DocumentCopy /></el-icon>
        {{ t('common.duplicate') }}
      </el-button>
      <el-button size="small" type="danger" plain @click="batchDelete">
        <el-icon class="mr-1"><Delete /></el-icon>
        {{ t('table.batchDelete') }}
      </el-button>
    </div>

    <div ref="tableRef" class="flex-1 overflow-auto zq-table-scroll" :class="scrollShadow" tabindex="0" @scroll="handleTableScroll">
      <!-- Empty state -->
      <div v-if="records.length === 0 && !hasGroups && !tableStore.loading" class="flex flex-col items-center justify-center py-20 px-4">
        <div class="w-48 h-48 mb-6 flex items-center justify-center rounded-full" style="background: var(--zq-bg-secondary);">
          <svg width="96" height="96" viewBox="0 0 96 96" fill="none" xmlns="http://www.w3.org/2000/svg">
            <rect x="16" y="24" width="64" height="48" rx="4" stroke="var(--zq-border-color)" stroke-width="2" fill="none"/>
            <line x1="16" y1="38" x2="80" y2="38" stroke="var(--zq-border-color)" stroke-width="2"/>
            <line x1="40" y1="24" x2="40" y2="72" stroke="var(--zq-border-color-light)" stroke-width="1.5"/>
            <line x1="60" y1="24" x2="60" y2="72" stroke="var(--zq-border-color-light)" stroke-width="1.5"/>
            <line x1="16" y1="52" x2="80" y2="52" stroke="var(--zq-border-color-light)" stroke-width="1.5"/>
            <circle cx="48" cy="72" r="12" fill="var(--zq-brand-color)" opacity="0.15"/>
            <line x1="44" y1="72" x2="52" y2="72" stroke="var(--zq-brand-color)" stroke-width="2" stroke-linecap="round"/>
            <line x1="48" y1="68" x2="48" y2="76" stroke="var(--zq-brand-color)" stroke-width="2" stroke-linecap="round"/>
          </svg>
        </div>
        <div class="text-sm font-medium mb-2" style="color: var(--zq-text-primary);">{{ t('table.emptyTable') }}</div>
        <div class="text-xs mb-6" style="color: var(--zq-text-placeholder);">{{ t('table.addRecord') }}</div>
        <el-button type="primary" @click="tableStore.addRecord()">
          <el-icon class="mr-1"><Plus /></el-icon>
          {{ t('table.addRecord') }}
        </el-button>
      </div>

      <table v-else :class="{ 'zq-table-zebra': tableStore.activeView?.zebra }" style="min-width: max-content; border-collapse: separate; border-spacing: 0; user-select: none;" @mousemove="handleTableMouseMove">
        <!-- Header -->
        <thead>
          <tr>
            <!-- Row index column header (shows checkbox for select all) -->
            <th
              class="sticky top-0 left-0 z-20 px-2 py-2 text-center text-xs font-medium select-none"
              style="background: var(--zq-bg-header); border-bottom: 1px solid var(--zq-border-color); border-right: 1px solid var(--zq-border-color-light); width: 52px; min-width: 52px;"
            >
              <el-checkbox :model-value="allSelected" @change="toggleSelectAll" size="small" />
            </th>
            <!-- Field columns -->
            <th
              v-for="field in visibleFields"
              :key="field.id"
              :data-field-id="field.id"
              draggable="true"
              class="sticky top-0 z-10 px-3 py-2 text-left text-xs font-medium whitespace-nowrap select-none relative group/th"
              :class="{
                'zq-frozen-col': isFrozenField(field.id),
                'zq-frozen-col-last': isLastFrozenField(field.id),
                'opacity-50': draggingFieldId === field.id,
                'zq-col-drag-over': dragOverFieldId === field.id && draggingFieldId !== field.id,
              }"
              :style="{
                background: 'var(--zq-bg-header)',
                borderBottom: '1px solid var(--zq-border-color)',
                borderRight: '1px solid var(--zq-border-color-light)',
                color: 'var(--zq-text-secondary)',
                width: field.width + 'px',
                minWidth: field.width + 'px',
                ...(isFrozenField(field.id) ? { left: getFrozenLeft(field.id) + 'px', zIndex: 21 } : {}),
              }"
              @contextmenu="handleHeaderContextMenu($event, field)"
              @dragstart="handleColDragStart($event, field.id)"
              @dragover="handleColDragOver($event, field.id)"
              @drop="handleColDrop($event, field.id)"
              @dragend="handleColDragEnd"
            >
              <!-- Field name or rename input with dropdown arrow -->
              <div class="flex items-center justify-between gap-2 pr-2 flex-1 min-w-0">
                <div class="flex items-center gap-1.5 min-w-0 flex-1">
                  <FieldIcon :type="field.type" :size="13" class="opacity-60 flex-shrink-0" />
                  <template v-if="renamingFieldId === field.id">
                    <input
                      ref="renameInputRef"
                      v-model="renamingFieldValue"
                      class="text-xs font-medium outline-none border-b border-[var(--zq-brand-color)] bg-transparent w-full py-0.5"
                      :style="{ color: 'var(--zq-text-primary)' }"
                      @blur="confirmRename"
                      @keyup.enter="confirmRename"
                      @keyup.escape="cancelRename"
                    />
                  </template>
                  <template v-else>
                    <span class="truncate">{{ field.name }}</span>
                    <el-tooltip v-if="field.description" :content="field.description" placement="bottom" :show-after="300">
                      <el-icon :size="11" class="flex-shrink-0 opacity-40 hover:opacity-80 cursor-help"><InfoFilled /></el-icon>
                    </el-tooltip>
                  </template>
                </div>

                <div class="flex items-center gap-0.5 flex-shrink-0">
                  <!-- Filter shortcut (visible on hover or when active) -->
                  <el-tooltip :content="fieldHasFilter(field.id) ? t('table.clearFilter') : t('table.filterByField')" placement="bottom" :show-after="400">
                    <span
                      class="zq-header-filter w-5 h-5 flex items-center justify-center rounded cursor-pointer transition-opacity"
                      :class="fieldHasFilter(field.id) ? 'opacity-100' : 'opacity-0 group-hover/th:opacity-100'"
                      :style="{ color: fieldHasFilter(field.id) ? 'var(--zq-brand-color)' : 'var(--zq-text-secondary)' }"
                      @click.stop="quickFilterField($event, field)"
                    >
                      <el-icon :size="12"><Filter /></el-icon>
                    </span>
                  </el-tooltip>
                  <!-- Dropdown arrow button (visible on hover) - opens same context menu -->
                  <span
                    class="zq-header-arrow w-5 h-5 flex items-center justify-center rounded opacity-0 group-hover/th:opacity-100 cursor-pointer transition-opacity"
                    @click.stop="handleHeaderArrowClick($event, field)"
                  >
                    <el-icon :size="12" style="color: var(--zq-text-secondary);"><ArrowDown /></el-icon>
                  </span>
                </div>
              </div>

              <!-- Resize handle -->
              <div
                class="absolute right-0 top-0 h-full w-1 cursor-col-resize opacity-0 group-hover/th:opacity-100 hover:!opacity-100"
                style="background: var(--zq-brand-color);"
                @mousedown="startResize($event, field)"
                @dblclick.stop="autoFitColumnWidth(field)"
              />
            </th>
            <!-- Add field column -->
            <th
              ref="addFieldBtnRef"
              class="sticky top-0 z-10 px-3 py-2 text-center select-none relative"
              style="background: var(--zq-bg-header); border-bottom: 1px solid var(--zq-border-color); color: var(--zq-text-placeholder); width: 48px;"
            >
              <div class="cursor-pointer hover:opacity-70" @click="openAddFieldPopover">
                <el-icon :size="14"><Plus /></el-icon>
              </div>
            </th>
          </tr>
        </thead>

        <!-- Grouped body with virtual scrolling -->
        <template v-if="hasGroups">
          <tbody>
            <tr v-if="beforeGroupHeight > 0" aria-hidden="true">
              <td :colspan="visibleFields.length + 2" :style="{ height: beforeGroupHeight + 'px', padding: 0, border: 'none' }" />
            </tr>
            <template v-for="item in virtualGroupItems" :key="item.key">
              <!-- Group header row -->
              <tr v-if="item.type === 'header'" class="zq-group-header" @click="tableStore.toggleGroupCollapse(item.group.key)">
                <td
                  :colspan="visibleFields.length + 2"
                  class="px-3 py-2 text-xs font-semibold sticky left-0 cursor-pointer select-none"
                  style="background: var(--zq-bg-secondary); color: var(--zq-text-primary); border-bottom: 1px solid var(--zq-border-color-light);"
                >
                  <div class="flex items-center gap-1.5">
                    <el-icon :size="14" class="zq-group-chevron transition-transform" :class="{ 'rotate-90': !tableStore.isGroupCollapsed(item.group.key) }">
                      <CaretRight />
                    </el-icon>
                    <span>{{ item.group.label || t('kanban.uncategorized') }}</span>
                    <span class="font-normal" style="color: var(--zq-text-placeholder);">({{ item.group.records.length }})</span>
                    <template v-if="item.groupIdx === 0">
                      <span class="ml-auto text-[10px] font-normal px-2 py-0.5 rounded cursor-pointer hover:bg-black/5 dark:hover:bg-white/10 transition-colors" style="color: var(--zq-text-placeholder);" @click.stop="tableStore.collapsedGroups.size === groupedRecords.length ? tableStore.expandAllGroups() : tableStore.collapseAllGroups()">
                        {{ tableStore.collapsedGroups.size === groupedRecords.length ? t('toolbar.expandAll') : t('toolbar.collapseAll') }}
                      </span>
                    </template>
                  </div>
                </td>
              </tr>
              <!-- Group data row -->
              <tr
                v-else-if="item.type === 'data'"
                class="transition-colors group/row zq-row-indicator"
                :class="{ 'zq-row-selected': selectedRows.has(item.record.id) }"
                :style="{ ...getRowConditionalStyle(item.record), background: getRowConditionalStyle(item.record).background ?? (hoveredRow === item.record.id ? 'var(--zq-bg-cell-hover)' : selectedRows.has(item.record.id) ? 'var(--zq-brand-color-light)' : 'var(--zq-bg-cell)') }"
                @mouseenter="hoveredRow = item.record.id"
                @mouseleave="hoveredRow = null"
                @contextmenu="handleRowContextMenu($event, item.record.id)"
              >
                <td
                  draggable="true"
                  class="zq-sticky-col zq-row-num-cell px-1 py-0 text-xs text-center cursor-grab active:cursor-grabbing"
                  :style="{ left: '0px', borderBottom: '1px solid var(--zq-border-color-light)', borderRight: '1px solid var(--zq-border-color-light)', color: 'var(--zq-text-placeholder)', width: '52px', background: selectedRows.has(item.record.id) ? 'var(--zq-brand-color-light)' : hoveredRow === item.record.id ? 'var(--zq-bg-cell-hover)' : 'var(--zq-bg-cell)' }"
                  @dragstart="handleRowDragStart($event, item.record.id)"
                  @dblclick="openDetail(item.record.id)"
                >
                  <div class="flex items-center justify-center h-full">
                    <span class="zq-row-num">{{ groupGlobalOffsets[item.groupIdx] + item.recordLocalIdx + 1 }}</span>
                    <div class="zq-row-actions">
                      <el-icon :size="12" class="opacity-60 flex-shrink-0 cursor-grab"><Rank /></el-icon>
                      <el-checkbox :model-value="selectedRows.has(item.record.id)" @click.native.stop="(e: Event) => toggleSelect(item.record.id, e)" size="small" />
                    </div>
                  </div>
                </td>
                <td
                  v-for="(field, fIdx) in visibleFields"
                  :key="field.id"
                  :data-cell="`${item.record.id}-${field.id}`"
                  class="p-0 text-xs cursor-default"
                  :class="[
                    { 'zq-cell-editing': isEditing(item.record.id, field.id) },
                    { 'zq-cell-title': isTitleField(field) && !isEditing(item.record.id, field.id) },
                    { 'zq-cell-focused': focusedCell?.recordId === item.record.id && focusedCell?.fieldId === field.id },
                    { 'zq-frozen-col': isFrozenField(field.id) },
                    { 'zq-frozen-col-last': isLastFrozenField(field.id) },
                    { 'zq-cell-search-hit': cellMatchesSearch(item.record.id, field.id) },
                    { 'zq-cell-in-selection': isCellInSelection(getCellRowIndex(item.record.id), fIdx) },
                    { 'zq-cell-error': !!cellErrors[`${item.record.id}:${field.id}`] },
                    getSelectionBorderClasses(getCellRowIndex(item.record.id), fIdx),
                  ]"
                  :style="{ borderBottom: '1px solid var(--zq-border-color-light)', borderRight: '1px solid var(--zq-border-color-light)', color: 'var(--zq-text-primary)', width: field.width + 'px', maxWidth: field.width + 'px', height: currentRowHeight + 'px', ...(isFrozenField(field.id) ? { left: getFrozenLeft(field.id) + 'px' } : {}) }"
                  @click="handleCellClick($event, item.record.id, field.id)"
                  @dblclick="handleCellDblClick($event, item.record.id, field.id)"
                  @mousedown="handleCellMouseDown($event, item.record.id, field.id)"
                >
                  <div class="w-full h-full px-2 flex items-center">
                    <CellRenderer :field="field" :value="item.record.values[field.id]" :record-id="item.record.id" :editing="isEditing(item.record.id, field.id)" @update="(val) => handleCellUpdate(item.record.id, field.id, val)" @start-edit="startEdit(item.record.id, field.id)" @end-edit="endEdit" @expand-link="handleLinkExpand" @open-link-selector="handleOpenLinkSelector(item.record.id, field.id)" />
                  </div>
                </td>
                <td style="border-bottom: 1px solid var(--zq-border-color-light);" />
              </tr>
              <!-- Group subtotal row -->
              <tr v-else-if="item.type === 'subtotal'" class="zq-group-subtotal">
                <td
                  class="zq-sticky-col px-1 py-0 text-[10px] text-center"
                  :style="{ left: '0px', width: '52px', borderBottom: '2px solid var(--zq-border-color-light)', borderRight: '1px solid var(--zq-border-color-light)', background: 'var(--zq-bg-secondary)', color: 'var(--zq-text-placeholder)' }"
                >
                  &Sigma;
                </td>
                <td
                  v-for="field in visibleFields"
                  :key="'gsub-' + field.id"
                  class="p-0 text-[11px]"
                  :style="{ borderBottom: '2px solid var(--zq-border-color-light)', borderRight: '1px solid var(--zq-border-color-light)', width: field.width + 'px', maxWidth: field.width + 'px', height: '28px', background: 'var(--zq-bg-secondary)' }"
                >
                  <div v-if="getFieldSummaryAgg(field.id)" class="flex items-center h-full px-2 truncate">
                    <span class="mr-1" style="color: var(--zq-text-placeholder);">{{ summaryLabel(field.id) }}</span>
                    <span class="font-medium" style="color: var(--zq-text-primary);">{{ formatGroupSubtotalValue(item.group.subtotals[field.id], field.id) }}</span>
                  </div>
                </td>
                <td :style="{ borderBottom: '2px solid var(--zq-border-color-light)', background: 'var(--zq-bg-secondary)' }" />
              </tr>
            </template>
            <tr v-if="afterGroupHeight > 0" aria-hidden="true">
              <td :colspan="visibleFields.length + 2" :style="{ height: afterGroupHeight + 'px', padding: 0, border: 'none' }" />
            </tr>
          </tbody>
        </template>

        <!-- Ungrouped body with virtual scrolling -->
        <tbody v-else>
          <!-- Top spacer for virtual scroll -->
          <tr v-if="beforeVirtualHeight > 0" aria-hidden="true">
            <td :colspan="visibleFields.length + 2" :style="{ height: beforeVirtualHeight + 'px', padding: 0, border: 'none' }" />
          </tr>

          <tr
            v-for="{ record, index } in virtualRecordRows"
            :key="record.id"
            class="transition-colors group/row zq-row-indicator"
            :class="{
              'opacity-50': draggingRowId === record.id,
              'zq-row-drag-over': dragOverRowId === record.id && draggingRowId !== record.id,
              'zq-row-selected': selectedRows.has(record.id),
            }"
            :style="{ ...getRowConditionalStyle(record), background: getRowConditionalStyle(record).background ?? (hoveredRow === record.id ? 'var(--zq-bg-cell-hover)' : selectedRows.has(record.id) ? 'var(--zq-brand-color-light)' : 'var(--zq-bg-cell)') }"
            @mouseenter="hoveredRow = record.id"
            @mouseleave="hoveredRow = null"
            @contextmenu="handleRowContextMenu($event, record.id)"
            @dragover="handleRowDragOver($event, record.id)"
            @drop="handleRowDrop($event, record.id)"
            @dragend="handleRowDragEnd"
          >
            <td
              draggable="true"
              class="zq-sticky-col zq-row-num-cell px-1 py-0 text-xs text-center cursor-grab active:cursor-grabbing"
              :style="{ left: '0px', borderBottom: '1px solid var(--zq-border-color-light)', borderRight: '1px solid var(--zq-border-color-light)', color: 'var(--zq-text-placeholder)', width: '52px', background: selectedRows.has(record.id) ? 'var(--zq-brand-color-light)' : hoveredRow === record.id ? 'var(--zq-bg-cell-hover)' : 'var(--zq-bg-cell)' }"
              @dragstart="handleRowDragStart($event, record.id)"
              @dblclick="openDetail(record.id)"
            >
              <div class="flex items-center justify-center h-full">
                <span class="zq-row-num">{{ index + 1 }}</span>
                <div class="zq-row-actions">
                  <el-icon :size="12" class="opacity-60 flex-shrink-0 cursor-grab"><Rank /></el-icon>
                  <el-checkbox :model-value="selectedRows.has(record.id)" @click.native.stop="(e: Event) => toggleSelect(record.id, e)" size="small" />
                </div>
              </div>
            </td>
            <td
              v-for="(field, fIdx) in visibleFields"
              :key="field.id"
              :data-cell="`${record.id}-${field.id}`"
              class="p-0 text-xs cursor-default"
              :class="[
                { 'zq-cell-editing': isEditing(record.id, field.id) },
                { 'zq-cell-title': isTitleField(field) && !isEditing(record.id, field.id) },
                { 'zq-cell-focused': focusedCell?.recordId === record.id && focusedCell?.fieldId === field.id },
                { 'zq-frozen-col': isFrozenField(field.id) },
                { 'zq-frozen-col-last': isLastFrozenField(field.id) },
                { 'zq-cell-search-hit': cellMatchesSearch(record.id, field.id) },
                { 'zq-cell-in-selection': isCellInSelection(index, fIdx) },
                { 'zq-cell-error': !!cellErrors[`${record.id}:${field.id}`] },
                getSelectionBorderClasses(index, fIdx),
              ]"
              :style="{
                borderBottom: '1px solid var(--zq-border-color-light)',
                borderRight: '1px solid var(--zq-border-color-light)',
                color: 'var(--zq-text-primary)',
                width: field.width + 'px',
                maxWidth: field.width + 'px',
                height: currentRowHeight + 'px',
                ...(isFrozenField(field.id) ? { left: getFrozenLeft(field.id) + 'px' } : {}),
              }"
              @click="handleCellClick($event, record.id, field.id)"
              @dblclick="handleCellDblClick($event, record.id, field.id)"
              @mousedown="handleCellMouseDown($event, record.id, field.id)"
            >
              <div class="w-full h-full px-2 flex items-center">
                <CellRenderer
                  :field="field"
                  :value="record.values[field.id]"
                  :record-id="record.id"
                  :editing="isEditing(record.id, field.id)"
                  @update="(val) => handleCellUpdate(record.id, field.id, val)"
                  @start-edit="startEdit(record.id, field.id)"
                  @end-edit="endEdit"
                  @expand-link="handleLinkExpand"
                  @open-link-selector="handleOpenLinkSelector(record.id, field.id)"
                />
              </div>
            </td>
            <td style="border-bottom: 1px solid var(--zq-border-color-light);" />
          </tr>

          <!-- Bottom spacer for virtual scroll -->
          <tr v-if="afterVirtualHeight > 0" aria-hidden="true">
            <td :colspan="visibleFields.length + 2" :style="{ height: afterVirtualHeight + 'px', padding: 0, border: 'none' }" />
          </tr>

          <!-- Loading more indicator -->
          <tr v-if="tableStore.loadingMore" class="zq-loading-more">
            <td :colspan="visibleFields.length + 2" class="text-center py-3 text-xs" style="color: var(--zq-text-placeholder); border-bottom: 1px solid var(--zq-border-color-light);">
              <el-icon class="is-loading mr-1"><Loading /></el-icon>
              {{ t('common.loading') }}
            </td>
          </tr>

          <!-- Add row -->
          <tr class="zq-add-row group/add">
            <td
              class="zq-sticky-col px-2 py-0 text-center"
              style="left: 0; border-bottom: 1px solid var(--zq-border-color-light); border-right: 1px solid var(--zq-border-color-light); width: 52px; height: 36px; background: var(--zq-bg-cell);"
            >
              <el-icon
                :size="14"
                class="cursor-pointer text-[var(--zq-brand-color)] opacity-60 group-hover/add:opacity-100 transition-opacity"
                @click="tableStore.addRecord()"
              ><Plus /></el-icon>
            </td>
            <td
              :colspan="visibleFields.length + 1"
              class="px-3 py-0 text-xs cursor-pointer select-none"
              style="border-bottom: 1px solid var(--zq-border-color-light); color: var(--zq-text-placeholder); height: 36px;"
              @click="tableStore.addRecord()"
            >
              <span class="opacity-0 group-hover/add:opacity-100 transition-opacity">{{ t('table.addRecord') }}</span>
            </td>
          </tr>

        </tbody>
      </table>
    </div>

    <!-- Batch operations toolbar -->
    <Transition name="batch-bar">
      <div v-if="showBatchBar" class="zq-batch-bar">
        <div class="zq-batch-bar-left">
          <el-checkbox
            :model-value="allSelected"
            size="small"
            @change="toggleSelectAll"
          />
          <span class="zq-batch-count">{{ t('table.selectedCount', { count: batchOperationCount }) }}</span>
        </div>
        <div class="zq-batch-bar-actions">
          <el-button size="small" :loading="batchLoading" @click="batchDuplicate">
            <template #icon><el-icon :size="14"><DocumentCopy /></el-icon></template>
            {{ t('common.duplicate') }}
          </el-button>
          <el-button size="small" @click="openBatchEdit">
            <template #icon><el-icon :size="14"><Edit /></el-icon></template>
            {{ t('table.batchEdit') }}
          </el-button>
          <el-button size="small" type="danger" plain :loading="batchLoading" @click="batchDelete">
            <template #icon><el-icon :size="14"><Delete /></el-icon></template>
            {{ t('common.delete') }}
          </el-button>
          <el-button size="small" text @click="selectedRows.clear()">
            {{ t('common.cancel') }}
          </el-button>
        </div>
      </div>
    </Transition>

    <!-- Summary Row (fixed at bottom, syncs horizontal scroll) -->
    <div v-if="showSummaryRow" ref="summaryRowRef" class="zq-summary-row flex-shrink-0 overflow-hidden" style="background: var(--zq-bg-header); border-top: 1px solid var(--zq-border-color);">
      <table style="min-width: max-content; border-collapse: separate; border-spacing: 0;">
        <tr>
          <td
            class="zq-summary-sticky-col px-2 py-0 text-center text-xs font-semibold"
            style="position: sticky; left: 0; z-index: 3; width: 52px; min-width: 52px; height: 32px; background: var(--zq-bg-header); border-right: 1px solid var(--zq-border-color-light); color: var(--zq-text-placeholder);"
          >
            &Sigma;
          </td>
          <td
            v-for="field in visibleFields"
            :key="'sum-' + field.id"
            class="px-2 py-0 text-xs cursor-pointer select-none relative group/sum"
            :class="{
              'zq-frozen-col': isFrozenField(field.id),
              'zq-frozen-col-last': isLastFrozenField(field.id),
            }"
            :style="{
              width: field.width + 'px',
              minWidth: field.width + 'px',
              height: '32px',
              borderRight: '1px solid var(--zq-border-color-light)',
              color: 'var(--zq-text-secondary)',
              background: 'var(--zq-bg-header)',
              ...(isFrozenField(field.id) ? { position: 'sticky', left: getFrozenLeft(field.id) + 'px', zIndex: 3 } : {}),
            }"
            @click="toggleSummaryPopover(field.id, $event)"
          >
            <div class="flex items-center h-full truncate">
              <template v-if="getFieldSummaryAgg(field.id)">
                <span class="text-[var(--zq-text-placeholder)] mr-1">{{ summaryLabel(field.id) }}</span>
                <span class="font-medium" style="color: var(--zq-text-primary);">{{ formatSummaryValue(field.id) }}</span>
              </template>
              <span v-else class="text-[var(--zq-text-placeholder)] opacity-30 group-hover/sum:opacity-70 transition-opacity text-xs">
                {{ t('summary.clickToAdd') }}
              </span>
            </div>
          </td>
          <td />
        </tr>
      </table>
    </div>

    <!-- Summary popover (teleported to body to avoid overflow clipping) -->
    <Teleport to="body">
      <div
        v-if="summaryPopoverFieldId"
        class="zq-summary-popover fixed z-[9999] rounded-lg shadow-lg py-1"
        :style="{
          top: (summaryPopoverPos.top - 8) + 'px',
          left: summaryPopoverPos.left + 'px',
          transform: 'translateY(-100%)',
          background: 'var(--zq-bg-primary)',
          border: '1px solid var(--zq-border-color-light)',
          minWidth: '160px',
        }"
        @click.stop
      >
        <div
          class="px-3 py-1.5 text-xs cursor-pointer hover:bg-[var(--zq-bg-cell-hover)] transition-colors"
          :class="{ 'font-semibold': !getFieldSummaryAgg(summaryPopoverFieldId) }"
          style="color: var(--zq-text-secondary);"
          @click="selectSummaryAgg(summaryPopoverFieldId!, null)"
        >
          {{ t('summary.none') }}
        </div>
        <div style="border-top: 1px solid var(--zq-border-color-light); margin: 2px 0;" />
        <div
          v-for="opt in getSummaryOptions(visibleFields.find(f => f.id === summaryPopoverFieldId))"
          :key="opt.value"
          class="px-3 py-1.5 text-xs cursor-pointer hover:bg-[var(--zq-bg-cell-hover)] transition-colors"
          :class="{ 'font-semibold': getFieldSummaryAgg(summaryPopoverFieldId!) === opt.value }"
          :style="{ color: getFieldSummaryAgg(summaryPopoverFieldId!) === opt.value ? 'var(--zq-brand-color)' : 'var(--zq-text-primary)' }"
          @click="selectSummaryAgg(summaryPopoverFieldId!, opt.value)"
        >
          {{ t(opt.labelKey) }}
        </div>
      </div>
    </Teleport>

    <!-- Footer -->
    <div class="flex items-center gap-4 px-4 py-2 text-xs flex-shrink-0" style="background: var(--zq-bg-header); border-top: 1px solid var(--zq-border-color); color: var(--zq-text-secondary);">
      <span>
        {{ t('table.rowCount', { count: records.length }) }}
        <template v-if="tableStore.activePagination && tableStore.activePagination.total > records.length">
          / {{ tableStore.activePagination.total }}
        </template>
      </span>
      <span style="color: var(--zq-text-placeholder);">{{ visibleFields.length }} {{ t('toolbar.fields') }}</span>
      <span v-if="selectedRows.size > 0" style="color: var(--zq-brand-color);">{{ t('table.selectedCount', { count: selectedRows.size }) }}</span>
      <span class="ml-auto flex items-center gap-2" style="color: var(--zq-text-placeholder);">
        <span>⌘Z {{ t('toolbar.undo') }} · ⌘C {{ t('toolbar.copy') }}</span>
        <span class="cursor-pointer hover:text-[var(--zq-brand-color)] transition-colors" @click="showShortcutHelp = true">⌘/ {{ t('table.keyboardShortcuts') }}</span>
      </span>
    </div>

    <!-- Right-click context menu (teleported) -->
    <Teleport to="body">
      <div
        v-if="contextMenuVisible && contextMenuField"
        class="zq-header-context-menu fixed z-[9999] py-1 rounded-lg shadow-lg"
        style="background: var(--zq-bg-primary); border: 1px solid var(--zq-border-color-light); min-width: 180px;"
        :style="{ left: contextMenuPos.x + 'px', top: contextMenuPos.y + 'px' }"
      >
        <div class="zq-ctx-item" @click="handleHeaderCommand('editField', contextMenuField!)">
          <el-icon :size="14"><Edit /></el-icon> {{ t('table.editField') }}
        </div>
        <div class="zq-ctx-item" @click="handleHeaderCommand('rename', contextMenuField!)">
          <el-icon :size="14"><Edit /></el-icon> {{ t('table.renameField') }}
        </div>

        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleHeaderCommand('sortAsc', contextMenuField!)">
          <el-icon :size="14"><SortUp /></el-icon> {{ t('table.sortAsc') }}
        </div>
        <div class="zq-ctx-item" @click="handleHeaderCommand('sortDesc', contextMenuField!)">
          <el-icon :size="14"><SortDown /></el-icon> {{ t('table.sortDesc') }}
        </div>
        <div class="zq-ctx-item" @click="handleHeaderCommand('clearSort', contextMenuField!)">
          <el-icon :size="14"><RemoveFilled /></el-icon> {{ t('table.clearSort') }}
        </div>

        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleHeaderCommand('filterByField', contextMenuField!)">
          <el-icon :size="14"><Filter /></el-icon> {{ t('table.filterByField') }}
        </div>
        <template v-if="contextMenuField!.options && contextMenuField!.options.length > 0">
          <div
            v-for="opt in contextMenuField!.options"
            :key="opt.id"
            class="zq-ctx-item"
            @click="handleHeaderCommand(`filterByValue:${opt.id}`, contextMenuField!)"
          >
            <span class="w-2 h-2 rounded-full inline-block" :style="{ background: opt.color }" />
            {{ opt.label }}
          </div>
        </template>

        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleHeaderCommand('insertLeft', contextMenuField!)">
          <el-icon :size="14"><ArrowLeft /></el-icon> {{ t('table.insertLeft') }}
        </div>
        <div class="zq-ctx-item" @click="handleHeaderCommand('insertRight', contextMenuField!)">
          <el-icon :size="14"><ArrowRight /></el-icon> {{ t('table.insertRight') }}
        </div>

        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleHeaderCommand('duplicate', contextMenuField!)">
          <el-icon :size="14"><CopyDocument /></el-icon> {{ t('table.duplicateField') }}
        </div>
        <div class="zq-ctx-item" @click="handleHeaderCommand('hide', contextMenuField!)">
          <el-icon :size="14"><Hide /></el-icon> {{ t('table.hideField') }}
        </div>
        <div v-if="!isFrozenField(contextMenuField!.id) || !isLastFrozenField(contextMenuField!.id)" class="zq-ctx-item" @click="handleHeaderCommand('freeze', contextMenuField!)">
          <el-icon :size="14"><Lock /></el-icon> {{ t('table.frozenField') }}
        </div>
        <div v-if="tableStore.activeView?.frozenFieldId" class="zq-ctx-item" @click="handleHeaderCommand('unfreeze', contextMenuField!)">
          <el-icon :size="14"><Unlock /></el-icon> {{ t('table.unfreezeField') }}
        </div>

        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item zq-ctx-danger" @click="handleHeaderCommand('delete', contextMenuField!)">
          <el-icon :size="14"><Delete /></el-icon> {{ t('table.deleteField') }}
        </div>
      </div>
    </Teleport>

    <!-- Row right-click context menu (teleported) -->
    <Teleport to="body">
      <div
        v-if="rowContextMenuVisible && rowContextMenuRecord"
        class="zq-row-context-menu fixed z-[9999] py-1 rounded-lg shadow-lg"
        style="background: var(--zq-bg-primary); border: 1px solid var(--zq-border-color-light); min-width: 180px;"
        :style="{ left: rowContextMenuPos.x + 'px', top: rowContextMenuPos.y + 'px' }"
      >
        <div class="zq-ctx-item" @click="handleRowCommand('expand')">
          <el-icon :size="14"><Expand /></el-icon> {{ t('table.expandRecord') }}
        </div>
        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleRowCommand('insertAbove')">
          <el-icon :size="14"><Top /></el-icon> {{ t('table.insertAbove') }}
        </div>
        <div class="zq-ctx-item" @click="handleRowCommand('insertBelow')">
          <el-icon :size="14"><Bottom /></el-icon> {{ t('table.insertBelow') }}
        </div>
        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item" @click="handleRowCommand('duplicate')">
          <el-icon :size="14"><DocumentCopy /></el-icon> {{ t('common.duplicate') }}
        </div>
        <div class="zq-ctx-item" @click="handleRowCommand('copy')">
          <el-icon :size="14"><CopyDocument /></el-icon> {{ t('table.copyRecord') }}
        </div>
        <div class="zq-ctx-divider" />
        <div class="zq-ctx-item zq-ctx-danger" @click="handleRowCommand('delete')">
          <el-icon :size="14"><Delete /></el-icon> {{ t('table.deleteRecord') }}
        </div>
      </div>
    </Teleport>

    <!-- Batch edit dialog -->
    <BatchEditDialog
      :visible="batchEditVisible"
      :record-ids="[...selectedRows]"
      @close="batchEditVisible = false"
      @done="onBatchEditDone"
    />

    <!-- Field config dialog (NocoDB-style) -->
    <FieldConfigDialog
      v-model:visible="showFieldConfigDialog"
      :field="editingField"
      :anchor-field-id="addFieldAnchor"
      :insert-position="addFieldPosition"
      @saved="closeFieldPopover"
    />

    <RecordDetailDrawer v-model:visible="showDetail" v-model:record-id="detailRecordId" v-model:external-table-id="detailLinkedTableId" />

    <LinkRecordSelector
      :linked-table-id="(visibleFields.find(f => f.id === linkSelectorFieldId) as any)?.linkedTableId ?? ''"
      :model-value="linkSelectorLinkValues"
      :visible="linkSelectorVisible"
      :record-id="linkSelectorRecordId || undefined"
      :field-id="linkSelectorFieldId || undefined"
      :link-type="(visibleFields.find(f => f.id === linkSelectorFieldId) as any)?.linkType ?? 'manyToMany'"
      @update:model-value="handleLinkSelectorUpdate"
      @update:visible="linkSelectorVisible = $event"
      @expand="handleLinkExpand"
    />

    <!-- Keyboard shortcut help dialog -->
    <Teleport to="body">
      <div
        v-if="showShortcutHelp"
        class="fixed inset-0 z-[9998] flex items-center justify-center"
        style="background: rgba(0,0,0,0.3);"
        @click.self="showShortcutHelp = false"
      >
        <div class="rounded-xl shadow-2xl p-6 w-[420px] max-h-[80vh] overflow-auto" style="background: var(--zq-bg-primary);">
          <div class="flex items-center justify-between mb-4">
            <span class="text-base font-semibold" style="color: var(--zq-text-primary);">{{ t('table.keyboardShortcuts') }}</span>
            <el-icon class="cursor-pointer" style="color: var(--zq-text-placeholder);" @click="showShortcutHelp = false"><Delete /></el-icon>
          </div>
          <div class="space-y-2 text-xs" style="color: var(--zq-text-secondary);">
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('toolbar.copy') }}</span><kbd class="zq-kbd">Ctrl + C</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.paste') }}</span><kbd class="zq-kbd">Ctrl + V</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('toolbar.undo') }}</span><kbd class="zq-kbd">Ctrl + Z</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.redo') }}</span><kbd class="zq-kbd">Ctrl + Shift + Z</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.selectAll') }}</span><kbd class="zq-kbd">Ctrl + A</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.clearCell') }}</span><kbd class="zq-kbd">Delete</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.editCell') }}</span><kbd class="zq-kbd">Enter</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.cancelEdit') }}</span><kbd class="zq-kbd">Escape</kbd></div>
            <div class="flex justify-between py-1.5" style="border-bottom: 1px solid var(--zq-border-color-light);"><span>{{ t('table.navigate') }}</span><kbd class="zq-kbd">Arrow Keys</kbd></div>
            <div class="flex justify-between py-1.5"><span>{{ t('table.nextCell') }}</span><kbd class="zq-kbd">Tab / Shift + Tab</kbd></div>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style>
/* Batch operations toolbar */
.zq-batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 12px;
  background: var(--zq-bg-primary, #fff);
  border-bottom: 1px solid var(--zq-border-color, #e0e0e0);
  gap: 8px;
  flex-shrink: 0;
}
.zq-batch-bar-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.zq-batch-count {
  font-size: 12px;
  font-weight: 500;
  color: var(--zq-brand-color, #4e83fd);
}
.zq-batch-bar-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.batch-bar-enter-active,
.batch-bar-leave-active {
  transition: all 0.15s ease;
}
.batch-bar-enter-from,
.batch-bar-leave-to {
  opacity: 0;
  max-height: 0;
  padding-top: 0;
  padding-bottom: 0;
  overflow: hidden;
}
</style>
