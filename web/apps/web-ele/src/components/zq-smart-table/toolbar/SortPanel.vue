<script setup lang="ts">
import { watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { Plus, Delete } from '@element-plus/icons-vue'

const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const tableStore = useTableStore()

function addSort() {
  const view = tableStore.activeView
  const table = tableStore.activeTable
  if (!view || !table || table.fields.length === 0) return
  view.sorts.push({
    fieldId: table.fields[0].id,
    direction: 'asc',
  })
  tableStore.saveActiveViewConfig()
}

function removeSort(index: number) {
  const view = tableStore.activeView
  if (!view) return
  view.sorts.splice(index, 1)
  tableStore.saveActiveViewConfigAndReload()
}

watch(
  () => tableStore.activeView?.sorts.map((s) => `${s.fieldId}|${s.direction}`).join(','),
  () => { tableStore.saveActiveViewConfigAndReload() },
)
</script>

<template>
  <div v-if="tableStore.activeView && tableStore.activeTable">
    <div class="text-sm font-medium mb-3" style="color: var(--zq-text-primary);">{{ t('toolbar.sort') }}</div>

    <div v-for="(sort, index) in tableStore.activeView.sorts" :key="index" class="flex items-center gap-2 mb-2">
      <el-select v-model="sort.fieldId" size="small" style="width: 140px;">
        <el-option
          v-for="field in tableStore.activeTable.fields"
          :key="field.id"
          :label="field.name"
          :value="field.id"
        />
      </el-select>
      <el-select v-model="sort.direction" size="small" style="width: 120px;">
        <el-option :label="t('table.sortAsc')" value="asc" />
        <el-option :label="t('table.sortDesc')" value="desc" />
      </el-select>
      <el-button size="small" text type="danger" @click="removeSort(index)">
        <el-icon><Delete /></el-icon>
      </el-button>
    </div>

    <el-button size="small" text type="primary" @click="addSort">
      <el-icon class="mr-1"><Plus /></el-icon>
      {{ t('toolbar.addSort') }}
    </el-button>
  </div>
</template>
