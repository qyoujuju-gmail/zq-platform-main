<script lang="ts" setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElInput, ElTree } from 'element-plus';

import { getFieldValuesApi } from '#/api/online-dev/form-data-api';

import {
  buildSidebarFilterTreeData,
  isSidebarFacetFillHeight,
  isSidebarFacetMultiple,
  usesDynamicFilterOptions,
} from '../utils/list-filter-fields';

const props = defineProps<{
  field: any;
  formCode?: string;
  /** 父级侧栏重置时递增，用于清空本地搜索关键词 */
  facetResetKey?: number;
  modelValue?: any;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: any): void;
  (e: 'change'): void;
}>();

const PAGE_SIZE = 20;
const searchKeyword = ref('');
const apiOptions = ref<Array<{ label: string; value: any }>>([]);
const loading = ref(false);
const hasMore = ref(false);
const apiPage = ref(1);
const listRef = ref<HTMLElement | null>(null);
const treeRef = ref<InstanceType<typeof ElTree> | null>(null);

/** 已加载的配置选项（静态 / 字典 / 数据源 / 表单数据） */
const useConfiguredOptions = computed(
  () => Array.isArray(props.field.options) && props.field.options.length > 0,
);

/** 无配置数据源时，从表单数据 distinct 值拉取 */
const useDistinctValuesApi = computed(
  () =>
    !usesDynamicFilterOptions(props.field) && !useConfiguredOptions.value,
);

const multiple = computed(() => isSidebarFacetMultiple(props.field));

const showSearch = computed(() => props.field.facetShowSearch !== false);

const showCheckbox = computed(() => props.field.facetShowCheckbox !== false);

const fillHeight = computed(() => isSidebarFacetFillHeight(props.field));

const maxHeight = computed(() => `${props.field.facetMaxHeight ?? 160}px`);

const scrollAreaStyle = computed(() =>
  fillHeight.value ? undefined : { maxHeight: maxHeight.value },
);

const treeData = computed(() => {
  if (useConfiguredOptions.value) {
    return buildSidebarFilterTreeData(props.field.options || []);
  }
  return buildSidebarFilterTreeData(apiOptions.value);
});

function getSelectedValues(): any[] {
  const v = props.modelValue;
  if (Array.isArray(v)) return [...v];
  if (v !== undefined && v !== null && v !== '') return [v];
  return [];
}

function isValueEqual(a: any, b: any): boolean {
  return String(a) === String(b);
}

const checkedKeys = computed(() => getSelectedValues().map((k) => String(k)));

const treeProps = computed(() => ({
  label: 'label',
  children: 'children',
  class: showCheckbox.value
    ? undefined
    : (data: { value?: any }) =>
        checkedKeys.value.includes(String(data.value ?? ''))
          ? 'is-tree-node-selected'
          : '',
}));

function syncCheckedKeys() {
  nextTick(() => {
    if (showCheckbox.value) {
      treeRef.value?.setCheckedKeys(checkedKeys.value, false);
      return;
    }
    if (!multiple.value && checkedKeys.value.length > 0) {
      treeRef.value?.setCurrentKey(checkedKeys.value[0]);
    } else if (!multiple.value) {
      treeRef.value?.setCurrentKey(undefined);
    }
  });
}

function emitValue(keys: any[]) {
  if (!multiple.value) {
    emit('update:modelValue', keys.length > 0 ? keys[keys.length - 1] : '');
  } else {
    emit('update:modelValue', keys);
  }
  emit('change');
}

function onCheck(
  data: { value?: any },
  checked: { checkedKeys: any[] },
) {
  const keys = [...(checked.checkedKeys ?? [])];
  if (!multiple.value) {
    const clickedValue = data?.value;
    const isNowChecked = keys.some((k) => isValueEqual(k, clickedValue));
    const nextKeys = isNowChecked ? [clickedValue] : [];
    treeRef.value?.setCheckedKeys(
      nextKeys.map((k) => String(k)),
      false,
    );
    emitValue(nextKeys);
    return;
  }
  emitValue(keys);
}

function onNodeClick(data: { value?: any }) {
  if (showCheckbox.value) return;
  const value = data.value;
  if (!multiple.value) {
    const selected = getSelectedValues();
    const next = selected.some((v) => isValueEqual(v, value)) ? [] : [value];
    emitValue(next);
    return;
  }
  const values = getSelectedValues();
  const idx = values.findIndex((v) => isValueEqual(v, value));
  if (idx >= 0) {
    values.splice(idx, 1);
  } else {
    values.push(value);
  }
  emitValue(values);
}

