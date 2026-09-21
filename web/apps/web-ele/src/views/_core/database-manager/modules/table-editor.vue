<script setup lang="ts">
import type { TreeNode } from '../types';

import type { ZqTabItem } from '#/components/zq-tabs';

import { computed, ref, watch } from 'vue';

import { Eye, RotateCw, Save } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
} from 'element-plus';

import { CodeEditor } from '#/components/zq-form/code-editor';
import { ZqTabs } from '#/components/zq-tabs';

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

import { quoteIdentifier, quoteTable } from '../utils/sql-identifier';

import ConstraintEditor from './constraint-editor.vue';
import FieldEditor from './field-editor.vue';
import IndexEditor from './index-editor.vue';

interface Props {
  node: TreeNode;
}

const props = defineProps<Props>();

const activeTab = ref('fields');

const tabItems = computed<ZqTabItem[]>(() => [
  { key: 'fields', label: $t('database-manager.fieldManagement') },
  { key: 'indexes', label: $t('database-manager.indexManagement') },
  { key: 'constraints', label: $t('database-manager.constraintManagement') },
]);

interface FieldDefinition extends ColumnFieldDefinition {}

interface IndexDefinition {
  name: string;
  type: string;
  columns: string[];
  unique: boolean;
}

interface ConstraintDefinition extends TableConstraintDefinition {}

const loading = ref(false);
const saving = ref(false);
const tableName = ref('');
const tableComment = ref('');
const fields = ref<FieldDefinition[]>([]);
const indexes = ref<IndexDefinition[]>([]);
const constraints = ref<ConstraintDefinition[]>([]);
const originalData = ref<any>(null);

const hasChanges = computed(() => {
  if (!originalData.value) return false;
  return (
    tableName.value !== originalData.value.tableName ||
    tableComment.value !== originalData.value.tableComment ||
    JSON.stringify(fields.value) !==
      JSON.stringify(originalData.value.fields) ||
    JSON.stringify(indexes.value) !==
      JSON.stringify(originalData.value.indexes) ||
    JSON.stringify(constraints.value) !==
      JSON.stringify(originalData.value.constraints)
  );
});

const sqlPreviewVisible = ref(false);
const generatedSQL = ref('');
const fieldEditorRef = ref<InstanceType<typeof FieldEditor>>();
const constraintEditorRef = ref<InstanceType<typeof ConstraintEditor>>();

function getDbType(): string {
  return props.node.meta?.dbType?.toLowerCase() || 'postgresql';
}

function getSchema(): string | undefined {
  return props.node.meta?.schema;
}

