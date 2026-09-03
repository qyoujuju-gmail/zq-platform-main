<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType } from '#/types/zq-smart-table/field'
import type { Record as TableRecord } from '#/types/zq-smart-table/table'
import type { DependencyType, GanttDependency } from '#/types/zq-smart-table/table'
import dayjs from 'dayjs'
import RecordDetailDrawer from './RecordDetailDrawer.vue'
import { ElSelect, ElOption, ElButton, ElTooltip, ElTag } from 'element-plus'
import { Calendar, Diamond, Flag, Link2 } from '@vben/icons'

function genId() {
  return `dep_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`
}

const { t } = useI18n()
const tableStore = useTableStore()

const startFieldId = ref('')
const endFieldId = ref('')
const detailRecordId = ref<string | null>(null)
const showDetail = ref(false)

type ZoomLevel = 'day' | 'week' | 'month'
const zoomLevel = ref<ZoomLevel>('day')

const ZOOM_CONFIG: Record<ZoomLevel, { dayWidth: number; labelKey: string }> = {
  day: { dayWidth: 36, labelKey: 'gantt.zoomDay' },
  week: { dayWidth: 14, labelKey: 'gantt.zoomWeek' },
  month: { dayWidth: 5, labelKey: 'gantt.zoomMonth' },
}

const dayWidth = computed(() => ZOOM_CONFIG[zoomLevel.value].dayWidth)

const dateFields = computed(() =>
  tableStore.activeTable?.fields.filter((f) => f.type === FieldType.Date) ?? [],
)
const checkboxFields = computed(() =>
  tableStore.activeTable?.fields.filter((f) => f.type === FieldType.Checkbox) ?? [],
)

const milestoneFieldId = ref('')
const showCriticalPath = ref(false)
const showDependencies = ref(true)

watch(
  dateFields,
  (fields) => {
    if (fields.length > 0 && !startFieldId.value) startFieldId.value = fields[0]!.id
    if (fields.length > 1 && !endFieldId.value) endFieldId.value = fields[1]?.id ?? fields[0]!.id
    else if (fields.length === 1 && !endFieldId.value) endFieldId.value = fields[0]!.id
  },
  { immediate: true },
)

watch(
  () => tableStore.activeView,
  (view) => {
    if (view?.ganttStartFieldId) startFieldId.value = view.ganttStartFieldId
    if (view?.ganttEndFieldId) endFieldId.value = view.ganttEndFieldId
    if (view?.ganttMilestoneFieldId) milestoneFieldId.value = view.ganttMilestoneFieldId
  },
  { immediate: true },
)

function saveFieldSelection() {
  const view = tableStore.activeView
  if (view) {
    view.ganttStartFieldId = startFieldId.value
    view.ganttEndFieldId = endFieldId.value
    view.ganttMilestoneFieldId = milestoneFieldId.value
  }
}

watch([startFieldId, endFieldId, milestoneFieldId], saveFieldSelection)

const dependencies = computed<GanttDependency[]>(() => {
  return tableStore.activeView?.ganttDependencies ?? []
})

function addDependency(fromId: string, toId: string, type: DependencyType) {
  const view = tableStore.activeView
  if (!view) return
  if (!view.ganttDependencies) view.ganttDependencies = []
  const exists = view.ganttDependencies.some(
    (d) => d.fromRecordId === fromId && d.toRecordId === toId,
  )
  if (exists) return
  view.ganttDependencies.push({ id: genId(), fromRecordId: fromId, toRecordId: toId, type })
}

function removeDependency(depId: string) {
  const view = tableStore.activeView
  if (!view || !view.ganttDependencies) return
  view.ganttDependencies = view.ganttDependencies.filter((d) => d.id !== depId)
}

function updateDependencyType(depId: string, type: DependencyType) {
  const view = tableStore.activeView
  if (!view || !view.ganttDependencies) return
  const dep = view.ganttDependencies.find((d) => d.id === depId)
  if (dep) dep.type = type
}

const titleField = computed(() =>
  tableStore.activeTable?.fields.find((f) => f.type === FieldType.Text),
)

const statusField = computed(() =>
  tableStore.activeTable?.fields.find((f) => f.type === FieldType.SingleSelect),
)

const records = computed(() => tableStore.getFilteredRecords())

interface GanttItem {
  record: TableRecord
  title: string
  start: dayjs.Dayjs | null
  end: dayjs.Dayjs | null
  status?: string
  statusColor?: string
  durationDays: number
  isMilestone: boolean
}

const ganttItems = computed<GanttItem[]>(() => {
  return records.value
    .map((r) => {
      const startVal = r.values[startFieldId.value]
      const endVal = r.values[endFieldId.value]
      const start = startVal ? dayjs(String(startVal)) : null
      const end = endVal ? dayjs(String(endVal)) : null
      const title = titleField.value ? String(r.values[titleField.value.id] ?? '') : r.id

      let status: string | undefined
      let statusColor: string | undefined
      if (statusField.value) {
        const optId = String(r.values[statusField.value.id] ?? '')
        const opt = statusField.value.options?.find((o) => o.id === optId)
        if (opt) {
          status = opt.label
          statusColor = opt.color
        }
      }

      const validStart = start?.isValid() ? start : null
      const validEnd = end?.isValid() ? end : null
      const effectiveEnd = validEnd ?? validStart
      const durationDays = validStart && effectiveEnd ? effectiveEnd.diff(validStart, 'day') + 1 : 0

      let isMilestone = false
      if (milestoneFieldId.value) {
        const val = r.values[milestoneFieldId.value]
        isMilestone = val === true || val === 'true' || val === 1
      } else if (startFieldId.value !== endFieldId.value) {
        isMilestone = validStart !== null && (validEnd === null || validStart.isSame(validEnd, 'day'))
      }

      return { record: r, title, start: validStart, end: validEnd, status, statusColor, durationDays, isMilestone }
    })
    .filter((item) => item.start !== null)
})

