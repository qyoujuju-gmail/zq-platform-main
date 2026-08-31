<script setup lang="ts">
import { computed, ref } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import ZqTableSidebar from '#/components/zq-smart-table/layout/ZqTableSidebar.vue'
import { usePreferences } from '@vben/preferences'
import { useI18n } from '@vben/locales'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, PieChart, LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, TitleComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { FieldType } from '#/types/zq-smart-table/field'

use([CanvasRenderer, BarChart, PieChart, LineChart, GridComponent, TooltipComponent, LegendComponent, TitleComponent])

const { t } = useI18n()
const tableStore = useTableStore()
const { isDark } = usePreferences()
const chartTextColor = computed(() => isDark.value ? '#a0a0a0' : '#555')
const chartAxisColor = computed(() => isDark.value ? '#444' : '#e8e8e8')

// Dynamic field discovery
const selectFields = computed(() =>
  tableStore.activeTable?.fields.filter(
    (f) => f.type === FieldType.SingleSelect && f.options?.length
  ) ?? []
)

const numberFields = computed(() =>
  tableStore.activeTable?.fields.filter(
    (f) => f.type === FieldType.Number || f.type === FieldType.Progress || f.type === FieldType.Rating
  ) ?? []
)

const checkboxFields = computed(() =>
  tableStore.activeTable?.fields.filter((f) => f.type === FieldType.Checkbox) ?? []
)

// User selections
const selectedPieFieldId = ref('')
const selectedBarFieldId = ref('')
const selectedLineFieldId = ref('')
const selectedCheckboxFieldId = ref('')

const pieField = computed(() => {
  const id = selectedPieFieldId.value || selectFields.value[0]?.id
  return tableStore.activeTable?.fields.find((f) => f.id === id) ?? null
})

const barField = computed(() => {
  const id = selectedBarFieldId.value || selectFields.value[1]?.id || selectFields.value[0]?.id
  return tableStore.activeTable?.fields.find((f) => f.id === id) ?? null
})

const lineField = computed(() => {
  const id = selectedLineFieldId.value || numberFields.value[0]?.id
  return tableStore.activeTable?.fields.find((f) => f.id === id) ?? null
})

const checkboxField = computed(() => {
  const id = selectedCheckboxFieldId.value || checkboxFields.value[0]?.id
  return tableStore.activeTable?.fields.find((f) => f.id === id) ?? null
})

// Stats
const totalRecords = computed(() => tableStore.activeTable?.records.length ?? 0)

const completedCount = computed(() => {
  const table = tableStore.activeTable
  const field = checkboxField.value
  if (!table || !field) return 0
  return table.records.filter((r) => r.values[field.id] === true).length
})

const completionRate = computed(() =>
  totalRecords.value > 0 ? Math.round((completedCount.value / totalRecords.value) * 100) : 0
)

// Pie chart: single select distribution
const pieChartOption = computed(() => {
  const table = tableStore.activeTable
  const field = pieField.value
  if (!table || !field?.options) return {}
  const data = field.options.map((opt) => ({
    name: opt.label,
    value: table.records.filter((r) => r.values[field.id] === opt.id).length,
    itemStyle: { color: opt.color },
  })).filter((d) => d.value > 0)
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, textStyle: { color: chartTextColor.value } },
    series: [{
      type: 'pie',
      radius: ['35%', '65%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 6, borderColor: 'transparent', borderWidth: 2 },
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 13, fontWeight: 'bold' } },
      data,
    }],
  }
})

// Bar chart: single select distribution
const barChartOption = computed(() => {
  const table = tableStore.activeTable
  const field = barField.value
  if (!table || !field?.options) return {}
  const categories = field.options.map((o) => o.label)
  const values = field.options.map((o) => table.records.filter((r) => r.values[field.id] === o.id).length)
  const colors = field.options.map((o) => o.color)
  return {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: categories, axisLabel: { color: chartTextColor.value, rotate: categories.some((c) => c.length > 4) ? 15 : 0 }, axisLine: { lineStyle: { color: chartAxisColor.value } } },
    yAxis: { type: 'value', minInterval: 1, axisLabel: { color: chartTextColor.value }, splitLine: { lineStyle: { color: chartAxisColor.value } } },
    series: [{
      type: 'bar',
      data: values.map((v, i) => ({ value: v, itemStyle: { color: colors[i], borderRadius: [4, 4, 0, 0] } })),
      barWidth: '50%',
    }],
  }
})

// Line chart: number/progress field distribution
const lineChartOption = computed(() => {
  const table = tableStore.activeTable
  const field = lineField.value
  if (!table || !field) return {}

  let ranges: { label: string; min: number; max: number }[]
  if (field.type === FieldType.Progress) {
    ranges = [
      { label: '0%', min: 0, max: 0 },
      { label: '1-25%', min: 1, max: 25 },
      { label: '26-50%', min: 26, max: 50 },
      { label: '51-75%', min: 51, max: 75 },
      { label: '76-99%', min: 76, max: 99 },
      { label: '100%', min: 100, max: 100 },
    ]
  } else if (field.type === FieldType.Rating) {
    const max = field.maxRating ?? 5
    ranges = Array.from({ length: max }, (_, i) => ({ label: String(i + 1), min: i + 1, max: i + 1 }))
  } else {
    // Number: auto-bucket
    const vals = table.records.map((r) => Number(r.values[field.id] ?? 0)).filter((v) => !isNaN(v))
    if (!vals.length) return {}
    const min = Math.min(...vals)
    const max = Math.max(...vals)
    const step = Math.max(1, Math.ceil((max - min) / 6))
    ranges = []
    for (let s = min; s <= max; s += step) {
      ranges.push({ label: `${s}-${Math.min(s + step - 1, max)}`, min: s, max: Math.min(s + step - 1, max) })
    }
  }

  const data = ranges.map((r) => ({
    name: r.label,
    value: table.records.filter((rec) => {
      const v = Number(rec.values[field.id] ?? 0)
      return v >= r.min && v <= r.max
    }).length,
  }))

  return {
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: ranges.map((r) => r.label), axisLabel: { color: chartTextColor.value }, axisLine: { lineStyle: { color: chartAxisColor.value } } },
    yAxis: { type: 'value', minInterval: 1, axisLabel: { color: chartTextColor.value }, splitLine: { lineStyle: { color: chartAxisColor.value } } },
    series: [{
      type: 'line',
      data: data.map((d) => d.value),
      smooth: true,
      areaStyle: { opacity: 0.15 },
      itemStyle: { color: '#4e83fd' },
      lineStyle: { width: 2.5 },
    }],
  }
})
</script>

