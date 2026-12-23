<script setup lang="ts">
import type { ParamDefinition, SqlAiConfig } from '#/api/core/data-source';

import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue';

import { CirclePlus, Play, Settings, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElInput,
  ElMessage,
  ElOption,
  ElScrollbar,
  ElSelect,
  ElTable,
  ElTableColumn,
  ElTag,
} from 'element-plus';

import { testDataSourceApi } from '#/api/core/data-source';
import { executeSQLApi } from '#/api/core/database-manager';
import { ZqDialog } from '#/components/zq-dialog';
import { ZqTabs, type ZqTabItem } from '@zq/ui';
import { getParamTypeOptions } from '#/views/_core/data-source/data';
import SqlEditorWorkspace from '#/views/_core/data-source/modules/SqlEditorWorkspace.vue';

import SmartInput from './SmartInput.vue';

interface SqlParam {
  name: string;
  type: string;
  value: string;
}

interface DbConfig {
  dbName: string;
  dbType?: string;
  database?: string;
  schema?: string;
}

interface EditorData {
  sql: string;
  db_config: DbConfig;
  params: SqlParam[];
  sql_type: 'execute' | 'query';
  sql_ai_config?: SqlAiConfig | null;
}

const props = defineProps<{
  modelValue: boolean;
  data: EditorData;
  nodeId: string;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  update: [value: Partial<EditorData>];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (value: boolean) => emit('update:modelValue', value),
});

const sqlWorkspaceRef = ref<InstanceType<typeof SqlEditorWorkspace> | null>(null);
const isSyncing = ref(false);
let testSequence = 0;
const localSql = ref('');
const localDbConfig = ref<DbConfig>({
  dbName: 'default',
  dbType: 'postgresql',
});
const localParams = ref<SqlParam[]>([]);
const localSqlAiConfig = ref<SqlAiConfig>({});
const localSqlType = ref<'execute' | 'query'>('query');
const configActiveTab = ref<'params' | 'test'>('params');
const testLoading = ref(false);
const testResult = ref<null | {
  data?: unknown;
  error?: string;
  limited?: number;
  success: boolean;
  total?: number;
}>(null);

const paramTypeOptions = getParamTypeOptions();

const configTabs = computed<ZqTabItem[]>(() => [
  {
    key: 'params',
    label: $t('ai-platform.workflow.panels.dbSql.paramList'),
    icon: Settings,
  },
  {
    key: 'test',
    label: $t('data-source.testResult'),
    icon: Play,
  },
]);

const testTableColumns = computed(() => {
  const data = testResult.value?.data;
  if (!Array.isArray(data) || data.length === 0) return [];
  const first = data[0];
  if (!first || typeof first !== 'object') return [];
  return Object.keys(first as Record<string, unknown>);
});

function normalizeParam(raw: Partial<SqlParam> & { default?: string }): SqlParam {
  return {
    name: raw.name ?? '',
    type: raw.type ?? 'string',
    value: raw.value ?? raw.default ?? '',
  };
}

function isSameDbConfig(a: DbConfig, b: DbConfig): boolean {
  return (
    a.dbName === b.dbName &&
    a.dbType === b.dbType &&
    a.database === b.database &&
    a.schema === b.schema
  );
}

function buildDbConfig(dbConfig: Partial<DbConfig> = {}): DbConfig {
  return {
    database: dbConfig.database,
    schema: dbConfig.schema,
    dbName: dbConfig.dbName || 'default',
    dbType: dbConfig.dbType || 'postgresql',
  };
}

function cloneSqlAiConfig(config?: SqlAiConfig | null): SqlAiConfig {
  if (!config || typeof config !== 'object') {
    return {};
  }
  return JSON.parse(JSON.stringify(config)) as SqlAiConfig;
}

function syncFromProps() {
  isSyncing.value = true;
  localSql.value = props.data.sql || '';
  localDbConfig.value = buildDbConfig(props.data.db_config);
  localParams.value = (props.data.params || []).map(normalizeParam);
  localSqlAiConfig.value = cloneSqlAiConfig(props.data.sql_ai_config);
  localSqlType.value = props.data.sql_type || 'query';
  testResult.value = null;
  configActiveTab.value = 'params';
  nextTick(() => {
    isSyncing.value = false;
  });
}

function emitUpdate(patch: Partial<EditorData>) {
  if (isSyncing.value) return;
  emit('update', patch);
}

watch(
  () => localSql.value,
  (value) => emitUpdate({ sql: value }),
);

watch(
  localDbConfig,
  (value) => emitUpdate({ db_config: { ...value } }),
  { deep: true },
);

watch(
  localParams,
  (value) => emitUpdate({ params: value.map((item) => ({ ...item })) }),
  { deep: true },
);