async function loadTableStructure() {
  if (!props.node.meta?.dbName || !props.node.meta?.table) {
    return;
  }

  loading.value = true;
  try {
    const data = await getTableStructureApi(
      props.node.meta.dbName,
      props.node.meta.table,
      props.node.meta.database,
      props.node.meta.schema,
    );

    tableName.value = data.table_info.table_name;
    tableComment.value = data.table_info.description || '';
    fields.value = data.columns.map((col) =>
      mapDbColumnToField(col, getDbType()),
    );
    indexes.value = data.indexes.map((idx) =>
      mapIndexFromApi(idx, getDbType()),
    );
    constraints.value = data.constraints.map((con) => mapConstraintFromApi(con));

    originalData.value = {
      tableName: tableName.value,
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

function handleReset() {
  if (!originalData.value) return;

  ElMessageBox.confirm(
    $t('database-manager.confirmReset'),
    $t('database-manager.confirmResetTitle'),
    {
      confirmButtonText: $t('database-manager.confirm'),
      cancelButtonText: $t('database-manager.cancel'),
      type: 'warning',
    },
  )
    .then(() => {
      tableName.value = originalData.value.tableName;
      tableComment.value = originalData.value.tableComment;
      fields.value = JSON.parse(JSON.stringify(originalData.value.fields));
      indexes.value = JSON.parse(JSON.stringify(originalData.value.indexes));
      constraints.value = JSON.parse(
        JSON.stringify(originalData.value.constraints),
      );
      ElMessage.success($t('database-manager.resetSuccess'));
    })
    .catch(() => {
      // 取消
    });
}

function generateSQL() {
  if (!originalData.value) return '';

  const sqlStatements: string[] = [];
  const dbType = getDbType();
  const schema = getSchema();
  const tableRef = (name: string) => quoteTable(schema, name, dbType);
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

  if (tableName.value !== originalData.value.tableName) {
    switch (dbType) {
      case 'mysql': {
        sqlStatements.push(
          `RENAME TABLE ${tableRef(originalData.value.tableName)} TO ${tableRef(tableName.value)};`,
        );
        break;
      }
      case 'sqlserver': {
        sqlStatements.push(
          `EXEC sp_rename '${schema ? `${schema}.` : ''}${originalData.value.tableName}', '${tableName.value}';`,
        );
        break;
      }
      case 'oracle':
      case 'postgresql':
      default: {
        sqlStatements.push(
          `ALTER TABLE ${tableRef(originalData.value.tableName)} RENAME TO ${colRef(tableName.value)};`,
        );
        break;
      }
    }
  }

  if (tableComment.value !== originalData.value.tableComment) {
    const commentSql = buildTableCommentAlterSql(
      tableRef(tableName.value),
      tableName.value,
      tableComment.value,
      dbType,
      schema,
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
      tableRef(tableName.value),
      tableName.value,
      dbType,
      schema,
    ),
  );

  sqlStatements.push(
    ...buildIndexAlterSql(
      applyRenamesToIndexes(originalData.value.indexes as IndexDefinition[]),
      applyRenamesToIndexes(indexes.value),
      tableRef(tableName.value),
      dbType,
      schema,
    ),
  );

  sqlStatements.push(
    ...buildConstraintAlterSql(
      applyRenamesToConstraints(
        originalData.value.constraints as ConstraintDefinition[],
      ),
      applyRenamesToConstraints(constraints.value),
      tableRef(tableName.value),
      dbType,
      schema,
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

    const sql = generateSQL();
    if (!sql) {
      ElMessage.warning($t('database-manager.noSQLGenerated'));
      return;
    }

    if (!(await confirmIfDroppingColumns(sql))) {
      return;
    }

    if (!props.node.meta?.dbName) {
      ElMessage.error($t('database-manager.missingDatabaseConfig'));
      return;
    }

    const result = await executeDDLApi(props.node.meta.dbName, {
      sql,
      database: props.node.meta.database,
      schema_name: props.node.meta.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.saveSuccess'));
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

  if (!props.node.meta?.dbName) {
    ElMessage.error($t('database-manager.missingDatabaseConfig'));
    return;
  }

  try {
    saving.value = true;

    // 执行编辑后的SQL
    const result = await executeDDLApi(props.node.meta.dbName, {
      sql,
      database: props.node.meta.database,
      schema_name: props.node.meta.schema,
    });

    if (result.success) {
      ElMessage.success($t('database-manager.saveSuccess'));
      sqlPreviewVisible.value = false;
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

watch(
  () => props.node,
  () => {
    loadTableStructure();
  },
  { immediate: true },
);
</script>

<template>
  <div class="flex h-full flex-col gap-3">
    <!-- 基本信息 -->
    <ElCard shadow="never" v-loading="loading">
      <template #header>
        <div class="font-semibold">{{ $t('database-manager.basicInfo') }}</div>
      </template>
      <ElForm label-width="80px">
        <ElFormItem :label="$t('database-manager.tableNameLabel')">
          <ElInput
            v-model="tableName"
            :placeholder="$t('database-manager.tableNamePlaceholder')"
            :disabled="loading"
          />
        </ElFormItem>
        <ElFormItem :label="$t('database-manager.schemaLabel')">
          <ElInput :model-value="node.meta?.schema" disabled />
        </ElFormItem>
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
    </ElCard>

    <!-- 字段/索引/约束 -->
    <ElCard
      shadow="never"
      class="flex-1"
      :body-style="{ padding: '12px', height: '100%' }"
      v-loading="loading"
    >
      <ZqTabs v-model="activeTab" :items="tabItems" class="mb-3 flex-shrink-0" />
      <div class="min-h-0 flex-1">
        <FieldEditor
          v-show="activeTab === 'fields'"
          ref="fieldEditorRef"
          v-model:fields="fields"
          :disabled="loading"
          :db-type="node.meta?.dbType"
        />
        <IndexEditor
          v-show="activeTab === 'indexes'"
          v-model:indexes="indexes"
          :fields="fields"
          :disabled="loading"
          :db-type="node.meta?.dbType"
        />
        <ConstraintEditor
          v-show="activeTab === 'constraints'"
          ref="constraintEditorRef"
          v-model:constraints="constraints"
          :fields="fields"
          :disabled="loading"
          :db-name="node.meta?.dbName || ''"
          :database="node.meta?.database"
          :schema="node.meta?.schema"
          :current-table-name="tableName"
          :db-type="node.meta?.dbType"
        />
      </div>
    </ElCard>

    <!-- 操作按钮 -->
    <div class="flex items-center justify-between">
      <div class="text-sm text-gray-500">
        <span v-if="hasChanges" class="text-orange-500"
          >● {{ $t('database-manager.unsavedChanges') }}</span
        >
        <span v-else class="text-green-500"
          >● {{ $t('database-manager.noChanges') }}</span
        >
      </div>
      <div class="flex gap-2">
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

    <!-- SQL预览对话框 -->
    <ElDialog
      v-model="sqlPreviewVisible"
      :title="$t('database-manager.sqlPreview')"
      width="800px"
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
  </div>
</template>

<style scoped>
.sql-preview pre {
  font-family:
    Monaco, Menlo, 'Ubuntu Mono', Consolas, source-code-pro, monospace;
  line-height: 1.6;
}
</style>
