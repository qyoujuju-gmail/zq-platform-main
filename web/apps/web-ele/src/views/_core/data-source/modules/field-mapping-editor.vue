<script setup lang="ts">
import { nextTick, ref, watch } from 'vue';

import { CirclePlus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput } from 'element-plus';

import { createRowId } from './create-row-id';

const mapping = defineModel<Record<string, string>>({ default: () => ({}) });

interface MappingRow {
  id: string;
  source: string;
  target: string;
}

function newRow(source = '', target = ''): MappingRow {
  return {
    id: createRowId('map'),
    source,
    target,
  };
}

const rows = ref<MappingRow[]>([newRow()]);
let syncingFromModel = false;

function buildRowsFromModel(): MappingRow[] {
  const entries = Object.entries(mapping.value ?? {});
  if (entries.length === 0) {
    return [newRow()];
  }
  return entries.map(([source, target]) => newRow(source, target));
}

function rowsToMapping(): Record<string, string> {
  const next: Record<string, string> = {};
  for (const row of rows.value) {
    const source = row.source.trim();
    if (source) {
      next[source] = row.target;
    }
  }
  return next;
}

function syncToModel() {
  mapping.value = rowsToMapping();
}

function isMappingSyncedWithRows(): boolean {
  return (
    JSON.stringify(mapping.value ?? {}) === JSON.stringify(rowsToMapping())
  );
}

watch(
  mapping,
  () => {
    if (syncingFromModel || isMappingSyncedWithRows()) return;
    rows.value = buildRowsFromModel();
  },
  { immediate: true, deep: true },
);

watch(
  rows,
  async () => {
    syncingFromModel = true;
    syncToModel();
    await nextTick();
    syncingFromModel = false;
  },
  { deep: true },
);

function addRow() {
  rows.value.push(newRow());
}

function removeRow(index: number) {
  if (rows.value.length <= 1) {
    rows.value = [newRow()];
    return;
  }
  rows.value.splice(index, 1);
}
</script>

<template>
  <div class="paired-fields-editor w-full">
    <div
      class="paired-fields-editor__head text-muted-foreground mb-2 grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_32px] gap-2 text-xs"
    >
      <span>{{ $t('data-source.originalField') }}</span>
      <span>{{ $t('data-source.mappedField') }}</span>
      <span />
    </div>
    <div
      v-for="(row, index) in rows"
      :key="row.id"
      class="paired-fields-editor__row mb-2 grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_32px] items-center gap-2"
    >
      <ElInput
        v-model="row.source"
        clearable
        :placeholder="$t('data-source.fieldMappingSourcePlaceholder')"
        class="w-full"
      />
      <ElInput
        v-model="row.target"
        clearable
        :placeholder="$t('data-source.fieldMappingTargetPlaceholder')"
        class="w-full"
      />
      <ElButton
        type="danger"
        :icon="Trash"
        circle
        size="small"
        :disabled="rows.length <= 1 && !row.source && !row.target"
        @click="removeRow(index)"
      />
    </div>
    <ElButton
      type="primary"
      link
      :icon="CirclePlus"
      class="paired-fields-editor__add"
      @click="addRow"
    >
      {{ $t('data-source.addMapping') }}
    </ElButton>
    <p class="paired-fields-editor__tip text-muted-foreground mt-2 text-xs">
      {{ $t('data-source.fieldMappingTip') }}
    </p>
  </div>
</template>
