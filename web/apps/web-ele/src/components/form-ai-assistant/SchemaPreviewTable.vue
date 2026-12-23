<script lang="ts" setup>
import type { AIFormTableConfig, AIFormTableField } from '#/api/online-dev/form-manager';

import { computed, reactive, ref, watch } from 'vue';

import { Plus } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElTag } from 'element-plus';

import FieldEditor from '#/views/_core/database-manager/modules/field-editor.vue';

const SYSTEM_FIELD_NAMES = [
  'id',
  'sys_create_datetime',
  'sys_update_datetime',
  'sys_creator_id',
  'sys_modifier_id',
  'sys_dept_id',
  'is_deleted',
  'sort',
] as const;

interface EditorField {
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

const props = defineProps<{
  dbType?: string;
  modelValue: AIFormTableConfig[];
}>();

const emit = defineEmits<{
  'update:modelValue': [value: AIFormTableConfig[]];
}>();

const tables = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const fieldEditorRefs = ref<Record<number, InstanceType<typeof FieldEditor>>>({});
const editorFieldsByTable = reactive<Record<string, EditorField[]>>({});

function setFieldEditorRef(tableIndex: number, el: unknown) {
  if (el) {
    fieldEditorRefs.value[tableIndex] = el as InstanceType<typeof FieldEditor>;
    return;
  }
  delete fieldEditorRefs.value[tableIndex];
}

function getTableKey(table: AIFormTableConfig) {
  return table.id || table.tableName;
}

function toEditorField(field: AIFormTableField): EditorField {
  const isId = field.name === 'id';
  return {
    name: field.name,
    type: field.type,
    length: field.maxLength,
    precision: field.precision,
    scale: field.scale,
    nullable: field.nullable,
    default: field.defaultValue ?? (field.name === 'sort' ? '0' : undefined),
    primaryKey: isId || field.isPrimaryKey === true,
    unique: field.uniqueCheck ?? false,
    comment: field.comment,
  };
}

function toAiField(field: EditorField): AIFormTableField {
  const isSystem = SYSTEM_FIELD_NAMES.includes(
    field.name as (typeof SYSTEM_FIELD_NAMES)[number],
  );
  return {
    name: field.name,
    type: field.type,
    comment: field.comment || '',
    nullable: field.nullable,
    isPrimaryKey: field.name === 'id' ? field.primaryKey : false,
    maxLength: field.length,
    precision: field.precision,
    scale: field.scale,
    uniqueCheck: isSystem ? false : field.unique,
    defaultValue: field.default,
  };
}

function serializeAiFields(fields: AIFormTableField[]) {
  return JSON.stringify(fields);
}

function serializeEditorFields(fields: EditorField[]) {
  return JSON.stringify(fields.map(toAiField));
}

function buildForeignKeyField(
  foreignKey: string,
  comment?: string,
): AIFormTableField {
  return {
    name: foreignKey,
    type: 'varchar',
    maxLength: 36,
    comment: comment || '',
    nullable: false,
    isPrimaryKey: false,
  };
}

function ensureForeignKeyInFields(table: AIFormTableConfig): AIFormTableField[] {
  const fields = [...table.fields];
  if (table.type !== 'sub' || !table.foreignKey) {
    return fields;
  }
  if (fields.some((field) => field.name === table.foreignKey)) {
    return fields;
  }

  const fkField = buildForeignKeyField(
    table.foreignKey,
    $t('form-manager.dataSource.foreignKeyField'),
  );
  const idIndex = fields.findIndex((field) => field.name === 'id');
  const insertAt = idIndex >= 0 ? idIndex + 1 : 0;
  fields.splice(insertAt, 0, fkField);
  return fields;
}

function syncEditorFieldsFromTables(value: AIFormTableConfig[]) {
  const activeKeys = new Set<string>();

  value.forEach((table) => {
    const key = getTableKey(table);
    activeKeys.add(key);
    const nextFields = ensureForeignKeyInFields(table).map(toEditorField);
    const currentFields = editorFieldsByTable[key];

    if (
      !currentFields ||
      serializeEditorFields(currentFields) !== serializeAiFields(table.fields)
    ) {
      editorFieldsByTable[key] = nextFields;
    }
  });

  Object.keys(editorFieldsByTable).forEach((key) => {
    if (!activeKeys.has(key)) {
      delete editorFieldsByTable[key];
    }
  });
}

watch(
  () => props.modelValue,
  (value) => syncEditorFieldsFromTables(value),
  { deep: true, immediate: true },
);

function getProtectedFieldNames(table: AIFormTableConfig): string[] {
  const names: string[] = [...SYSTEM_FIELD_NAMES];
  if (table.foreignKey) {
    names.push(table.foreignKey);
  }
  return names;
}

function updateTable(index: number, patch: Partial<AIFormTableConfig>) {
  const next = [...tables.value];
  const table = { ...next[index]!, ...patch };
  next[index] = table;

  if (table.type === 'main' && patch.tableName) {
    const newForeignKey = `${patch.tableName}_id`;
    for (let subIndex = 0; subIndex < next.length; subIndex += 1) {
      const subTable = next[subIndex];
      if (!subTable || subTable.type !== 'sub') {
        continue;
      }
      const oldForeignKey = subTable.foreignKey;
      const updatedSub: AIFormTableConfig = {
        ...subTable,
        foreignKey: newForeignKey,
        fields: subTable.fields.map((field) =>
          field.name === oldForeignKey
            ? { ...field, name: newForeignKey }
            : field,
        ),
      };
      next[subIndex] = {
        ...updatedSub,
        fields: ensureForeignKeyInFields(updatedSub),
      };
    }
  }

  tables.value = next;
}

function handleEditorFieldsUpdate(
  table: AIFormTableConfig,
  tableIndex: number,
  editorFields: EditorField[],
) {
  const key = getTableKey(table);
  editorFieldsByTable[key] = editorFields;
  updateTable(tableIndex, {
    fields: editorFields.map(toAiField),
  });
}

function addField(tableIndex: number) {
  fieldEditorRefs.value[tableIndex]?.addField();
}

function resolveDbType(table: AIFormTableConfig) {
  return table.meta?.dbType || props.dbType || 'postgresql';
}

function tableEditorHeight(table: AIFormTableConfig) {
  const rowHeight = 48;
  const headerHeight = 42;
  const minHeight = 280;
  const maxHeight = 560;
  const calculated = table.fields.length * rowHeight + headerHeight;
  return Math.min(maxHeight, Math.max(minHeight, calculated));
}
</script>

<template>
  <div class="space-y-4">
    <div
      v-for="(table, tableIndex) in tables"
      :key="table.id || table.tableName"
      class="border-border rounded-lg border p-4"
    >
      <div class="mb-3 flex items-center gap-2">
        <ElTag
          :type="table.type === 'main' ? 'primary' : 'success'"
          size="small"
          class="shrink-0"
        >
          {{
            table.type === 'main'
              ? $t('form-manager.dataSource.mainTable')
              : $t('form-manager.dataSource.subTable')
          }}
        </ElTag>
        <div class="grid min-w-0 flex-1 grid-cols-2 gap-2">
          <ElInput
            :model-value="table.tableName"
            size="small"
            :placeholder="$t('form-manager.dataSource.tableName')"
            @update:model-value="(v) => updateTable(tableIndex, { tableName: String(v) })"
          />
          <ElInput
            :model-value="table.alias"
            size="small"
            :placeholder="$t('form-manager.dataSource.alias')"
            @update:model-value="(v) => updateTable(tableIndex, { alias: String(v) })"
          />
        </div>
        <ElButton size="small" :icon="Plus" @click="addField(tableIndex)">
          {{ $t('database-manager.addField') }}
        </ElButton>
      </div>

      <FieldEditor
        :ref="(el) => setFieldEditorRef(tableIndex, el)"
        :fields="editorFieldsByTable[getTableKey(table)] || []"
        :db-type="resolveDbType(table)"
        :system-fields="getProtectedFieldNames(table)"
        :table-height="tableEditorHeight(table)"
        :show-primary-key="true"
        @update:fields="(fields) => handleEditorFieldsUpdate(table, tableIndex, fields)"
      />
    </div>
  </div>
</template>
