<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';

import { CircleHelp, Plus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
  ElTooltip,
} from 'element-plus';

import {
  getTableColumnsApi,
  getTablesApi,
} from '#/api/core/database-manager';
import {
  FOREIGN_KEY_ACTIONS,
  inferForeignKeyLocalColumnFromName,
  normalizeConstraintType,
  parseForeignKeyFromDefinition,
  validateConstraints,
  type TableConstraintDefinition,
} from '#/utils/constraint-sql';

interface FieldDefinition {
  name: string;
}

interface TableOption {
  label: string;
  value: string;
}

interface Props {
  constraints: TableConstraintDefinition[];
  fields: FieldDefinition[];
  disabled?: boolean;
  dbName?: string;
  database?: string;
  schema?: string;
  currentTableName?: string;
  dbType?: string;
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
  dbName: '',
  database: '',
  schema: '',
  currentTableName: '',
  dbType: 'postgresql',
});
const emit = defineEmits<{
  'update:constraints': [constraints: TableConstraintDefinition[]];
}>();

const constraintTypes = [
  { label: $t('database-manager.primaryKey'), value: 'primary' },
  { label: $t('database-manager.foreignKeyLabel'), value: 'foreign' },
  { label: $t('database-manager.unique'), value: 'unique' },
  { label: $t('database-manager.checkLabel'), value: 'check' },
];

function buildForeignKeyActionOption(value: string) {
  if (!value) {
    return {
      label: $t('database-manager.fkActionDefaultLabel'),
      tip: $t('database-manager.fkActionDefaultTip'),
      value: '',
    };
  }

  const labelKeyMap: Record<string, string> = {
    'NO ACTION': 'fkActionNoActionLabel',
    RESTRICT: 'fkActionRestrictLabel',
    CASCADE: 'fkActionCascadeLabel',
    'SET NULL': 'fkActionSetNullLabel',
    'SET DEFAULT': 'fkActionSetDefaultLabel',
  };
  const tipKeyMap: Record<string, string> = {
    'NO ACTION': 'fkActionNoActionTip',
    RESTRICT: 'fkActionRestrictTip',
    CASCADE: 'fkActionCascadeTip',
    'SET NULL': 'fkActionSetNullTip',
    'SET DEFAULT': 'fkActionSetDefaultTip',
  };

  const labelKey = labelKeyMap[value];
  const tipKey = tipKeyMap[value];
  return {
    label: labelKey ? $t(`database-manager.${labelKey}`) : value,
    tip: tipKey ? $t(`database-manager.${tipKey}`) : '',
    value,
  };
}

const foreignKeyActionOptions = computed(() => [
  buildForeignKeyActionOption(''),
  ...FOREIGN_KEY_ACTIONS.map((action) => buildForeignKeyActionOption(action)),
]);

const supportsForeignKeyOnUpdate = computed(() => {
  const db = (props.dbType || 'postgresql').toLowerCase();
  return db !== 'sqlserver' && db !== 'oracle' && db !== 'mssql';
});

function getForeignKeyActionOptionsForRow(row: TableConstraintDefinition) {
  const options = [...foreignKeyActionOptions.value];
  for (const field of ['onDelete', 'onUpdate'] as const) {
    const value = row[field];
    if (value && !options.some((item) => item.value === value)) {
      options.push(buildForeignKeyActionOption(value));
    }
  }
  return options;
}

const localConstraints = computed({
  get: () => props.constraints,
  set: (value) => emit('update:constraints', value),
});

const tableOptions = ref<TableOption[]>([]);
const tableLoading = ref(false);
const referencedColumnOptions = ref<Record<string, string[]>>({});
const referencedColumnsLoading = ref<Record<string, boolean>>({});

async function loadTableOptions() {
  if (!props.dbName) {
    tableOptions.value = [];
    return;
  }

  tableLoading.value = true;
  try {
    const tables = await getTablesApi(
      props.dbName,
      props.database || undefined,
      props.schema || undefined,
    );
    tableOptions.value = tables
      .filter((table) => table.table_name !== props.currentTableName)
      .map((table) => ({
        label: table.schema_name
          ? `${table.schema_name}.${table.table_name}`
          : table.table_name,
        value: table.table_name,
      }));
  } catch (error) {
    console.error('Failed to load table options:', error);
    tableOptions.value = [];
  } finally {
    tableLoading.value = false;
  }
}