watch(
  localSqlAiConfig,
  (value) => emitUpdate({ sql_ai_config: cloneSqlAiConfig(value) }),
  { deep: true },
);

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      syncFromProps();
      return;
    }
    testSequence += 1;
    testLoading.value = false;
    sqlWorkspaceRef.value?.resetChatHistory();
  },
);

watch(
  () => props.data.sql_type,
  (sqlType, prev) => {
    if (props.modelValue && sqlType) {
      localSqlType.value = sqlType;
      testResult.value = null;
      if (prev !== undefined && sqlType !== prev) {
        sqlWorkspaceRef.value?.resetChatHistory();
      }
    }
  },
);

watch(
  () => props.data.db_config,
  (dbConfig) => {
    if (!props.modelValue || !dbConfig || isSyncing.value) return;
    const next = buildDbConfig(dbConfig);
    if (isSameDbConfig(next, localDbConfig.value)) return;
    isSyncing.value = true;
    localDbConfig.value = next;
    nextTick(() => {
      isSyncing.value = false;
    });
  },
  { deep: true },
);

watch(configActiveTab, (tab, prev) => {
  if (!props.modelValue || tab !== 'test' || prev === 'test') return;
  void handleTest();
});

function handleDialogOpened() {
  nextTick(async () => {
    sqlWorkspaceRef.value?.refreshEditorLayout();
    await sqlWorkspaceRef.value?.applySchemaContext();
    sqlWorkspaceRef.value?.resetChatHistory();
    sqlWorkspaceRef.value?.applySqlAiConfig(localSqlAiConfig.value);
  });
}

function handleSelectContext(context: {
  database?: string;
  dbName: string;
  dbType?: string;
  schema?: string;
}) {
  localDbConfig.value = {
    ...localDbConfig.value,
    dbName: context.dbName,
    dbType: context.dbType || localDbConfig.value.dbType,
    database: context.database,
    schema: context.schema,
  };
}

function handleApplySqlParams(params: ParamDefinition[]) {
  localParams.value = params.map((item) =>
    normalizeParam({
      name: item.name,
      type: item.type || 'string',
      value: item.default ?? '',
    }),
  );
}

function addParam() {
  localParams.value.push({
    name: '',
    type: 'string',
    value: '',
  });
}

function removeParam(index: number) {
  localParams.value.splice(index, 1);
}

function buildTestParams(): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  localParams.value.forEach((param) => {
    if (!param.name) return;
    const raw = param.value ?? '';
    if (!raw || raw.startsWith('{{')) {
      result[param.name] = raw;
      return;
    }
    switch (param.type) {
      case 'boolean':
        result[param.name] = raw === 'true' || raw === '1';
        break;
      case 'float':
        result[param.name] = Number.parseFloat(raw);
        break;
      case 'integer':
        result[param.name] = Number.parseInt(raw, 10);
        break;
      default:
        result[param.name] = raw;
    }
  });
  return result;
}

function buildParamsDef(): ParamDefinition[] {
  return localParams.value.map((param) => ({
    name: param.name,
    label: param.name,
    type: (param.type || 'string') as ParamDefinition['type'],
    required: false,
    default: param.value ?? '',
  }));
}

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function toSqlLiteral(param: SqlParam): string {
  const rawValue = param.value ?? '';
  if (rawValue.startsWith('{{') || !rawValue) return 'NULL';
  switch (param.type) {
    case 'boolean':
      return rawValue === 'true' || rawValue === '1' ? 'TRUE' : 'FALSE';
    case 'float':
    case 'integer': {
      const numeric = Number(rawValue);
      return Number.isFinite(numeric) ? String(numeric) : 'NULL';
    }
    case 'date':
    case 'datetime':
      return `'${String(rawValue).replace(/'/g, "''")}'`;
    default:
      return `'${String(rawValue).replace(/'/g, "''")}'`;
  }
}

function substituteTestParams(sql: string, params: SqlParam[]): string {
  let result = sql;
  for (const param of params) {
    if (!param.name) continue;
    result = result.replace(
      new RegExp(`:${escapeRegExp(param.name)}\\b`, 'g'),
      toSqlLiteral(param),
    );
  }
  return result;
}

