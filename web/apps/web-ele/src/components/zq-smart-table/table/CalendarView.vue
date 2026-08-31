<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType } from '#/types/zq-smart-table/field'
import type { Record as TableRecord } from '#/types/zq-smart-table/table'
import { ArrowLeft, ArrowRight, Plus } from '@element-plus/icons-vue'
import RecordDetailDrawer from './RecordDetailDrawer.vue'
import dayjs from 'dayjs'
import isSameOrBefore from 'dayjs/plugin/isSameOrBefore'
import isSameOrAfter from 'dayjs/plugin/isSameOrAfter'

dayjs.extend(isSameOrBefore)
dayjs.extend(isSameOrAfter)

const { t } = useI18n()
const tableStore = useTableStore()

const detailRecordId = ref<string | null>(null)
const showDetail = ref(false)

// ==================== View mode ====================
type CalendarMode = 'month' | 'week' | 'day'
const calendarMode = ref<CalendarMode>('month')
const currentDate = ref(dayjs())

watch(() => tableStore.activeView, (v) => {
  if (v?.calendarMode) calendarMode.value = v.calendarMode
}, { immediate: true })

function setCalendarMode(mode: CalendarMode) {
  calendarMode.value = mode
  const view = tableStore.activeView
  if (view) view.calendarMode = mode
}

// ==================== Date fields ====================
const dateFields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter((f) => f.type === FieldType.Date)
})

const selectedDateFieldId = ref<string>('')
const selectedEndDateFieldId = ref<string>('')

const activeDateFieldId = computed(() => {
  if (selectedDateFieldId.value) return selectedDateFieldId.value
  return tableStore.activeView?.calendarDateFieldId || dateFields.value[0]?.id || ''
})

const activeEndDateFieldId = computed(() => {
  if (selectedEndDateFieldId.value) return selectedEndDateFieldId.value
  return tableStore.activeView?.calendarEndDateFieldId || ''
})

watch(selectedDateFieldId, (v) => {
  const view = tableStore.activeView
  if (view && v) view.calendarDateFieldId = v
})

watch(selectedEndDateFieldId, (v) => {
  const view = tableStore.activeView
  if (view) view.calendarEndDateFieldId = v
})

const titleField = computed(() => {
  const table = tableStore.activeTable
  if (!table) return null
  return table.fields.find((f) => f.type === FieldType.Text) || table.fields[0]
})

function getRecordTitle(record: TableRecord): string {
  if (!titleField.value) return record.id
  return String(record.values[titleField.value.id] ?? '') || t('table.noTitle')
}

// ==================== Color ====================
const statusField = computed(() => {
  const table = tableStore.activeTable
  if (!table) return null
  return table.fields.find((f) => f.type === FieldType.SingleSelect)
})

function getRecordColor(record: TableRecord): string {
  if (!statusField.value?.options) return 'var(--zq-brand-color)'
  const val = record.values[statusField.value.id]
  const opt = statusField.value.options.find((o) => o.id === val)
  return opt?.color ?? 'var(--zq-brand-color)'
}

// ==================== Navigation ====================
function prevPeriod() {
  currentDate.value = currentDate.value.subtract(1, calendarMode.value === 'day' ? 'day' : calendarMode.value === 'week' ? 'week' : 'month')
}
function nextPeriod() {
  currentDate.value = currentDate.value.add(1, calendarMode.value === 'day' ? 'day' : calendarMode.value === 'week' ? 'week' : 'month')
}
function goToday() { currentDate.value = dayjs() }

function isToday(day: dayjs.Dayjs) {
  return day.isSame(dayjs(), 'day')
}
function isCurrentMonth(day: dayjs.Dayjs) {
  return day.month() === currentDate.value.month()
}

const headerTitle = computed(() => {
  if (calendarMode.value === 'day') return currentDate.value.format('YYYY/MM/DD')
  if (calendarMode.value === 'week') {
    const start = currentDate.value.startOf('week')
    const end = currentDate.value.endOf('week')
    return `${start.format('MM/DD')} - ${end.format('MM/DD')} (${start.format('YYYY')})`
  }
  return currentDate.value.format('YYYY/MM')
})

