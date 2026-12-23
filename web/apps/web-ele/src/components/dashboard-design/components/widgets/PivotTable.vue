<script setup lang="ts">
import type { DashboardWidget } from '../../store/dashboardDesignStore';

import { computed } from 'vue';

defineOptions({ name: 'PivotTable' });

const props = defineProps<{
  isDesignMode?: boolean;
  widget: DashboardWidget;
}>();

interface MetricDef {
  field: string;
  label?: string;
  precision?: number | string;
  unit?: string;
}

interface ColorRule {
  field: string;
  rowBg?: string;
  tagColor?: string;
  value: string;
}

interface DimCell {
  field: string;
  rowspan: number;
  value: string;
}

interface BodyRow {
  cells: Array<Array<{ metric: MetricDef; value: number }>>;
  dimCells: Array<DimCell | null>;
  rule?: ColorRule;
}

const p = computed<Record<string, any>>(() => props.widget.props || {});

const rawData = computed<any[]>(() =>
  Array.isArray(p.value.data) ? p.value.data : [],
);

const rowFields = computed<string[]>(() => {
  const rf = p.value.rowFields;
  if (Array.isArray(rf)) {
    return rf.map((f: any) => String(f || '').trim()).filter(Boolean);
  }
  if (typeof rf === 'string') {
    return rf
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
  }
  return [];
});

const columnField = computed(() => String(p.value.columnField || '').trim());

const fieldLabels = computed<Record<string, string>>(() =>
  p.value.fieldLabels && typeof p.value.fieldLabels === 'object'
    ? p.value.fieldLabels
    : {},
);

function labelOf(field: string): string {
  return fieldLabels.value[field] || field;
}

const metrics = computed<MetricDef[]>(() => {
  const ms = p.value.metrics;
  if (Array.isArray(ms) && ms.length > 0) {
    return ms
      .map((m: any) =>
        typeof m === 'string'
          ? { field: m }
          : {
              field: String(m.field || ''),
              label: m.label,
              unit: m.unit,
              precision: m.precision,
            },
      )
      .filter((m: MetricDef) => m.field);
  }
  // 未配置指标时，自动取数值型字段
  const exclude = new Set([...rowFields.value, columnField.value]);
  const fields = new Set<string>();
  for (const row of rawData.value) {
    for (const key of Object.keys(row || {})) {
      if (!exclude.has(key) && typeof row[key] === 'number') {
        fields.add(key);
      }
    }
  }
  return [...fields].map((field) => ({ field }));
});

const colorRules = computed<ColorRule[]>(() =>
  Array.isArray(p.value.colorRules) ? p.value.colorRules : [],
);

