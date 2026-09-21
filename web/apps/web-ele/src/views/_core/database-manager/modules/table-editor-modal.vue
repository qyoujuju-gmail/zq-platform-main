<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { Eye, RotateCw, Save } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
} from 'element-plus';

import { CodeEditor } from '#/components/zq-form/code-editor';
import { ZqTabs } from '#/components/zq-tabs';
import type { ZqTabItem } from '#/components/zq-tabs';

import {
  executeDDLApi,
  getTableStructureApi,
} from '#/api/core/database-manager';
import {
  buildFieldAlterSql,
  buildTableCommentAlterSql,
  detectColumnRenames,
  extractDroppedColumns,
  renameColumnsInList,
  renameColumnsInText,
  type ColumnFieldDefinition,
} from '#/utils/column-sql';
import {
  buildConstraintAlterSql,
  mapConstraintFromApi,
  type TableConstraintDefinition,
} from '#/utils/constraint-sql';
import { mapDbColumnToField } from '#/utils/database-types';
import { buildIndexAlterSql, mapIndexFromApi } from '#/utils/index-sql';

import ConstraintEditor from './constraint-editor.vue';
import FieldEditor from './field-editor.vue';
import IndexEditor from './index-editor.vue';
import { quoteIdentifier, quoteTable } from '../utils/sql-identifier';

interface Props {
  visible: boolean;
  dbName: string;
  database: string;
  schema?: string;
  tableName: string;
  dbType: string;
}

interface Emits {
  (e: 'update:visible', value: boolean): void;
  (e: 'success'): void;
}

const props = defineProps<Props>();
const emit = defineEmits<Emits>();

// 字段定义
interface FieldDefinition extends ColumnFieldDefinition {}

interface IndexDefinition {
  name: string;
  type: string;
  columns: string[];
  unique: boolean;
}

interface ConstraintDefinition extends TableConstraintDefinition {}

// 数据权限所需的系统字段
const systemFieldNames = [
  'id',
  'sys_create_datetime',
  'sys_update_datetime',
  'sys_creator_id',
  'sys_modifier_id',
  'sys_dept_id',
];

// 表编辑数据
const loading = ref(false);
const saving = ref(false);
const editTableName = ref('');
const tableComment = ref('');
const fields = ref<FieldDefinition[]>([]);
const indexes = ref<IndexDefinition[]>([]);
const constraints = ref<ConstraintDefinition[]>([]);
const originalData = ref<any>(null);

// 是否有修改
const hasChanges = computed(() => {
  if (!originalData.value) return false;
  return (
    editTableName.value !== originalData.value.tableName ||
    tableComment.value !== originalData.value.tableComment ||
    JSON.stringify(fields.value) !==
      JSON.stringify(originalData.value.fields) ||
    JSON.stringify(indexes.value) !==
      JSON.stringify(originalData.value.indexes) ||
    JSON.stringify(constraints.value) !==
      JSON.stringify(originalData.value.constraints)
  );
});

// SQL预览
const sqlPreviewVisible = ref(false);
const generatedSQL = ref('');
const fieldEditorRef = ref<InstanceType<typeof FieldEditor>>();
const constraintEditorRef = ref<InstanceType<typeof ConstraintEditor>>();
const activeTab = ref('fields');

const tabItems = computed<ZqTabItem[]>(() => [
  { key: 'fields', label: $t('database-manager.fieldManagement') },
  { key: 'indexes', label: $t('database-manager.indexManagement') },
  { key: 'constraints', label: $t('database-manager.constraintManagement') },
]);

async function loadTableStructure() {
  if (!props.dbName || !props.tableName) {
    return;
  }

  loading.value = true;
  try {
    const data = await getTableStructureApi(
      props.dbName,
      props.tableName,
      props.database,
      props.schema,
    );

    // 转换为编辑格式
    editTableName.value = data.table_info.table_name;
    tableComment.value = data.table_info.description || '';

    fields.value = data.columns.map((col) =>
      mapDbColumnToField(col, props.dbType),
    );

    // 转换索引
    indexes.value = data.indexes.map((idx) =>
      mapIndexFromApi(idx, props.dbType),
    );

    // 转换约束
    constraints.value = data.constraints.map((con) => mapConstraintFromApi(con));

    // 保存原始数据用于比较
    originalData.value = {
      tableName: editTableName.value,
      tableComment: tableComment.value,
      fields: JSON.parse(JSON.stringify(fields.value)),
      indexes: JSON.parse(JSON.stringify(indexes.value)),
      constraints: JSON.parse(JSON.stringify(constraints.value)),
    };
  } catch (error) {
    console.error('Failed to load table structure:', error);
    ElMessage.error($t('database-manager.loadTableStructureFailed'));
  } finally {
    loading.value = false;
  }
}

