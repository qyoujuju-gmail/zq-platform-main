<script lang="ts" setup>
import type {
  SqlAiConfig,
  TableFieldInfo,
  TableRelation,
} from '#/api/core/data-source';
import type {
  DbConfigInfo,
  SelectedTableInfo,
  TableRelation as TableRelationType,
} from '#/views/ai-platform/workflow/editor/components/TableSelectModal.vue';

import { computed, ref, watch } from 'vue';

import { ChevronDown, Database } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCollapseTransition,
  ElSwitch,
  ElTag,
} from 'element-plus';

import TableSelectModal from '#/views/ai-platform/workflow/editor/components/TableSelectModal.vue';

export interface SqlAiContextConfig {
  dbConnection: string;
  database: string;
  schemaName: string;
  selectedTables: string[];
  tableFields: Record<string, TableFieldInfo[]>;
  tableRelations: TableRelation[];
  includeRelations: boolean;
}

const props = defineProps<{
  dbConnection?: string;
  dbDatabase?: string;
  dbSchema?: string;
  initialConfig?: SqlAiConfig | null;
  collapsed?: boolean;
}>();

const emit = defineEmits<{
  'config-change': [config: SqlAiConfig];
  'context-change': [
    context: { database?: string; dbName: string; schema?: string },
  ];
  'update:collapsed': [value: boolean];
}>();

const panelCollapsed = computed({
  get: () => props.collapsed ?? false,
  set: (value: boolean) => emit('update:collapsed', value),
});

const tableSelectVisible = ref(false);
const dbConfig = ref<DbConfigInfo | null>(null);
const selectedTables = ref<string[]>([]);
const tableFields = ref<Record<string, TableFieldInfo[]>>({});
const tableRelations = ref<TableRelation[]>([]);
const includeRelations = ref(true);

const selectedTableCount = computed(() => selectedTables.value.length);

function toPersistedConfig(): SqlAiConfig {
  return {
    selected_tables: [...selectedTables.value],
    table_fields: JSON.parse(JSON.stringify(tableFields.value || {})),
    table_relations: JSON.parse(JSON.stringify(tableRelations.value || [])),
    include_table_relations: includeRelations.value,
  };
}

function emitConfigChange() {
  emit('config-change', toPersistedConfig());
}

function buildDbConfig(
  config?: SqlAiConfig | null,
  context?: { database?: string; dbName?: string; schema?: string },
): DbConfigInfo | null {
  if (!config?.selected_tables?.length && !props.dbConnection) {
    return null;
  }
  return {
    dbName: context?.dbName || props.dbConnection || 'default',
    dbType: '',
    database: context?.database || props.dbDatabase || '',
    schema: context?.schema || props.dbSchema || undefined,
  };
}

function applyPersistedConfig(config?: SqlAiConfig | null) {
  if (!config) {
    clearAllTables({ silent: true });
    includeRelations.value = true;
    return;
  }

  selectedTables.value = [...(config.selected_tables || [])];
  tableFields.value = JSON.parse(JSON.stringify(config.table_fields || {}));
  tableRelations.value = JSON.parse(JSON.stringify(config.table_relations || []));
  includeRelations.value = config.include_table_relations !== false;

  if (selectedTables.value.length > 0) {
    dbConfig.value = buildDbConfig(config);
  } else {
    dbConfig.value = null;
  }
}

function handleTableSelect(
  tables: SelectedTableInfo[],
  config: DbConfigInfo,
  relations: TableRelationType[],
) {
  dbConfig.value = config;
  selectedTables.value = tables.map((t) => t.tableName);

  const fields: Record<string, TableFieldInfo[]> = {};
  tables.forEach((t) => {
    fields[t.tableName] = t.fields.map((f) => ({
      name: f.name,
      type: f.type,
      comment: f.comment,
      isPrimaryKey: f.isPrimaryKey,
    }));
  });
  tableFields.value = fields;

  tableRelations.value = relations.map((r) => ({
    id: r.id,
    sourceTable: r.sourceTable,
    sourceField: r.sourceField,
    targetTable: r.targetTable,
    targetField: r.targetField,
    relationType: r.relationType,
  }));

  emit('context-change', {
    dbName: config.dbName,
    database: config.database,
    schema: config.schema,
  });
  emitConfigChange();
}

function removeTable(tableName: string) {
  selectedTables.value = selectedTables.value.filter((t) => t !== tableName);
  delete tableFields.value[tableName];
  tableRelations.value = tableRelations.value.filter(
    (r) => r.sourceTable !== tableName && r.targetTable !== tableName,
  );
  if (selectedTables.value.length === 0) {
    dbConfig.value = null;
  }
  emitConfigChange();
}