function num(v: any): number {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

/** 动态列（列维度取值，按配置的顺序） */
const columnValues = computed<string[]>(() => {
  const cf = columnField.value;
  if (!cf) return [];
  const seen: string[] = [];
  const set = new Set<string>();
  for (const row of rawData.value) {
    const v = row?.[cf];
    if (v === null || v === undefined || v === '') continue;
    const s = String(v);
    if (!set.has(s)) {
      set.add(s);
      seen.push(s);
    }
  }
  const order = String(p.value.columnOrder || 'firstSeen');
  if (order === 'asc') {
    return [...seen].sort((a, b) => a.localeCompare(b, 'zh-CN'));
  }
  if (order === 'desc') {
    return [...seen].sort((a, b) => b.localeCompare(a, 'zh-CN'));
  }
  return seen;
});

const effectiveColumns = computed<string[]>(() =>
  columnField.value ? columnValues.value : ['__single__'],
);

/** 行分组聚合：行维度组合 -> 列取值 -> 指标求和 */
const groups = computed<
  Array<{ colMap: Record<string, Record<string, number>>; dims: string[] }>
>(() => {
  const gs: Array<{
    colMap: Record<string, Record<string, number>>;
    dims: string[];
  }> = [];
  const index = new Map<string, number>();
  const rfs = rowFields.value;
  const cf = columnField.value;
  for (const row of rawData.value) {
    const dims = rfs.map((f) => {
      const v = row?.[f];
      return v === null || v === undefined ? '' : String(v);
    });
    const key = JSON.stringify(dims);
    let gi = index.get(key);
    if (gi === undefined) {
      gi = gs.length;
      index.set(key, gi);
      gs.push({ colMap: {}, dims });
    }
    const group = gs[gi]!;
    const rawCol = cf ? row?.[cf] : '__single__';
    const colKey =
      rawCol === null || rawCol === undefined ? '' : String(rawCol);
    const bucket =
      group.colMap[colKey] || (group.colMap[colKey] = {});
    for (const m of metrics.value) {
      bucket[m.field] = num(bucket[m.field]) + num(row?.[m.field]);
    }
  }
  return gs;
});

/** 行维度单元格：相邻相同值合并（rowspan），逐级嵌套 */
const bodyRows = computed<BodyRow[]>(() => {
  const rfs = rowFields.value;
  const gs = groups.value;
  const merge = p.value.rowMerge !== false;
  const rules = colorRules.value;
  return gs.map((g, ri) => {
    const dimCells: Array<DimCell | null> = [];
    for (let k = 0; k < rfs.length; k++) {
      let hidden = false;
      if (merge && ri > 0) {
        hidden = true;
        for (let d = 0; d <= k; d++) {
          if (gs[ri - 1]!.dims[d] !== g.dims[d]) {
            hidden = false;
            break;
          }
        }
      }
      if (hidden) {
        dimCells.push(null);
        continue;
      }
      let span = 1;
      if (merge) {
        for (let rj = ri + 1; rj < gs.length; rj++) {
          let same = true;
          for (let d = 0; d <= k; d++) {
            if (gs[rj]!.dims[d] !== g.dims[d]) {
              same = false;
              break;
            }
          }
          if (!same) break;
          span++;
        }
      }
      dimCells.push({
        field: rfs[k]!,
        rowspan: span,
        value: g.dims[k] || '',
      });
    }
    let rule: ColorRule | undefined;
    for (const rr of rules) {
      const di = rfs.indexOf(String(rr.field));
      if (di >= 0 && String(g.dims[di] ?? '') === String(rr.value ?? '')) {
        rule = rr;
        break;
      }
    }
    const cells = effectiveColumns.value.map((cv) =>
      metrics.value.map((m) => ({
        metric: m,
        value: num((g.colMap[cv] || {})[m.field]),
      })),
    );
    return { cells, dimCells, rule };
  });
});

const totalRow = computed<Record<string, Record<string, number>>>(() => {
  const totals: Record<string, Record<string, number>> = {};
  for (const cv of effectiveColumns.value) {
    totals[cv] = {};
    for (const m of metrics.value) {
      let sum = 0;
      for (const g of groups.value) {
        sum += num((g.colMap[cv] || {})[m.field]);
      }
      totals[cv][m.field] = sum;
    }
  }
  return totals;
});

function metricLabel(m: MetricDef): string {
  const base = m.label || m.field;
  return m.unit ? `${base}(${m.unit})` : base;
}

function formatValue(v: number, m: MetricDef): string {
  const n = num(v);
  if (
    m.precision !== undefined &&
    m.precision !== null &&
    m.precision !== ''
  ) {
    return n.toFixed(Number(m.precision));
  }
  if (Number.isInteger(n)) return String(n);
  return String(Math.round(n * 1000) / 1000);
}

function rowStyle(row: BodyRow): Record<string, string> {
  return row.rule?.rowBg ? { '--pv-row-bg': row.rule.rowBg } : {};
}

const sizeClass = computed(() => `pv-size-${p.value.size || 'default'}`);
</script>

<template>
  <div class="pivot-table-widget">
    <div v-if="widget.props.title" class="pv-title">
      {{ widget.props.title }}
    </div>

    <div v-if="bodyRows.length" class="pv-table-wrap">
      <table
        class="pv-table"
        :class="[
          sizeClass,
          {
            'pv-bordered': widget.props.border !== false,
            'pv-stripe': widget.props.stripe,
          },
        ]"
      >
        <thead v-if="widget.props.showHeader !== false">
          <template v-if="columnField">
            <tr>
              <th
                v-for="f in rowFields"
                :key="`h-${f}`"
                :rowspan="2"
                class="pv-left"
              >
                {{ labelOf(f) }}
              </th>
              <th
                v-for="cv in effectiveColumns"
                :key="`gh-${cv}`"
                :colspan="metrics.length"
              >
                {{ cv }}
              </th>
            </tr>
            <tr>
              <template v-for="cv in effectiveColumns" :key="`mh-${cv}`">
                <th v-for="m in metrics" :key="`m-${cv}-${m.field}`">
                  {{ metricLabel(m) }}
                </th>
              </template>
            </tr>
          </template>
          <template v-else>
            <tr>
              <th v-for="f in rowFields" :key="`h-${f}`" class="pv-left">
                {{ labelOf(f) }}
              </th>
              <th v-for="m in metrics" :key="`m-${m.field}`">
                {{ metricLabel(m) }}
              </th>
            </tr>
          </template>
        </thead>
        <tbody>
          <tr
            v-for="(row, ri) in bodyRows"
            :key="`r-${ri}`"
            :style="rowStyle(row)"
          >
            <template
              v-for="(dc, di) in row.dimCells"
              :key="`d-${ri}-${di}`"
            >
              <td
                v-if="dc"
                :rowspan="dc.rowspan"
                class="pv-dim"
                :class="{ 'pv-left': di === 0 }"
              >
                <template
                  v-if="
                    row.rule &&
                    row.rule.tagColor &&
                    row.rule.field === dc.field
                  "
                >
                  <span
                    class="pv-tag"
                    :style="{ background: row.rule.tagColor }"
                  >
                    {{ dc.value }}
                  </span>
                </template>
                <template v-else>{{ dc.value }}</template>
              </td>
            </template>
            <template
              v-for="(mcellList, ci) in row.cells"
              :key="`c-${ri}-${ci}`"
            >
              <td
                v-for="mc in mcellList"
                :key="`v-${ri}-${ci}-${mc.metric.field}`"
                class="pv-num"
              >
                {{ formatValue(mc.value, mc.metric) }}
              </td>
            </template>
          </tr>
        </tbody>
        <tfoot v-if="widget.props.showTotalRow !== false">
          <tr class="pv-total">
            <td :colspan="rowFields.length || 1" class="pv-left">合计</td>
            <template
              v-for="cv in effectiveColumns"
              :key="`tf-${cv}`"
            >
              <td
                v-for="m in metrics"
                :key="`tfv-${cv}-${m.field}`"
                class="pv-num"
              >
                {{ formatValue(totalRow[cv]?.[m.field] ?? 0, m) }}
              </td>
            </template>
          </tr>
        </tfoot>
      </table>
    </div>
    <div v-else class="pv-empty">
      {{ widget.props.emptyText || '暂无数据' }}
    </div>
  </div>
