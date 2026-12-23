<script lang="ts" setup>
import type { TransferEmits, TransferKey, TransferProps } from './types';

import { computed, watch } from 'vue';

import { ElTag, ElTransfer } from 'element-plus';

import {
  isJsonStringListValue,
  parseListLikeValue,
} from '#/components/zq-form/shared/parseListLikeValue';

defineOptions({
  name: 'ZqTransfer',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<TransferProps>(), {
  modelValue: () => [],
  data: () => [],
  filterable: true,
  filterPlaceholder: '',
  titles: () => ['', ''],
  buttonTexts: () => [],
  targetOrder: 'original',
  width: '100%',
  panelHeight: 300,
  disabled: false,
  readonly: false,
  loading: false,
});

const emit = defineEmits<TransferEmits>();

const normalizedValue = computed(() => parseListLikeValue(props.modelValue));

const selectedLabels = computed(() => {
  const labelMap = new Map<string, string>();
  for (const item of props.data) {
    labelMap.set(String(item.key), item.label);
  }
  return normalizedValue.value.map(
    (key) => labelMap.get(key) ?? key,
  );
});

const transferTitles = computed(() => {
  const [left, right] = props.titles || ['', ''];
  return [left || '', right || ''] as [string, string];
});

const transferButtonTexts = computed(() => {
  const texts = props.buttonTexts || [];
  if (!texts.length || (!texts[0] && !texts[1])) {
    return undefined;
  }
  return texts as [string, string];
});

const panelHeightStyle = computed(() => `${props.panelHeight || 300}px`);

function emitValue(next: TransferKey[]) {
  emit('update:modelValue', next);
  emit('change', next);
}

function handleChange(next: TransferKey[]) {
  emitValue(next.map(String));
}

watch(
  () => props.modelValue,
  (val) => {
    if (isJsonStringListValue(val)) {
      emit('update:modelValue', parseListLikeValue(val));
    }
  },
  { immediate: true },
);
</script>

<template>
  <div
    v-loading="loading"
    class="zq-transfer overflow-x-auto"
    :style="{ width: width || '100%' }"
  >
    <div v-if="readonly" class="flex flex-wrap gap-1">
      <ElTag
        v-for="(label, index) in selectedLabels"
        :key="`${label}-${index}`"
        type="info"
        size="small"
      >
        {{ label }}
      </ElTag>
      <span
        v-if="selectedLabels.length === 0"
        class="text-sm text-[var(--el-text-color-placeholder)]"
      >
        -
      </span>
    </div>
    <ElTransfer
      v-else
      :model-value="normalizedValue"
      :data="data"
      :filterable="filterable"
      :filter-placeholder="filterPlaceholder"
      :titles="transferTitles"
      :button-texts="transferButtonTexts"
      :target-order="targetOrder"
      :disabled="disabled"
      class="zq-transfer__inner"
      @update:model-value="handleChange"
    />
  </div>
</template>

<style scoped>
.zq-transfer__inner :deep(.el-transfer-panel) {
  height: v-bind(panelHeightStyle);
}

.zq-transfer__inner :deep(.el-transfer-panel__body) {
  height: calc(v-bind(panelHeightStyle) - 40px);
}

.zq-transfer__inner :deep(.el-transfer-panel__list) {
  height: 100%;
}
</style>
