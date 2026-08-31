<script setup lang="ts">
import type { EditorView } from '@codemirror/view';

import type { TreeNode } from '../types';

import type { ExecuteSQLResponse } from '#/api/core/database-manager';

import { onBeforeUnmount, ref } from 'vue';

import { Zap } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElCard,
  ElMessage,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import { executeSQLApi } from '#/api/core/database-manager';
import { CodeEditor } from '#/components/zq-form/code-editor';

interface Props {
  node: TreeNode;
}

const props = defineProps<Props>();

const sqlText = ref('');
const executing = ref(false);
const result = ref<ExecuteSQLResponse | null>(null);
const editorView = ref<EditorView | null>(null);
let keydownHandler: ((event: KeyboardEvent) => void) | null = null;

async function executeSQL() {
  if (!sqlText.value.trim()) {
    ElMessage.warning($t('database-manager.pleaseEnterSQL'));
    return;
  }

  if (!props.node.meta?.dbName) {
    ElMessage.error($t('database-manager.invalidDatabaseConnection'));
    return;
  }

  executing.value = true;
  result.value = null;

  try {
    const sql = sqlText.value.trim();
    const isQuery = /^\s*(SELECT|SHOW|DESCRIBE|DESC|EXPLAIN)\s+/i.test(sql);

    const data = await executeSQLApi(props.node.meta.dbName, {
      sql,
      is_query: isQuery,
    });

    result.value = data;

    if (data.success) {
      ElMessage.success(data.message || $t('database-manager.executeSuccess'));
    } else {
      ElMessage.error({
        message: data.message || $t('database-manager.executeFailed'),
        duration: 8000,
        showClose: true,
      });
    }
  } catch (error: any) {
    console.error('Failed to execute SQL:', error);
    const detail =
      error?.response?.data?.detail ||
      error?.message ||
      $t('database-manager.executeSQLFailed');
    ElMessage.error({
      message: detail,
      duration: 8000,
      showClose: true,
    });
  } finally {
    executing.value = false;
  }
}

function clearSQL() {
  sqlText.value = '';
  result.value = null;
}

function loadExample() {
  sqlText.value = props.node.meta?.table
    ? `SELECT * FROM ${props.node.meta.schema ? `${props.node.meta.schema}.` : ''}${props.node.meta.table} LIMIT 10;`
    : 'SELECT 1;';
}

function handleEditorReady(view: EditorView) {
  if (keydownHandler && editorView.value) {
    editorView.value.dom.removeEventListener('keydown', keydownHandler);
  }

  editorView.value = view;
  keydownHandler = (event: KeyboardEvent) => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
      event.preventDefault();
      executeSQL();
    }
  };
  view.dom.addEventListener('keydown', keydownHandler);
}

onBeforeUnmount(() => {
  if (keydownHandler && editorView.value) {
    editorView.value.dom.removeEventListener('keydown', keydownHandler);
  }
});
</script>

<template>
  <div class="flex h-full flex-col gap-3">
    <ElCard shadow="never">
      <template #header>
        <div class="flex items-center justify-between">
          <div>
            <span class="font-semibold">{{
              $t('database-manager.sqlEditor')
            }}</span>
            <span class="text-muted-foreground ml-2 text-xs">{{
              $t('database-manager.executeShortcutHint')
            }}</span>
          </div>
          <div class="flex gap-2">
            <ElButton size="small" @click="loadExample">
              {{ $t('database-manager.loadExample') }}
            </ElButton>
            <ElButton size="small" @click="clearSQL">
              {{ $t('database-manager.clearSQL') }}
            </ElButton>
            <ElButton
              type="primary"
              size="small"
              :loading="executing"
              @click="executeSQL"
            >
              <Zap :size="14" />
              <span class="ml-1">{{ $t('database-manager.execute') }}</span>
            </ElButton>
          </div>
        </div>
      </template>

      <CodeEditor
        v-model="sqlText"
        language="sql"
        theme="auto"
        height="192px"
        min-height="192px"
        :line-numbers="true"
        :fold-gutter="false"
        :placeholder="$t('database-manager.sqlPlaceholder')"
        @ready="handleEditorReady"
      />
    </ElCard>

    <ElCard v-if="result" shadow="never" class="flex-1">
      <template #header>
        <div class="flex items-center justify-between">
          <span class="font-semibold">{{
            $t('database-manager.executionResult')
          }}</span>
          <span class="text-muted-foreground text-sm">
            {{ $t('database-manager.executionTime') }}:
            {{ result.execution_time?.toFixed(2) }}ms
          </span>
        </div>
      </template>

      <ElAlert
        v-if="result.success && !result.rows"
        type="success"
        :closable="false"
        class="mb-3"
      >
        <template #title>
          <div>{{ result.message }}</div>
          <div v-if="result.affected_rows !== undefined" class="mt-1 text-sm">
            {{ $t('database-manager.affectedRows') }}:
            {{ result.affected_rows }}
          </div>
        </template>
      </ElAlert>

      <ElAlert
        v-if="!result.success"
        type="error"
        :closable="false"
        class="mb-3"
      >
        <template #title>
          <div class="font-mono text-sm">{{ result.message }}</div>
        </template>
      </ElAlert>

      <div v-if="result.success && result.rows && result.rows.length > 0">
        <div class="text-muted-foreground mb-2 text-sm">
          {{ $t('database-manager.returned') }} {{ result.rows.length }}
          {{ $t('database-manager.records') }}
        </div>
        <ElTable
          :data="result.rows"
          stripe
          border
          max-height="400"
          style="width: 100%"
        >
          <ElTableColumn
            v-for="column in result.columns || []"
            :key="column"
            :prop="column"
            :label="column"
            min-width="120"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <span
                v-if="row[column] === null"
                class="text-muted-foreground italic"
                >NULL</span
              >
              <span v-else>{{ row[column] }}</span>
            </template>
          </ElTableColumn>
        </ElTable>
      </div>

      <div
        v-if="result.success && result.rows && result.rows.length === 0"
        class="text-muted-foreground py-8 text-center"
      >
        {{ $t('database-manager.querySuccessNoData') }}
      </div>
    </ElCard>

    <ElCard v-else shadow="never" class="flex-1">
      <div
        class="text-muted-foreground flex h-full flex-col items-center justify-center"
      >
        <Zap :size="48" class="mb-4 opacity-50" />
        <div class="text-sm">{{ $t('database-manager.enterSQL') }}</div>
        <div class="mt-2 text-xs">
          {{ $t('database-manager.sqlWarning') }}
        </div>
      </div>
    </ElCard>
  </div>
</template>
