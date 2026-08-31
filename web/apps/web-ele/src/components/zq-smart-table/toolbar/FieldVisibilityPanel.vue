<script setup lang="ts">
import { computed } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'

const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const tableStore = useTableStore()

const fields = computed(() => tableStore.activeTable?.fields ?? [])
const view = computed(() => tableStore.activeView)

function isVisible(fieldId: string): boolean {
  return !!view.value?.visibleFieldIds.includes(fieldId)
}

function toggleField(fieldId: string) {
  const v = view.value
  if (!v) return
  const idx = v.visibleFieldIds.indexOf(fieldId)
  if (idx !== -1) {
    if (v.visibleFieldIds.length <= 1) return
    v.visibleFieldIds.splice(idx, 1)
    const f = fields.value.find((ff) => ff.id === fieldId)
    if (f) f.visible = false
  } else {
    v.visibleFieldIds.push(fieldId)
    const f = fields.value.find((ff) => ff.id === fieldId)
    if (f) f.visible = true
  }
  tableStore.saveActiveViewConfig()
}

function showAll() {
  const v = view.value
  if (!v) return
  v.visibleFieldIds = fields.value.map((f) => f.id)
  fields.value.forEach((f) => { f.visible = true })
  tableStore.saveActiveViewConfig()
}

function hideAll() {
  const v = view.value
  if (!v) return
  if (fields.value.length > 0) {
    v.visibleFieldIds = [fields.value[0].id]
    fields.value.forEach((f, i) => { f.visible = i === 0 })
  }
  tableStore.saveActiveViewConfig()
}

const hiddenCount = computed(() => {
  return fields.value.length - (view.value?.visibleFieldIds.length ?? 0)
})
</script>

<template>
  <div v-if="view">
    <div class="flex items-center justify-between mb-3">
      <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('toolbar.fieldVisibility') }}</span>
      <span v-if="hiddenCount > 0" class="text-[11px]" style="color: var(--zq-text-placeholder);">
        {{ hiddenCount }} {{ t('toolbar.hideFields').toLowerCase() }}
      </span>
    </div>

    <div class="space-y-1 max-h-[300px] overflow-auto mb-3">
      <div
        v-for="field in fields"
        :key="field.id"
        class="flex items-center gap-2 px-2 py-1.5 rounded cursor-pointer transition-colors hover:bg-black/4 dark:hover:bg-white/6"
        @click="toggleField(field.id)"
      >
        <el-switch
          :model-value="isVisible(field.id)"
          size="small"
          @click.stop
          @change="toggleField(field.id)"
        />
        <FieldIcon :type="field.type" :size="13" class="opacity-60 flex-shrink-0" />
        <span class="text-xs truncate" style="color: var(--zq-text-primary);">{{ field.name }}</span>
      </div>
    </div>

    <div class="flex gap-2 border-t pt-2" style="border-color: var(--zq-border-color-light);">
      <el-button size="small" text type="primary" @click="showAll">{{ t('toolbar.showAll') }}</el-button>
      <el-button size="small" text @click="hideAll">{{ t('toolbar.hideAll') }}</el-button>
    </div>
  </div>
</template>