const weekDayLabels = computed(() => [
  t('calendar.weekSun'), t('calendar.weekMon'), t('calendar.weekTue'),
  t('calendar.weekWed'), t('calendar.weekThu'), t('calendar.weekFri'), t('calendar.weekSat'),
])

// ==================== Calendar grid ====================

// Month view days
const monthDays = computed(() => {
  const start = currentDate.value.startOf('month').startOf('week')
  const end = currentDate.value.endOf('month').endOf('week')
  const days: dayjs.Dayjs[] = []
  let cur = start
  while (cur.isBefore(end) || cur.isSame(end, 'day')) {
    days.push(cur)
    cur = cur.add(1, 'day')
  }
  return days
})

// Week view days (7 days)
const weekDays = computed(() => {
  const start = currentDate.value.startOf('week')
  return Array.from({ length: 7 }, (_, i) => start.add(i, 'day'))
})

// Hours for day/week view
const dayHours = computed(() => Array.from({ length: 24 }, (_, i) => i))

// ==================== Records mapping ====================
interface CalendarEvent {
  record: TableRecord
  startDate: dayjs.Dayjs
  endDate: dayjs.Dayjs
  isMultiDay: boolean
}

const allEvents = computed<CalendarEvent[]>(() => {
  const fieldId = activeDateFieldId.value
  if (!fieldId) return []
  const endFieldId = activeEndDateFieldId.value
  const records = tableStore.getFilteredRecords()
  const events: CalendarEvent[] = []

  for (const record of records) {
    const val = record.values[fieldId]
    if (!val) continue
    const startDate = dayjs(String(val))
    if (!startDate.isValid()) continue

    let endDate = startDate
    if (endFieldId) {
      const endVal = record.values[endFieldId]
      if (endVal) {
        const parsed = dayjs(String(endVal))
        if (parsed.isValid() && parsed.isAfter(startDate)) endDate = parsed
      }
    }

    events.push({
      record,
      startDate,
      endDate,
      isMultiDay: !endDate.isSame(startDate, 'day'),
    })
  }
  return events
})

// Events grouped by date key for month view (single-day events + multi-day starts)
function getEventsForDay(day: dayjs.Dayjs): CalendarEvent[] {
  const key = day.format('YYYY-MM-DD')
  return allEvents.value.filter((e) => {
    if (e.isMultiDay) {
      return day.isSameOrAfter(e.startDate, 'day') && day.isSameOrBefore(e.endDate, 'day')
    }
    return e.startDate.format('YYYY-MM-DD') === key
  })
}

// Multi-day events that span across a day in month view
function getMultiDayBars(day: dayjs.Dayjs): { event: CalendarEvent; isStart: boolean; isEnd: boolean; spanDays: number }[] {
  return allEvents.value
    .filter((e) => e.isMultiDay && day.isSameOrAfter(e.startDate, 'day') && day.isSameOrBefore(e.endDate, 'day'))
    .map((e) => {
      const isStart = day.isSame(e.startDate, 'day')
      const isEnd = day.isSame(e.endDate, 'day')
      const isWeekStart = day.day() === 0
      const showBar = isStart || isWeekStart
      const endOfWeek = day.endOf('week')
      const actualEnd = e.endDate.isBefore(endOfWeek) ? e.endDate : endOfWeek
      const spanDays = actualEnd.diff(day, 'day') + 1
      return { event: e, isStart, isEnd, spanDays, showBar }
    })
    .filter((b) => b.showBar)
}

function getSingleDayEvents(day: dayjs.Dayjs): CalendarEvent[] {
  const key = day.format('YYYY-MM-DD')
  return allEvents.value.filter((e) => !e.isMultiDay && e.startDate.format('YYYY-MM-DD') === key)
}

// Whether the event has an explicit time component (not midnight)
function eventHasTime(e: CalendarEvent): boolean {
  return e.startDate.hour() !== 0 || e.startDate.minute() !== 0 || e.startDate.second() !== 0
}