const ganttItemMap = computed(() => {
  const map = new Map<string, { item: GanttItem; index: number }>()
  ganttItems.value.forEach((item, idx) => {
    map.set(item.record.id, { item, index: idx })
  })
  return map
})

const noDateRecordCount = computed(() => {
  return records.value.length - ganttItems.value.length
})

const timeRange = computed(() => {
  if (ganttItems.value.length === 0) {
    const today = dayjs()
    return { start: today.subtract(7, 'day'), end: today.add(30, 'day') }
  }
  let minDate = dayjs('2099-12-31')
  let maxDate = dayjs('2000-01-01')
  for (const item of ganttItems.value) {
    if (item.start && item.start.isBefore(minDate)) minDate = item.start
    const itemEnd = item.end?.isValid() ? item.end : item.start
    if (itemEnd && itemEnd.isAfter(maxDate)) maxDate = itemEnd
  }
  const paddingBefore = zoomLevel.value === 'month' ? 14 : zoomLevel.value === 'week' ? 7 : 3
  const paddingAfter = zoomLevel.value === 'month' ? 30 : zoomLevel.value === 'week' ? 14 : 7
  return {
    start: minDate.subtract(paddingBefore, 'day'),
    end: maxDate.add(paddingAfter, 'day'),
  }
})

const totalDays = computed(() => timeRange.value.end.diff(timeRange.value.start, 'day') + 1)

const headerDays = computed(() => {
  const days: { date: dayjs.Dayjs; label: string; isToday: boolean; isWeekend: boolean }[] = []
  const today = dayjs().startOf('day')
  for (let i = 0; i < totalDays.value; i++) {
    const d = timeRange.value.start.add(i, 'day')
    days.push({
      date: d,
      label: d.format('DD'),
      isToday: d.isSame(today, 'day'),
      isWeekend: d.day() === 0 || d.day() === 6,
    })
  }
  return days
})

const headerMonths = computed(() => {
  const months: { label: string; span: number }[] = []
  let currentMonth = ''
  let currentSpan = 0
  for (const day of headerDays.value) {
    const monthLabel = day.date.format('YYYY/MM')
    if (monthLabel !== currentMonth) {
      if (currentMonth) months.push({ label: currentMonth, span: currentSpan })
      currentMonth = monthLabel
      currentSpan = 1
    } else {
      currentSpan++
    }
  }
  if (currentMonth) months.push({ label: currentMonth, span: currentSpan })
  return months
})

const headerWeeks = computed(() => {
  const weeks: { label: string; span: number }[] = []
  let currentWeek = ''
  let currentSpan = 0
  for (const day of headerDays.value) {
    const weekStart = day.date.startOf('week').format('MM/DD')
    const weekLabel = weekStart
    if (weekLabel !== currentWeek) {
      if (currentWeek) weeks.push({ label: currentWeek, span: currentSpan })
      currentWeek = weekLabel
      currentSpan = 1
    } else {
      currentSpan++
    }
  }
  if (currentWeek) weeks.push({ label: currentWeek, span: currentSpan })
  return weeks
})

function getBarLeft(item: GanttItem): number {
  if (!item.start) return 0
  return item.start.diff(timeRange.value.start, 'day') * dayWidth.value
}

function getBarWidth(item: GanttItem): number {
  if (!item.start) return 0
  const endDate = item.end?.isValid() ? item.end : item.start
  const duration = Math.max(endDate!.diff(item.start, 'day') + 1, 1)
  return Math.max(duration * dayWidth.value - 2, 8)
}

function getBarStyle(item: GanttItem) {
  if (!item.start) return { display: 'none' }
  if (item.isMilestone) {
    const left = getBarLeft(item) + dayWidth.value / 2
    return {
      left: `${left - 12}px`,
      width: '24px',
    }
  }
  return {
    left: `${getBarLeft(item)}px`,
    width: `${getBarWidth(item)}px`,
  }
}

const BAR_COLORS = ['#4e83fd', '#36b37e', '#ff991f', '#8777d9', '#00b8d9', '#ff6b6b']
function barColor(item: GanttItem, idx: number): string {
  return item.statusColor ?? BAR_COLORS[idx % BAR_COLORS.length]!
}

function barTooltip(item: GanttItem): string {
  const parts = [item.title || t('table.noTitle')]
  if (item.isMilestone) parts.push(`[${t('gantt.milestone')}]`)
  if (item.start) parts.push(`${t('gantt.startField')}: ${item.start.format('YYYY-MM-DD')}`)
  if (item.end?.isValid()) parts.push(`${t('gantt.endField')}: ${item.end.format('YYYY-MM-DD')}`)
  if (item.durationDays > 0 && !item.isMilestone) parts.push(t('gantt.durationDays', { days: item.durationDays }))
  if (item.status) parts.push(item.status)
  return parts.join('<br>')
}

const todayOffset = computed(() => {
  const today = dayjs().startOf('day')
  const offset = today.diff(timeRange.value.start, 'day')
  return offset * dayWidth.value + dayWidth.value / 2
})

const showTodayLine = computed(() => {
  const today = dayjs().startOf('day')
  return !today.isBefore(timeRange.value.start) && !today.isAfter(timeRange.value.end)
})

const scrollContainer = ref<HTMLElement | null>(null)
const leftPanel = ref<HTMLElement | null>(null)
const svgLayer = ref<SVGSVGElement | null>(null)

function scrollToToday() {
  if (!scrollContainer.value) return
  const today = dayjs().startOf('day')
  const offset = today.diff(timeRange.value.start, 'day')
  scrollContainer.value.scrollLeft = Math.max(0, offset * dayWidth.value - 300)
}

function handleTimelineScroll() {
  if (!scrollContainer.value || !leftPanel.value) return
  leftPanel.value.scrollTop = scrollContainer.value.scrollTop
}

function handleLeftPanelScroll() {
  if (!scrollContainer.value || !leftPanel.value) return
  scrollContainer.value.scrollTop = leftPanel.value.scrollTop
}