async function handleTest() {
  if (!localSql.value.trim()) {
    ElMessage.warning($t('ai-platform.workflow.editor.validation.dbSqlNoStatement'));
    return;
  }
  if (!localDbConfig.value.dbName) {
    ElMessage.warning($t('ai-platform.workflow.editor.validation.dbNoConnection'));
    return;
  }

  const currentSequence = ++testSequence;
  testLoading.value = true;
  testResult.value = null;

  try {
    if (localSqlType.value === 'query') {
      const result = await testDataSourceApi({
        source_type: 'sql',
        sql_content: localSql.value,
        db_connection: localDbConfig.value.dbName,
        db_database: localDbConfig.value.database,
        db_schema: localDbConfig.value.schema,
        params_def: buildParamsDef(),
        params: buildTestParams(),
        result_type: 'list',
      });
      if (currentSequence !== testSequence) return;
      testResult.value = result;
      if (result.success) {
        ElMessage.success($t('data-source.testConnectionSuccess'));
      } else {
        ElMessage.error($t('data-source.testDataSourceFailed'));
      }
      return;
    }

    const result = await executeSQLApi(localDbConfig.value.dbName, {
      sql: substituteTestParams(localSql.value, localParams.value),
      is_query: false,
    });
    if (currentSequence !== testSequence) return;
    testResult.value = {
      success: result.success,
      total: result.affected_rows ?? 0,
      data: result.affected_rows ?? 0,
      error: result.success ? undefined : result.message,
    };
    if (result.success) {
      ElMessage.success($t('data-source.testConnectionSuccess'));
    } else {
      ElMessage.error(result.message || $t('data-source.testDataSourceFailed'));
    }
  } catch (error: unknown) {
    if (currentSequence !== testSequence) return;
    const message =
      error instanceof Error ? error.message : $t('data-source.testDataSourceFailed');
    testResult.value = { success: false, error: message };
    ElMessage.error(message);
  } finally {
    if (currentSequence === testSequence) {
      testLoading.value = false;
    }
  }
}

async function handleQuickTest() {
  if (configActiveTab.value === 'test') {
    await handleTest();
    return;
  }
  configActiveTab.value = 'test';
}

function handleSqlWorkspaceResize() {
  nextTick(() => {
    sqlWorkspaceRef.value?.refreshEditorLayout();
  });
}

onBeforeUnmount(() => {
  testSequence += 1;
});
</script>