// 重置
function handleReset() {
  if (originalData.value) {
    editTableName.value = originalData.value.tableName;
    tableComment.value = originalData.value.tableComment;
    fields.value = JSON.parse(JSON.stringify(originalData.value.fields));
    indexes.value = JSON.parse(JSON.stringify(originalData.value.indexes));
    constraints.value = JSON.parse(
      JSON.stringify(originalData.value.constraints),
    );
  }
}

// 生成ALTER TABLE SQL
function generateSQL(): string {
  if (!originalData.value) return '';

  const sqlStatements: string[] = [];
  const dbType = props.dbType?.toLowerCase() || 'postgresql';
  const tableRef = (name: string) => quoteTable(props.schema, name, dbType);
  const colRef = (name: string) => quoteIdentifier(name, dbType);

  // 列改名后，索引/约束里存的列名会变成陈旧引用（它们是各自由 API 读来的独立字符串，
  // 不跟 fields 联动）。**两侧都要**按改名映射重写：
  //   - 只改「当前」侧 → diff 会误判成「索引定义变了」，白白重建一遍索引
  //   - 两侧都改 → diff 正确认定「相对于改名后的库，索引没变」，不产生多余 DDL
  const columnRenames = detectColumnRenames(
    originalData.value.fields,
    fields.value,
  );
  const applyRenamesToIndexes = (list: IndexDefinition[]) =>
    columnRenames.length
      ? list.map((idx) => ({
          ...idx,
          columns: renameColumnsInList(idx.columns, columnRenames) ?? [],
        }))
      : list;
  const applyRenamesToConstraints = (list: ConstraintDefinition[]) =>
    columnRenames.length
      ? list.map((cst) => ({
          ...cst,
          columns: renameColumnsInList(cst.columns, columnRenames),
          referencedColumns: renameColumnsInList(
            cst.referencedColumns,
            columnRenames,
          ),
          definition: renameColumnsInText(cst.definition, columnRenames),
        }))
      : list;

  // 检查表名是否变化
  if (editTableName.value !== originalData.value.tableName) {
    switch (dbType) {
      case 'mysql': {
        sqlStatements.push(
          `RENAME TABLE ${tableRef(originalData.value.tableName)} TO ${tableRef(editTableName.value)};`,
        );

        break;
      }
      case 'postgresql':
      case 'oracle': {
        sqlStatements.push(
          `ALTER TABLE ${tableRef(originalData.value.tableName)} RENAME TO ${colRef(editTableName.value)};`,
        );

        break;
      }
      case 'sqlserver': {
        sqlStatements.push(
          `EXEC sp_rename '${props.schema ? `${props.schema}.` : ''}${originalData.value.tableName}', '${editTableName.value}';`,
        );

        break;
      }
      // No default
    }
  }

  // 检查注释是否变化
  if (tableComment.value !== originalData.value.tableComment) {
    const commentSql = buildTableCommentAlterSql(
      tableRef(editTableName.value),
      editTableName.value,
      tableComment.value,
      dbType,
      props.schema,
      Boolean(originalData.value.tableComment),
    );
    if (commentSql) {
      sqlStatements.push(commentSql);
    }
  }

  sqlStatements.push(
    ...buildFieldAlterSql(
      originalData.value.fields as FieldDefinition[],
      fields.value,
      tableRef(editTableName.value),
      editTableName.value,
      dbType,
      props.schema,
    ),
  );

  sqlStatements.push(
    ...buildIndexAlterSql(
      applyRenamesToIndexes(originalData.value.indexes as IndexDefinition[]),
      applyRenamesToIndexes(indexes.value),
      tableRef(editTableName.value),
      dbType,
      props.schema,
    ),
  );

  sqlStatements.push(
    ...buildConstraintAlterSql(
      applyRenamesToConstraints(
        originalData.value.constraints as ConstraintDefinition[],
      ),
      applyRenamesToConstraints(constraints.value),
      tableRef(editTableName.value),
      dbType,
      props.schema,
    ),
  );

  return sqlStatements.join('\n\n');
}

/**
 * 执行 DDL 前，若本次会 DROP COLUMN，就把要删的列名逐条列出让人确认。
 * 刻意从**生成的 SQL 文本**里反推、不依赖改名判断 —— 这是独立于改名逻辑的一道兜底，
 * 能挡住手动删列、以及改名识别万一漏掉的场景。
 */
