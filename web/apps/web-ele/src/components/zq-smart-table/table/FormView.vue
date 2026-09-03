<script setup lang="ts">
import { ref, computed, reactive, defineAsyncComponent } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType } from '#/types/zq-smart-table/field'
import type { CellValue } from '#/types/zq-smart-table/table'
import { ElMessage } from 'element-plus'
import { User, Warning } from '@element-plus/icons-vue'

const UserSelector = defineAsyncComponent(() => import('#/components/zq-form/user-selector/user-selector.vue'))
const DeptSelector = defineAsyncComponent(() => import('#/components/zq-form/dept-selector/dept-selector.vue'))
const RegionSelector = defineAsyncComponent(() => import('#/components/zq-form/region-selector/region-selector.vue'))
const RichTextEditor = defineAsyncComponent(() => import('#/components/zq-form/rich-text-editor/rich-text-editor.vue'))
const MoneyInput = defineAsyncComponent(() => import('#/components/zq-form/money-input/money-input.vue'))
const ImageSelector = defineAsyncComponent(() => import('#/components/zq-form/image-selector/image-selector.vue'))
const FileSelector = defineAsyncComponent(() => import('#/components/zq-form/file-selector/file-selector.vue'))

const { t } = useI18n()
const tableStore = useTableStore()

const REGION_LEVEL_MAP: Record<string, number> = { province: 1, city: 2, district: 3 }
function toRegionLevel(level?: string): number {
  return REGION_LEVEL_MAP[level ?? 'district'] ?? 3
}

const formValues = reactive<{ [fieldId: string]: CellValue }>({})
const submitted = ref(false)
const validationErrors = reactive<Record<string, string>>({})

const fields = computed(() => {
  const table = tableStore.activeTable
  if (!table) return []
  return table.fields.filter(
    (f) => f.type !== FieldType.CreatedTime && f.type !== FieldType.ModifiedTime
      && f.type !== FieldType.CreatedBy && f.type !== FieldType.ModifiedBy
      && f.type !== FieldType.AutoNumber && f.type !== FieldType.Formula
  )
})

function isValidEmail(str: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(str)
}

function isValidPhone(str: string): boolean {
  return /^[\d\s\-+()]{5,20}$/.test(str)
}

function isValidUrl(str: string): boolean {
  try { new URL(str); return true } catch { return false }
}

function validateField(fieldId: string): boolean {
  const field = fields.value.find(f => f.id === fieldId)
  if (!field) return true
  const val = formValues[fieldId]

  if (field.required) {
    const empty = val == null || val === '' || (Array.isArray(val) && val.length === 0)
    if (empty) {
      validationErrors[fieldId] = t('form.fieldRequired', { name: field.name })
      return false
    }
  }

  if (val && field.type === FieldType.Email && !isValidEmail(String(val))) {
    validationErrors[fieldId] = t('form.invalidEmail')
    return false
  }
  if (val && field.type === FieldType.Phone && !isValidPhone(String(val))) {
    validationErrors[fieldId] = t('form.invalidPhone')
    return false
  }
  if (val && field.type === FieldType.URL && !isValidUrl(String(val))) {
    validationErrors[fieldId] = t('form.invalidUrl')
    return false
  }

  delete validationErrors[fieldId]
  return true
}

function validateAll(): boolean {
  let valid = true
  for (const field of fields.value) {
    if (!validateField(field.id)) valid = false
  }
  return valid
}

function resetForm() {
  for (const key of Object.keys(formValues)) {
    delete formValues[key]
  }
  for (const key of Object.keys(validationErrors)) {
    delete validationErrors[key]
  }
  submitted.value = false
}

function handleSubmit() {
  if (!validateAll()) {
    ElMessage.warning(t('form.checkFormErrors'))
    return
  }
  const record = tableStore.addRecord()
  if (!record) return
  for (const [fieldId, value] of Object.entries(formValues)) {
    tableStore.updateCellValue(record.id, fieldId, value)
  }
  ElMessage.success(t('form.submitSuccess'))
  resetForm()
  submitted.value = true
  setTimeout(() => { submitted.value = false }, 2000)
}