<template>
  <ZqDialog
    v-model="visible"
    default-fullscreen
    :show-footer="false"
    :show-fullscreen-button="false"
    :draggable="false"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    content-height="100%"
    class="db-sql-editor-dialog"
    :destroy-on-close="true"
    @opened="handleDialogOpened"
  >
    <template #title>
      <div class="flex items-center gap-2">
        <div
          class="bg-primary flex h-8 w-8 items-center justify-center rounded"
        >
          <span class="text-sm font-bold text-white">S</span>
        </div>
        <span class="text-foreground/70 text-base font-medium">
          {{ $t('ai-platform.workflow.panels.dbSql.editorTitle') }}
        </span>
      </div>
    </template>

    <div class="h-full overflow-hidden">
      <SqlEditorWorkspace
        ref="sqlWorkspaceRef"
        class="h-full rounded-[8px]"
        v-model:sql-content="localSql"
        v-model:sql-ai-config="localSqlAiConfig"
        :db-connection="localDbConfig.dbName"
        :db-database="localDbConfig.database"
        :db-schema="localDbConfig.schema"
        :db-type="localDbConfig.dbType"
        :sql-type="localSqlType"
        :test-loading="testLoading"
        @select-context="handleSelectContext"
        @quick-test="handleQuickTest"
        @apply-params="handleApplySqlParams"
        @resize-config="handleSqlWorkspaceResize"
      >
        <template #config-panel>
          <div class="flex h-full min-h-0 overflow-hidden">
            <div class="h-full flex-shrink-0 p-2">
              <ZqTabs
                v-model="configActiveTab"
                :items="configTabs"
                vertical
              />
            </div>

            <div class="flex min-h-0 flex-1 flex-col overflow-hidden">
              <div v-show="configActiveTab === 'params'" class="h-full min-h-0">
                <ElScrollbar class="h-full">
                  <div class="space-y-3 p-4">
                    <div class="flex items-center justify-between">
                      <span class="text-muted-foreground text-sm">
                        {{ $t('ai-platform.workflow.panels.dbSql.paramList') }}
                      </span>
                      <ElButton
                        type="primary"
                        :icon="CirclePlus"
                        size="small"
                        @click="addParam"
                      >
                        {{ $t('ai-platform.workflow.panels.dbSql.addParam') }}
                      </ElButton>
                    </div>

                    <div
                      v-if="localParams.length === 0"
                      class="text-muted-foreground py-6 text-center text-xs"
                    >
                      {{ $t('ai-platform.workflow.panels.dbSql.noParams') }}
                    </div>

                    <div v-else class="space-y-3">
                      <div
                        v-for="(param, index) in localParams"
                        :key="index"
                        class="border-border bg-muted rounded border p-3"
                      >
                        <div class="flex flex-wrap items-center gap-2">
                          <ElInput
                            v-model="param.name"
                            :placeholder="
                              $t('ai-platform.workflow.panels.dbSql.paramName')
                            "
                            size="small"
                            class="!w-32"
                          />
                          <ElSelect
                            v-model="param.type"
                            :placeholder="
                              $t('ai-platform.workflow.panels.dbSql.paramType')
                            "
                            size="small"
                            class="!w-28"
                          >
                            <ElOption
                              v-for="opt in paramTypeOptions"
                              :key="opt.value"
                              :label="opt.label"
                              :value="opt.value"
                            />
                          </ElSelect>
                          <div class="min-w-0 flex-1">
                            <SmartInput
                              v-model="param.value"
                              :current-node-id="nodeId"
                              :placeholder="
                                $t(
                                  'ai-platform.workflow.panels.dbSql.paramValuePlaceholder',
                                )
                              "
                              size="small"
                            />
                          </div>
                          <ElButton
                            link
                            type="danger"
                            :icon="Trash"
                            @click="removeParam(index)"
                          />
                        </div>
                      </div>
                    </div>

                    <div class="text-muted-foreground text-xs">
                      {{ $t('ai-platform.workflow.panels.dbSql.paramsHint') }}
                    </div>
                  </div>
                </ElScrollbar>
              </div>

              <div v-show="configActiveTab === 'test'" class="h-full min-h-0">
                <ElScrollbar class="h-full">
                  <div class="space-y-3 p-4">
                    <div class="flex items-center justify-between">
                      <div class="flex items-center gap-2">
                        <span class="text-sm font-medium">
                          {{ $t('data-source.testResult') }}
                        </span>
                        <ElTag
                          v-if="testResult"
                          :type="testResult.success ? 'success' : 'danger'"
                          size="small"
                        >
                          {{
                            testResult.success
                              ? $t('data-source.success')
                              : $t('data-source.failed')
                          }}
                        </ElTag>
                        <span
                          v-if="testResult?.success"
                          class="text-muted-foreground text-xs"
                        >
                          {{
                            localSqlType === 'query'
                              ? $t('data-source.returnedData', {
                                  count: testResult.total || 0,
                                })
                              : $t('ai-platform.workflow.panels.dbSql.affectedRowsHint')
                          }}
                        </span>
                      </div>
                      <ElButton
                        type="primary"
                        plain
                        size="small"
                        :loading="testLoading"
                        @click="handleTest"
                      >
                        <Play class="mr-1 h-4 w-4" />
                        {{ $t('data-source.testConnection') }}
                      </ElButton>
                    </div>

                    <div
                      v-if="testLoading"
                      class="text-muted-foreground py-10 text-center text-sm"
                    >
                      {{ $t('data-source.testing') }}
                    </div>

                    <template v-else-if="testResult">
                      <ElTable
                        v-if="
                          localSqlType === 'query' &&
                          Array.isArray(testResult.data) &&
                          testResult.data.length > 0
                        "
                        :data="testResult.data"
                        border
                        stripe
                        size="small"
                        max-height="280"
                      >
                        <ElTableColumn
                          v-for="col in testTableColumns"
                          :key="col"
                          :prop="col"
                          :label="col"
                          min-width="120"
                          show-overflow-tooltip
                        />
                      </ElTable>

                      <ElEmpty
                        v-else-if="
                          localSqlType === 'query' &&
                          testResult.success &&
                          Array.isArray(testResult.data) &&
                          testResult.data.length === 0
                        "
                        :description="$t('data-source.noData')"
                        :image-size="72"
                      />

                      <div
                        v-else-if="
                          localSqlType === 'execute' && testResult.success
                        "
                        class="text-muted-foreground text-sm"
                      >
                        {{
                          $t('ai-platform.workflow.panels.dbSql.affectedRowsHint')
                        }}: {{ testResult.total ?? 0 }}
                      </div>

                      <pre
                        v-else-if="
                          testResult.data !== undefined &&
                          !(
                            localSqlType === 'query' &&
                            Array.isArray(testResult.data)
                          )
                        "
                        class="bg-muted max-h-72 overflow-auto rounded p-3 text-xs"
                      >{{ JSON.stringify(testResult.data, null, 2) }}</pre>

                      <div
                        v-else-if="!testResult.success"
                        class="text-destructive text-sm"
                      >
                        {{ testResult.error || $t('data-source.failed') }}
                      </div>
                    </template>

                    <ElEmpty
                      v-else
                      :description="$t('ai-platform.workflow.panels.dbSql.testEmptyHint')"
                      :image-size="72"
                    />
                  </div>
                </ElScrollbar>
              </div>
            </div>
          </div>
        </template>
      </SqlEditorWorkspace>
    </div>
  </ZqDialog>
</template>

<style scoped>
:deep(.el-splitter-bar__dragger)::before,
:deep(.el-splitter-bar__dragger)::after {
  background-color: transparent !important;
}
:deep(.db-sql-editor-dialog.is-fullscreen .el-dialog__body) {
  height: calc(100vh - 84px);
  overflow: hidden;
}

:deep(.el-splitter-bar__collapse-icon) {
  background: transparent !important;
  opacity: 0 !important;
}
</style>
