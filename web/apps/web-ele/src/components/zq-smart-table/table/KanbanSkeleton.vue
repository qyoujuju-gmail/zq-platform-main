<template>
  <div class="flex flex-col h-full animate-pulse">
    <!-- Toolbar skeleton -->
    <div class="flex items-center justify-between px-4 py-2" style="border-bottom: 1px solid var(--el-border-color-lighter);">
      <div class="flex items-center gap-2">
        <div class="w-16 h-3.5 rounded" style="background: var(--el-fill-color);" />
        <div class="w-20 h-3.5 rounded" style="background: var(--el-fill-color);" />
      </div>
      <div class="w-24 h-7 rounded" style="background: var(--el-fill-color);" />
    </div>
    <!-- Columns -->
    <div class="flex gap-3 p-4 flex-1 overflow-hidden">
      <div v-for="col in columns" :key="col" class="w-[280px] flex-shrink-0 rounded-lg flex flex-col" style="background: var(--el-fill-color-lighter);">
        <!-- Column header -->
        <div class="flex items-center gap-2 px-3 py-2.5">
          <div class="w-2.5 h-2.5 rounded-full" :style="{ background: dotColors[col - 1] }" />
          <div class="h-3.5 rounded" :style="{ width: headerWidths[col - 1] + 'px', background: 'var(--el-fill-color)' }" />
          <div class="w-6 h-4 rounded-full ml-auto" style="background: var(--el-fill-color);" />
        </div>
        <!-- Cards -->
        <div class="flex flex-col gap-2 px-2 pb-2">
          <div
            v-for="card in cardCounts[col - 1]"
            :key="card"
            class="rounded-md p-3 flex flex-col gap-2"
            style="background: var(--el-bg-color); box-shadow: 0 1px 2px rgb(0 0 0 / 5%);"
          >
            <div class="h-3.5 rounded" :style="{ width: cardTitleWidths[(col - 1) * 5 + (card - 1)] + '%', background: 'var(--el-fill-color)' }" />
            <div class="h-3 rounded w-3/5" style="background: var(--el-fill-color); opacity: 0.6;" />
            <div v-if="card % 2 === 0" class="h-5 w-16 rounded-full" style="background: var(--el-fill-color); opacity: 0.5;" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  columns?: number
}>(), {
  columns: 4,
})

function seededRandom(seed: number): number {
  const x = Math.sin(seed * 9301 + 49297) * 233280
  return x - Math.floor(x)
}

const dotColors = ['#4e83fd', '#36b37e', '#ff991f', '#f54a45', '#8777d9', '#00b8d9']
const headerWidths = computed(() =>
  Array.from({ length: props.columns }, (_, i) => 50 + Math.floor(seededRandom(i + 10) * 50)),
)
const cardCounts = computed(() =>
  Array.from({ length: props.columns }, (_, i) => 2 + Math.floor(seededRandom(i + 20) * 3)),
)
const cardTitleWidths = computed(() =>
  Array.from({ length: props.columns * 5 }, (_, i) => 40 + Math.floor(seededRandom(i + 30) * 50)),
)
</script>
