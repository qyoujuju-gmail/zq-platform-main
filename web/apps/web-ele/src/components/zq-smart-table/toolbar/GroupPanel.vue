<script setup lang="ts">
import { watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { Plus, Delete } from '@element-plus/icons-vue'

const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const tableStore = useTableStore()

function addGroup() {
  const view = tableStore.activeView
  const table = tableStore.activeTable
  if (!view || !table) return
  const usedIds = view.groups.map((g) => g.fieldId)
  const available = table.fields.filter((f) => !usedIds.includes(f.id))
  if (available.length === 0) return
  view.groups.push({ fieldId: available[0].id })
  tableStore.saveActiveViewConfigAndReload()
}

function removeGroup(index: number) {
  const view = tableStore.activeView
  if (!view) return
  view.groups.splice(index, 1)
  tableStore.saveActiveViewConfigAndReload()
}

function clearGroups() {
  const view = tableStore.activeView
  if (!view) return
  view.groups = []
  tableStore.saveActiveViewConfigAndReload()
}

watch(
  () => tableStore.activeView?.groups.map((g) => g.fieldId).join(','),
  () => { tableStore.saveActiveViewConfigAndReload() },
)
</script>

<template>
  <div class="space-y-3">
    <div class="flex items-center justify-between">
      <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('toolbar.group') }}</span>
      <el-button v-if="tableStore.activeView && tableStore.activeView.groups.length > 0" text size="small" @click="clearGroups">{{ t('common.reset') }}</el-button>
    </div>

    <div
      v-for="(group, index) in tableStore.activeView?.groups ?? []"
      :key="index"
      class="flex items-center gap-2"
    >
      <el-select
        v-model="group.fieldId"
        size="small"
        style="flex: 1;"
      >
        <el-option
          v-for="field in tableStore.activeTable?.fields ?? []"
          :key="field.id"
          :label="field.name"
          :value="field.id"
        />
      </el-select>
      <el-button text size="small" @click="removeGroup(index)">
        <el-icon><Delete /></el-icon>
      </el-button>
    </div>

    <el-button size="small" text type="primary" @click="addGroup">
      <el-icon class="mr-1"><Plus /></el-icon>
      {{ t('toolbar.addGroup') }}
    </el-button>
  </div>
</template>