function openDetail(recordId: string) {
  detailRecordId.value = recordId
  showDetail.value = true
}

watch(ganttItems, () => {
  nextTick(() => setTimeout(scrollToToday, 50))
}, { immediate: true })

const ROW_HEIGHT = 40
const HEADER_HEIGHT = 56

// ========== Dependency Lines (SVG) ==========

interface DepLineData {
  dep: GanttDependency
  path: string
  arrowPoints: string
  midX: number
  midY: number
  isCritical: boolean
}

function getAnchorPoint(item: GanttItem, rowIndex: number, side: 'start' | 'end'): { x: number; y: number } {
  const y = HEADER_HEIGHT + rowIndex * ROW_HEIGHT + ROW_HEIGHT / 2

  if (item.isMilestone) {
    const cx = getBarLeft(item) + dayWidth.value / 2
    return { x: cx, y }
  }

  if (side === 'start') {
    return { x: getBarLeft(item), y }
  }
  return { x: getBarLeft(item) + getBarWidth(item), y }
}

function buildDepPath(fromPt: { x: number; y: number }, toPt: { x: number; y: number }): string {
  const dx = toPt.x - fromPt.x
  const dy = toPt.y - fromPt.y
  const minBend = 20

  if (Math.abs(dy) < 2) {
    const cx = fromPt.x + dx / 2
    return `M ${fromPt.x} ${fromPt.y} C ${cx} ${fromPt.y}, ${cx} ${toPt.y}, ${toPt.x} ${toPt.y}`
  }

  if (dx > minBend * 2) {
    const cx1 = fromPt.x + dx * 0.3
    const cx2 = fromPt.x + dx * 0.7
    return `M ${fromPt.x} ${fromPt.y} C ${cx1} ${fromPt.y}, ${cx2} ${toPt.y}, ${toPt.x} ${toPt.y}`
  }

  const offset = minBend
  const mx = Math.max(fromPt.x, toPt.x) + offset
  return `M ${fromPt.x} ${fromPt.y} L ${mx} ${fromPt.y} L ${mx} ${toPt.y} L ${toPt.x} ${toPt.y}`
}

function buildArrowHead(toPt: { x: number; y: number }, approachPt: { x: number; y: number }): string {
  const size = 6
  const angle = Math.atan2(toPt.y - approachPt.y, toPt.x - approachPt.x)
  const p1x = toPt.x - size * Math.cos(angle - Math.PI / 6)
  const p1y = toPt.y - size * Math.sin(angle - Math.PI / 6)
  const p2x = toPt.x - size * Math.cos(angle + Math.PI / 6)
  const p2y = toPt.y - size * Math.sin(angle + Math.PI / 6)
  return `${toPt.x},${toPt.y} ${p1x},${p1y} ${p2x},${p2y}`
}

function getApproachPoint(fromPt: { x: number; y: number }, toPt: { x: number; y: number }): { x: number; y: number } {
  const dx = toPt.x - fromPt.x
  const minBend = 20
  if (Math.abs(toPt.y - fromPt.y) < 2 || dx > minBend * 2) {
    return fromPt
  }
  const mx = Math.max(fromPt.x, toPt.x) + minBend
  return { x: mx, y: toPt.y }
}

const depLines = computed<DepLineData[]>(() => {
  if (!showDependencies.value) return []

  const lines: DepLineData[] = []
  for (const dep of dependencies.value) {
    const fromEntry = ganttItemMap.value.get(dep.fromRecordId)
    const toEntry = ganttItemMap.value.get(dep.toRecordId)
    if (!fromEntry || !toEntry) continue

    let fromSide: 'start' | 'end' = 'end'
    let toSide: 'start' | 'end' = 'start'
    switch (dep.type) {
      case 'FS': fromSide = 'end'; toSide = 'start'; break
      case 'FF': fromSide = 'end'; toSide = 'end'; break
      case 'SS': fromSide = 'start'; toSide = 'start'; break
      case 'SF': fromSide = 'start'; toSide = 'end'; break
    }

    const fromPt = getAnchorPoint(fromEntry.item, fromEntry.index, fromSide)
    const toPt = getAnchorPoint(toEntry.item, toEntry.index, toSide)

    const path = buildDepPath(fromPt, toPt)
    const approachPt = getApproachPoint(fromPt, toPt)
    const arrowPoints = buildArrowHead(toPt, approachPt)
    const midX = (fromPt.x + toPt.x) / 2
    const midY = (fromPt.y + toPt.y) / 2
    const isCritical = criticalRecordIds.value.has(dep.fromRecordId) && criticalRecordIds.value.has(dep.toRecordId)

    lines.push({ dep, path, arrowPoints, midX, midY, isCritical })
  }
  return lines
})

// ========== Critical Path ==========