function clearAllTables(options?: { silent?: boolean }) {
  selectedTables.value = [];
  tableFields.value = {};
  tableRelations.value = [];
  dbConfig.value = null;
  if (!options?.silent) {
    emitConfigChange();
  }
}

function resetContext() {
  tableSelectVisible.value = false;
  clearAllTables();
  includeRelations.value = true;
}

function getConfig(): SqlAiContextConfig {
  return {
    dbConnection: dbConfig.value?.dbName || props.dbConnection || 'default',
    database: dbConfig.value?.database || props.dbDatabase || '',
    schemaName: dbConfig.value?.schema || props.dbSchema || '',
    selectedTables: selectedTables.value,
    tableFields: tableFields.value,
    tableRelations: tableRelations.value,
    includeRelations: includeRelations.value,
  };
}

watch(includeRelations, () => {
  if (selectedTables.value.length > 0) {
    emitConfigChange();
  }
});

watch(
  () => props.initialConfig,
  (config) => {
    applyPersistedConfig(config);
  },
  { immediate: true, deep: true },
);

watch(
  () => [props.dbConnection, props.dbDatabase, props.dbSchema] as const,
  ([dbConnection, dbDatabase, dbSchema]) => {
    if (!selectedTables.value.length || !dbConfig.value) return;
    dbConfig.value = {
      ...dbConfig.value,
      dbName: dbConnection || dbConfig.value.dbName,
      database: dbDatabase || dbConfig.value.database,
      schema: dbSchema || dbConfig.value.schema,
    };
  },
);

defineExpose({
  getConfig,
  resetContext,
  applyPersistedConfig,
  selectedTableCount,
});
</script>

<template>
  <div class="border-border border-b">
    <button
      type="button"
      class="hover:bg-muted/50 flex w-full items-center justify-between px-3 py-2 text-left"
      @click="panelCollapsed = !panelCollapsed"
    >
      <span class="text-sm font-medium">
        {{ $t('data-source.sqlScriptAI.contextTitle') }}
      </span>
      <ChevronDown
        class="h-4 w-4 transition-transform"
        :class="panelCollapsed ? '' : 'rotate-180'"
      />
    </button>

    <ElCollapseTransition>
      <div v-show="!panelCollapsed" class="px-3 pb-3">
        <div class="flex items-center gap-3 overflow-hidden py-1">
          <div class="flex flex-shrink-0 items-center gap-2">
            <span class="text-muted-foreground whitespace-nowrap text-xs">{{
              $t('data-source.sqlScriptAI.includeTableRelationsLabel')
            }}</span>
            <ElSwitch v-model="includeRelations" size="small" />
          </div>

          <ElButton
            type="primary"
            plain
            size="small"
            class="flex-shrink-0"
            @click="tableSelectVisible = true"
          >
            <Database class="mr-1 h-4 w-4" />
            {{
              selectedTableCount > 0
                ? $t('data-source.modifySelection')
                : $t('data-source.selectTable')
            }}
          </ElButton>

          <template v-if="selectedTableCount > 0">
            <span class="text-muted-foreground min-w-0 flex-1 truncate text-xs">
              {{ $t('data-source.selectedTables', { count: selectedTableCount }) }}
            </span>
            <ElButton
              link
              size="small"
              type="danger"
              class="flex-shrink-0"
              @click="clearAllTables"
            >
              {{ $t('data-source.clear') }}
            </ElButton>
          </template>
        </div>

        <div v-if="dbConfig" class="bg-muted mt-2 rounded px-3 py-2">
          <div class="text-muted-foreground text-xs">
            <span class="font-medium">{{
              dbConfig.database || dbConfig.dbName
            }}</span>
            <span v-if="dbConfig.schema">.{{ dbConfig.schema }}</span>
            <span v-if="dbConfig.dbType" class="text-muted-foreground ml-2"
              >({{ dbConfig.dbType }})</span
            >
          </div>
        </div>

        <div v-if="selectedTableCount > 0" class="mt-2 flex flex-wrap gap-1">
          <ElTag
            v-for="tableName in selectedTables"
            :key="tableName"
            closable
            size="small"
            @close="removeTable(tableName)"
          >
            {{ tableName }}
          </ElTag>
        </div>

        <div
          v-if="tableRelations.length > 0"
          class="bg-muted/50 mt-2 rounded px-3 py-2"
        >
          <div class="text-muted-foreground text-xs">
            {{
              $t('data-source.tableRelationsCount', {
                count: tableRelations.length,
              })
            }}
          </div>
        </div>
      </div>
    </ElCollapseTransition>

    <TableSelectModal
      v-model:visible="tableSelectVisible"
      :selected-tables="selectedTables"
      :table-fields="tableFields"
      :db-config="dbConfig || undefined"
      :table-relations="tableRelations"
      relations-optional
      @select="handleTableSelect"
    />
  </div>
</template>
