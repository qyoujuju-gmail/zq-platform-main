<script setup lang="ts">
import { computed, ref } from 'vue';

import { Eye, Plus, RotateCw, Save } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
} from 'element-plus';

import { ZqTabs, type ZqTabItem } from '@zq/ui';

import { executeDDLApi } from '#/api/core/database-manager';
import { ZqDialog } from '#/components/zq-dialog';
import { CodeEditor } from '#/components/zq-form/code-editor';
import { buildCreateTableCommentSql } from '#/utils/column-sql';
import { buildCreateTableConstraintSql } from '#/utils/constraint-sql';
import type { TableConstraintDefinition } from '#/utils/constraint-sql';
import { mapToDbType } from '#/utils/database-types';
import { buildCreateIndexSql } from '#/utils/index-sql';
import {
  normalizeFieldNameOnBlur,
  validateTableNameCode,
  type TableNameErrorKey,
} from '#/utils/field-name-validator';

import {
  quoteIdentifier,
  quoteTable,
} from '../utils/sql-identifier';

import ConstraintEditor from './constraint-editor.vue';
import FieldEditor from './field-editor.vue';
import IndexEditor from './index-editor.vue';

interface Props {
  visible: boolean;
  dbName: string;
  database: string;
  schema?: string;
  dbType: string;
}

interface Emits {
  (e: 'update:visible', value: boolean): void;
  (e: 'success', tableName: string): void;
}

const props = defineProps<Props>();
const emit = defineEmits<Emits>();

const dialogVisible = computed({
  get: () => props.visible,
  set: (value: boolean) => emit('update:visible', value),
});

// 字段定义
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
  autoIncrement?: boolean;
  comment?: string;
}

interface IndexDefinition {
  name: string;
  type: string;
  columns: string[];
  unique: boolean;
}

interface ConstraintDefinition extends TableConstraintDefinition {}

// 表单数据
const tableName = ref('');
const tableNameError = ref('');
const tableComment = ref('');
// 系统字段名称列表（不可修改和删除）
const systemFieldNames = [
  'id',
  'sys_create_datetime',
  'sys_update_datetime',
  'sys_creator_id',
  'sys_modifier_id',
  'sys_dept_id',
  'sort',
];

const fields = ref<FieldDefinition[]>([
  {
    name: 'id',
    type: 'varchar',
    length: 36,
    nullable: false,
    primaryKey: true,
    unique: false,
    autoIncrement: false,
    comment: '主键ID',
  },
  {
    name: 'sys_create_datetime',
    type: 'datetime',
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    comment: '创建时间',
  },
  {
    name: 'sys_update_datetime',
    type: 'datetime',
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    comment: '更新时间',
  },
  {
    name: 'sys_creator_id',
    type: 'varchar',
    length: 36,
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    comment: '创建人ID',
  },
  {
    name: 'sys_modifier_id',
    type: 'varchar',
    length: 36,
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    comment: '修改人ID',
  },
  {
    name: 'sys_dept_id',
    type: 'varchar',
    length: 36,
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    comment: '部门ID',
  },
  {
    name: 'sort',
    type: 'int',
    nullable: true,
    primaryKey: false,
    unique: false,
    autoIncrement: false,
    default: '0',
    comment: '排序',
  },
]);
const indexes = ref<IndexDefinition[]>([]);
const constraints = ref<ConstraintDefinition[]>([]);

// SQL预览
const sqlPreviewVisible = ref(false);
const generatedSQL = ref('');

// Loading状态
const loading = ref(false);
const fieldEditorRef = ref<InstanceType<typeof FieldEditor>>();
const indexEditorRef = ref<InstanceType<typeof IndexEditor>>();
const constraintEditorRef = ref<InstanceType<typeof ConstraintEditor>>();
const activeTab = ref('fields');

const tabItems = computed<ZqTabItem[]>(() => [
  { key: 'fields', label: $t('database-manager.fieldManagement') },
  { key: 'indexes', label: $t('database-manager.indexManagement') },
  { key: 'constraints', label: $t('database-manager.constraintManagement') },
]);