const criticalRecordIds = computed<Set<string>>(() => {
  if (!showCriticalPath.value) return new Set()

  const items = ganttItems.value
  const deps = dependencies.value.filter((d) => d.type === 'FS')

  if (items.length === 0 || deps.length === 0) return new Set()

  const idToItem = new Map<string, GanttItem>()
  items.forEach((item) => idToItem.set(item.record.id, item))

  const successors = new Map<string, string[]>()
  const predecessors = new Map<string, string[]>()
  for (const dep of deps) {
    if (!idToItem.has(dep.fromRecordId) || !idToItem.has(dep.toRecordId)) continue
    if (!successors.has(dep.fromRecordId)) successors.set(dep.fromRecordId, [])
    successors.get(dep.fromRecordId)!.push(dep.toRecordId)
    if (!predecessors.has(dep.toRecordId)) predecessors.set(dep.toRecordId, [])
    predecessors.get(dep.toRecordId)!.push(dep.fromRecordId)
  }

  const allIds = [...idToItem.keys()]
  const es = new Map<string, number>()
  const ef = new Map<string, number>()
  const ls = new Map<string, number>()
  const lf = new Map<string, number>()

  const baseDate = timeRange.value.start

  for (const id of allIds) {
    const item = idToItem.get(id)!
    const start = item.start ? item.start.diff(baseDate, 'day') : 0
    es.set(id, start)
    ef.set(id, start + Math.max(item.durationDays, 1))
  }

  const visited = new Set<string>()
  const inStack = new Set<string>()
  const topoOrder: string[] = []
  let hasCycle = false

  function dfs(id: string) {
    if (hasCycle) return
    if (inStack.has(id)) { hasCycle = true; return }
    if (visited.has(id)) return
    visited.add(id)
    inStack.add(id)
    for (const succ of successors.get(id) ?? []) {
      dfs(succ)
    }
    inStack.delete(id)
    topoOrder.unshift(id)
  }

  for (const id of allIds) dfs(id)

  if (hasCycle) return new Set()

  // Forward pass

  for (const id of topoOrder) {
    const preds = predecessors.get(id) ?? []
    if (preds.length > 0) {
      const maxPredEf = Math.max(...preds.map((p) => ef.get(p) ?? 0))
      const item = idToItem.get(id)!
      const dur = Math.max(item.durationDays, 1)
      es.set(id, maxPredEf)
      ef.set(id, maxPredEf + dur)
    }
  }

  // Backward pass
  const projectEnd = Math.max(...allIds.map((id) => ef.get(id) ?? 0))

  for (const id of allIds) {
    lf.set(id, projectEnd)
    ls.set(id, projectEnd - Math.max(idToItem.get(id)!.durationDays, 1))
  }

  for (const id of [...topoOrder].reverse()) {
    const succs = successors.get(id) ?? []
    if (succs.length > 0) {
      const minSuccLs = Math.min(...succs.map((s) => ls.get(s) ?? projectEnd))
      lf.set(id, minSuccLs)
      ls.set(id, minSuccLs - Math.max(idToItem.get(id)!.durationDays, 1))
    }
  }

  const critical = new Set<string>()
  for (const id of allIds) {
    const slack = (ls.get(id) ?? 0) - (es.get(id) ?? 0)
    if (Math.abs(slack) < 0.5) critical.add(id)
  }

  return critical
})

// ========== Bar Drag (move + resize) ==========

type DragMode = 'move' | 'resize-start' | 'resize-end'
const dragging = ref(false)
const dragMoved = ref(false)
const dragMode = ref<DragMode>('move')
const dragItem = ref<GanttItem | null>(null)
const dragStartX = ref(0)
const dragOrigStart = ref<dayjs.Dayjs | null>(null)
const dragOrigEnd = ref<dayjs.Dayjs | null>(null)
let lastAppliedDelta = 0

function handleBarDragStart(e: MouseEvent, item: GanttItem, mode: DragMode) {
  if (e.button !== 0) return
  if (item.isMilestone && mode !== 'move') return
  e.preventDefault()
  e.stopPropagation()
  dragging.value = true
  dragMoved.value = false
  dragMode.value = mode
  dragItem.value = item
  dragStartX.value = e.clientX
  dragOrigStart.value = item.start
  dragOrigEnd.value = item.end?.isValid() ? item.end : item.start
  lastAppliedDelta = 0

  document.addEventListener('mousemove', handleBarDragMove)
  document.addEventListener('mouseup', handleBarDragEnd)
}

function handleBarDragMove(e: MouseEvent) {
  if (!dragging.value || !dragItem.value || !dragOrigStart.value || !dragOrigEnd.value) return
  const dx = e.clientX - dragStartX.value
  const daysDelta = Math.round(dx / dayWidth.value)
  if (daysDelta === lastAppliedDelta) return
  lastAppliedDelta = daysDelta
  dragMoved.value = true

  const recordId = dragItem.value.record.id

  if (dragMode.value === 'move') {
    const newStart = dragOrigStart.value.add(daysDelta, 'day')
    const newEnd = dragOrigEnd.value.add(daysDelta, 'day')
    tableStore.updateCellValue(recordId, startFieldId.value, newStart.format('YYYY-MM-DD'))
    if (startFieldId.value !== endFieldId.value) {
      tableStore.updateCellValue(recordId, endFieldId.value, newEnd.format('YYYY-MM-DD'))
    }
  } else if (dragMode.value === 'resize-start') {
    const newStart = dragOrigStart.value.add(daysDelta, 'day')
    if (newStart.isBefore(dragOrigEnd.value) || newStart.isSame(dragOrigEnd.value, 'day')) {
      tableStore.updateCellValue(recordId, startFieldId.value, newStart.format('YYYY-MM-DD'))
    }
  } else if (dragMode.value === 'resize-end') {
    const newEnd = dragOrigEnd.value.add(daysDelta, 'day')
    if (newEnd.isAfter(dragOrigStart.value) || newEnd.isSame(dragOrigStart.value, 'day')) {
      if (startFieldId.value !== endFieldId.value) {
        tableStore.updateCellValue(recordId, endFieldId.value, newEnd.format('YYYY-MM-DD'))
      }
    }
  }
}

function handleBarDragEnd() {
  dragging.value = false
  dragItem.value = null
  dragOrigStart.value = null
  dragOrigEnd.value = null
  lastAppliedDelta = 0
  document.removeEventListener('mousemove', handleBarDragMove)
  document.removeEventListener('mouseup', handleBarDragEnd)

  if (dragMoved.value) {
    requestAnimationFrame(() => { dragMoved.value = false })
  }
}

function handleBarClick(_e: MouseEvent, recordId: string) {
  if (dragMoved.value) return
  openDetail(recordId)
}

// ========== Dependency Linking (interactive) ==========

const linkingFrom = ref<string | null>(null)
const linkingFromSide = ref<'start' | 'end'>('end')
const linkMousePos = ref<{ x: number; y: number } | null>(null)

function startLinking(recordId: string, side: 'start' | 'end') {
  linkingFrom.value = recordId
  linkingFromSide.value = side
}