function handleCheckboxChange(fieldId: string, val: boolean | string | number) {
  formValues[fieldId] = !!val
}

function handleRatingChange(fieldId: string, val: number) {
  formValues[fieldId] = val
}

function onFieldInput(fieldId: string) {
  if (validationErrors[fieldId]) {
    validateField(fieldId)
  }
}
</script>

<template>
  <div class="h-full overflow-auto flex justify-center py-8 px-4" style="background: var(--zq-bg-secondary);">
    <div class="w-full max-w-2xl">
      <!-- Form Header -->
      <div class="rounded-xl p-6 mb-6" style="background: var(--zq-brand-color);">
        <h1 class="text-xl font-bold text-white mb-1">{{ t('form.formTitle') }}</h1>
        <p class="text-sm text-white/70">{{ t('form.formDescription') }}</p>
      </div>

      <!-- Form Fields -->
      <div class="space-y-4">
        <div
          v-for="field in fields"
          :key="field.id"
          class="rounded-xl p-5"
          style="background: var(--zq-bg-cell); box-shadow: var(--zq-shadow);"
        >
          <label class="block text-sm font-medium mb-1" style="color: var(--zq-text-primary);">
            {{ field.name }}
            <span v-if="field.required" class="text-red-500 ml-0.5">*</span>
          </label>
          <p v-if="field.description" class="text-xs mb-2" style="color: var(--zq-text-secondary);">{{ field.description }}</p>

          <!-- Text -->
          <el-input
            v-if="field.type === FieldType.Text"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            @update:model-value="(v: string) => { formValues[field.id] = v; onFieldInput(field.id) }"
          />

          <!-- Email (with validation hint) -->
          <el-input
            v-else-if="field.type === FieldType.Email"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            type="email"
            @update:model-value="(v: string) => { formValues[field.id] = v; onFieldInput(field.id) }"
            @blur="() => validateField(field.id)"
          />

          <!-- Phone -->
          <el-input
            v-else-if="field.type === FieldType.Phone"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            type="tel"
            @update:model-value="(v: string) => { formValues[field.id] = v; onFieldInput(field.id) }"
            @blur="() => validateField(field.id)"
          />

          <!-- URL -->
          <el-input
            v-else-if="field.type === FieldType.URL"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            type="url"
            @update:model-value="(v: string) => { formValues[field.id] = v; onFieldInput(field.id) }"
            @blur="() => validateField(field.id)"
          />

          <!-- Number -->
          <el-input-number
            v-else-if="field.type === FieldType.Number"
            :model-value="Number(formValues[field.id] ?? 0)"
            :placeholder="field.name"
            controls-position="right"
            style="width: 100%;"
            @update:model-value="(v: number | undefined) => formValues[field.id] = v ?? 0"
          />

          <!-- Currency (MoneyInput) -->
          <MoneyInput
            v-else-if="field.type === FieldType.Currency"
            :model-value="formValues[field.id] as number | string | undefined"
            :currency-symbol="field.currencySymbol ?? '¥'"
            :precision="field.precision ?? 2"
            :placeholder="field.name"
            show-currency
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Single Select -->
          <el-select
            v-else-if="field.type === FieldType.SingleSelect"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            style="width: 100%;"
            clearable
            @change="(v: string) => formValues[field.id] = v"
          >
            <el-option
              v-for="opt in field.options"
              :key="opt.id"
              :label="opt.label"
              :value="opt.id"
            >
              <div class="flex items-center gap-2">
                <span class="w-2.5 h-2.5 rounded-full inline-block" :style="{ background: opt.color }" />
                {{ opt.label }}
              </div>
            </el-option>
          </el-select>

          <!-- Multi Select -->
          <el-select
            v-else-if="field.type === FieldType.MultiSelect"
            :model-value="(formValues[field.id] as string[]) ?? []"
            :placeholder="field.name"
            style="width: 100%;"
            multiple
            clearable
            @change="(v: string[]) => formValues[field.id] = v"
          >
            <el-option
              v-for="opt in field.options"
              :key="opt.id"
              :label="opt.label"
              :value="opt.id"
            />
          </el-select>

          <!-- Date -->
          <el-date-picker
            v-else-if="field.type === FieldType.Date"
            :model-value="formValues[field.id] ? String(formValues[field.id]) : ''"
            :type="field.includeTime ? 'datetime' : 'date'"
            :placeholder="field.name"
            :value-format="field.includeTime ? 'YYYY-MM-DD HH:mm' : 'YYYY-MM-DD'"
            style="width: 100%;"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Checkbox (rendered as switch) -->
          <el-switch
            v-else-if="field.type === FieldType.Checkbox"
            :model-value="!!formValues[field.id]"
            size="small"
            @change="(val: boolean | string | number) => handleCheckboxChange(field.id, val)"
          />

          <!-- Rating -->
          <el-rate
            v-else-if="field.type === FieldType.Rating"
            :model-value="Number(formValues[field.id] ?? 0)"
            :max="field.maxRating ?? 5"
            @update:model-value="(val: number) => handleRatingChange(field.id, val)"
          />

          <!-- Progress -->
          <el-slider
            v-else-if="field.type === FieldType.Progress"
            :model-value="Number(formValues[field.id] ?? 0)"
            :min="0"
            :max="100"
            @update:model-value="(v: any) => formValues[field.id] = Number(v)"
          />

          <!-- Person (text input with avatar) -->
          <el-input
            v-else-if="field.type === FieldType.Person"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            @update:model-value="(v: string) => formValues[field.id] = v"
          >
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>

          <!-- User (UserSelector) -->
          <UserSelector
            v-else-if="field.type === FieldType.User"
            :model-value="formValues[field.id] as string | string[] | undefined"
            :multiple="field.multiple"
            :placeholder="field.name"
            display-mode="select"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Department (DeptSelector) -->
          <DeptSelector
            v-else-if="field.type === FieldType.Department"
            :model-value="formValues[field.id] as string | string[] | undefined"
            :multiple="field.multiple"
            :placeholder="field.name"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Region (RegionSelector) -->
          <RegionSelector
            v-else-if="field.type === FieldType.Region"
            :model-value="formValues[field.id] as string[] | undefined"
            :level="toRegionLevel(field.regionLevel)"
            :placeholder="field.name"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Image (ImageSelector) -->
          <ImageSelector
            v-else-if="field.type === FieldType.Image"
            :model-value="formValues[field.id] as string | string[] | undefined"
            multiple
            :placeholder="field.name"
            source="smart-table"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- Attachment (FileSelector) -->
          <FileSelector
            v-else-if="field.type === FieldType.Attachment"
            :model-value="formValues[field.id] as string | string[] | undefined"
            multiple
            :placeholder="field.name"
            show-size
            show-icon
            source="smart-table"
            :show-server-files="true"
            @update:model-value="(v: any) => formValues[field.id] = v"
          />

          <!-- RichText (RichTextEditor) -->
          <RichTextEditor
            v-else-if="field.type === FieldType.RichText"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            min-height="120"
            max-height="300"
            @update:model-value="(v: string) => formValues[field.id] = v"
          />

          <!-- Location -->
          <el-input
            v-else-if="field.type === FieldType.Location"
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            @update:model-value="(v: string) => formValues[field.id] = v"
          >
            <template #prefix>📍</template>
          </el-input>

          <!-- Default -->
          <el-input
            v-else
            :model-value="String(formValues[field.id] ?? '')"
            :placeholder="field.name"
            @update:model-value="(v: string) => formValues[field.id] = v"
          />

          <!-- Validation error -->
          <div v-if="validationErrors[field.id]" class="flex items-center gap-1 mt-1 text-xs" style="color: var(--zq-danger-color, #f56c6c);">
            <el-icon :size="12"><Warning /></el-icon>
            {{ validationErrors[field.id] }}
          </div>
        </div>
      </div>

      <!-- Submit -->
      <div class="mt-6 flex gap-3">
        <el-button type="primary" size="large" @click="handleSubmit" style="min-width: 120px;">
          {{ t('form.submit') }}
        </el-button>
        <el-button size="large" @click="resetForm">{{ t('common.reset') }}</el-button>
      </div>
    </div>
  </div>
</template>