async function loadReferencedColumns(tableName: string) {
  if (!tableName || !props.dbName) {
    return;
  }

  if (referencedColumnOptions.value[tableName]) {
    return;
  }

  referencedColumnsLoading.value[tableName] = true;
  try {
    const columns = await getTableColumnsApi(
      props.dbName,
      tableName,
      props.database || undefined,
      props.schema || undefined,
    );
    referencedColumnOptions.value = {
      ...referencedColumnOptions.value,
      [tableName]: columns.map((column) => column.column_name),
    };
  } catch (error) {
    console.error('Failed to load referenced columns:', error);
    referencedColumnOptions.value = {
      ...referencedColumnOptions.value,
      [tableName]: [],
    };
  } finally {
    referencedColumnsLoading.value[tableName] = false;
  }
}

function preloadReferencedColumns() {
  const tableNames = new Set(
    props.constraints
      .filter((constraint) => isForeignKey(constraint.type))
      .map((constraint) => constraint.referencedTable?.trim())
      .filter(Boolean) as string[],
  );
  tableNames.forEach((tableName) => {
    loadReferencedColumns(tableName);
  });
}

function getReferencedColumnOptionsForRow(
  row: TableConstraintDefinition,
): string[] {
  const tableName = row.referencedTable;
  if (!tableName) {
    return [];
  }

  const loaded = referencedColumnOptions.value[tableName] || [];
  const merged = new Set(loaded);
  (row.referencedColumns || []).forEach((column) => merged.add(column));
  return [...merged];
}

function handleReferencedTableChange(row: TableConstraintDefinition) {
  row.referencedColumns = [];
  if (row.referencedTable) {
    loadReferencedColumns(row.referencedTable);
  }
}

function isForeignKey(type: string) {
  return normalizeConstraintType(type) === 'foreign';
}

function isCheckConstraint(type: string) {
  return normalizeConstraintType(type) === 'check';
}

function getTableOptionsForRow(row: TableConstraintDefinition): TableOption[] {
  const options = [...tableOptions.value];
  if (
    row.referencedTable &&
    !options.some((item) => item.value === row.referencedTable)
  ) {
    options.unshift({
      label: row.referencedTable,
      value: row.referencedTable,
    });
  }
  return options;
}

function enrichForeignKeyRow(row: TableConstraintDefinition) {
  if (!isForeignKey(row.type)) {
    return;
  }

  const fromDef = parseForeignKeyFromDefinition(row.definition);
  if (!row.columns?.length && fromDef.columns.length) {
    row.columns = fromDef.columns;
  }
  if (!row.referencedTable && fromDef.referencedTable) {
    row.referencedTable = fromDef.referencedTable;
  }
  if (!row.referencedColumns?.length && fromDef.referencedColumns.length) {
    row.referencedColumns = fromDef.referencedColumns;
  }
  if (!row.columns?.length) {
    const inferred = inferForeignKeyLocalColumnFromName(row.name);
    if (inferred && props.fields.some((field) => field.name === inferred)) {
      row.columns = [inferred];
    }
  }
}

function handleTypeChange(row: TableConstraintDefinition) {
  const type = normalizeConstraintType(row.type);
  if (type !== 'foreign') {
    row.referencedTable = '';
    row.referencedColumns = [];
    row.onDelete = '';
    row.onUpdate = '';
  } else {
    row.onDelete = row.onDelete || '';
    row.onUpdate = row.onUpdate || '';
    if (!tableOptions.value.length) {
      loadTableOptions();
    }
  }
  if (type !== 'check') {
    row.definition = '';
  }
  enrichForeignKeyRow(row);
}

function handleConstraintNameChange(row: TableConstraintDefinition) {
  enrichForeignKeyRow(row);
}

function addConstraint() {
  const newConstraint: TableConstraintDefinition = {
    name: '',
    type: 'check',
    definition: '',
    columns: [],
    referencedTable: '',
    referencedColumns: [],
    onDelete: '',
    onUpdate: '',
  };
  localConstraints.value = [...localConstraints.value, newConstraint];
}