<template>
  <div class="flex h-full overflow-hidden">
    <!-- Left sidebar: table list -->
    <ZqTableSidebar />

    <!-- Right content: dashboard -->
    <div class="flex-1 h-full overflow-auto p-6" style="background: var(--zq-bg-secondary);">
      <h1 class="text-xl font-bold mb-6" style="color: var(--zq-text-primary);">{{ t('dashboard.title') }}</h1>

      <div v-if="!tableStore.activeTable" class="flex items-center justify-center h-40" style="color: var(--zq-text-placeholder);">
        {{ t('common.noData') }}
      </div>

      <template v-else>
        <!-- Stat Cards -->
        <div class="grid grid-cols-3 gap-4 mb-6">
          <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
            <div class="text-xs mb-1" style="color: var(--zq-text-secondary);">{{ t('dashboard.totalRecords') }}</div>
            <div class="text-3xl font-bold" style="color: var(--zq-brand-color);">{{ totalRecords }}</div>
            <div class="text-xs mt-1" style="color: var(--zq-text-placeholder);">{{ tableStore.activeTable.name }}</div>
          </div>
          <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
            <div class="flex items-center justify-between mb-1">
              <span class="text-xs" style="color: var(--zq-text-secondary);">{{ t('dashboard.completed') }}</span>
              <el-select v-if="checkboxFields.length" v-model="selectedCheckboxFieldId" size="small" style="width: 100px;" :placeholder="checkboxFields[0]?.name">
                <el-option v-for="f in checkboxFields" :key="f.id" :label="f.name" :value="f.id" />
              </el-select>
            </div>
            <div class="text-3xl font-bold" style="color: #34c724;">{{ completedCount }}</div>
            <div class="text-xs mt-1" style="color: var(--zq-text-placeholder);">{{ checkboxField?.name ?? t('dashboard.noCheckbox') }}</div>
          </div>
          <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
            <div class="text-xs mb-1" style="color: var(--zq-text-secondary);">{{ t('dashboard.completionRate') }}</div>
            <div class="text-3xl font-bold" style="color: #ff7d00;">{{ completionRate }}%</div>
            <el-progress :percentage="completionRate" :stroke-width="4" :show-text="false" class="mt-2" />
          </div>
        </div>

        <!-- Charts -->
        <div class="grid grid-cols-2 gap-4 mb-4">
          <!-- Pie: single select field -->
          <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
            <div class="flex items-center justify-between mb-3">
              <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('dashboard.distribution') }}</span>
              <el-select v-if="selectFields.length" v-model="selectedPieFieldId" size="small" style="width: 120px;" :placeholder="selectFields[0]?.name">
                <el-option v-for="f in selectFields" :key="f.id" :label="f.name" :value="f.id" />
              </el-select>
            </div>
            <div v-if="!pieField" class="flex items-center justify-center h-40 text-xs" style="color: var(--zq-text-placeholder);">{{ t('dashboard.noSelectField') }}</div>
            <VChart v-else :option="pieChartOption" style="height: 280px;" autoresize />
          </div>

          <!-- Bar: single select field -->
          <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
            <div class="flex items-center justify-between mb-3">
              <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('dashboard.barChart') }}</span>
              <el-select v-if="selectFields.length" v-model="selectedBarFieldId" size="small" style="width: 120px;" :placeholder="(selectFields[1] ?? selectFields[0])?.name">
                <el-option v-for="f in selectFields" :key="f.id" :label="f.name" :value="f.id" />
              </el-select>
            </div>
            <div v-if="!barField" class="flex items-center justify-center h-40 text-xs" style="color: var(--zq-text-placeholder);">{{ t('dashboard.noSelectField') }}</div>
            <VChart v-else :option="barChartOption" style="height: 280px;" autoresize />
          </div>
        </div>

        <!-- Line: number/progress/rating field -->
        <div class="rounded-xl p-5" style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);">
          <div class="flex items-center justify-between mb-3">
            <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('dashboard.lineChart') }}</span>
            <el-select v-if="numberFields.length" v-model="selectedLineFieldId" size="small" style="width: 140px;" :placeholder="numberFields[0]?.name">
              <el-option v-for="f in numberFields" :key="f.id" :label="f.name" :value="f.id" />
            </el-select>
          </div>
          <div v-if="!lineField" class="flex items-center justify-center h-40 text-xs" style="color: var(--zq-text-placeholder);">{{ t('dashboard.noNumberField') }}</div>
          <VChart v-else :option="lineChartOption" style="height: 280px;" autoresize />
        </div>
      </template>
    </div>
  </div>
</template>