function handleSvgMouseMove(e: MouseEvent) {
  if (!linkingFrom.value || !scrollContainer.value) return
  const rect = scrollContainer.value.getBoundingClientRect()
  linkMousePos.value = {
    x: e.clientX - rect.left + scrollContainer.value.scrollLeft,
    y: e.clientY - rect.top + scrollContainer.value.scrollTop,
  }
}

function handleBarMouseUp(recordId: string) {
  if (!linkingFrom.value || linkingFrom.value === recordId) {
    cancelLinking()
    return
  }
  const depType: DependencyType = linkingFromSide.value === 'end' ? 'FS' : 'SS'
  addDependency(linkingFrom.value, recordId, depType)
  cancelLinking()
}

function cancelLinking() {
  linkingFrom.value = null
  linkMousePos.value = null
}

const linkingLinePath = computed(() => {
  if (!linkingFrom.value || !linkMousePos.value) return ''
  const entry = ganttItemMap.value.get(linkingFrom.value)
  if (!entry) return ''
  const fromPt = getAnchorPoint(entry.item, entry.index, linkingFromSide.value)
  return `M ${fromPt.x} ${fromPt.y} L ${linkMousePos.value.x} ${linkMousePos.value.y}`
})

// ========== Dependency context menu ==========
const depContextMenu = ref<{ visible: boolean; x: number; y: number; dep: GanttDependency | null }>({
  visible: false, x: 0, y: 0, dep: null,
})

function showDepContextMenu(e: MouseEvent, dep: GanttDependency) {
  e.preventDefault()
  e.stopPropagation()
  if (!scrollContainer.value) return
  const rect = scrollContainer.value.getBoundingClientRect()
  depContextMenu.value = {
    visible: true,
    x: e.clientX - rect.left + scrollContainer.value.scrollLeft,
    y: e.clientY - rect.top + scrollContainer.value.scrollTop,
    dep,
  }
}

function hideDepContextMenu() {
  depContextMenu.value.visible = false
}

function handleDepTypeChange(type: DependencyType) {
  if (depContextMenu.value.dep) {
    updateDependencyType(depContextMenu.value.dep.id, type)
  }
  hideDepContextMenu()
}

function handleDepDelete() {
  if (depContextMenu.value.dep) {
    removeDependency(depContextMenu.value.dep.id)
  }
  hideDepContextMenu()
}

onMounted(() => {
  document.addEventListener('click', hideDepContextMenu)
  document.addEventListener('mouseup', handleGlobalMouseUp)
})

onBeforeUnmount(() => {
  document.removeEventListener('click', hideDepContextMenu)
  document.removeEventListener('mouseup', handleGlobalMouseUp)
  document.removeEventListener('mousemove', handleBarDragMove)
  document.removeEventListener('mouseup', handleBarDragEnd)
})

function handleGlobalMouseUp() {
  if (linkingFrom.value) cancelLinking()
}
</script>

