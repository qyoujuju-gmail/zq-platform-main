<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';

import { CirclePlus, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElOption, ElSelect } from 'element-plus';

import { createRowId } from './create-row-id';

const props = withDefaults(
  defineProps<{
    /** 列头：数据字段 */
    fieldColumnLabel?: string;
    /** 列头：图例名称 / 表头名称 */
    nameColumnLabel?: string;
    /** 是否显示名称/表头列 */
    showNameColumn?: boolean;
    /** 自定义底部提示，不传则用默认图表系列提示 */
    tip?: string;
    /** 隐藏组件内置底部提示（由父级展示 tip 时） */
    hideBuiltinTip?: boolean;
    excludeFields?: string[];
    suggestions?: string[];
  }>(),
  {
    fieldColumnLabel: undefined,
    nameColumnLabel: undefined,
    showNameColumn: true,
    tip: undefined,
    hideBuiltinTip: false,
    excludeFields: () => [],
    suggestions: () => [],
  },
);

const fields = defineModel<string[]>('fields', { default: () => [] });
const names = defineModel<string[]>('names', { default: () => [] });

interface SeriesPair {
  id: string;
  field: string;
  name: string;
}

function newPair(field = '', name = ''): SeriesPair {
  return { id: createRowId('series'), field, name };
}

const pairs = ref<SeriesPair[]>([newPair()]);
let syncingFromModel = false;

function buildPairsFromModels(): SeriesPair[] {
  const fs = fields.value ?? [];
  const ns = names.value ?? [];
  const len = Math.max(fs.length, ns.length);
  if (len === 0) {
    return [newPair()];
  }
  return Array.from({ length: len }, (_, i) => newPair(fs[i] ?? '', ns[i] ?? ''));
}

function pairsToModels() {
  const valid = pairs.value.filter((p) => p.field.trim());
  fields.value = valid.map((p) => p.field.trim());
  names.value = valid.map((p) => p.name.trim());
}

function isSyncedWithModels(): boolean {
  const valid = pairs.value.filter((p) => p.field.trim());
  const fs = valid.map((p) => p.field.trim());
  const ns = valid.map((p) => p.name.trim());
  return (
    JSON.stringify(fields.value ?? []) === JSON.stringify(fs) &&
    JSON.stringify(names.value ?? []) === JSON.stringify(ns)
  );
}

watch(
  [fields, names],
  () => {
    if (syncingFromModel || isSyncedWithModels()) return;
    pairs.value = buildPairsFromModels();
  },
  { immediate: true, deep: true },
);

watch(
  pairs,
  async () => {
    syncingFromModel = true;
    pairsToModels();
    await nextTick();
    syncingFromModel = false;
  },
  { deep: true },
);

const fieldOptions = computed(() => {
  const exclude = new Set(props.excludeFields.filter(Boolean));
  return (props.suggestions ?? []).filter((k) => k && !exclude.has(k));
});

function addPair() {
  pairs.value.push(newPair());
}

function removePair(index: number) {
  if (pairs.value.length <= 1) {
    pairs.value = [newPair()];
    return;
  }
  pairs.value.splice(index, 1);
}
</script>

<template>
  <div class="paired-fields-editor w-full">
    <div
      class="paired-fields-editor__head text-muted-foreground mb-2 grid gap-2 text-xs"
      :class="
        showNameColumn
          ? 'grid-cols-[minmax(0,1fr)_minmax(0,1fr)_32px]'
          : 'grid-cols-[minmax(0,1fr)_32px]'
      "
    >
      <span>{{ fieldColumnLabel ?? $t('data-source.seriesField') }}</span>
      <span v-if="showNameColumn">{{
        nameColumnLabel ?? $t('data-source.seriesName')
      }}</span>
      <span />
    </div>
    <div
      v-for="(pair, index) in pairs"
      :key="pair.id"
      class="paired-fields-editor__row mb-2 grid items-center gap-2"
      :class="
        showNameColumn
          ? 'grid-cols-[minmax(0,1fr)_minmax(0,1fr)_32px]'
          : 'grid-cols-[minmax(0,1fr)_32px]'
      "
    >
      <ElSelect
        v-model="pair.field"
        filterable
        allow-create
        default-first-option
        clearable
        :placeholder="$t('data-source.chartSeriesFieldPlaceholder')"
        class="w-full"
      >
        <ElOption
          v-for="key in fieldOptions"
          :key="key"
          :label="key"
          :value="key"
        />
      </ElSelect>
      <ElInput
        v-if="showNameColumn"
        v-model="pair.name"
        clearable
        :placeholder="$t('data-source.chartSeriesNamePlaceholder')"
        class="w-full"
      />
      <ElButton
        type="danger"
        :icon="Trash"
        circle
        size="small"
        :disabled="pairs.length <= 1 && !pair.field && !pair.name"
        @click="removePair(index)"
      />
    </div>
    <ElButton
      type="primary"
      link
      :icon="CirclePlus"
      class="paired-fields-editor__add"
      @click="addPair"
    >
      {{ $t('data-source.chartSeriesAdd') }}
    </ElButton>
    <p
      v-if="!hideBuiltinTip"
      class="paired-fields-editor__tip text-muted-foreground mt-2 text-xs"
    >
      {{ tip ?? $t('data-source.chartSeriesPairsTip') }}
    </p>
  </div>
</template>