</template>

<style scoped>
.pivot-table-widget {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  padding: 12px;
  box-sizing: border-box;
}
.pv-title {
  flex-shrink: 0;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-regular);
}
.pv-table-wrap {
  flex: 1;
  min-height: 0;
  overflow: auto;
}
.pv-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  color: var(--el-text-color-primary);
}
.pv-table th,
.pv-table td {
  padding: 6px 10px;
  text-align: center;
  white-space: nowrap;
}
.pv-table.pv-bordered th,
.pv-table.pv-bordered td {
  border: 1px solid var(--el-border-color-lighter);
}
.pv-table.pv-bordered thead th {
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.pv-table thead th {
  background: var(--el-fill-color-light);
  font-weight: 600;
}
.pv-table td {
  background: var(--pv-row-bg, transparent);
}
.pv-table td.pv-left,
.pv-table th.pv-left {
  text-align: left;
}
.pv-table td.pv-num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.pv-table tbody tr:hover td {
  filter: brightness(0.97);
}
.pv-tag {
  display: inline-block;
  min-width: 56px;
  padding: 2px 10px;
  border-radius: 10px;
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  line-height: 18px;
  text-align: center;
}
.pv-total td {
  background: var(--el-fill-color-lighter);
  font-weight: 600;
}
.pv-table.pv-stripe tbody tr:nth-child(even) td {
  background: var(--pv-row-bg, var(--el-fill-color-lighter));
}
.pv-size-small th,
.pv-size-small td {
  padding: 4px 8px;
  font-size: 12px;
}
.pv-size-large th,
.pv-size-large td {
  padding: 10px 14px;
  font-size: 14px;
}
.pv-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  min-height: 80px;
}
</style>
