<script setup lang="ts">
import type { DatabaseConfig } from '#/api/core/database-manager';

import { computed, onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElInput, ElOption, ElSelect, ElTooltip } from 'element-plus';

import {
  getDatabaseConfigsApi,
  getDatabasesApi,
  getSchemasApi,
} from '#/api/core/database-manager';
import {
  hasSchemaLayer,
  isOracleLikeDbType,
  normalizeDbType,
  supportsDatabaseCatalog,
} from '#/views/_core/database-manager/utils/db-type-capabilities';

export interface DbContextValue {
  dbName: string;
  dbType?: string;
  database?: string;
  schema?: string;
}

const props = withDefaults(
  defineProps<{
    modelValue: DbContextValue;
    size?: 'default' | 'large' | 'small';
    /** 紧凑模式：不换行、不撑满，适合编辑器顶栏右侧 */
    compact?: boolean;
  }>(),
  {
    size: 'small',
    compact: false,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: DbContextValue];
  change: [value: DbContextValue];
}>();

const loadingConnections = ref(false);
const loadingDatabases = ref(false);
const loadingSchemas = ref(false);
const connections = ref<DatabaseConfig[]>([]);
const databaseOptions = ref<Array<{ name: string }>>([]);
const schemaOptions = ref<Array<{ name: string }>>([]);
const oracleLikeDatabase = ref('');

const currentConnection = computed(() =>
  connections.value.find((item) => item.db_name === props.modelValue.dbName),
);

const resolvedDbType = computed(
  () =>
    normalizeDbType(
      props.modelValue.dbType || currentConnection.value?.db_type || 'postgresql',
    ),
);

const showDatabaseSelect = computed(() =>
  supportsDatabaseCatalog(resolvedDbType.value),
);

const showFixedDatabase = computed(() =>
  isOracleLikeDbType(resolvedDbType.value),
);

const fixedDatabaseName = computed(
  () =>
    props.modelValue.database ||
    currentConnection.value?.database ||
    oracleLikeDatabase.value ||
    '',
);

const resolvedOracleLikeDatabase = computed(
  () =>
    currentConnection.value?.database ||
    oracleLikeDatabase.value ||
    '',
);

const showSchemaSelect = computed(() => hasSchemaLayer(resolvedDbType.value));

const schemaDatabaseParam = computed(() => {
  if (showDatabaseSelect.value) {
    return props.modelValue.database || '';
  }
  return (
    props.modelValue.database ||
    resolvedOracleLikeDatabase.value ||
    ''
  );
});

const schemaSelectEnabled = computed(() => {
  if (!showSchemaSelect.value) return false;
  if (showDatabaseSelect.value) return !!props.modelValue.database;
  return !!schemaDatabaseParam.value;
});

function buildNextContext(patch: Partial<DbContextValue>): DbContextValue {
  const next: DbContextValue = {
    dbName: props.modelValue.dbName || 'default',
    dbType: props.modelValue.dbType,
    database: props.modelValue.database,
    schema: props.modelValue.schema,
    ...patch,
  };

  const conn = connections.value.find((item) => item.db_name === next.dbName);
  if (conn) {
    next.dbType = conn.db_type;
  }
  next.dbType = normalizeDbType(next.dbType || 'postgresql');

  if (
    isOracleLikeDbType(next.dbType) &&
    !next.database
  ) {
    next.database =
      conn?.database ||
      oracleLikeDatabase.value ||
      '';
  }

  if (patch.dbName !== undefined && patch.dbName !== props.modelValue.dbName) {
    if (isOracleLikeDbType(next.dbType)) {
      next.database =
        conn?.database ||
        oracleLikeDatabase.value ||
        '';
      next.schema = '';
    } else if (supportsDatabaseCatalog(next.dbType)) {
      next.database = '';
      next.schema = '';
    } else {
      next.database = '';
      next.schema = '';
    }
  }

  if (
    patch.database !== undefined &&
    patch.database !== props.modelValue.database
  ) {
    next.schema = '';
  }

  return next;
}

function emitContext(patch: Partial<DbContextValue>) {
  const next = buildNextContext(patch);
  emit('update:modelValue', next);
  emit('change', next);
}

async function loadConnections() {
  loadingConnections.value = true;
  try {
    connections.value = await getDatabaseConfigsApi();
  } catch (error) {
    console.error('Failed to load database connections:', error);
    connections.value = [];
  } finally {
    loadingConnections.value = false;
  }
}

async function loadDatabaseOptions(dbName: string, dbType: string) {
  if (!dbName || !supportsDatabaseCatalog(dbType)) {
    databaseOptions.value = [];
    return;
  }
  loadingDatabases.value = true;
  try {
    databaseOptions.value = await getDatabasesApi(dbName);
  } catch (error) {
    console.error('Failed to load databases:', error);
    databaseOptions.value = [];
  } finally {
    loadingDatabases.value = false;
  }
}

async function loadOracleLikeDatabase(dbName: string, dbType: string) {
  if (!dbName || !isOracleLikeDbType(dbType)) {
    oracleLikeDatabase.value = '';
    return;
  }
  loadingDatabases.value = true;
  try {
    const databases = await getDatabasesApi(dbName);
    oracleLikeDatabase.value = databases[0]?.name || '';
  } catch (error) {
    console.error('Failed to load oracle-like database instance:', error);
    oracleLikeDatabase.value = '';
  } finally {
    loadingDatabases.value = false;
  }
}