<template>
  <div class="gantt-root">
    <!-- Toolbar -->
    <div class="gantt-toolbar">
      <div class="toolbar-left">
        <div class="field-picker">
          <span class="field-label">{{ t('gantt.startField') }}</span>
          <ElSelect v-model="startFieldId" size="small" class="field-select">
            <ElOption v-for="f in dateFields" :key="f.id" :value="f.id" :label="f.name" />
          </ElSelect>
        </div>
        <div class="field-picker">
          <span class="field-label">{{ t('gantt.endField') }}</span>
          <ElSelect v-model="endFieldId" size="small" class="field-select">
            <ElOption v-for="f in dateFields" :key="f.id" :value="f.id" :label="f.name" />
          </ElSelect>
        </div>
        <div class="field-picker">
          <span class="field-label">{{ t('gantt.milestoneField') }}</span>
          <ElSelect v-model="milestoneFieldId" size="small" class="field-select" clearable :placeholder="t('gantt.autoDetect')">
            <ElOption v-for="f in checkboxFields" :key="f.id" :value="f.id" :label="f.name" />
          </ElSelect>
        </div>
      </div>
      <div class="toolbar-right">
        <ElTooltip :content="t('gantt.toggleDependencies')" placement="bottom" :show-after="300">
          <button class="gantt-icon-btn" :class="{ active: showDependencies }" @click="showDependencies = !showDependencies">
            <Link2 class="gantt-icon-14" />
          </button>
        </ElTooltip>
        <ElTooltip :content="t('gantt.toggleCriticalPath')" placement="bottom" :show-after="300">
          <button class="gantt-icon-btn" :class="{ active: showCriticalPath }" @click="showCriticalPath = !showCriticalPath">
            <Flag class="gantt-icon-14" />
          </button>
        </ElTooltip>
        <div class="zoom-group">
          <button
            v-for="z in (['day', 'week', 'month'] as ZoomLevel[])"
            :key="z"
            class="zoom-btn"
            :class="{ active: zoomLevel === z }"
            @click="zoomLevel = z"
          >
            {{ t(ZOOM_CONFIG[z].labelKey) }}
          </button>
        </div>
        <ElButton size="small" text class="today-btn" @click="scrollToToday">
          <Calendar class="today-icon" />
          {{ t('calendar.today') }}
        </ElButton>
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="dateFields.length === 0" class="gantt-empty">
      {{ t('gantt.noDateField') }}
    </div>

    <!-- Gantt body -->
    <div v-else class="gantt-body">
      <!-- Left panel -->
      <div class="gantt-left">
        <div class="left-header">
          <span class="left-header-text">{{ t('gantt.taskName') }}</span>
          <span v-if="noDateRecordCount > 0" class="no-date-hint">
            {{ t('gantt.noDateCount', { count: noDateRecordCount }) }}
          </span>
        </div>
        <div ref="leftPanel" class="left-body" @scroll="handleLeftPanelScroll">
          <div
            v-for="item in ganttItems"
            :key="item.record.id"
            class="left-row"
            :class="{ 'is-critical': showCriticalPath && criticalRecordIds.has(item.record.id) }"
            @click="openDetail(item.record.id)"
          >
            <Diamond v-if="item.isMilestone" class="milestone-icon" />
            <ElTag
              v-if="item.status"
              :color="item.statusColor"
              effect="dark"
              round
              size="small"
              class="status-tag"
            >
              {{ item.status }}
            </ElTag>
            <span class="task-title">{{ item.title || t('table.noTitle') }}</span>
          </div>
        </div>
      </div>

      <!-- Right timeline -->
      <div
        ref="scrollContainer"
        class="gantt-right"
        @scroll="handleTimelineScroll"
        @mousemove="handleSvgMouseMove"
      >
        <div class="timeline-canvas" :style="{ width: totalDays * dayWidth + 'px' }">
          <!-- Month row -->
          <div class="timeline-header month-row">
            <div
              v-for="m in headerMonths"
              :key="m.label"
              class="month-cell"
              :style="{ width: m.span * dayWidth + 'px' }"
            >
              {{ m.label }}
            </div>
          </div>

          <!-- Day/week row -->
          <div class="timeline-header day-row">
            <template v-if="zoomLevel === 'day'">
              <div
                v-for="day in headerDays"
                :key="day.date.valueOf()"
                class="day-cell"
                :class="{ 'is-today': day.isToday, 'is-weekend': day.isWeekend }"
                :style="{ width: dayWidth + 'px' }"
              >
                {{ day.label }}
              </div>
            </template>
            <template v-else>
              <div
                v-for="w in headerWeeks"
                :key="w.label"
                class="week-cell"
                :style="{ width: w.span * dayWidth + 'px' }"
              >
                {{ w.label }}
              </div>
            </template>
          </div>

          <!-- Background columns (weekends + today) -->
          <div class="bg-columns" :style="{ height: ganttItems.length * ROW_HEIGHT + 'px' }">
            <div
              v-for="day in headerDays"
              :key="day.date.valueOf()"
              class="bg-col"
              :class="{ 'bg-weekend': day.isWeekend, 'bg-today': day.isToday }"
              :style="{ left: day.date.diff(timeRange.start, 'day') * dayWidth + 'px', width: dayWidth + 'px' }"
            />
          </div>

          <!-- Today line -->
          <div
            v-if="showTodayLine"
            class="today-line"
            :style="{ left: todayOffset + 'px', height: ganttItems.length * ROW_HEIGHT + HEADER_HEIGHT + 'px' }"
          >
            <div class="today-marker">{{ t('gantt.todayMark') }}</div>
          </div>

          <!-- SVG dependency layer -->
          <svg
            ref="svgLayer"
            class="dep-svg-layer"
            :style="{
              width: totalDays * dayWidth + 'px',
              height: ganttItems.length * ROW_HEIGHT + HEADER_HEIGHT + 'px',
            }"
          >
            <!-- Dependency arrows -->
            <g v-for="line in depLines" :key="line.dep.id">
              <path
                :d="line.path"
                class="dep-line"
                :class="{ 'dep-critical': line.isCritical && showCriticalPath }"
                @contextmenu="showDepContextMenu($event, line.dep)"
              />
              <polygon
                :points="line.arrowPoints"
                class="dep-arrow"
                :class="{ 'dep-critical': line.isCritical && showCriticalPath }"
              />
              <text
                :x="line.midX"
                :y="line.midY - 6"
                class="dep-type-label"
              >{{ line.dep.type }}</text>
            </g>

            <!-- Linking line (in-progress) -->
            <path
              v-if="linkingLinePath"
              :d="linkingLinePath"
              class="dep-linking-line"
            />
          </svg>

          <!-- Data rows -->
          <div class="timeline-rows">
            <div
              v-for="(item, idx) in ganttItems"
              :key="item.record.id"
              class="timeline-row"
              :class="{ 'is-critical-row': showCriticalPath && criticalRecordIds.has(item.record.id) }"
              :style="{ height: ROW_HEIGHT + 'px' }"
              @mouseup="handleBarMouseUp(item.record.id)"
            >
              <ElTooltip
                :content="barTooltip(item)"
                placement="top"
                :show-after="400"
                raw-content
              >
                <div
                  v-if="item.isMilestone"
                  class="gantt-milestone"
                  :style="getBarStyle(item)"
                  :class="{ 'gantt-bar-dragging': dragging && dragItem?.record.id === item.record.id }"
                  @click.stop="handleBarClick($event, item.record.id)"
                  @mousedown.stop.prevent="handleBarDragStart($event, item, 'move')"
                >
                  <div
                    class="link-handle link-handle-milestone-left"
                    @mousedown.stop.prevent="startLinking(item.record.id, 'start')"
                  />
                  <div class="milestone-diamond" :style="{ background: barColor(item, idx) }" />
                  <div
                    class="link-handle link-handle-milestone-right"
                    @mousedown.stop.prevent="startLinking(item.record.id, 'end')"
                  />
                </div>
                <div
                  v-else
                  class="gantt-bar"
                  :class="{
                    'gantt-bar-critical': showCriticalPath && criticalRecordIds.has(item.record.id),
                    'gantt-bar-dragging': dragging && dragItem?.record.id === item.record.id,
                  }"
                  :style="{ ...getBarStyle(item), background: barColor(item, idx) }"
                  @click.stop="handleBarClick($event, item.record.id)"
                  @mousedown.stop.prevent="handleBarDragStart($event, item, 'move')"
                >
                  <!-- Resize handle left -->
                  <div
                    class="resize-handle resize-handle-left"
                    @mousedown.stop.prevent="handleBarDragStart($event, item, 'resize-start')"
                  />
                  <!-- Link handle left -->
                  <div
                    class="link-handle link-handle-left"
                    @mousedown.stop.prevent="startLinking(item.record.id, 'start')"
                  />
                  <span v-if="dayWidth >= 14" class="bar-text">{{ item.title }}</span>
                  <!-- Link handle right -->
                  <div
                    class="link-handle link-handle-right"
                    @mousedown.stop.prevent="startLinking(item.record.id, 'end')"
                  />
                  <!-- Resize handle right -->
                  <div
                    class="resize-handle resize-handle-right"
                    @mousedown.stop.prevent="handleBarDragStart($event, item, 'resize-end')"
                  />
                </div>
              </ElTooltip>
            </div>
          </div>
        </div>

        <!-- Dependency context menu -->
        <div
          v-if="depContextMenu.visible"
          class="dep-context-menu"
          :style="{ left: depContextMenu.x + 'px', top: depContextMenu.y + 'px' }"
          @click.stop
        >
          <div class="dep-menu-title">{{ t('gantt.depType') }}</div>
          <div
            v-for="dt in (['FS', 'FF', 'SS', 'SF'] as DependencyType[])"
            :key="dt"
            class="dep-menu-item"
            :class="{ active: depContextMenu.dep?.type === dt }"
            @click="handleDepTypeChange(dt)"
          >
            <span class="dep-type-tag">{{ dt }}</span>
            <span class="dep-type-desc">{{ t(`gantt.depDesc_${dt}`) }}</span>
          </div>
          <div class="dep-menu-divider" />
          <div class="dep-menu-item dep-menu-delete" @click="handleDepDelete">
            {{ t('gantt.deleteDep') }}
          </div>
        </div>
      </div>
    </div>

    <RecordDetailDrawer v-model:visible="showDetail" :record-id="detailRecordId" />
  </div>
