<template>
  <div class="h-full overflow-hidden p-5 animate-pulse" style="background: var(--el-bg-color-page, var(--zq-bg-primary));">
    <div class="grid gap-4" :style="{ gridTemplateColumns: `repeat(auto-fill, minmax(264px, 1fr))` }">
      <div
        v-for="i in count"
        :key="i"
        class="rounded-lg overflow-hidden"
        style="background: var(--el-bg-color, var(--zq-bg-cell)); border: 1px solid var(--el-border-color-lighter);"
      >
        <!-- Cover placeholder -->
        <div v-if="showCover" class="h-[140px]" style="background: var(--el-fill-color-light);" />
        <!-- Body -->
        <div class="p-4 flex flex-col gap-2.5">
          <div class="h-4 rounded" :style="{ width: titleWidths[i - 1] + '%', background: 'var(--el-fill-color)' }" />
          <div class="flex flex-col gap-2 mt-1">
            <div v-for="f in fieldRows" :key="f" class="flex items-center gap-2">
              <div class="w-[70px] h-3 rounded flex-shrink-0" style="background: var(--el-fill-color); opacity: 0.5;" />
              <div class="h-3 rounded" :style="{ width: fieldWidths[(i - 1) * fieldRows + (f - 1)] + '%', background: 'var(--el-fill-color)', opacity: 0.6 }" />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  count?: number
  showCover?: boolean
  fieldRows?: number
}>(), {
  count: 8,
  showCover: false,
  fieldRows: 3,
})

function seededRandom(seed: number): number {
  const x = Math.sin(seed * 9301 + 49297) * 233280
  return x - Math.floor(x)
}

const titleWidths = computed(() =>
  Array.from({ length: props.count }, (_, i) => 40 + Math.floor(seededRandom(i + 1) * 45)),
)

const fieldWidths = computed(() =>
  Array.from({ length: props.count * props.fieldRows }, (_, i) => 30 + Math.floor(seededRandom(i + 50) * 55)),
)
</script>