// Events for week/day time slots (only timed, non-multi-day events)
function getEventsAtHour(day: dayjs.Dayjs, hour: number): CalendarEvent[] {
  return allEvents.value.filter((e) => {
    if (e.isMultiDay) return false
    if (!eventHasTime(e)) return false
    return e.startDate.isSame(day, 'day') && e.startDate.hour() === hour
  })
}

// All-day events: multi-day events + single-day events without time
function getAllDayEvents(day: dayjs.Dayjs): CalendarEvent[] {
  return allEvents.value.filter((e) => {
    if (e.isMultiDay) {
      return day.isSameOrAfter(e.startDate, 'day') && day.isSameOrBefore(e.endDate, 'day')
    }
    if (!eventHasTime(e)) {
      return e.startDate.isSame(day, 'day')
    }
    return false
  })
}

// ==================== Drag & Drop ====================
const draggingEvent = ref<CalendarEvent | null>(null)
const dragOverDate = ref<string | null>(null)
let dragEnterCounter = 0

function handleDragStart(e: DragEvent, event: CalendarEvent) {
  draggingEvent.value = event
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', event.record.id)
  }
}

function handleDragEnter(e: DragEvent, dateKey: string) {
  e.preventDefault()
  dragEnterCounter++
  dragOverDate.value = dateKey
}

function handleDragOver(e: DragEvent, _dateKey: string) {
  e.preventDefault()
  if (e.dataTransfer) e.dataTransfer.dropEffect = 'move'
}

function handleDragLeave() {
  dragEnterCounter--
  if (dragEnterCounter <= 0) {
    dragOverDate.value = null
    dragEnterCounter = 0
  }
}

function resetDragState() {
  draggingEvent.value = null
  dragOverDate.value = null
  dragEnterCounter = 0
}

