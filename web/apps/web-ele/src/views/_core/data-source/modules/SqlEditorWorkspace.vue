<script setup lang="ts">
import type { ParamDefinition, SqlAiConfig } from '#/api/core/data-source';
import type { CodeEditorExpose } from '#/components/zq-form/code-editor/types';

import { computed, nextTick, ref } from 'vue';

import { PanelLeft, PanelRight, Play } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDivider,
  ElSplitter,
  ElSplitterPanel,
  ElTooltip,
} from 'element-plus';

import { CodeEditor, CodeEditorToolbar } from '#/components/zq-form/code-editor';
import ScriptEditorThreeColumnLayout from '#/components/form-design/components/ScriptEditorThreeColumnLayout.vue';
import '#/components/form-design/components/js-script-editor-shell.css';

import DbContextSelector, {
  type DbContextValue,
} from './DbContextSelector.vue';
import DbSchemaPanel from './db-schema-panel.vue';
import SqlScriptAIPanel from './SqlScriptAIPanel.vue';

const props = defineProps<{
  sqlContent: string;
  dbConnection?: string;
  dbDatabase?: string;
  dbSchema?: string;
  dbType?: string;
  sqlAiConfig?: SqlAiConfig | null;
  testLoading?: boolean;
  /** query=只读；execute=允许 DML（流程 SQL 执行节点） */
  sqlType?: 'execute' | 'query';
}>();

const emit = defineEmits<{
  'update:sqlContent': [value: string];
  'update:sqlAiConfig': [value: SqlAiConfig];
  'select-context': [
    context: {
      database?: string;
      dbName: string;
      dbType?: string;
      schema?: string;
    },
  ];
  'quick-test': [];
  'apply-params': [params: ParamDefinition[]];
  'resize-config': [];
}>();

const localSql = computed({
  get: () => props.sqlContent,
  set: (value: string) => emit('update:sqlContent', value),
});

const leftCollapsed = ref(false);
const rightCollapsed = ref(false);
const leftWidth = ref(280);
const rightWidth = ref(360);
const codeEditorRef = ref<CodeEditorExpose | null>(null);
const codeEditorToolbarRef = ref<InstanceType<typeof CodeEditorToolbar> | null>(
  null,
);
const aiPanelRef = ref<InstanceType<typeof SqlScriptAIPanel> | null>(null);
const schemaPanelRef = ref<InstanceType<typeof DbSchemaPanel> | null>(null);

const schemaInitialContext = computed(() => {
  if (!props.dbConnection) return null;
  return {
    dbName: props.dbConnection,
    dbType: props.dbType,
    database: props.dbDatabase,
    schema: props.dbSchema,
  };
});

const dbContextValue = computed<DbContextValue>(() => ({
  dbName: props.dbConnection || 'default',
  dbType: props.dbType,
  database: props.dbDatabase,
  schema: props.dbSchema,
}));

function handleContextSelectorChange(context: DbContextValue) {
  emit('select-context', {
    dbName: context.dbName,
    dbType: context.dbType,
    database: context.database,
    schema: context.schema,
  });
  nextTick(() => {
    schemaPanelRef.value?.applyInitialContext();
  });
}

function handleEditorResize() {
  nextTick(() => {
    codeEditorRef.value?.refreshLayout();
  });
}

function handleConfigResize() {
  handleEditorResize();
  emit('resize-config');
}

function insertAtCursor(text: string) {
  const view = codeEditorRef.value?.getView();
  if (view) {
    const { from, to } = view.state.selection.main;
    view.dispatch({
      changes: { from, to, insert: text },
      selection: { anchor: from + text.length },
    });
    view.focus();
    return;
  }
  localSql.value = `${localSql.value}${localSql.value ? '\n' : ''}${text}`;
}

function handleInsertTable(tableName: string) {
  insertAtCursor(tableName);
}

function handleInsertField(tableName: string, fieldName: string) {
  insertAtCursor(`${tableName}.${fieldName}`);
}

function handleApplySql(sql: string) {
  localSql.value = sql;
  nextTick(() => {
    codeEditorRef.value?.refreshLayout();
  });
}

function handleHistoryChange(state: { canRedo: boolean; canUndo: boolean }) {
  codeEditorToolbarRef.value?.handleHistoryChange(state);
}

function handleClearSql() {
  localSql.value = '';
}

function resetAiChat() {
  aiPanelRef.value?.resetChat();
}

function resetAiChatAll() {
  aiPanelRef.value?.resetAll();
}

function applySqlAiConfig(config?: SqlAiConfig | null) {
  aiPanelRef.value?.applySqlAiConfig(config);
}

function handleSqlAiConfigChange(config: SqlAiConfig) {
  emit('update:sqlAiConfig', config);
}

function resetChatHistory() {
  aiPanelRef.value?.resetChatHistory();
}

function applySchemaContext() {
  return schemaPanelRef.value?.applyInitialContext();
}

defineExpose({
  resetAiChat,
  resetAiChatAll,
  applySqlAiConfig,
  resetChatHistory,
  refreshEditorLayout: () => codeEditorRef.value?.refreshLayout(),
  applySchemaContext,
});
</script>