function filterNode(value: string, data: { label?: string }) {
  if (!value) return true;
  return String(data.label ?? '')
    .toLowerCase()
    .includes(value.toLowerCase());
}

function applyTreeFilter() {
  nextTick(() => {
    treeRef.value?.filter(searchKeyword.value.trim());
  });
}

async function loadApiOptions(page = 1, search = '') {
  if (!props.formCode || !useDistinctValuesApi.value) return;
  loading.value = true;
  try {
    const res = await getFieldValuesApi(
      props.formCode,
      props.field.field,
      { page, pageSize: PAGE_SIZE, search: search || undefined },
    );
    const items = (res?.items || []).map((item) => ({
      label: item.label ?? String(item.value ?? ''),
      value: item.value,
    }));
    apiOptions.value = page === 1 ? items : [...apiOptions.value, ...items];
    hasMore.value = !!res?.hasMore;
    apiPage.value = page;
    syncCheckedKeys();
  } catch {
    if (page === 1) apiOptions.value = [];
    hasMore.value = false;
  } finally {
    loading.value = false;
  }
}

function onListScroll(e: Event) {
  if (!useDistinctValuesApi.value || loading.value || !hasMore.value) return;
  const el = e.target as HTMLElement;
  if (el.scrollTop + el.clientHeight >= el.scrollHeight - 8) {
    loadApiOptions(apiPage.value + 1, searchKeyword.value.trim());
  }
}

let searchTimer: ReturnType<typeof setTimeout> | undefined;

watch(searchKeyword, () => {
  if (useConfiguredOptions.value) {
    applyTreeFilter();
    return;
  }
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    loadApiOptions(1, searchKeyword.value.trim());
  }, 300);
});

watch(
  () => props.modelValue,
  () => syncCheckedKeys(),
  { deep: true },
);

watch(
  () => props.facetResetKey,
  (key) => {
    if (!key) return;
    searchKeyword.value = '';
    nextTick(() => {
      treeRef.value?.filter('');
      syncCheckedKeys();
    });
  },
);

watch(treeData, () => {
  syncCheckedKeys();
  if (useConfiguredOptions.value) applyTreeFilter();
});

watch(
  () => props.field.options,
  () => {
    syncCheckedKeys();
    if (useConfiguredOptions.value) applyTreeFilter();
  },
  { deep: true },
);

onMounted(() => {
  if (useDistinctValuesApi.value) {
    loadApiOptions(1, '');
  } else {
    syncCheckedKeys();
    if (useConfiguredOptions.value) applyTreeFilter();
  }
});
</script>

<template>
  <div
    class="sidebar-filter-facet"
    :class="
      fillHeight
        ? 'flex h-0 min-h-0 flex-1 flex-col overflow-hidden'
        : 'mb-4 shrink-0'
    "
  >
    <div class="text-foreground mb-2 shrink-0 text-sm">
      {{ field.label }}
    </div>
    <ElInput
      v-if="showSearch"
      v-model="searchKeyword"
      size="default"
      clearable
      class="sidebar-filter-facet-search mb-2 w-full shrink-0"
      :placeholder="$t('common.search')"
    />
    <div
      ref="listRef"
      class="sidebar-filter-facet-scroll overflow-y-auto"
      :class="{ 'min-h-0 flex-1': fillHeight }"
      :style="scrollAreaStyle"
      @scroll="onListScroll"
    >
      <div
        v-if="loading && treeData.length === 0"
        class="text-muted-foreground py-2 text-xs"
      >
        {{ $t('common.loading') }}
      </div>
      <div
        v-else-if="!loading && treeData.length === 0"
        class="text-muted-foreground py-2 text-xs"
      >
        {{ $t('form-manager.listDesign.sidebarFacetNoOptions') }}
      </div>
      <ElTree
        v-else
        ref="treeRef"
        class="sidebar-filter-tree sidebar-filter-facet-tree w-full"
        :class="{ 'sidebar-filter-tree--no-checkbox': !showCheckbox }"
        :data="treeData"
        node-key="value"
        :show-checkbox="showCheckbox"
        check-strictly
        default-expand-all
        :highlight-current="!showCheckbox && !multiple"
        :expand-on-click-node="showCheckbox"
        :props="treeProps"
        :filter-node-method="filterNode"
        @check="onCheck"
        @node-click="onNodeClick"
      />
      <div
        v-if="loading && treeData.length > 0"
        class="text-muted-foreground py-1 text-center text-xs"
      >
        {{ $t('common.loading') }}
      </div>
    </div>
  </div>
</template>

<style lang="scss">
@use '../styles/sidebar-filter-tree';
</style>