function handleDrop(e: DragEvent, targetDate: dayjs.Dayjs) {
  e.preventDefault()
  const ev = draggingEvent.value
  if (!ev) { resetDragState(); return }

  const fieldId = activeDateFieldId.value
  if (!fieldId) { resetDragState(); return }

  const oldStart = ev.startDate
  const diff = targetDate.startOf('day').diff(oldStart.startOf('day'), 'day')
  if (diff === 0) { resetDragState(); return }

  const hasTime = eventHasTime(ev)
  const newStart = hasTime ? oldStart.add(diff, 'day') : targetDate

  tableStore.updateCellValue(ev.record.id, fieldId, newStart.format(hasTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'))

  if (ev.isMultiDay && activeEndDateFieldId.value) {
    const newEnd = ev.endDate.add(diff, 'day')
    const endHasTime = ev.endDate.hour() !== 0 || ev.endDate.minute() !== 0
    tableStore.updateCellValue(ev.record.id, activeEndDateFieldId.value, newEnd.format(endHasTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD'))
  }

  resetDragState()
}

function handleDropOnHour(e: DragEvent, day: dayjs.Dayjs, hour: number) {
  e.preventDefault()
  const ev = draggingEvent.value
  if (!ev) { resetDragState(); return }

  const fieldId = activeDateFieldId.value
  if (!fieldId) { resetDragState(); return }

  const oldStart = ev.startDate
  const target = day.hour(hour).minute(0).second(0)
  tableStore.updateCellValue(ev.record.id, fieldId, target.format('YYYY-MM-DD HH:mm:ss'))

  if (ev.isMultiDay && activeEndDateFieldId.value) {
    const diff = target.startOf('day').diff(oldStart.startOf('day'), 'day')
    const newEnd = ev.endDate.add(diff, 'day')
    tableStore.updateCellValue(ev.record.id, activeEndDateFieldId.value, newEnd.format('YYYY-MM-DD HH:mm:ss'))
  }

  resetDragState()
}

function handleDragEnd() {
  resetDragState()
}

// ==================== Actions ====================
function openDetail(recordId: string) {
  detailRecordId.value = recordId
  showDetail.value = true
}

function addRecordOnDate(day: dayjs.Dayjs) {
  const fieldId = activeDateFieldId.value
  const record = tableStore.addRecord()
  if (record && fieldId) {
    tableStore.updateCellValue(record.id, fieldId, day.format('YYYY-MM-DD'))
  }
}

function addRecordAtHour(day: dayjs.Dayjs, hour: number) {
  const fieldId = activeDateFieldId.value
  const record = tableStore.addRecord()
  if (record && fieldId) {
    tableStore.updateCellValue(record.id, fieldId, day.hour(hour).minute(0).format('YYYY-MM-DD HH:mm:ss'))
  }
}

function formatHour(h: number): string {
  return `${String(h).padStart(2, '0')}:00`
}
</script>

<template>
  <div class="flex flex-col h-full overflow-hidden">
    <!-- Header toolbar -->
    <div class="flex items-center gap-3 px-4 py-2 flex-shrink-0" style="background: var(--zq-bg-toolbar); border-bottom: 1px solid var(--zq-border-color-light);">
      <!-- Navigation -->
      <el-button size="small" text @click="prevPeriod">
        <el-icon><ArrowLeft /></el-icon>
      </el-button>
      <span class="text-sm font-semibold min-w-[160px] text-center select-none" style="color: var(--zq-text-primary);">
        {{ headerTitle }}
      </span>
      <el-button size="small" text @click="nextPeriod">
        <el-icon><ArrowRight /></el-icon>
      </el-button>
      <el-button size="small" @click="goToday">{{ t('calendar.today') }}</el-button>

      <!-- Mode switcher -->
      <div class="zq-cal-mode-switcher flex rounded-md overflow-hidden" style="border: 1px solid var(--zq-border-color);">
        <button
          v-for="mode in (['month', 'week', 'day'] as CalendarMode[])"
          :key="mode"
          class="px-3 py-1 text-xs transition-colors"
          :class="{ 'zq-cal-mode-active': calendarMode === mode }"
          :style="{
            background: calendarMode === mode ? 'var(--zq-brand-color)' : 'transparent',
            color: calendarMode === mode ? '#fff' : 'var(--zq-text-secondary)',
          }"
          @click="setCalendarMode(mode)"
        >
          {{ t(`calendar.mode${mode.charAt(0).toUpperCase() + mode.slice(1)}`) }}
        </button>
      </div>

      <div class="flex-1" />

      <!-- Date field selectors -->
      <span class="text-xs" style="color: var(--zq-text-secondary);">{{ t('calendar.dateField') }}:</span>
      <el-select
        v-if="dateFields.length > 0"
        v-model="selectedDateFieldId"
        size="small"
        style="width: 120px;"
        :placeholder="dateFields[0]?.name"
      >
        <el-option v-for="f in dateFields" :key="f.id" :label="f.name" :value="f.id" />
      </el-select>

      <span class="text-xs" style="color: var(--zq-text-secondary);">{{ t('calendar.endDateField') }}:</span>
      <el-select
        v-if="dateFields.length > 1"
        v-model="selectedEndDateFieldId"
        size="small"
        clearable
        style="width: 120px;"
        :placeholder="t('calendar.none')"
      >
        <el-option v-for="f in dateFields.filter(df => df.id !== activeDateFieldId)" :key="f.id" :label="f.name" :value="f.id" />
      </el-select>
      <span v-if="dateFields.length === 0" class="text-xs" style="color: var(--zq-text-placeholder);">{{ t('calendar.noDateField') }}</span>
    </div>

    <!-- No date field warning -->
    <div v-if="dateFields.length === 0" class="flex-1 flex items-center justify-center" style="color: var(--zq-text-secondary);">
      {{ t('calendar.noDateField') }}
    </div>

    <!-- ======================== MONTH VIEW ======================== -->
    <template v-else-if="calendarMode === 'month'">
      <div class="flex-1 overflow-auto">
        <!-- Week header -->
        <div class="grid grid-cols-7 flex-shrink-0" style="border-bottom: 1px solid var(--zq-border-color);">
          <div
            v-for="(wd, i) in weekDayLabels" :key="i"
            class="py-2 text-center text-xs font-medium"
            :style="{ color: i === 0 || i === 6 ? 'var(--zq-danger-color)' : 'var(--zq-text-secondary)' }"
          >{{ wd }}</div>
        </div>

        <!-- Days grid -->
        <div class="grid grid-cols-7" style="min-height: calc(100% - 36px);">
          <div
            v-for="(day, idx) in monthDays"
            :key="idx"
            class="border-r border-b p-1 flex flex-col group/day zq-cal-day-cell"
            :class="{ 'zq-cal-drag-over': dragOverDate === day.format('YYYY-MM-DD') }"
            :style="{
              borderColor: 'var(--zq-border-color-light)',
              background: isCurrentMonth(day) ? 'var(--zq-bg-cell)' : 'var(--zq-bg-secondary)',
              minHeight: '100px',
            }"
            @dragenter="handleDragEnter($event, day.format('YYYY-MM-DD'))"
            @dragover="handleDragOver($event, day.format('YYYY-MM-DD'))"
            @dragleave="handleDragLeave"
            @drop="handleDrop($event, day)"
          >
            <!-- Day number -->
            <div class="flex items-center justify-between mb-1">
              <span
                class="w-6 h-6 flex items-center justify-center text-xs font-medium rounded-full"
                :style="{
                  background: isToday(day) ? 'var(--zq-brand-color)' : 'transparent',
                  color: isToday(day) ? '#fff' : isCurrentMonth(day) ? (day.day() === 0 || day.day() === 6 ? 'var(--zq-danger-color)' : 'var(--zq-text-primary)') : 'var(--zq-text-placeholder)',
                }"
              >{{ day.date() }}</span>
              <el-icon
                :size="12"
                class="opacity-0 group-hover/day:opacity-70 cursor-pointer transition-opacity"
                style="color: var(--zq-brand-color);"
                @click="addRecordOnDate(day)"
              ><Plus /></el-icon>
            </div>

            <!-- Multi-day event bars -->
            <div v-for="bar in getMultiDayBars(day)" :key="'md-' + bar.event.record.id" class="mb-0.5">
              <div
                draggable="true"
                class="zq-cal-event zq-cal-event-multiday text-[10px] px-1.5 py-0.5 truncate cursor-pointer"
                :style="{
                  background: getRecordColor(bar.event.record) + '33',
                  color: getRecordColor(bar.event.record),
                  borderLeft: bar.isStart ? '3px solid ' + getRecordColor(bar.event.record) : 'none',
                  borderRadius: (bar.isStart ? '4px' : '0') + ' ' + (bar.isEnd ? '4px' : '0') + ' ' + (bar.isEnd ? '4px' : '0') + ' ' + (bar.isStart ? '4px' : '0'),
                  width: `calc(${bar.spanDays * 100}% + ${(bar.spanDays - 1) * 1}px)`,
                  position: 'relative',
                  zIndex: 2,
                }"
                @click="openDetail(bar.event.record.id)"
                @dragstart="handleDragStart($event, bar.event)"
                @dragend="handleDragEnd"
              >
                {{ getRecordTitle(bar.event.record) }}
              </div>
            </div>

            <!-- Single-day events -->
            <div class="space-y-0.5 flex-1 overflow-hidden">
              <div
                v-for="event in getSingleDayEvents(day).slice(0, 3)"
                :key="event.record.id"
                draggable="true"
                class="zq-cal-event text-[11px] px-1.5 py-0.5 rounded truncate cursor-pointer hover:opacity-80 transition-opacity"
                :style="{ background: getRecordColor(event.record) + '22', color: getRecordColor(event.record), borderLeft: '2px solid ' + getRecordColor(event.record) }"
                @click="openDetail(event.record.id)"
                @dragstart="handleDragStart($event, event)"
                @dragend="handleDragEnd"
              >
                {{ getRecordTitle(event.record) }}
              </div>
              <div
                v-if="getSingleDayEvents(day).length > 3"
                class="text-[10px] px-1 cursor-pointer"
                style="color: var(--zq-text-placeholder);"
              >
                +{{ getSingleDayEvents(day).length - 3 }} {{ t('calendar.more') }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ======================== WEEK VIEW ======================== -->
    <template v-else-if="calendarMode === 'week'">
      <div class="flex-1 overflow-auto zq-cal-week-scroll">
        <div class="zq-cal-week-grid">
          <!-- Week header -->
          <div class="zq-cal-week-header">
            <div class="zq-cal-time-gutter" style="background: var(--zq-bg-header);" />
            <div
              v-for="day in weekDays"
              :key="day.format('YYYY-MM-DD')"
              class="zq-cal-week-header-cell text-center"
              :style="{ background: isToday(day) ? 'var(--zq-brand-color-light)' : 'var(--zq-bg-header)' }"
            >
              <div class="text-[10px] font-medium" :style="{ color: day.day() === 0 || day.day() === 6 ? 'var(--zq-danger-color)' : 'var(--zq-text-secondary)' }">
                {{ weekDayLabels[day.day()] }}
              </div>
              <div
                class="w-7 h-7 flex items-center justify-center text-sm font-semibold rounded-full mx-auto"
                :style="{
                  background: isToday(day) ? 'var(--zq-brand-color)' : 'transparent',
                  color: isToday(day) ? '#fff' : 'var(--zq-text-primary)',
                }"
              >{{ day.date() }}</div>
            </div>
          </div>

          <!-- All-day row -->
          <div class="zq-cal-allday-row">
            <div class="zq-cal-time-gutter zq-cal-allday-label">
              <span class="text-[10px]" style="color: var(--zq-text-placeholder);">{{ t('calendar.allDay') }}</span>
            </div>
            <div
              v-for="day in weekDays"
              :key="'ad-' + day.format('YYYY-MM-DD')"
              class="zq-cal-allday-cell"
              :class="{ 'zq-cal-drag-over': dragOverDate === day.format('YYYY-MM-DD') + '-allday' }"
              @dragenter="handleDragEnter($event, day.format('YYYY-MM-DD') + '-allday')"
              @dragover="handleDragOver($event, day.format('YYYY-MM-DD') + '-allday')"
              @dragleave="handleDragLeave"
              @drop="handleDrop($event, day)"
            >
              <div
                v-for="ev in getAllDayEvents(day)"
                :key="ev.record.id"
                draggable="true"
                class="zq-cal-event text-[10px] px-1 py-0.5 rounded truncate cursor-pointer mb-0.5"
                :style="{ background: getRecordColor(ev.record) + '22', color: getRecordColor(ev.record), borderLeft: '2px solid ' + getRecordColor(ev.record) }"
                @click="openDetail(ev.record.id)"
                @dragstart="handleDragStart($event, ev)"
                @dragend="handleDragEnd"
              >{{ getRecordTitle(ev.record) }}</div>
            </div>
          </div>

          <!-- Time slots -->
          <div class="zq-cal-time-body">
            <template v-for="hour in dayHours" :key="hour">
              <div class="zq-cal-time-row">
                <div class="zq-cal-time-gutter zq-cal-time-label">
                  <span class="text-[10px]" style="color: var(--zq-text-placeholder);">{{ formatHour(hour) }}</span>
                </div>
                <div
                  v-for="day in weekDays"
                  :key="day.format('YYYY-MM-DD') + '-' + hour"
                  class="zq-cal-time-cell group/slot"
                  :class="{ 'zq-cal-drag-over': dragOverDate === day.format('YYYY-MM-DD') + '-' + hour }"
                  :style="{ background: isToday(day) ? 'var(--zq-brand-color-light)' : 'transparent' }"
                  @dragenter="handleDragEnter($event, day.format('YYYY-MM-DD') + '-' + hour)"
                  @dragover="handleDragOver($event, day.format('YYYY-MM-DD') + '-' + hour)"
                  @dragleave="handleDragLeave"
                  @drop="handleDropOnHour($event, day, hour)"
                >
                  <div
                    v-for="ev in getEventsAtHour(day, hour)"
                    :key="ev.record.id"
                    draggable="true"
                    class="zq-cal-event text-[10px] px-1.5 py-0.5 rounded truncate cursor-pointer mb-0.5"
                    :style="{ background: getRecordColor(ev.record) + '22', color: getRecordColor(ev.record), borderLeft: '2px solid ' + getRecordColor(ev.record) }"
                    @click.stop="openDetail(ev.record.id)"
                    @dragstart="handleDragStart($event, ev)"
                    @dragend="handleDragEnd"
                  >{{ getRecordTitle(ev.record) }}</div>
                  <el-icon
                    :size="10"
                    class="opacity-0 group-hover/slot:opacity-50 cursor-pointer absolute top-0.5 right-0.5"
                    style="color: var(--zq-brand-color);"
                    @click="addRecordAtHour(day, hour)"
                  ><Plus /></el-icon>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </template>

    <!-- ======================== DAY VIEW ======================== -->
    <template v-else-if="calendarMode === 'day'">
      <div class="flex-1 overflow-auto zq-cal-week-scroll">
        <div class="zq-cal-day-grid">
          <!-- Day header -->
          <div class="zq-cal-week-header">
            <div class="zq-cal-time-gutter" style="background: var(--zq-bg-header);" />
            <div
              class="zq-cal-week-header-cell text-center flex-1"
              :style="{ background: isToday(currentDate) ? 'var(--zq-brand-color-light)' : 'var(--zq-bg-header)' }"
            >
              <div class="text-[10px] font-medium" :style="{ color: currentDate.day() === 0 || currentDate.day() === 6 ? 'var(--zq-danger-color)' : 'var(--zq-text-secondary)' }">
                {{ weekDayLabels[currentDate.day()] }}
              </div>
              <div
                class="w-8 h-8 flex items-center justify-center text-base font-semibold rounded-full mx-auto"
                :style="{
                  background: isToday(currentDate) ? 'var(--zq-brand-color)' : 'transparent',
                  color: isToday(currentDate) ? '#fff' : 'var(--zq-text-primary)',
                }"
              >{{ currentDate.date() }}</div>
            </div>
          </div>

          <!-- All-day row -->
          <div class="zq-cal-allday-row">
            <div class="zq-cal-time-gutter zq-cal-allday-label">
              <span class="text-[10px]" style="color: var(--zq-text-placeholder);">{{ t('calendar.allDay') }}</span>
            </div>
            <div
              class="zq-cal-allday-cell flex-1"
              :class="{ 'zq-cal-drag-over': dragOverDate === currentDate.format('YYYY-MM-DD') + '-allday' }"
              @dragenter="handleDragEnter($event, currentDate.format('YYYY-MM-DD') + '-allday')"
              @dragover="handleDragOver($event, currentDate.format('YYYY-MM-DD') + '-allday')"
              @dragleave="handleDragLeave"
              @drop="handleDrop($event, currentDate)"
            >
              <div
                v-for="ev in getAllDayEvents(currentDate)"
                :key="ev.record.id"
                draggable="true"
                class="zq-cal-event text-[10px] px-1.5 py-0.5 rounded truncate cursor-pointer mb-0.5"
                :style="{ background: getRecordColor(ev.record) + '22', color: getRecordColor(ev.record), borderLeft: '2px solid ' + getRecordColor(ev.record) }"
                @click="openDetail(ev.record.id)"
                @dragstart="handleDragStart($event, ev)"
                @dragend="handleDragEnd"
              >{{ getRecordTitle(ev.record) }}</div>
            </div>
          </div>

          <!-- Time slots -->
          <div class="zq-cal-time-body">
            <template v-for="hour in dayHours" :key="hour">
              <div class="zq-cal-time-row">
                <div class="zq-cal-time-gutter zq-cal-time-label">
                  <span class="text-[10px]" style="color: var(--zq-text-placeholder);">{{ formatHour(hour) }}</span>
                </div>
                <div
                  class="zq-cal-time-cell group/slot flex-1"
                  :class="{ 'zq-cal-drag-over': dragOverDate === currentDate.format('YYYY-MM-DD') + '-' + hour }"
                  :style="{ background: isToday(currentDate) ? 'var(--zq-brand-color-light)' : 'transparent' }"
                  @dragenter="handleDragEnter($event, currentDate.format('YYYY-MM-DD') + '-' + hour)"
                  @dragover="handleDragOver($event, currentDate.format('YYYY-MM-DD') + '-' + hour)"
                  @dragleave="handleDragLeave"
                  @drop="handleDropOnHour($event, currentDate, hour)"
                >
                  <div
                    v-for="ev in getEventsAtHour(currentDate, hour)"
                    :key="ev.record.id"
                    draggable="true"
                    class="zq-cal-event text-[11px] px-2 py-1 rounded truncate cursor-pointer mb-0.5"
                    :style="{ background: getRecordColor(ev.record) + '22', color: getRecordColor(ev.record), borderLeft: '3px solid ' + getRecordColor(ev.record) }"
                    @click.stop="openDetail(ev.record.id)"
                    @dragstart="handleDragStart($event, ev)"
                    @dragend="handleDragEnd"
                  >{{ getRecordTitle(ev.record) }}</div>
                  <el-icon
                    :size="12"
                    class="opacity-0 group-hover/slot:opacity-50 cursor-pointer absolute top-1 right-1"
                    style="color: var(--zq-brand-color);"
                    @click="addRecordAtHour(currentDate, hour)"
                  ><Plus /></el-icon>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </template>

    <RecordDetailDrawer v-model:visible="showDetail" v-model:record-id="detailRecordId" />
  </div>
