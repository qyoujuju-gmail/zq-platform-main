<script setup lang="ts">
import { computed } from 'vue';

import { Plus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCheckbox,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
} from 'element-plus';

interface IndexDefinition {
  name: string;
  type: string;
  columns: string[];
  unique: boolean;
}

interface FieldDefinition {
  name: string;
}

interface Props {
  indexes: IndexDefinition[];
  fields: FieldDefinition[];
  disabled?: boolean;
  dbType?: string;
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
  dbType: 'postgresql',
});

const emit = defineEmits<{
  'update:indexes': [indexes: IndexDefinition[]];
}>();

function normalizeDbType(dbType: string): string {
  const db = (dbType || 'postgresql').toLowerCase();
  if (db === 'sql server' || db === 'mssql') {
    return 'sqlserver';
  }
  return db;
}

const indexTypeOptions = computed(() => {
  const db = normalizeDbType(props.dbType);

  const optionsByDb: Record<string, Array<{ label: string; value: string }>> = {
    postgresql: [
      { label: $t('database-manager.indexTypes.btree'), value: 'btree' },
      { label: $t('database-manager.indexTypes.hash'), value: 'hash' },
      { label: $t('database-manager.indexTypes.gin'), value: 'gin' },
      { label: $t('database-manager.indexTypes.gist'), value: 'gist' },
      { label: $t('database-manager.indexTypes.brin'), value: 'brin' },
    ],
    mysql: [
      { label: $t('database-manager.indexTypes.btree'), value: 'btree' },
      { label: $t('database-manager.indexTypes.hash'), value: 'hash' },
    ],
    sqlserver: [
      {
        label: $t('database-manager.indexTypes.nonclustered'),
        value: 'nonclustered',
      },
      {
        label: $t('database-manager.indexTypes.clustered'),
        value: 'clustered',
      },
      { label: $t('database-manager.indexTypes.hash'), value: 'hash' },
    ],
    oracle: [
      { label: $t('database-manager.indexTypes.normal'), value: 'normal' },
      { label: $t('database-manager.indexTypes.bitmap'), value: 'bitmap' },
    ],
  };

  return optionsByDb[db] || optionsByDb.postgresql;
});

const showIndexTypeColumn = computed(() => indexTypeOptions.value.length > 0);

const defaultIndexType = computed(
  () => indexTypeOptions.value[0]?.value || 'btree',
);

const localIndexes = computed({
  get: () => props.indexes,
  set: (value) => emit('update:indexes', value),
});

function addIndex() {
  const newIndex: IndexDefinition = {
    name: '',
    type: defaultIndexType.value,
    columns: [],
    unique: false,
  };
  localIndexes.value = [...localIndexes.value, newIndex];
}

function deleteIndex(index: number) {
  localIndexes.value = localIndexes.value.filter((_, i) => i !== index);
  ElMessage.success($t('database-manager.indexDeleted'));
}
</script>

<template>
  <div class="index-editor">
    <div class="mb-3 flex items-center justify-between">
      <div class="text-sm font-semibold">
        {{ $t('database-manager.indexList') }}
      </div>
      <ElButton
        type="primary"
        size="small"
        @click="addIndex"
        :disabled="disabled"
      >
        <Plus :size="14" />
        <span class="ml-1">{{ $t('database-manager.addIndex') }}</span>
      </ElButton>
    </div>

    <ElTable :data="localIndexes" border stripe max-height="400">
      <ElTableColumn
        :label="$t('database-manager.serialNumber')"
        width="60"
        align="center"
      >
        <template #default="{ $index }">
          {{ $index + 1 }}
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.indexName')" width="200">
        <template #default="{ row }">
          <ElInput
            v-model="row.name"
            :placeholder="$t('database-manager.indexNamePlaceholder')"
            size="small"
          />
        </template>
      </ElTableColumn>

      <ElTableColumn
        v-if="showIndexTypeColumn"
        :label="$t('database-manager.indexType')"
        width="130"
      >
        <template #default="{ row }">
          <ElSelect
            v-model="row.type"
            :placeholder="$t('database-manager.typePlaceholder')"
            size="small"
          >
            <ElOption
              v-for="type in indexTypeOptions"
              :key="type.value"
              :label="type.label"
              :value="type.value"
            />
          </ElSelect>
        </template>
      </ElTableColumn>

      <ElTableColumn :label="$t('database-manager.field')" min-width="200">
        <template #default="{ row }">
          <ElSelect
            v-model="row.columns"
            multiple
            :placeholder="$t('database-manager.selectFields')"
            size="small"
            style="width: 100%"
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

      <ElTableColumn
        :label="$t('database-manager.unique')"
        width="80"
        align="center"
      >
        <template #default="{ row }">
          <ElCheckbox v-model="row.unique" />
        </template>
      </ElTableColumn>

      <ElTableColumn
        :label="$t('database-manager.operation')"
        width="80"
        fixed="right"
        align="center"
      >
        <template #default="{ $index }">
          <ElButton size="small" type="danger" @click="deleteIndex($index)">
            <Trash :size="14" />
          </ElButton>
        </template>
      </ElTableColumn>
    </ElTable>

    <div
      v-if="localIndexes.length === 0"
      class="py-8 text-center text-gray-400"
    >
      {{ $t('database-manager.noIndexes') }}
    </div>
  </div>
</template>
