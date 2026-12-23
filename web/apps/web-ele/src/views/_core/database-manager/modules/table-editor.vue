<script setup lang="ts">
import type { TreeNode } from '../types';


import { computed, ref, watch } from 'vue';

import { Eye, Plus, RotateCw, Save } from '@vben/icons';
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

import { ZqTabs, type ZqTabItem } from '@zq/ui';

import {
  executeDDLApi,
  getTableStructureApi,
} from '#/api/core/database-manager';
import { CodeEditor } from '#/components/zq-form/code-editor';
import {
  buildFieldAlterSql,
  buildTableCommentAlterSql,
  type ColumnFieldDefinition,
} from '#/utils/column-sql';
import {
  buildConstraintAlterSql,
  mapConstraintFromApi,
  type TableConstraintDefinition,
} from '#/utils/constraint-sql';
import { mapDbColumnToField } from '#/utils/database-types';
import { buildIndexAlterSql, mapIndexFromApi } from '#/utils/index-sql';
import { buildTableRenameSql } from '#/utils/table-ddl-sql';

import { quoteTable } from '../utils/sql-identifier';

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
const indexEditorRef = ref<InstanceType<typeof IndexEditor>>();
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

  if (tableName.value !== originalData.value.tableName) {
    sqlStatements.push(
      buildTableRenameSql(
        originalData.value.tableName,
        tableName.value,
        dbType,
        schema,
      ),
    );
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
      originalData.value.indexes as IndexDefinition[],
      indexes.value,
      tableRef(tableName.value),
      dbType,
      schema,
    ),
  );

  sqlStatements.push(
    ...buildConstraintAlterSql(
      originalData.value.constraints as ConstraintDefinition[],
      constraints.value,
      tableRef(tableName.value),
      dbType,
      schema,
    ),
  );

  return sqlStatements.join('\n\n');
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
          :disabled="loading"
          @click="fieldEditorRef?.addField()"
        >
          <Plus :size="14" />
          <span class="ml-1">{{ $t('database-manager.addField') }}</span>
        </ElButton>
        <ElButton
          v-else-if="activeTab === 'indexes'"
          type="primary"
          size="small"
          :disabled="loading"
          @click="indexEditorRef?.addIndex()"
        >
          <Plus :size="14" />
          <span class="ml-1">{{ $t('database-manager.addIndex') }}</span>
        </ElButton>
        <ElButton
          v-else-if="activeTab === 'constraints'"
          type="primary"
          size="small"
          :disabled="loading"
          @click="constraintEditorRef?.addConstraint()"
        >
          <Plus :size="14" />
          <span class="ml-1">{{ $t('database-manager.addConstraint') }}</span>
        </ElButton>
      </div>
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
          ref="indexEditorRef"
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
              :loading="saving"
              @click="handleExecuteFromPreview"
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