</template>

<style scoped>
/* ========== Mode switcher ========== */
.zq-cal-mode-switcher button:not(:last-child) {
  border-right: 1px solid var(--zq-border-color-light);
}
.zq-cal-mode-switcher button:hover:not(.zq-cal-mode-active) {
  background: var(--zq-bg-cell-hover);
}

/* ========== Month view ========== */
.zq-cal-day-cell {
  transition: background 0.15s;
}
.zq-cal-drag-over {
  background: var(--zq-brand-color-light) !important;
  outline: 2px dashed var(--zq-brand-color);
  outline-offset: -2px;
}

.zq-cal-event {
  transition: opacity 0.15s, box-shadow 0.15s;
  user-select: none;
}
.zq-cal-event:hover {
  box-shadow: 0 1px 4px rgba(0,0,0,0.12);
}
.zq-cal-event[draggable="true"] {
  cursor: grab;
}
.zq-cal-event[draggable="true"]:active {
  cursor: grabbing;
  opacity: 0.7;
}

/* ========== Week / Day view shared ========== */
.zq-cal-week-grid,
.zq-cal-day-grid {
  display: flex;
  flex-direction: column;
  min-height: 100%;
}

.zq-cal-week-header {
  display: flex;
  position: sticky;
  top: 0;
  z-index: 10;
  border-bottom: 1px solid var(--zq-border-color);
}
.zq-cal-week-header-cell {
  flex: 1;
  padding: 4px 0 6px;
  border-right: 1px solid var(--zq-border-color-light);
}
.zq-cal-week-header-cell:last-child {
  border-right: none;
}