function deleteConstraint(index: number) {
  localConstraints.value = localConstraints.value.filter((_, i) => i !== index);
  ElMessage.success($t('database-manager.constraintDeleted'));
}

function getErrorMessage(
  errorKey: NonNullable<
    ReturnType<typeof validateConstraints>['errorKey']
  >,
): string {
  switch (errorKey) {
    case 'constraintNameRequired':
      return $t('database-manager.constraintNameRequired');
    case 'constraintColumnsRequired':
      return $t('database-manager.constraintColumnsRequired');
    case 'constraintCheckDefinitionRequired':
      return $t('database-manager.constraintCheckDefinitionRequired');
    case 'constraintReferencedTableRequired':
      return $t('database-manager.constraintReferencedTableRequired');
    case 'constraintReferencedColumnsRequired':
      return $t('database-manager.constraintReferencedColumnsRequired');
    case 'constraintReferencedColumnsMismatch':
      return $t('database-manager.constraintReferencedColumnsMismatch');
    default:
      return $t('database-manager.constraintValidationFailed');
  }
}

function validateAll(showMessage = true): boolean {
  const result = validateConstraints(props.constraints);
  if (!result.valid && result.errorKey && showMessage) {
    ElMessage.warning(getErrorMessage(result.errorKey));
  }
  return result.valid;
}

defineExpose({
  validateAll,
});

watch(
  () => [props.dbName, props.database, props.schema, props.currentTableName],
  () => {
    loadTableOptions();
  },
);

watch(
  () => props.constraints,
  (constraints) => {
    constraints.forEach((constraint) => enrichForeignKeyRow(constraint));
    preloadReferencedColumns();
  },
  { deep: true, immediate: true },
);

onMounted(() => {
  loadTableOptions();
});
</script>

