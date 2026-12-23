<script setup lang="ts">
import { computed } from 'vue';

import { $t } from '@vben/locales';

import { ElAlert } from 'element-plus';

const props = defineProps<{
  resultType: string;
}>();

const DESC_KEYS: Record<string, string> = {
  list: 'data-source.resultTypeListDesc',
  paged: 'data-source.resultTypePagedDesc',
  tree: 'data-source.resultTypeTreeDesc',
  object: 'data-source.resultTypeObjectDesc',
  value: 'data-source.resultTypeValueDesc',
  'chart-axis': 'data-source.resultTypeChartAxisDesc',
  'chart-pie': 'data-source.resultTypeChartPieDesc',
  'chart-gauge': 'data-source.resultTypeChartGaugeDesc',
  'chart-radar': 'data-source.resultTypeChartRadarDesc',
  'chart-scatter': 'data-source.resultTypeChartScatterDesc',
  'chart-heatmap': 'data-source.resultTypeChartHeatmapDesc',
  'chart-table': 'data-source.resultTypeChartTableDesc',
};

const descKey = computed(() => DESC_KEYS[props.resultType] ?? '');
</script>

<template>
  <ElAlert
    v-if="descKey"
    type="primary"
    show-icon
    class="mb-4"
    :title="$t(descKey)"
  />
</template>