function getTableNameErrorMessage(errorKey: TableNameErrorKey): string {
  return $t(`database-manager.${errorKey}`);
}

function validateTableName(showMessage = false): boolean {
  const result = validateTableNameCode(tableName.value);
  if (!result.valid && result.errorKey) {
    tableNameError.value = getTableNameErrorMessage(result.errorKey);
    if (showMessage) {
      ElMessage.warning(tableNameError.value);
    }
    return false;
  }
  tableNameError.value = '';
  return true;
}

function handleTableNameInput() {
  tableNameError.value = '';
}

function handleTableNameBlur() {
  tableName.value = normalizeFieldNameOnBlur(tableName.value);
  validateTableName();
}

// 表单验证
const formValid = computed(() => {
  return (
    validateTableNameCode(tableName.value).valid && fields.value.length > 0
  );
});

// 生成CREATE TABLE SQL
function generateCreateTableSQL(): string {
  const sqlLines: string[] = [];
  const { dbType } = props;
  const rawDbType = (dbType || '').toLowerCase().trim();
  const normalizedDbType =
    rawDbType === 'mssql' ||
    rawDbType === 'sql server' ||
    rawDbType === 'azure_sql' ||
    rawDbType === 'azuresql' ||
    rawDbType === 'azure sql'
      ? 'sqlserver'
      : rawDbType === 'dm' || rawDbType === 'dm8'
        ? 'dameng'
        : rawDbType;

  const fullTableName = quoteTable(
    props.schema,
    tableName.value,
    normalizedDbType,
  );

  sqlLines.push(`CREATE TABLE ${fullTableName} (`);

  const fieldDefs: string[] = [];
  const primaryKeys: string[] = [];

  fields.value.forEach((field) => {
    const dbFieldType = mapToDbType(field.type, normalizedDbType);
    const quotedField = quoteIdentifier(field.name, normalizedDbType);
    let fieldDef = `  ${quotedField} ${dbFieldType}`;

    // 需要长度的类型
    const typesNeedLength = [
      'varchar',
      'char',
      'nvarchar',
      'nchar',
      'binary',
      'varbinary',
    ];
    // 需要精度的类型（PostgreSQL: double precision 和 real 不支持精度参数）
    const typesNeedPrecision = ['numeric', 'decimal'];
    // MySQL: float 支持精度参数
    const mysqlTypesNeedPrecision = ['float'];

    // 长度/精度（注意：某些类型如 TINYINT(1), NVARCHAR(MAX) 已经包含长度，不需要再添加）
    const lowerFieldType = field.type.toLowerCase();
    if (
      field.length > 0 &&
      field.length > 0 &&
      typesNeedLength.includes(lowerFieldType)
    ) {
      fieldDef += `(${field.length})`;
    } else if (field.precision && typesNeedPrecision.includes(lowerFieldType)) {
      fieldDef += `(${field.precision}${field.scale ? `,${field.scale}` : ''})`;
    } else if (
      field.precision &&
      normalizedDbType === 'mysql' &&
      mysqlTypesNeedPrecision.includes(lowerFieldType)
    ) {
      fieldDef += `(${field.precision}${field.scale ? `,${field.scale}` : ''})`;
    }

    // 自增（根据数据库类型）
    if (field.autoIncrement) {
      switch (normalizedDbType) {
        case 'mysql': {
          fieldDef += ' AUTO_INCREMENT';

          break;
        }
        case 'postgresql': {
          fieldDef = `  ${quotedField} SERIAL`;

          break;
        }
        case 'sqlserver': {
          fieldDef += ' IDENTITY(1,1)';

          break;
        }
        case 'oracle':
        case 'dameng': {
          fieldDef += ' GENERATED BY DEFAULT AS IDENTITY';

          break;
        }
      }
    }

    // NOT NULL
    if (!field.nullable) {
      fieldDef += ' NOT NULL';
    }

    // DEFAULT
    if (field.default) {
      fieldDef += ` DEFAULT ${field.default}`;
    }

    // UNIQUE
    if (field.unique && !field.primaryKey) {
      fieldDef += ' UNIQUE';
    }

    // 注释（MySQL支持）
    if (field.comment && normalizedDbType === 'mysql') {
      fieldDef += ` COMMENT '${field.comment}'`;
    }

    fieldDefs.push(fieldDef);

    // 收集主键
    if (field.primaryKey) {
      primaryKeys.push(quoteIdentifier(field.name, normalizedDbType));
    }
  });

  const constraintDefs = constraints.value
    .map((constraint) =>
      buildCreateTableConstraintSql(constraint, normalizedDbType, props.schema),
    )
    .filter(Boolean);

  // 添加字段定义
  sqlLines.push(
    ...fieldDefs.map((def, idx) =>
      idx < fieldDefs.length - 1 ||
      primaryKeys.length > 0 ||
      constraintDefs.length > 0
        ? `${def},`
        : def,
    ),
  );

  // 主键约束
  if (primaryKeys.length > 0) {
    const pkConstraint = `  PRIMARY KEY (${primaryKeys.join(', ')})`;
    sqlLines.push(
      constraintDefs.length > 0 ? `${pkConstraint},` : pkConstraint,
    );
  }

  // 其他约束
  constraintDefs.forEach((constraintDef, idx) => {
    sqlLines.push(
      idx < constraintDefs.length - 1 ? `${constraintDef},` : constraintDef,
    );
  });

  sqlLines.push(');');

  const commentStatements = buildCreateTableCommentSql(
    tableName.value,
    props.schema,
    normalizedDbType,
    tableComment.value,
    fields.value,
  );
  if (commentStatements.length > 0) {
    sqlLines.push('', ...commentStatements);
  }

  indexes.value.forEach((index) => {
    sqlLines.push('');
    sqlLines.push(
      buildCreateIndexSql(index, fullTableName, normalizedDbType, props.schema),
    );
  });

  return sqlLines.join('\n');
}