async function loadSchemaOptions(dbName: string, database: string) {
  if (!dbName || !database) {
    schemaOptions.value = [];
    return;
  }
  loadingSchemas.value = true;
  try {
    schemaOptions.value = await getSchemasApi(dbName, database);
  } catch (error) {
    console.error('Failed to load schemas:', error);
    schemaOptions.value = [];
  } finally {
    loadingSchemas.value = false;
  }
}

watch(
  () => [props.modelValue.dbName, resolvedDbType.value] as const,
  ([dbName, dbType]) => {
    if (isOracleLikeDbType(dbType)) {
      void loadOracleLikeDatabase(dbName || '', dbType);
      return;
    }
    oracleLikeDatabase.value = '';
    void loadDatabaseOptions(dbName || '', dbType);
  },
  { immediate: true },
);

watch(
  () =>
    [
      props.modelValue.dbName,
      schemaDatabaseParam.value,
      showSchemaSelect.value,
    ] as const,
  ([dbName, database, showSchema]) => {
    if (!showSchema || !dbName || !database) {
      schemaOptions.value = [];
      return;
    }
    void loadSchemaOptions(dbName, database);
  },
  { immediate: true },
);

watch(
  () => ({
    loading: loadingConnections.value,
    loadingDb: loadingDatabases.value,
    database: props.modelValue.database,
    dbType: resolvedDbType.value,
    resolved: fixedDatabaseName.value,
  }),
  ({ loading, loadingDb, database, dbType, resolved }) => {
    if (
      loading ||
      loadingDb ||
      !isOracleLikeDbType(dbType) ||
      !resolved ||
      database === resolved
    ) {
      return;
    }
    if (!database) {
      emitContext({ database: resolved });
    }
  },
  { immediate: true },
);

onMounted(loadConnections);
</script>

<template>
  <div
    class="flex min-w-0 items-center gap-1.5"
    :class="compact ? 'shrink-0 flex-nowrap' : 'flex-1 flex-wrap'"
  >
    <span class="text-sm font-medium shrink-0">
      {{ $t('data-source.dbSchema') }}:
    </span>

    <ElSelect
      :model-value="modelValue.dbName"
      :loading="loadingConnections"
      :size="size"
      filterable
      class="db-context-select db-context-select--connection"
      :placeholder="$t('data-source.dbContextConnectionPlaceholder')"
      @change="emitContext({ dbName: $event as string })"
    >
      <ElOption
        v-for="item in connections"
        :key="item.db_name"
        :label="item.display_name || item.name"
        :value="item.db_name"
      >
        <span>{{ item.display_name || item.name }}</span>
        <span class="text-muted-foreground ml-2 text-xs">({{ item.db_type }})</span>
      </ElOption>
    </ElSelect>

    <template v-if="showDatabaseSelect">
      <span class="text-muted-foreground text-xs">/</span>
      <ElSelect
        :model-value="modelValue.database || ''"
        :loading="loadingDatabases"
        :size="size"
        filterable
        clearable
        class="db-context-select db-context-select--database"
        :placeholder="$t('data-source.dbContextDatabasePlaceholder')"
        @change="emitContext({ database: ($event as string) || '' })"
      >
        <ElOption
          v-for="item in databaseOptions"
          :key="item.name"
          :label="item.name"
          :value="item.name"
        />
      </ElSelect>
    </template>

    <template v-else-if="showFixedDatabase">
      <span class="text-muted-foreground text-xs">/</span>
      <ElTooltip
        :content="$t('data-source.dbContextFixedDatabaseHint')"
        placement="bottom"
      >
        <ElInput
          :model-value="
            loadingDatabases && !fixedDatabaseName
              ? $t('data-source.loading')
              : fixedDatabaseName
          "
          :size="size"
          readonly
          class="db-context-select db-context-select--database db-context-fixed-database"
          :placeholder="$t('data-source.dbContextFixedDatabaseEmpty')"
        />
      </ElTooltip>
    </template>

    <template v-if="showSchemaSelect">
      <span class="text-muted-foreground text-xs">/</span>
      <ElSelect
        :model-value="modelValue.schema || ''"
        :loading="loadingSchemas"
        :disabled="!schemaSelectEnabled"
        :size="size"
        filterable
        clearable
        class="db-context-select db-context-select--schema"
        :placeholder="$t('data-source.dbContextSchemaPlaceholder')"
        @change="emitContext({ schema: ($event as string) || '' })"
      >
        <ElOption
          v-for="item in schemaOptions"
          :key="item.name"
          :label="item.name"
          :value="item.name"
        />
      </ElSelect>
    </template>
  </div>
</template>

<style scoped>
.db-context-select {
  min-width: 108px;
}

.db-context-select--connection {
  width: 148px;
}

.db-context-select--database {
  width: 132px;
}

.db-context-select--schema {
  width: 120px;
}

.db-context-fixed-database :deep(.el-input__wrapper) {
  cursor: default;
}
</style>