<template>
  <div class="constraint-editor">
    <div class="mb-3 flex items-center justify-between">
      <div class="text-sm font-semibold">
        {{ $t('database-manager.constraintList') }}
      </div>
      <ElButton
        type="primary"
        size="small"
        @click="addConstraint"
        :disabled="disabled"
      >
        <Plus :size="14" />
        <span class="ml-1">{{ $t('database-manager.addConstraint') }}</span>
      </ElButton>
    </div>

    <ElTable :data="localConstraints" border stripe max-height="400">
      <ElTableColumn
        :label="$t('database-manager.serialNumber')"
        width="60"
        align="center"
      >
        <template #default="{ $index }">
          {{ $index + 1 }}
        </template>
      </ElTableColumn>

      <ElTableColumn width="160">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.constraintName') }}</span>
            <ElTooltip
              :content="$t('database-manager.constraintNameTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElInput
            v-model="row.name"
            :placeholder="$t('database-manager.constraintName')"
            size="small"
            :disabled="disabled"
            @change="handleConstraintNameChange(row)"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn width="140">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.constraintType') }}</span>
            <ElTooltip
              :content="$t('database-manager.constraintTypeTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-model="row.type"
            :placeholder="$t('database-manager.constraintType')"
            size="small"
            :disabled="disabled"
            @change="handleTypeChange(row)"
          >
            <ElOption
              v-for="type in constraintTypes"
              :key="type.value"
              :label="type.label"
              :value="type.value"
            />
          </ElSelect>
        </template>
      </ElTableColumn>

      <ElTableColumn width="160">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.field') }}</span>
            <ElTooltip
              :content="$t('database-manager.constraintFieldTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-model="row.columns"
            multiple
            :placeholder="$t('database-manager.selectField')"
            size="small"
            style="width: 100%"
            :disabled="disabled"
          >
            <ElOption
              v-for="field in fields"
              :key="field.name"
              :label="field.name"
              :value="field.name"
            />
          </ElSelect>
        </template>
      </ElTableColumn>

      <ElTableColumn width="180">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.referencedTable') }}</span>
            <ElTooltip
              :content="$t('database-manager.referencedTableTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-if="isForeignKey(row.type)"
            v-model="row.referencedTable"
            filterable
            clearable
            :placeholder="$t('database-manager.selectReferencedTable')"
            size="small"
            style="width: 100%"
            :disabled="disabled || !dbName"
            :loading="tableLoading"
            @change="handleReferencedTableChange(row)"
          >
            <ElOption
              v-for="table in getTableOptionsForRow(row)"
              :key="table.value"
              :label="table.label"
              :value="table.value"
            />
          </ElSelect>
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn width="180">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.referencedColumns') }}</span>
            <ElTooltip
              :content="$t('database-manager.referencedColumnsTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-if="isForeignKey(row.type)"
            v-model="row.referencedColumns"
            multiple
            filterable
            :placeholder="$t('database-manager.referencedColumnsPlaceholder')"
            size="small"
            style="width: 100%"
            :disabled="disabled || !row.referencedTable"
            :loading="!!referencedColumnsLoading[row.referencedTable || '']"
          >
            <ElOption
              v-for="column in getReferencedColumnOptionsForRow(row)"
              :key="column"
              :label="column"
              :value="column"
            />
          </ElSelect>
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn width="130">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.onDelete') }}</span>
            <ElTooltip
              :content="$t('database-manager.onDeleteTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-if="isForeignKey(row.type)"
            v-model="row.onDelete"
            :placeholder="$t('database-manager.fkActionDefault')"
            size="small"
            style="width: 100%"
            :disabled="disabled"
            clearable
          >
            <ElOption
              v-for="action in getForeignKeyActionOptionsForRow(row)"
              :key="`delete-${action.value || 'default'}`"
              :label="action.label"
              :value="action.value"
            >
              <ElTooltip
                :content="action.tip"
                placement="left"
                :disabled="!action.tip"
              >
                <span>{{ action.label }}</span>
              </ElTooltip>
            </ElOption>
          </ElSelect>
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn v-if="supportsForeignKeyOnUpdate" width="130">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.onUpdate') }}</span>
            <ElTooltip
              :content="$t('database-manager.onUpdateTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElSelect
            v-if="isForeignKey(row.type)"
            v-model="row.onUpdate"
            :placeholder="$t('database-manager.fkActionDefault')"
            size="small"
            style="width: 100%"
            :disabled="disabled"
            clearable
          >
            <ElOption
              v-for="action in getForeignKeyActionOptionsForRow(row)"
              :key="`update-${action.value || 'default'}`"
              :label="action.label"
              :value="action.value"
            >
              <ElTooltip
                :content="action.tip"
                placement="left"
                :disabled="!action.tip"
              >
                <span>{{ action.label }}</span>
              </ElTooltip>
            </ElOption>
          </ElSelect>
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn min-width="160">
        <template #header>
          <div class="constraint-column-header">
            <span>{{ $t('database-manager.definition') }}</span>
            <ElTooltip
              :content="$t('database-manager.constraintDefinitionTip')"
              placement="top"
            >
              <CircleHelp class="constraint-column-header__icon" />
            </ElTooltip>
          </div>
        </template>
        <template #default="{ row }">
          <ElInput
            v-if="isCheckConstraint(row.type)"
            v-model="row.definition"
            :placeholder="$t('database-manager.constraintDefinition')"
            size="small"
            :disabled="disabled"
          />
          <span v-else class="text-xs text-gray-400">-</span>
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.operation')"
        width="80"
        fixed="right"
        align="center"
      >
        <template #default="{ $index }">
          <ElButton
            size="small"
            type="danger"
            :disabled="disabled"
            @click="deleteConstraint($index)"
          >
            <Trash :size="14" />
          </ElButton>
        </template>
      </ElTableColumn>
    </ElTable>

    <div
      v-if="localConstraints.length === 0"
      class="py-8 text-center text-gray-400"
    >
      {{ $t('database-manager.noConstraints') }}
    </div>
  </div>
</template>

<style scoped>
.constraint-column-header {
  display: inline-flex;
  gap: 4px;
  align-items: center;
}

.constraint-column-header__icon {
  width: 14px;
  height: 14px;
  color: var(--el-text-color-secondary);
  cursor: help;
  flex-shrink: 0;
}
</style>