/* Time gutter (left labels) */
.zq-cal-time-gutter {
  width: 56px;
  min-width: 56px;
  flex-shrink: 0;
  border-right: 1px solid var(--zq-border-color-light);
  background: var(--zq-bg-cell);
}

/* All-day row */
.zq-cal-allday-row {
  display: flex;
  border-bottom: 2px solid var(--zq-border-color);
  min-height: 32px;
}
.zq-cal-allday-label {
  display: flex;
  align-items: center;
  justify-content: center;
}
.zq-cal-allday-cell {
  flex: 1;
  padding: 2px 4px;
  border-right: 1px solid var(--zq-border-color-light);
  min-height: 28px;
}
.zq-cal-allday-cell:last-child {
  border-right: none;
}

/* Time body */
.zq-cal-time-body {
  flex: 1;
}
.zq-cal-time-row {
  display: flex;
  min-height: 48px;
}
.zq-cal-time-label {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 2px;
  border-bottom: 1px solid var(--zq-border-color-light);
}
.zq-cal-time-cell {
  flex: 1;
  position: relative;
  padding: 2px 4px;
  border-right: 1px solid var(--zq-border-color-light);
  border-bottom: 1px solid var(--zq-border-color-light);
}
.zq-cal-time-cell:last-child {
  border-right: none;
}
</style>
