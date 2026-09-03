<script setup lang="ts">
import { computed, ref } from 'vue';

import { Plus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import { getDataTypesByDbType } from '#/utils/database-types';
import {
  normalizeFieldNameOnBlur,
  validateFieldNameCode,
  type FieldNameErrorKey,
} from '#/utils/field-name-validator';

interface FieldDefinition {
  name: string;
  type: string;
  length?: number;
  precision?: number;
  scale?: number;
  nullable: boolean;
  default?: string;
  primaryKey: boolean;
  unique: boolean;
  comment?: string;
}

interface Props {
  fields: FieldDefinition[];
  disabled?: boolean;
  dbType?: string;
  systemFields?: string[];
  tableHeight?: number | string;
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
  dbType: 'postgresql',
  systemFields: () => [],
  tableHeight: 400,
});

const emit = defineEmits<{
  'update:fields': [fields: FieldDefinition[]];
}>();

const fieldErrors = ref<Record<number, string>>({});

function isSystemField(fieldName: string): boolean {
  return props.systemFields.includes(fieldName);
}

const dataTypes = computed(() => getDataTypesByDbType(props.dbType));

const localFields = computed({
  get: () => props.fields,
  set: (value) => emit('update:fields', value),
});

function triggerUpdate() {
  emit('update:fields', [...props.fields]);
}

function getErrorMessage(
  errorKey: FieldNameErrorKey,
  duplicateName?: string,
): string {
  switch (errorKey) {
    case 'fieldNameRequired':
      return $t('database-manager.fieldNameRequired');
    case 'fieldNameInvalidFormat':
      return $t('database-manager.fieldNameInvalidFormat');
    case 'fieldNameDuplicate':
      return $t('database-manager.fieldNameDuplicate', {
        name: duplicateName || '',
      });
    default:
      return $t('database-manager.fieldNameInvalidFormat');
  }
}

function clearFieldError(index: number) {
  if (!fieldErrors.value[index]) return;
  const next = { ...fieldErrors.value };
  delete next[index];
  fieldErrors.value = next;
}

function setFieldError(index: number, message: string) {
  fieldErrors.value = { ...fieldErrors.value, [index]: message };
}

function validateSingleField(field: FieldDefinition, index: number): boolean {
  const result = validateFieldNameCode(field.name);
  if (!result.valid && result.errorKey) {
    setFieldError(index, getErrorMessage(result.errorKey));
    return false;
  }

  const duplicateIndex = props.fields.findIndex(
    (item, itemIndex) =>
      itemIndex !== index && item.name.trim() === field.name.trim(),
  );
  if (duplicateIndex !== -1) {
    const msg = getErrorMessage('fieldNameDuplicate', field.name.trim());
    setFieldError(index, msg);
    setFieldError(duplicateIndex, msg);
    return false;
  }

  clearFieldError(index);
  revalidateDuplicatePeers(index);
  return true;
}

function handleFieldNameInput(index: number) {
  clearFieldError(index);
}

function revalidateDuplicatePeers(changedIndex: number) {
  props.fields.forEach((field, index) => {
    if (index === changedIndex || isSystemField(field.name)) return;

    const formatResult = validateFieldNameCode(field.name);
    if (!formatResult.valid) return;

    const hasDuplicate = props.fields.some(
      (item, itemIndex) =>
        itemIndex !== index && item.name.trim() === field.name.trim(),
    );
    if (!hasDuplicate) {
      clearFieldError(index);
    }
  });
}

function handleFieldNameChange(field: FieldDefinition, index: number) {
  if (isSystemField(field.name)) return;

  field.name = normalizeFieldNameOnBlur(field.name);
  validateSingleField(field, index);
  triggerUpdate();
}

function handleTypeChange(field: FieldDefinition) {
  if (field.type === 'numeric' || field.type === 'decimal') {
    if (field.precision == null) {
      field.precision = 10;
    }
    if (field.scale == null) {
      field.scale = 2;
    }
  }
  triggerUpdate();
}

function validateAll(): boolean {
  fieldErrors.value = {};

  props.fields.forEach((field, index) => {
    if (isSystemField(field.name)) return;

    const result = validateFieldNameCode(field.name);
    if (!result.valid && result.errorKey) {
      setFieldError(index, getErrorMessage(result.errorKey));
    }
  });

  const nameToIndices = new Map<string, number[]>();
  props.fields.forEach((field, index) => {
    if (isSystemField(field.name)) return;

    const name = field.name.trim();
    if (!name || !validateFieldNameCode(name).valid) return;

    const indices = nameToIndices.get(name) || [];
    indices.push(index);
    nameToIndices.set(name, indices);
  });

  for (const [name, indices] of nameToIndices) {
    if (indices.length > 1) {
      const msg = getErrorMessage('fieldNameDuplicate', name);
      indices.forEach((index) => setFieldError(index, msg));
    }
  }

  return Object.keys(fieldErrors.value).length === 0;
}

defineExpose({
  validateAll,
});

function addField() {
  const newField: FieldDefinition = {
    name: '',
    type: 'varchar',
    length: 255,
    nullable: true,
    primaryKey: false,
    unique: false,
    default: undefined,
    comment: '',
  };

  let lastSystemFieldIndex = -1;
  for (let i = 0; i < localFields.value.length; i++) {
    if (isSystemField(localFields.value[i]?.name || '')) {
      lastSystemFieldIndex = i;
    }
  }

  const insertIndex = lastSystemFieldIndex + 1;
  const newFields = [...localFields.value];
  newFields.splice(insertIndex, 0, newField);
  localFields.value = newFields;
}

