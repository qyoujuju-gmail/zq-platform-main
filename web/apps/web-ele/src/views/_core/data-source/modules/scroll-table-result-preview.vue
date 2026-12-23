<script setup lang="ts">
import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElScrollbar, ElTable, ElTableColumn } from 'element-plus';

const props = defineProps<{
  data: unknown;
}>();

interface PreviewColumn {
  label: string;
  prop: string;
}

const preview = computed(() => {
  const raw = props.data;
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return null;
  }

  const record = raw as { dataset?: unknown; header?: unknown };
  const dataset = Array.isArray(record.dataset) ? record.dataset : [];
  const header = Array.isArray(record.header)
    ? record.header.map((item) => String(item ?? ''))
    : [];

  const columnCount = Math.max(
    header.length,
    ...dataset.map((row) => (Array.isArray(row) ? row.length : 0)),
    0,
  );

  if (columnCount === 0) {
    return { columns: [] as PreviewColumn[], rows: [] as Record<string, string>[] };
  }

  const columns: PreviewColumn[] = Array.from({ length: columnCount }, (_, i) => ({
    prop: `col_${i}`,
    label: header[i] || `${$t('data-source.tableColumnFallback')}${i + 1}`,
  }));

  const rows = dataset
    .filter((row) => Array.isArray(row))
    .map((row) => {
      const cells = row as unknown[];
      const record: Record<string, string> = {};
      columns.forEach((col, i) => {
        const value = cells[i];
        record[col.prop] = value === null || value === undefined ? '' : String(value);
      });
      return record;
    });

  return { columns, rows };
});
</script>

<template>
  <ElScrollbar
    v-if="preview && preview.rows.length > 0"
    class="h-full w-full"
  >
    <ElTable
      :data="preview.rows"
      border
      stripe
      size="small"
      class="w-full"
    >
      <ElTableColumn
        v-for="col in preview.columns"
        :key="col.prop"
        :prop="col.prop"
        :label="col.label"
        min-width="120"
        show-overflow-tooltip
      />
    </ElTable>
  </ElScrollbar>
  <div
    v-else
    class="text-muted-foreground flex h-full items-center justify-center text-sm"
  >
    {{ $t('data-source.noData') }}
  </div>
</template>
