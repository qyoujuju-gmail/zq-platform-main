<script setup lang="ts">
import { reactive, computed, ref, watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType, FIELD_TYPE_LABELS, SELECT_COLORS, type FieldConfig, type SelectOption, type RollupAggregation } from '#/types/zq-smart-table/field'
import { Plus, Delete } from '@element-plus/icons-vue'
import { getFieldListApi } from '#/api/smart-table'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ 'update:visible': [val: boolean]; added: [] }>()

const { t } = useI18n()
const tableStore = useTableStore()

function uid(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
}

const form = reactive({
  name: '',
  type: FieldType.Text as FieldType,
  options: [] as SelectOption[],
  linkedTableId: '' as string,
  linkFieldId: '' as string,
  lookupFieldId: '' as string,
  rollupFieldId: '' as string,
  aggregation: 'COUNT' as RollupAggregation,
})

const allTables = computed(() =>
  tableStore.tables.map((t) => ({ id: t.id, name: t.name })),
)

const currentTableLinkFields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter((f) => f.type === FieldType.Link)
})

const selectedLinkField = computed(() =>
  currentTableLinkFields.value.find((f) => f.id === form.linkFieldId),
)

const linkedTableFields = ref<{ id: string; name: string; type: string }[]>([])

watch(
  () => selectedLinkField.value?.linkedTableId,
  async (ltId) => {
    if (!ltId) {
      linkedTableFields.value = []
      return
    }
    try {
      const fields = await getFieldListApi(ltId)
      linkedTableFields.value = fields
        .filter((f: any) => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
        .map((f: any) => ({ id: f.id, name: f.name, type: f.type }))
    } catch {
      linkedTableFields.value = []
    }
  },
  { immediate: true },
)

const AGGREGATION_OPTIONS: { value: RollupAggregation; labelKey: string }[] = [
  { value: 'COUNT', labelKey: 'link.aggCount' },
  { value: 'COUNTA', labelKey: 'link.aggCounta' },
  { value: 'SUM', labelKey: 'link.aggSum' },
  { value: 'AVG', labelKey: 'link.aggAvg' },
  { value: 'MIN', labelKey: 'link.aggMin' },
  { value: 'MAX', labelKey: 'link.aggMax' },
]

const fieldTypeOptions = Object.values(FieldType).map((type) => ({
  value: type,
  label: FIELD_TYPE_LABELS[type],
}))

function addOption() {
  form.options.push({
    id: uid(),
    label: '',
    color: SELECT_COLORS[form.options.length % SELECT_COLORS.length],
  })
}

function removeOption(index: number) {
  form.options.splice(index, 1)
}

function handleConfirm() {
  if (!form.name.trim()) return
  const field: FieldConfig = {
    id: uid(),
    name: form.name,
    type: form.type,
    width: 150,
    visible: true,
    required: false,
  }
  if (form.type === FieldType.SingleSelect || form.type === FieldType.MultiSelect) {
    field.options = [...form.options]
  }
  if (form.type === FieldType.Rating) {
    field.maxRating = 5
  }
  if (form.type === FieldType.Link) {
    field.linkedTableId = form.linkedTableId
  }
  if (form.type === FieldType.Lookup) {
    field.linkFieldId = form.linkFieldId
    field.lookupFieldId = form.lookupFieldId
  }
  if (form.type === FieldType.Rollup) {
    field.linkFieldId = form.linkFieldId
    field.rollupFieldId = form.rollupFieldId
    field.aggregation = form.aggregation
  }
  tableStore.addField(field)
  form.name = ''
  form.type = FieldType.Text
  form.options = []
  form.linkedTableId = ''
  form.linkFieldId = ''
  form.lookupFieldId = ''
  form.rollupFieldId = ''
  form.aggregation = 'COUNT'
  emit('update:visible', false)
  emit('added')
}

function handleClose() {
  emit('update:visible', false)
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="t('table.addField')"
    width="480px"
    @update:model-value="handleClose"
  >
    <el-form label-position="top">
      <el-form-item :label="t('table.fieldName')">
        <el-input v-model="form.name" :placeholder="t('table.fieldName')" />
      </el-form-item>

      <el-form-item :label="t('table.fieldType')">
        <el-select v-model="form.type" style="width: 100%;">
          <el-option
            v-for="ft in fieldTypeOptions"
            :key="ft.value"
            :label="t(ft.label)"
            :value="ft.value"
          />
        </el-select>
      </el-form-item>

      <el-form-item
        v-if="form.type === FieldType.SingleSelect || form.type === FieldType.MultiSelect"
        :label="t('table.fieldOptions')"
      >
        <div class="w-full">
          <div v-for="(opt, idx) in form.options" :key="opt.id" class="flex items-center gap-2 mb-2">
            <el-color-picker v-model="opt.color" size="small" />
            <el-input v-model="opt.label" size="small" style="flex: 1;" />
            <el-button size="small" text type="danger" @click="removeOption(idx)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
          <el-button size="small" text type="primary" @click="addOption">
            <el-icon class="mr-1"><Plus /></el-icon>
            {{ t('common.add') }}
          </el-button>
        </div>
      </el-form-item>
      <!-- Link: target table -->
      <el-form-item v-if="form.type === FieldType.Link" :label="t('link.targetTable')">
        <el-select v-model="form.linkedTableId" style="width: 100%;" :placeholder="t('link.selectTable')" filterable>
          <el-option v-for="tb in allTables" :key="tb.id" :label="tb.name" :value="tb.id" />
        </el-select>
      </el-form-item>

      <!-- Lookup: link field + lookup field -->
      <template v-if="form.type === FieldType.Lookup">
        <el-form-item :label="t('link.linkField')">
          <el-select v-model="form.linkFieldId" style="width: 100%;" :placeholder="t('link.selectLinkField')">
            <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.linkFieldId" :label="t('link.lookupField')">
          <el-select v-model="form.lookupFieldId" style="width: 100%;" :placeholder="t('link.selectField')">
            <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
          </el-select>
        </el-form-item>
      </template>

      <!-- Rollup: link field + rollup field + aggregation -->
      <template v-if="form.type === FieldType.Rollup">
        <el-form-item :label="t('link.linkField')">
          <el-select v-model="form.linkFieldId" style="width: 100%;" :placeholder="t('link.selectLinkField')">
            <el-option v-for="lf in currentTableLinkFields" :key="lf.id" :label="lf.name" :value="lf.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.linkFieldId" :label="t('link.rollupField')">
          <el-select v-model="form.rollupFieldId" style="width: 100%;" :placeholder="t('link.selectField')">
            <el-option v-for="f in linkedTableFields" :key="f.id" :label="f.name" :value="f.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.linkFieldId" :label="t('link.aggregation')">
          <el-select v-model="form.aggregation" style="width: 100%;">
            <el-option v-for="agg in AGGREGATION_OPTIONS" :key="agg.value" :label="t(agg.labelKey)" :value="agg.value" />
          </el-select>
        </el-form-item>
      </template>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">{{ t('common.cancel') }}</el-button>
      <el-button type="primary" @click="handleConfirm" :disabled="!form.name.trim()">{{ t('common.confirm') }}</el-button>
    </template>
  </el-dialog>
</template>