<template>
  <div class="flex h-full min-h-0 w-full flex-col overflow-hidden">
    <ScriptEditorThreeColumnLayout
      v-model:left-collapsed="leftCollapsed"
      v-model:right-collapsed="rightCollapsed"
      v-model:left-width="leftWidth"
      v-model:right-width="rightWidth"
      class="h-full min-h-0 w-full"
      @resize="handleEditorResize"
    >
      <template #left>
        <DbSchemaPanel
          ref="schemaPanelRef"
          class="h-full"
          :initial-context="schemaInitialContext"
          @insert-table="handleInsertTable"
          @insert-field="handleInsertField"
          @select-context="emit('select-context', $event)"
        />
      </template>

      <template #center>
        <div class="flex h-full min-h-0 flex-col overflow-hidden">
          <div
            class="bg-background mx-2 mb-2 flex flex-shrink-0 items-center gap-1 rounded-lg px-2 py-1"
          >
            <ElTooltip
              :content="
                leftCollapsed
                  ? $t('data-source.sqlScriptAI.expandSchemaPanel')
                  : $t('data-source.sqlScriptAI.collapseSchemaPanel')
              "
              placement="bottom"
            >
              <ElButton size="small" link @click="leftCollapsed = !leftCollapsed">
                <PanelLeft
                  class="h-4 w-4 transition-transform duration-300"
                  :class="leftCollapsed ? 'rotate-180' : ''"
                />
              </ElButton>
            </ElTooltip>

            <ElDivider direction="vertical" class="!mx-1 !h-4" />

            <CodeEditorToolbar
              ref="codeEditorToolbarRef"
              :editor-ref="codeEditorRef"
              :code="localSql"
              :show-leading-divider="false"
              @clear="handleClearSql"
            />

            <div class="min-w-0 flex-1" />

            <div class="flex shrink-0 items-center">
              <DbContextSelector
                class="mr-4"
                :model-value="dbContextValue"
                size="small"
                compact
                @change="handleContextSelectorChange"
              />

              <div class="flex items-center gap-2">
                <ElTooltip
                  :content="$t('data-source.testConnection')"
                  placement="bottom"
                >
                  <ElButton
                    type="primary"
                    plain
                    size="small"
                    :loading="testLoading"
                    @click="emit('quick-test')"
                  >
                    <Play class="h-4 w-4" />
                  </ElButton>
                </ElTooltip>

                <ElTooltip
                  :content="
                    rightCollapsed
                      ? $t('data-source.sqlScriptAI.expandAiPanel')
                      : $t('data-source.sqlScriptAI.collapseAiPanel')
                  "
                  placement="bottom"
                >
                  <ElButton size="small" link @click="rightCollapsed = !rightCollapsed">
                    <PanelRight
                      class="h-4 w-4 transition-transform duration-300"
                      :class="rightCollapsed ? '' : 'rotate-180'"
                    />
                  </ElButton>
                </ElTooltip>
              </div>
            </div>
          </div>

          <ElSplitter
            layout="vertical"
            class="mx-2 min-h-0 flex-1"
            @resize-end="handleConfigResize"
          >
            <ElSplitterPanel :size="55" :min="25">
              <div
                class="sql-code-editor bg-background h-full overflow-hidden rounded-lg mx-2"
              >
                <CodeEditor
                  ref="codeEditorRef"
                  v-model="localSql"
                  language="sql"
                  height="100%"
                  placeholder="SELECT u.id, u.username, u.nickname
FROM core_user u
WHERE u.is_deleted = 0
  AND (:status IS NULL OR u.status = :status)
ORDER BY u.sys_create_datetime DESC"
                  :line-numbers="true"
                  :line-wrapping="false"
                  :fold-gutter="true"
                  :highlight-active-line="true"
                  :bracket-matching="true"
                  :autocompletion="true"
                  @history-change="handleHistoryChange"
                />
              </div>
            </ElSplitterPanel>

            <ElSplitterPanel :size="45" :min="20" class="mt-2">
              <div
                class="bg-background h-full min-h-0 overflow-hidden rounded-lg mx-2"
              >
                <slot name="config-panel" />
              </div>
            </ElSplitterPanel>
          </ElSplitter>
        </div>
      </template>

      <template #right>
        <SqlScriptAIPanel
          ref="aiPanelRef"
          :current-sql="localSql"
          :db-connection="dbConnection"
          :db-database="dbDatabase"
          :db-schema="dbSchema"
          :sql-ai-config="sqlAiConfig"
          :sql-type="sqlType || 'query'"
          @apply-sql="handleApplySql"
          @apply-params="emit('apply-params', $event)"
          @config-change="handleSqlAiConfigChange"
          @context-change="emit('select-context', $event)"
        />
      </template>
    </ScriptEditorThreeColumnLayout>
  </div>
</template>

<style scoped>
.sql-code-editor :deep(.code-editor) {
  border: none;
  border-radius: 0;
  /* background-color: transparent; */
}

.sql-code-editor :deep(.code-editor:focus-within) {
  border-color: transparent;
}

/* .sql-code-editor :deep(.cm-editor),
.sql-code-editor :deep(.cm-gutters) {
  background-color: transparent;
} */

.sql-code-editor :deep(.cm-gutters) {
  border-right: none;
}
</style>
