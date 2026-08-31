<template>
  <div class="w-full h-full animate-pulse">
    <!-- Header skeleton -->
    <div class="flex items-center gap-2 px-4 py-3" style="background: var(--zq-bg-header); border-bottom: 1px solid var(--zq-border-color);">
      <div class="w-[52px] h-4 rounded" style="background: var(--zq-border-color-light);" />
      <div v-for="i in cols" :key="i" class="h-4 rounded" :style="{ background: 'var(--zq-border-color-light)', width: colWidths[i - 1] + 'px' }" />
    </div>
    <!-- Row skeletons -->
    <div v-for="r in rows" :key="r" class="flex items-center gap-2 px-4 py-2.5" :style="{ borderBottom: '1px solid var(--zq-border-color-light)' }">
      <div class="w-[52px] h-3.5 rounded" :style="{ background: 'var(--zq-border-color-light)', opacity: 0.5 }" />
      <div v-for="c in cols" :key="c" class="h-3.5 rounded" :style="{ background: 'var(--zq-border-color-light)', opacity: cellOpacities[(r - 1) * cols + (c - 1)] ?? 0.4, width: cellWidths[(r - 1) * cols + (c - 1)] + 'px' }" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  rows?: number
  cols?: number
}>(), {
  rows: 12,
  cols: 6,
})

function seededRandom(seed: number): number {
  const x = Math.sin(seed * 9301 + 49297) * 233280
  return x - Math.floor(x)
}

const colWidths = computed(() =>
  Array.from({ length: props.cols }, (_, i) => 100 + Math.floor(seededRandom(i + 1) * 80)),
)

const cellWidths = computed(() =>
  Array.from({ length: props.rows * props.cols }, (_, i) => 60 + Math.floor(seededRandom(i + 100) * 120)),
)

const cellOpacities = computed(() =>
  Array.from({ length: props.rows * props.cols }, (_, i) => +(0.3 + seededRandom(i + 500) * 0.35).toFixed(2)),
)
</script>