</template>

<style scoped>
.gantt-root {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  background: var(--el-bg-color, var(--zq-bg-primary));
}

/* ===== Toolbar ===== */
.gantt-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
  gap: 16px;
  flex-wrap: wrap;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.field-picker {
  display: flex;
  align-items: center;
  gap: 6px;
}

.field-label {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}

.field-select {
  width: 130px;
}

.gantt-icon-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color);
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  cursor: pointer;
  transition: all 0.15s;
}

.gantt-icon-btn:hover {
  background: var(--el-fill-color-light);
}

.gantt-icon-btn.active {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary-light-5);
  color: var(--el-color-primary);
}

.gantt-icon-14 {
  width: 14px;
  height: 14px;
}

.zoom-group {
  display: flex;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  overflow: hidden;
}

.zoom-btn {
  padding: 4px 12px;
  font-size: 12px;
  cursor: pointer;
  border: none;
  background: var(--el-bg-color);
  color: var(--el-text-color-regular);
  transition: all 0.15s;
  outline: none;
}

.zoom-btn:not(:last-child) {
  border-right: 1px solid var(--el-border-color);
}

.zoom-btn.active {
  background: var(--el-color-primary);
  color: #fff;
}

.zoom-btn:hover:not(.active) {
  background: var(--el-fill-color-light);
}

.today-btn {
  font-size: 12px;
}

.today-icon {
  width: 14px;
  height: 14px;
  margin-right: 4px;
}

/* ===== Empty ===== */
.gantt-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-placeholder);
  font-size: 14px;
}

/* ===== Body layout ===== */
.gantt-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

/* ===== Left panel ===== */
.gantt-left {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--el-border-color-lighter);
  z-index: 2;
  background: var(--el-bg-color, var(--zq-bg-primary));
}

.left-header {
  height: 56px;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  padding: 0 14px 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
}

.left-header-text {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
}

.no-date-hint {
  font-size: 11px;
  color: var(--el-text-color-placeholder);
}

.left-body {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

.left-body::-webkit-scrollbar {
  width: 0;
  display: none;
}

.left-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  height: 40px;
  cursor: pointer;
  border-bottom: 1px solid var(--el-border-color-extra-light);
  transition: background 0.15s;
}

.left-row:hover {
  background: var(--el-fill-color-light);
}

.left-row.is-critical {
  background: var(--el-color-danger-light-9);
}

.left-row.is-critical:hover {
  background: var(--el-color-danger-light-8);
}

.milestone-icon {
  width: 14px;
  height: 14px;
  color: var(--el-color-warning);
  flex-shrink: 0;
}

.status-tag {
  border: none !important;
  color: #fff !important;
  font-size: 10px !important;
  padding: 0 6px !important;
  flex-shrink: 0;
}