// 预览SQL
function handlePreviewSQL() {
  if (!validateTableName(true)) {
    return;
  }
  if (!formValid.value) {
    ElMessage.warning($t('database-manager.fillTableNameAndFields'));
    return;
  }
  if (!fieldEditorRef.value?.validateAll()) {
    return;
  }
  if (!constraintEditorRef.value?.validateAll()) {
    return;
  }

  generatedSQL.value = generateCreateTableSQL();
  sqlPreviewVisible.value = true;
}

// 重新生成SQL（预览对话框中手动编辑后可一键恢复）
function handleRegenerateSQL() {
  generatedSQL.value = generateCreateTableSQL();
}

// 执行预览中编辑后的SQL（以编辑结果为准，跳过表单校验）
async function handleExecuteFromPreview() {
  const sql = generatedSQL.value.trim();
  if (!sql) {
    ElMessage.warning($t('database-manager.noSQLGenerated'));
    return;
  }

  try {
    loading.value = true;

    // 执行编辑后的SQL
    const result = await executeDDLApi(props.dbName, {
      sql,
      database: props.database,
      schema_name: props.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.createTableSuccess'));
      sqlPreviewVisible.value = false;
      emit('update:visible', false);
      emit('success', tableName.value);
    } else {
      ElMessage.error(
        result.message || $t('database-manager.createTableFailed'),
      );
    }
  } catch (error: any) {
    console.error('创建表失败:', error);
    ElMessage.error(error.message || $t('database-manager.createTableFailed'));
  } finally {
    loading.value = false;
  }
}

// 创建表
async function handleCreate() {
  if (!validateTableName(true)) {
    return;
  }
  if (!formValid.value) {
    ElMessage.warning($t('database-manager.fillTableNameAndFields'));
    return;
  }
  if (!fieldEditorRef.value?.validateAll()) {
    return;
  }
  if (!constraintEditorRef.value?.validateAll()) {
    return;
  }

  try {
    loading.value = true;

    // 生成SQL
    const sql = generateCreateTableSQL();

    // 调用API执行DDL
    const result = await executeDDLApi(props.dbName, {
      sql,
      database: props.database,
      schema_name: props.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.createTableSuccess'));
      emit('update:visible', false);
      emit('success', tableName.value);
    } else {
      ElMessage.error(
        result.message || $t('database-manager.createTableFailed'),
      );
    }
  } catch (error: any) {
    console.error('创建表失败:', error);
    ElMessage.error(error.message || $t('database-manager.createTableFailed'));
  } finally {
    loading.value = false;
  }
}

// 重置表单
function resetForm() {
  activeTab.value = 'fields';
  tableName.value = '';
  tableNameError.value = '';
  tableComment.value = '';
  fields.value = [
    {
      name: 'id',
      type: 'varchar',
      length: 36,
      nullable: false,
      primaryKey: true,
      unique: false,
      autoIncrement: false,
      comment: '主键ID',
    },
    {
      name: 'sys_create_datetime',
      type: 'datetime',
      nullable: true,
      primaryKey: false,
      unique: false,
      autoIncrement: false,
      comment: '创建时间',
    },
    {
      name: 'sys_update_datetime',
      type: 'datetime',
      nullable: true,
      primaryKey: false,
      unique: false,
      autoIncrement: false,
      comment: '更新时间',
    },
    {
      name: 'sys_creator_id',
      type: 'varchar',
      length: 36,
      nullable: true,
      primaryKey: false,
      unique: false,
      autoIncrement: false,
      comment: '创建人ID',
    },
    {
      name: 'sys_modifier_id',
      type: 'varchar',
      length: 36,
      nullable: true,
      primaryKey: false,
      unique: false,
      autoIncrement: false,
      comment: '修改人ID',
    },
    {
      name: 'sys_dept_id',
      type: 'varchar',
      length: 36,
      nullable: true,
      primaryKey: false,
      unique: false,
      autoIncrement: false,
      comment: '部门ID',
    },
  ];
  indexes.value = [];
  constraints.value = [];
}

// 关闭对话框
function handleClose() {
  emit('update:visible', false);
  setTimeout(resetForm, 300);
}
</script>

<template>
  <ZqDialog
    v-model="dialogVisible"
    :title="$t('database-manager.createNewTable')"
    default-fullscreen
    :draggable="false"
    content-height="100%"
    :show-confirm-button="false"
    :show-cancel-button="false"
    :before-close="
      (done) => {
        handleClose();
        done();
      }
    "
  >
    <div class="create-table-modal-body flex h-full flex-col gap-4">
      <!-- 基本信息 -->
      <ElForm label-width="72px">
        <div class="table-meta-row flex flex-wrap items-start gap-x-4">
          <ElFormItem
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.database')"
            required
          >
            <ElInput :model-value="database" disabled />
          </ElFormItem>
          <ElFormItem
            v-if="schema"
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.schema')"
          >
            <ElInput :model-value="schema" disabled />
          </ElFormItem>
          <ElFormItem
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.tableName')"
            required
            :error="tableNameError"
          >
            <ElInput
              v-model="tableName"
              :placeholder="$t('database-manager.enterTableName')"
              clearable
              @input="handleTableNameInput"
              @blur="handleTableNameBlur"
            />
          </ElFormItem>
        </div>
        <ElFormItem :label="$t('database-manager.tableComment')">
          <ElInput
            v-model="tableComment"
            type="textarea"
            :rows="2"
            :placeholder="$t('database-manager.enterTableComment')"
          />
        </ElFormItem>
      </ElForm>

      <!-- 字段/索引/约束 -->
      <div class="border-border flex min-h-0 flex-1 flex-col rounded border p-3">
        <div class="mb-3 flex flex-shrink-0 items-center justify-between gap-3">
          <ZqTabs
            v-model="activeTab"
            :items="tabItems"
            width="fit-content"
            :item-width="120"
          />
          <ElButton
            v-if="activeTab === 'fields'"
            type="primary"
            size="small"
            @click="fieldEditorRef?.addField()"
          >
            <Plus :size="14" />
            <span class="ml-1">{{ $t('database-manager.addField') }}</span>
          </ElButton>
          <ElButton
            v-else-if="activeTab === 'indexes'"
            type="primary"
            size="small"
            @click="indexEditorRef?.addIndex()"
          >
            <Plus :size="14" />
            <span class="ml-1">{{ $t('database-manager.addIndex') }}</span>
          </ElButton>
          <ElButton
            v-else-if="activeTab === 'constraints'"
            type="primary"
            size="small"
            @click="constraintEditorRef?.addConstraint()"
          >
            <Plus :size="14" />
            <span class="ml-1">{{ $t('database-manager.addConstraint') }}</span>
          </ElButton>
        </div>
        <div class="table-modal-panel min-h-0 flex-1">
          <div v-show="activeTab === 'fields'" class="h-full">
            <FieldEditor
              ref="fieldEditorRef"
              v-model:fields="fields"
              :db-type="dbType"
              :system-fields="systemFieldNames"
              table-height="calc(100vh - 380px)"
            />
          </div>
          <div v-show="activeTab === 'indexes'" class="h-full">
            <IndexEditor
              ref="indexEditorRef"
              v-model:indexes="indexes"
              :fields="fields"
              :db-type="dbType"
            />
          </div>
          <div v-show="activeTab === 'constraints'" class="h-full">
            <ConstraintEditor
              ref="constraintEditorRef"
              v-model:constraints="constraints"
              :fields="fields"
              :db-name="dbName"
              :database="database"
              :schema="schema"
              :current-table-name="tableName"
              :db-type="dbType"
            />
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex w-full items-center justify-between">
        <div class="text-sm text-gray-500">
          {{ $t('database-manager.databaseType') }}: {{ dbType }}
        </div>
        <div class="flex gap-2">
          <ElButton @click="handleClose" :disabled="loading">
            {{ $t('database-manager.cancel') }}
          </ElButton>
          <ElButton @click="handlePreviewSQL" :disabled="loading">
            <Eye :size="14" />
            <span class="ml-1">{{ $t('database-manager.previewSQL') }}</span>
          </ElButton>
          <ElButton
            type="primary"
            @click="handleCreate"
            :disabled="!formValid || loading"
            :loading="loading"
          >
            <Save :size="14" />
            <span class="ml-1">{{ $t('database-manager.createTable') }}</span>
          </ElButton>
        </div>
      </div>
    </template>

    <!-- SQL预览对话框 -->
    <ZqDialog
      v-model="sqlPreviewVisible"
      :title="$t('database-manager.createTableSQLPreview')"
      width="800px"
      :show-confirm-button="false"
      :show-cancel-button="false"
    >
      <div class="sql-preview">
        <CodeEditor
          v-model="generatedSQL"
          language="sql"
          theme="auto"
          height="400px"
          min-height="300px"
          :line-numbers="true"
          :fold-gutter="false"
        />
      </div>
      <template #footer>
        <div class="flex w-full items-center justify-between">
          <span class="text-xs text-gray-500">{{
            $t('database-manager.sqlEditableHint')
          }}</span>
          <div class="flex gap-2">
            <ElButton @click="handleRegenerateSQL" :disabled="loading">
              <RotateCw :size="14" />
              <span class="ml-1">{{
                $t('database-manager.regenerateSql')
              }}</span>
            </ElButton>
            <ElButton @click="sqlPreviewVisible = false" :disabled="loading">
              {{ $t('database-manager.close') }}
            </ElButton>
            <ElButton
              type="primary"
              :loading="loading"
              @click="handleExecuteFromPreview"
            >
              {{ $t('database-manager.executeCreate') }}
            </ElButton>
          </div>
        </div>
      </template>
    </ZqDialog>
  </ZqDialog>
</template>

<style scoped>
.table-meta-row :deep(.table-meta-item) {
  margin-bottom: 18px;
}

.create-table-modal-body {
  min-height: 0;
}

.table-modal-panel {
  min-height: 0;
}

.sql-preview pre {
  font-family:
    Monaco, Menlo, 'Ubuntu Mono', Consolas, source-code-pro, monospace;
  line-height: 1.6;
}
</style>
