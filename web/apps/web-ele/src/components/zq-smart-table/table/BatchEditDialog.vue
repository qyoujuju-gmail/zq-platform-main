<script setup lang="ts">
import { ref, computed } from 'vue'
import { FieldType, type FieldConfig } from '#/types/zq-smart-table/field'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { ElMessage, ElInput, ElSelect, ElOption, ElButton } from 'element-plus'

const { t } = useI18n()
const tableStore = useTableStore()

const props = defineProps<{
  visible: boolean
  recordIds: string[]
}>()

const emit = defineEmits<{
  close: []
  done: [count: number]
}>()

const selectedField = ref<FieldConfig | null>(null)
const editValue = ref<string>('')
const submitting = ref(false)

const READONLY_FIELD_TYPES = new Set([
  FieldType.CreatedTime, FieldType.ModifiedTime,
  FieldType.CreatedBy, FieldType.ModifiedBy,
  FieldType.AutoNumber, FieldType.Formula,
  FieldType.Lookup, FieldType.Rollup,
])

const editableFields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter((f) => !READONLY_FIELD_TYPES.has(f.type) && f.visible)
})

function handleClose() {
  if (!submitting.value) {
    selectedField.value = null
    editValue.value = ''
    emit('close')
  }
}

async function handleSubmit() {
  if (!selectedField.value) {
    ElMessage.warning(t('table.batchEditField'))
    return
  }
  if (editValue.value === '' && selectedField.value.type !== FieldType.Checkbox) {
    // Empty string is valid as "clear value", so let it pass
  }

  submitting.value = true
  try {
    const tid = tableStore.activeTable?.id
    if (!tid) return

    const value = selectedField.value.type === FieldType.Checkbox
      ? (editValue.value === 'true' || editValue.value === '1')
      : selectedField.value.type === FieldType.Number || selectedField.value.type === FieldType.Currency
        ? (editValue.value === '' ? null : Number(editValue.value))
        : selectedField.value === FieldType.Rating || selectedField.value === FieldType.Progress
          ? (editValue.value === '' ? null : Number(editValue.value))
          : editValue.value

    const updates = props.recordIds.map((rid) => ({
      record_id: rid,
      cells: { [selectedField.value!.id]: value },
    }))

    const { batchUpdateMultiRecordCellsApi } = await import('#/api/smart-table')
    await batchUpdateMultiRecordCellsApi(tid, updates)

    // Sync local store
    for (const rid of props.recordIds) {
      tableStore.updateCellValue(rid, selectedField.value!.id, value as any)
    }

    ElMessage.success(t('table.batchEditSuccess', { count: props.recordIds.length }))
    emit('done', props.recordIds.length)
  } catch (e) {
    console.error('[SmartTable] Batch edit failed', e)
    ElMessage.error(t('common.deleteFailed'))
  } finally {
    submitting.value = false
  }
}

function handleFieldChange(field: FieldConfig | number | string | boolean | undefined) {
  selectedField.value = (field as FieldConfig) ?? null
  editValue.value = ''
}
</script>

<template>
  <Teleport to="body">
    <div v-if="visible" class="batch-edit-overlay" @click.self="handleClose">
      <div class="batch-edit-dialog">
        <div class="batch-edit-header">
          {{ t('table.batchEdit') }}
          <span class="batch-edit-count">{{ props.recordIds.length }} {{ t('table.rowCount', { count: props.recordIds.length }).split(' ')[1] }}</span>
        </div>

        <div class="batch-edit-body">
          <label class="batch-edit-label">{{ t('table.batchEditField') }}</label>
          <el-select
            :model-value="selectedField"
            :placeholder="t('table.batchEditField')"
            size="small"
            filterable
            teleported
            popper-class="batch-edit-popper"
            style="width: 100%; margin-bottom: 12px;"
            value-key="id"
            @change="handleFieldChange"
          >
            <el-option
              v-for="f in editableFields"
              :key="f.id"
              :label="f.name"
              :value="f"
            >
              <div class="flex items-center gap-2">
                <span class="text-xs opacity-60">{{ t('field.' + f.type) }}</span>
                <span>{{ f.name }}</span>
              </div>
            </el-option>
          </el-select>

          <label class="batch-edit-label">{{ t('table.batchEditValue') }}</label>
          <el-input
            v-if="selectedField?.type !== FieldType.Checkbox"
            v-model="editValue"
            size="small"
            :placeholder="t('table.batchEditValue')"
            :type="selectedField?.type === FieldType.RichText ? 'textarea' : 'text'"
            :rows="2"
            @keyup.enter.prevent="handleSubmit"
          />
          <el-select
            v-else
            :model-value="editValue"
            size="small"
            style="width: 100%"
            @change="(v: string | number | boolean) => editValue = String(v)"
          >
            <el-option label="true" :value="'true'" />
            <el-option label="false" :value="'false'" />
          </el-select>
        </div>

        <div class="batch-edit-footer">
          <el-button size="small" @click="handleClose">{{ t('common.cancel') }}</el-button>
          <el-button size="small" type="primary" :loading="submitting" @click="handleSubmit">
            {{ t('common.confirm') }}
          </el-button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
.batch-edit-overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
}
.batch-edit-dialog {
  background: var(--zq-bg-primary, #fff);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  width: 420px;
  max-width: 90vw;
  overflow: hidden;
}
.batch-edit-header {
  padding: 14px 18px;
  font-size: 14px;
  font-weight: 600;
  color: var(--zq-text-primary, #1a1a1a);
  border-bottom: 1px solid var(--zq-border-color-light, #e8e8e8);
  display: flex;
  align-items: center;
  gap: 8px;
}
.batch-edit-count {
  font-size: 11px;
  font-weight: 400;
  color: var(--zq-text-placeholder, #999);
  background: var(--zq-bg-secondary, #f5f5f5);
  padding: 1px 8px;
  border-radius: 10px;
}
.batch-edit-body {
  padding: 16px 18px;
}
.batch-edit-label {
  display: block;
  font-size: 12px;
  font-weight: 500;
  color: var(--zq-text-secondary, #666);
  margin-bottom: 6px;
}
.batch-edit-footer {
  padding: 12px 18px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  border-top: 1px solid var(--zq-border-color-light, #e8e8e8);
}
</style>

<style>
/* ElSelect popper is teleported to body, so we need a non-scoped style */
.batch-edit-popper {
  z-index: 10000 !important;
}
</style>