.task-title {
  font-size: 13px;
  color: var(--el-text-color-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ===== Right timeline ===== */
.gantt-right {
  flex: 1;
  overflow: auto;
  position: relative;
}

.timeline-canvas {
  position: relative;
  min-height: 100%;
}

/* ===== Timeline header ===== */
.timeline-header {
  display: flex;
  position: sticky;
  top: 0;
  z-index: 3;
  background: var(--el-bg-color, var(--zq-bg-header));
}

.month-row {
  height: 28px;
}

.month-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  border-bottom: 1px solid var(--el-border-color-extra-light);
  border-right: 1px solid var(--el-border-color-extra-light);
  box-sizing: border-box;
}

.day-row {
  height: 28px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.day-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  box-sizing: border-box;
}

.day-cell.is-today {
  color: var(--el-color-primary);
  font-weight: 700;
  background: var(--el-color-primary-light-9);
}

.day-cell.is-weekend {
  color: var(--el-text-color-placeholder);
  background: var(--el-fill-color-lighter);
}

.week-cell {
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  border-right: 1px solid var(--el-border-color-extra-light);
  box-sizing: border-box;
}

/* ===== Background columns ===== */
.bg-columns {
  position: absolute;
  top: 56px;
  left: 0;
  right: 0;
  pointer-events: none;
  z-index: 0;
}

.bg-col {
  position: absolute;
  top: 0;
  bottom: 0;
}

.bg-col.bg-weekend {
  background: var(--el-fill-color-lighter);
}

.bg-col.bg-today {
  background: var(--el-color-primary-light-9);
}

/* ===== Today line ===== */
.today-line {
  position: absolute;
  top: 0;
  width: 2px;
  background: var(--el-color-primary);
  z-index: 4;
  pointer-events: none;
}

.today-marker {
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  background: var(--el-color-primary);
  color: #fff;
  font-size: 10px;
  padding: 2px 8px;
  border-radius: 0 0 4px 4px;
  white-space: nowrap;
  line-height: 1.4;
  font-weight: 500;
}

/* ===== SVG dependency layer ===== */
.dep-svg-layer {
  position: absolute;
  top: 0;
  left: 0;
  z-index: 5;
  pointer-events: none;
  overflow: visible;
}

.dep-svg-layer > g {
  pointer-events: auto;
}

.dep-line {
  fill: none;
  stroke: var(--el-text-color-placeholder);
  stroke-width: 1.5;
  pointer-events: stroke;
  cursor: pointer;
  transition: stroke 0.15s;
}

.dep-line:hover {
  stroke: var(--el-color-primary);
  stroke-width: 2.5;
}

.dep-line.dep-critical {
  stroke: var(--el-color-danger);
  stroke-width: 2;
}

.dep-arrow {
  fill: var(--el-text-color-placeholder);
  pointer-events: none;
  transition: fill 0.15s;
}

.dep-arrow.dep-critical {
  fill: var(--el-color-danger);
}

.dep-type-label {
  font-size: 9px;
  fill: var(--el-text-color-secondary);
  pointer-events: none;
  text-anchor: middle;
  font-weight: 500;
}

.dep-linking-line {
  fill: none;
  stroke: var(--el-color-primary);
  stroke-width: 2;
  stroke-dasharray: 6 3;
  pointer-events: none;
}

/* ===== Data rows ===== */
.timeline-rows {
  position: relative;
  z-index: 1;
}

.timeline-row {
  position: relative;
  border-bottom: 1px solid var(--el-border-color-extra-light);
}

.timeline-row.is-critical-row {
  background: var(--el-color-danger-light-9);
}

/* ===== Gantt bar ===== */
.gantt-bar {
  position: absolute;
  top: 8px;
  height: 24px;
  border-radius: 4px;
  cursor: grab;
  display: flex;
  align-items: center;
  transition: opacity 0.15s, box-shadow 0.15s;
  box-shadow: 0 1px 2px rgb(0 0 0 / 10%);
  z-index: 1;
}

.gantt-bar:active {
  cursor: grabbing;
}

.gantt-bar:hover {
  opacity: 0.9;
  box-shadow: 0 2px 6px rgb(0 0 0 / 15%);
}

.gantt-bar-critical {
  box-shadow: 0 0 0 2px var(--el-color-danger), 0 1px 3px rgb(0 0 0 / 12%);
}

.bar-text {
  color: #fff;
  font-size: 11px;
  font-weight: 500;
  padding: 0 8px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 24px;
  flex: 1;
  min-width: 0;
}

/* ===== Milestone diamond ===== */
.gantt-milestone {
  position: absolute;
  top: 8px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2;
  cursor: grab;
}

.gantt-milestone:active {
  cursor: grabbing;
}

.milestone-diamond {
  width: 16px;
  height: 16px;
  transform: rotate(45deg);
  border-radius: 2px;
  box-shadow: 0 1px 3px rgb(0 0 0 / 15%);
  transition: transform 0.15s;
}

.gantt-milestone:hover .milestone-diamond {
  transform: rotate(45deg) scale(1.15);
  box-shadow: 0 2px 6px rgb(0 0 0 / 20%);
}

/* ===== Link handles ===== */
.link-handle {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid var(--el-color-primary);
  opacity: 0;
  cursor: crosshair;
  z-index: 3;
  transition: opacity 0.15s;
}

.gantt-bar:hover .link-handle,
.gantt-milestone:hover .link-handle {
  opacity: 1;
}

.link-handle-left {
  left: -5px;
}

.link-handle-right {
  right: -5px;
}

.link-handle-milestone-left {
  left: -6px;
}

.link-handle-milestone-right {
  right: -6px;
}

/* ===== Resize handles ===== */
.resize-handle {
  position: absolute;
  top: 0;
  width: 6px;
  height: 100%;
  cursor: col-resize;
  z-index: 5;
  opacity: 0;
  transition: opacity 0.15s;
}

.gantt-bar:hover .resize-handle {
  opacity: 1;
}

.resize-handle::after {
  content: '';
  position: absolute;
  top: 4px;
  bottom: 4px;
  width: 2px;
  border-radius: 1px;
  background: rgba(255, 255, 255, 0.7);
}

.resize-handle-left {
  left: 0;
  border-radius: 4px 0 0 4px;
}

.resize-handle-left::after {
  left: 2px;
}

.resize-handle-right {
  right: 0;
  border-radius: 0 4px 4px 0;
}

.resize-handle-right::after {
  right: 2px;
}

.gantt-bar-dragging {
  opacity: 0.85;
  box-shadow: 0 3px 10px rgb(0 0 0 / 25%);
  z-index: 5;
}

/* ===== Dependency context menu ===== */
.dep-context-menu {
  position: absolute;
  z-index: 100;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgb(0 0 0 / 12%);
  padding: 4px 0;
  min-width: 200px;
}

.dep-menu-title {
  padding: 6px 12px;
  font-size: 11px;
  color: var(--el-text-color-placeholder);
  font-weight: 500;
}

.dep-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.15s;
  color: var(--el-text-color-primary);
}

.dep-menu-item:hover {
  background: var(--el-fill-color-light);
}

.dep-menu-item.active {
  color: var(--el-color-primary);
}

.dep-type-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 18px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: 700;
  background: var(--el-fill-color);
  color: var(--el-text-color-secondary);
}

.dep-menu-item.active .dep-type-tag {
  background: var(--el-color-primary-light-8);
  color: var(--el-color-primary);
}

.dep-type-desc {
  font-size: 12px;
}

.dep-menu-divider {
  height: 1px;
  background: var(--el-border-color-extra-light);
  margin: 4px 0;
}

.dep-menu-delete {
  color: var(--el-color-danger);
}

.dep-menu-delete:hover {
  background: var(--el-color-danger-light-9);
}
</style>