async function confirmIfDroppingColumns(sql: string): Promise<boolean> {
  const dropped = extractDroppedColumns([sql]);
  if (!dropped.length) return true;

  try {
    await ElMessageBox.confirm(
      $t('database-manager.confirmDropColumns', {
        columns: dropped.map((name) => `「${name}」`).join('、'),
      }),
      $t('database-manager.confirmDropColumnsTitle'),
      {
        confirmButtonText: $t('database-manager.confirmDropColumnsConfirm'),
        cancelButtonText: $t('database-manager.cancel'),
        type: 'warning',
      },
    );
    return true;
  } catch {
    return false;
  }
}

// 预览SQL
function handlePreviewSQL() {
  if (!fieldEditorRef.value?.validateAll()) {
    return;
  }
  if (!constraintEditorRef.value?.validateAll()) {
    return;
  }

  generatedSQL.value = generateSQL();
  if (!generatedSQL.value) {
    ElMessage.info($t('database-manager.noChangesDetected'));
    return;
  }
  sqlPreviewVisible.value = true;
}

// 保存
async function handleSave() {
  if (!hasChanges.value) {
    ElMessage.info($t('database-manager.noChangesDetected'));
    return;
  }

  if (!fieldEditorRef.value?.validateAll()) {
    return;
  }
  if (!constraintEditorRef.value?.validateAll()) {
    return;
  }

  try {
    await ElMessageBox.confirm(
      $t('database-manager.confirmSave'),
      $t('database-manager.confirmSaveTitle'),
      {
        confirmButtonText: $t('database-manager.confirm'),
        cancelButtonText: $t('database-manager.cancel'),
        type: 'warning',
      },
    );

    saving.value = true;

    // 生成SQL
    const sql = generateSQL();
    if (!sql) {
      ElMessage.warning($t('database-manager.noSQLGenerated'));
      return;
    }

    if (!(await confirmIfDroppingColumns(sql))) {
      return;
    }

    // 执行DDL
    const result = await executeDDLApi(props.dbName, {
      sql,
      database: props.database,
      schema_name: props.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.saveSuccess'));
      sqlPreviewVisible.value = false;
      emit('success');
      // 重新加载表结构
      await loadTableStructure();
    } else {
      ElMessage.error(result.message || $t('database-manager.saveFailed'));
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('保存失败:', error);
      ElMessage.error(error.message || $t('database-manager.saveFailed'));
    }
  } finally {
    saving.value = false;
  }
}

// 重新生成SQL（预览对话框中手动编辑后可一键恢复）
function handleRegenerateSQL() {
  generatedSQL.value = generateSQL();
}

// 执行预览中编辑后的SQL（以编辑结果为准）
async function handleExecuteFromPreview() {
  const sql = generatedSQL.value.trim();
  if (!sql) {
    ElMessage.warning($t('database-manager.noSQLGenerated'));
    return;
  }

  if (!(await confirmIfDroppingColumns(sql))) {
    return;
  }

  try {
    saving.value = true;

    // 执行编辑后的SQL
    const result = await executeDDLApi(props.dbName, {
      sql,
      database: props.database,
      schema_name: props.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.saveSuccess'));
      sqlPreviewVisible.value = false;
      emit('success');
      // 重新加载表结构
      await loadTableStructure();
    } else {
      ElMessage.error(result.message || $t('database-manager.saveFailed'));
    }
  } catch (error: any) {
    console.error('保存失败:', error);
    ElMessage.error(error.message || $t('database-manager.saveFailed'));
  } finally {
    saving.value = false;
  }
}

// 关闭对话框
function handleClose() {
  if (hasChanges.value) {
    ElMessageBox.confirm(
      $t('database-manager.confirmClose'),
      $t('database-manager.confirmCloseTitle'),
      {
        confirmButtonText: $t('database-manager.confirm'),
        cancelButtonText: $t('database-manager.cancel'),
        type: 'warning',
      },
    )
      .then(() => {
        emit('update:visible', false);
      })
      .catch(() => {});
  } else {
    emit('update:visible', false);
  }
}

// 监听弹窗打开及目标表变化
watch(
  () =>
    [
      props.visible,
      props.dbName,
      props.tableName,
      props.database,
      props.schema,
    ] as const,
  ([visible]) => {
    if (visible) {
      activeTab.value = 'fields';
      loadTableStructure();
      return;
    }
    fields.value = [];
    indexes.value = [];
    constraints.value = [];
    originalData.value = null;
    editTableName.value = '';
    tableComment.value = '';
  },
);
</script>

<template>
  <ElDialog
    :model-value="visible"
    :title="$t('database-manager.designTable', { tableName })"
    fullscreen
    :before-close="handleClose"
    @update:model-value="emit('update:visible', $event)"
  >
    <div
      v-loading="loading"
      class="table-editor-modal-body flex flex-col gap-4 pr-3"
    >
      <!-- 基本信息 -->
      <ElForm label-width="72px">
        <div class="table-meta-row flex flex-wrap items-start gap-x-4">
          <ElFormItem
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.databaseLabel')"
          >
            <ElInput :model-value="database" disabled />
          </ElFormItem>
          <ElFormItem
            v-if="schema"
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.schemaLabel')"
          >
            <ElInput :model-value="schema" disabled />
          </ElFormItem>
          <ElFormItem
            class="table-meta-item min-w-[200px] flex-1"
            :label="$t('database-manager.tableNameLabel')"
          >
            <ElInput
              v-model="editTableName"
              :placeholder="$t('database-manager.tableNamePlaceholder')"
              :disabled="loading"
            />
          </ElFormItem>
        </div>
        <ElFormItem :label="$t('database-manager.commentLabel')">
          <ElInput
            v-model="tableComment"
            type="textarea"
            :rows="2"
            :placeholder="$t('database-manager.tableCommentPlaceholder')"
            :disabled="loading"
          />
        </ElFormItem>
      </ElForm>

      <!-- 字段/索引/约束 -->
      <div class="border-border flex min-h-0 flex-1 flex-col rounded border p-3">
        <ZqTabs v-model="activeTab" :items="tabItems" class="mb-3 flex-shrink-0" />
        <div class="table-modal-panel min-h-0 flex-1">
          <div v-show="activeTab === 'fields'" class="h-full">
            <FieldEditor
              ref="fieldEditorRef"
              v-model:fields="fields"
              :disabled="loading"
              :db-type="dbType"
              :system-fields="systemFieldNames"
              table-height="calc(100vh - 380px)"
            />
          </div>
          <div v-show="activeTab === 'indexes'" class="h-full">
            <IndexEditor
              v-model:indexes="indexes"
              :fields="fields"
              :disabled="loading"
              :db-type="dbType"
            />
          </div>
          <div v-show="activeTab === 'constraints'" class="h-full">
            <ConstraintEditor
              ref="constraintEditorRef"
              v-model:constraints="constraints"
              :fields="fields"
              :disabled="loading"
              :db-name="dbName"
              :database="database"
              :schema="schema"
              :current-table-name="editTableName"
              :db-type="dbType"
            />
          </div>
        </div>
      </div>
    </div>
    <template #footer>
      <div class="flex w-full items-center justify-between">
        <div class="text-muted-foreground text-sm">
          <span v-if="hasChanges" class="text-orange-500"
            >● {{ $t('database-manager.unsavedChanges') }}</span
          >
          <span v-else class="text-green-500"
            >● {{ $t('database-manager.noChanges') }}</span
          >
        </div>
        <div class="flex gap-2">
          <ElButton @click="handleClose" :disabled="saving">
            {{ $t('database-manager.cancel') }}
          </ElButton>
          <ElButton @click="handleReset" :disabled="!hasChanges || saving">
            <RotateCw :size="14" />
            <span class="ml-1">{{ $t('database-manager.reset') }}</span>
          </ElButton>
          <ElButton @click="handlePreviewSQL" :disabled="!hasChanges || saving">
            <Eye :size="14" />
            <span class="ml-1">{{ $t('database-manager.previewSQL') }}</span>
          </ElButton>
          <ElButton
            type="primary"
            @click="handleSave"
            :disabled="!hasChanges || saving"
            :loading="saving"
          >
            <Save :size="14" />
            <span class="ml-1">{{ $t('database-manager.saveChanges') }}</span>
          </ElButton>
        </div>
      </div>
    </template>

    <!-- SQL预览对话框 -->
    <ElDialog
      v-model="sqlPreviewVisible"
      :title="$t('database-manager.sqlPreview')"
      width="800px"
      append-to-body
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
            <ElButton @click="handleRegenerateSQL" :disabled="saving">
              <RotateCw :size="14" />
              <span class="ml-1">{{
                $t('database-manager.regenerateSql')
              }}</span>
            </ElButton>
            <ElButton @click="sqlPreviewVisible = false" :disabled="saving">
              {{ $t('database-manager.close') }}
            </ElButton>
            <ElButton
              type="primary"
              @click="handleExecuteFromPreview"
              :loading="saving"
            >
              {{ $t('database-manager.executeSql') }}
            </ElButton>
          </div>
        </div>
      </template>
    </ElDialog>
  </ElDialog>
</template>

<style scoped>
.table-meta-row :deep(.table-meta-item) {
  margin-bottom: 18px;
}

.table-editor-modal-body {
  height: calc(100vh - 120px);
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