function deleteField(index: number) {
  localFields.value = localFields.value.filter((_, i) => i !== index);

  const next: Record<number, string> = {};
  Object.entries(fieldErrors.value).forEach(([key, message]) => {
    const fieldIndex = Number(key);
    if (fieldIndex < index) {
      next[fieldIndex] = message;
    } else if (fieldIndex > index) {
      next[fieldIndex - 1] = message;
    }
  });
  fieldErrors.value = next;

  ElMessage.success($t('database-manager.fieldDeleted'));
}

function needsLength(type: string) {
  const typeInfo = dataTypes.value.find((t) => t.value === type);
  if (typeInfo?.hasPrecision) return false;
  return typeInfo?.hasLength || false;
}

function needsPrecision(type: string) {
  const typeInfo = dataTypes.value.find((t) => t.value === type);
  return typeInfo?.hasPrecision || false;
}
</script>

<template>
  <div class="field-editor">
    <div class="mb-3 flex items-center justify-between">
      <div class="text-sm font-semibold">
        {{ $t('database-manager.fieldList') }}
      </div>
      <ElButton
        type="primary"
        size="small"
        @click="addField"
        :disabled="disabled"
      >
        <Plus :size="14" />
        <span class="ml-1">{{ $t('database-manager.addField') }}</span>
      </ElButton>
    </div>

    <ElTable :data="localFields" border stripe :height="tableHeight">
      <ElTableColumn
        :label="$t('database-manager.serialNumber')"
        width="60"
        align="center"
      >
        <template #default="{ $index }">
          {{ $index + 1 }}
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.fieldName')" min-width="200">
        <template #default="{ row, $index }">
          <div class="field-name-cell">
            <ElInput
              v-model="row.name"
              :placeholder="$t('database-manager.fieldNamePlaceholder')"
              size="small"
              :disabled="isSystemField(row.name) || disabled"
              :class="{ 'field-name-invalid': !!fieldErrors[$index] }"
              @input="handleFieldNameInput($index)"
              @blur="() => handleFieldNameChange(row, $index)"
              @change="triggerUpdate"
            />
            <div v-if="fieldErrors[$index]" class="field-name-error">
              {{ fieldErrors[$index] }}
            </div>
          </div>
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.dataType')" width="150">
        <template #default="{ row }">
          <ElSelect
            v-model="row.type"
            :placeholder="$t('database-manager.type')"
            size="small"
            :disabled="isSystemField(row.name) || disabled"
            @change="() => handleTypeChange(row)"
          >
            <ElOption
              v-for="type in dataTypes"
              :key="type.value"
              :label="`${type.label} - ${type.desc}`"
              :value="type.value"
            >
              <div class="flex items-center justify-between">
                <span class="font-medium">{{ type.label }}</span>
                <span class="ml-2 text-xs text-gray-500">{{ type.desc }}</span>
              </div>
            </ElOption>
          </ElSelect>
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.lengthPrecision')"
        width="130"
      >
        <template #default="{ row }">
          <ElInputNumber
            v-if="needsLength(row.type)"
            v-model="row.length"
            :min="1"
            :max="65535"
            size="small"
            controls-position="right"
            style="width: 70px"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
          <ElInputNumber
            v-else-if="needsPrecision(row.type)"
            v-model="row.precision"
            :min="1"
            :max="65"
            size="small"
            style="width: 70px"
            controls-position="right"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.decimalPlaces')" width="100">
        <template #default="{ row }">
          <ElInputNumber
            v-if="needsPrecision(row.type)"
            v-model="row.scale"
            :min="0"
            :max="30"
            size="small"
            style="width: 70px"
            controls-position="right"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.nullable')"
        width="60"
        align="center"
      >
        <template #default="{ row }">
          <ElCheckbox
            v-model="row.nullable"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.defaultValue')" width="120">
        <template #default="{ row }">
          <ElInput
            v-model="row.default"
            :placeholder="$t('database-manager.defaultValuePlaceholder')"
            size="small"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.primaryKey')"
        width="60"
        align="center"
      >
        <template #default="{ row }">
          <ElCheckbox
            v-model="row.primaryKey"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.unique')"
        width="60"
        align="center"
      >
        <template #default="{ row }">
          <ElCheckbox
            v-model="row.unique"
            :disabled="isSystemField(row.name) || disabled"
            @change="triggerUpdate"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.comment')" min-width="150">
        <template #default="{ row }">
          <ElInput
            v-model="row.comment"
            :placeholder="$t('database-manager.fieldCommentPlaceholder')"
            size="small"
            :disabled="disabled"
            @change="triggerUpdate"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.operation')"
        width="140"
        fixed="right"
        align="center"
      >
        <template #default="{ row, $index }">
          <div class="flex justify-center gap-1">
            <ElButton
              size="small"
              type="danger"
              :disabled="isSystemField(row.name) || disabled"
              @click="deleteField($index)"
            >
              <Trash :size="14" />
            </ElButton>
          </div>
        </template>
      </ElTableColumn>
    </ElTable>

    <div v-if="localFields.length === 0" class="py-8 text-center text-gray-400">
      {{ $t('database-manager.noFields') }}
    </div>
  </div>
</template>

<style scoped>
.field-editor :deep(.el-input__inner),
.field-editor :deep(.el-input-number__inner) {
  text-align: left;
}

.field-name-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.field-name-error {
  font-size: 12px;
  line-height: 1.3;
  color: var(--el-color-danger);
  word-break: break-word;
}

.field-editor :deep(.field-name-invalid .el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--el-color-danger) inset;
}
</style>
