<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { FormSelectorEmits, FormSelectorProps } from './types';

import { computed, ref, watch } from 'vue';

import { Table2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElOption, ElSelect } from 'element-plus';

import { requestClient } from '#/api/request';
import { getFormByCodeApi } from '#/api/online-dev/form-manager';

import {
  formatSelectorRecordLabel,
  getSelectorLabelFields,
} from '#/components/form-design/utils/displayLabelFields';
import {
  isJsonStringListValue,
  normalizeSelectorModelValue,
  parseListLikeValue,
} from '#/components/zq-form/shared/parseListLikeValue';
import { resolveFormSelectorListView } from '#/views/online-dev/form-manager/views/views-config';
import FormDataList from '#/views/online-dev/form-render/components/FormDataList.vue';

defineOptions({
  name: 'FormSelector',
  inheritAttrs: false,
});

const props = withDefaults(defineProps<FormSelectorProps>(), {
  multiple: false,
  collapseTags: false,
  maxCollapseTags: 1,
  placeholder: () => $t('form-design.attribute.clickToSelect'),
  disabled: false,
  clearable: true,
  dialogTitle: () => $t('form-design.attribute.selectData'),
  dialogWidth: '1200px',
  valueField: 'id',
  labelField: 'name',
  expandMultipleToRows: false,
  externalSelectedValues: () => [],
  initialFilters: undefined,
  sourceFilterParams: undefined,
  sourceFiltersBlocked: false,
  displayMode: 'table',
  gridColumns: 4,
  appearanceScheme: 'card',
  cardTitleField: '',
  cardFields: () => [],
  selectableField: '',
  selectableValues: () => [],
  emptySelectable: true,
  filtersReady: true,
  filtersHint: '',
});

const emit = defineEmits<FormSelectorEmits>();

function toSelectedSet(source: unknown): Set<string> {
  if (source instanceof Set) return source;
  if (Array.isArray(source)) return new Set(source.map(String));
  return new Set();
}

function toStringArray(source: unknown): string[] {
  if (!source) return [];
  if (Array.isArray(source)) return source.map(String);
  return [];
}

const dialogVisible = ref(false);
const resolvedViewConfig = ref<Record<string, any> | null>(null);
const loadingViewConfig = ref(false);

async function loadSelectorViewConfig() {
  if (!props.formCode) {
    resolvedViewConfig.value = null;
    return;
  }

  loadingViewConfig.value = true;
  try {
    const meta = await getFormByCodeApi(props.formCode);
    const { viewConfig } = resolveFormSelectorListView(
      meta.views_config,
      meta.list_config,
      props.viewId,
    );
    resolvedViewConfig.value = viewConfig;
  } catch (error) {
    console.error('加载表单选择器视图配置失败:', error);
    resolvedViewConfig.value = null;
  } finally {
    loadingViewConfig.value = false;
  }
}

watch(
  () => [props.formCode, props.viewId] as const,
  () => {
    void loadSelectorViewConfig();
  },
  { immediate: true },
);

// 选中的值
const selectedValues = ref<Set<string>>(new Set());
// 选中项的信息映射
const selectedItemsMap = ref<Map<string, any>>(new Map());
// 标签加载状态
const labelsLoading = ref(false);

// 触发 select-item 事件
const emitSelectItem = () => {
  const valueField = props.valueField || 'id';
  const items = [...toSelectedSet(selectedValues.value)]
    .map((v) => {
      const mapped = selectedItemsMap.value.get(v);
      if (mapped) return mapped;
      // 展开为多行：弹窗里勾选的 id 可能还没进 map，仍要交给父级拆行
      if (props.expandMultipleToRows) {
        return { [valueField]: v };
      }
      return undefined;
    })
    .filter(Boolean);
  if (props.multiple) {
    emit('select-item', items.length > 0 ? items : undefined);
  } else {
    emit('select-item', items[0] || undefined);
  }
};

// 加载初始值对应的标签信息
const loadInitialLabels = async (values: any[]) => {
  if (!props.formCode) return;

  try {
    const stringValues = values.map(String);
    const ids = stringValues.join(',');
    // 使用 filter_ 前缀格式，后端会自动将逗号分隔的字符串转换为 IN 查询
    const response = await requestClient.get(
      `/api/online_dev/form-data/${props.formCode}/list`,
      {
        params: {
          // 本地补丁 §038：回查已存值必须带上与栅格列表相同的过滤条件（单元号/管线号等），
          // 否则同一编码在多条线上都存在时，这里会解析到别的线的那条记录，覆盖刚选中的正确项。
          ...buildGridQueryParams(1, stringValues.length),
          [`filter_${props.valueField}`]: ids,
          pageSize: stringValues.length,
        },
      },
    );
    const data = response?.items || [];
    for (const item of data) {
      const value = String(item[props.valueField]);
      selectedItemsMap.value.set(value, item);
    }
  } catch (error) {
    console.error('加载初始标签失败:', error);
  }
};

function getNormalizedValues(val: unknown): string[] {
  return parseListLikeValue(val);
}

// 初始化选中值
watch(
  () => props.modelValue,
  async (val) => {
    // JSON 字段（varchar/text 存 JSON 字符串）回显时规范化。
    // 展开为多行：单元格只保留单个 id，不能写回数组。
    if (isJsonStringListValue(val)) {
      const ids = getNormalizedValues(val);
      // 多个 id 留给子表回显拆行，这里截成第一个会丢掉其余关联
      if (props.expandMultipleToRows && ids.length > 1) {
        selectedValues.value = new Set(ids);
        return;
      }
      emit(
        'update:modelValue',
        normalizeSelectorModelValue(
          val,
          props.multiple && !props.expandMultipleToRows,
        ),
      );
      return;
    }

    const values = getNormalizedValues(val);
    if (values.length > 0) {
      selectedValues.value = new Set(values);

      const missingValues = values.filter(
        (v) => !selectedItemsMap.value.has(v),
      );
      if (missingValues.length > 0) {
        labelsLoading.value = true;
        await loadInitialLabels(missingValues);
        labelsLoading.value = false;

        // expandMultipleToRows 模式下不触发，避免标签加载完后误触发行展开
        if (!props.expandMultipleToRows) {
          emitSelectItem();
        }
      }
    } else {
      selectedValues.value = new Set();
      selectedItemsMap.value.clear();
    }
  },
  { immediate: true },
);

// 监听 formCode 变化，当 formCode 有值且有 modelValue 时加载标签
watch(
  () => props.formCode,
  async (formCode) => {
    if (formCode && props.modelValue) {
      const values = getNormalizedValues(props.modelValue);
      const missingValues = values.filter(
        (v) => !selectedItemsMap.value.has(v),
      );
      if (missingValues.length > 0) {
        labelsLoading.value = true;
        await loadInitialLabels(missingValues);
        labelsLoading.value = false;
        if (!props.expandMultipleToRows) {
          emitSelectItem();
        }
      }
    }
  },
);

// el-select 的值
const selectValue = computed(() => {
  if (labelsLoading.value) {
    return props.multiple ? [] : '';
  }

  // expandMultipleToRows 模式：输入框只显示外部 modelValue，不跟随弹窗内实时选择
  if (props.expandMultipleToRows) {
    const values = getNormalizedValues(props.modelValue);
    if (values.length === 0) return props.multiple ? [] : '';
    return props.multiple ? values : values[0] || '';
  }

  const values = [...toSelectedSet(selectedValues.value)];
  return props.multiple ? values : values[0] || '';
});

// 获取显示标签的辅助函数
const getItemLabel = (item: any, value: string): string => {
  if (!item) return value;
  const fields = getSelectorLabelFields(props);
  if (fields.length > 0) {
    const joined = formatSelectorRecordLabel(item, props, '');
    if (joined) return joined;
  }
  // 尝试常见的标签字段名
  const fallbackFields = ['name', 'label', 'title', 'text'];
  for (const field of fallbackFields) {
    if (item[field]) {
      return item[field];
    }
  }
  return value;
};

// el-select 的选项（用于显示已选中的标签）
const selectOptions = computed(() => {
  if (labelsLoading.value) {
    return [];
  }

  // expandMultipleToRows 模式：只基于外部 modelValue 生成选项
  if (props.expandMultipleToRows) {
    return getNormalizedValues(props.modelValue).map((v) => {
      const item = selectedItemsMap.value.get(v);
      return {
        value: v,
        label: getItemLabel(item, v),
      };
    });
  }

  return [...toSelectedSet(selectedValues.value)].map((v) => {
    const item = selectedItemsMap.value.get(v);
    return {
      value: v,
      label: getItemLabel(item, v),
    };
  });
});

// 打开弹窗
const openDialog = () => {
  if (props.disabled) return;

  // expandMultipleToRows 模式：合并子表已有行的值到选中集合
  const externalValues = toStringArray(props.externalSelectedValues);
  if (props.expandMultipleToRows && externalValues.length > 0) {
    for (const v of externalValues) {
      selectedValues.value.add(String(v));
    }
    selectedValues.value = new Set(selectedValues.value);
  }

  dialogVisible.value = true;

  // 栅格模式：打开即按过滤条件加载数据（依赖未就绪时不请求）
  if (props.displayMode === 'grid') {
    gridColumnsLocal.value = props.gridColumns || 4;
    appearanceLocal.value = props.appearanceScheme || 'card';
    void loadFieldLabels();
    if (props.filtersReady) {
      void fetchGridData(1);
    }
  }
};

// 确认选择
const handleConfirm = () => {
  const values = [...toSelectedSet(selectedValues.value)];

  // 展开为多行：不把 id 数组写入当前单元格，由 select-item 拆成多行标量
  if (props.expandMultipleToRows) {
    emitSelectItem();
    dialogVisible.value = false;
    return;
  }

  const result = props.multiple ? values : values[0] || null;

  emit('update:modelValue', result);
  emit('change', result);
  emitSelectItem();

  dialogVisible.value = false;
};

// 清空选择
const handleClear = () => {
  selectedValues.value = new Set();
  selectedItemsMap.value.clear();
  const empty = props.multiple && !props.expandMultipleToRows ? [] : null;
  emit('update:modelValue', empty);
  emit('change', empty);
  emit('select-item', undefined);
};

// 移除单个标签
const handleRemoveTag = (value: string) => {
  selectedValues.value.delete(value);
  selectedItemsMap.value.delete(value);
  selectedValues.value = new Set(selectedValues.value);

  // 展开为多行：输入框只展示当前行的单个值，移除即清空当前单元格
  if (props.expandMultipleToRows) {
    emit('update:modelValue', null);
    emit('change', null);
    emit('select-item', undefined);
    return;
  }

  const values = [...toSelectedSet(selectedValues.value)];
  const result = props.multiple ? values : values[0] || null;
  emit('update:modelValue', result);
  emit('change', result);
  emitSelectItem();
};

// FormDataList 行选择处理
const handleRowSelect = (row: any) => {
  const value = String(row[props.valueField]);

  if (props.multiple) {
    if (selectedValues.value.has(value)) {
      selectedValues.value.delete(value);
      selectedItemsMap.value.delete(value);
    } else {
      selectedValues.value.add(value);
      selectedItemsMap.value.set(value, row);
    }
    selectedValues.value = new Set(selectedValues.value);
  } else {
    if (selectedValues.value.has(value)) {
      selectedValues.value.clear();
      selectedItemsMap.value.clear();
    } else {
      selectedValues.value = new Set([value]);
      selectedItemsMap.value.clear();
      selectedItemsMap.value.set(value, row);
    }
  }
};

// FormDataList 全选处理
const handleSelectAll = (rows: any[]) => {
  const valueField = props.valueField;
  const allValues = rows.map((row) => String(row[valueField]));

  const allSelected = allValues.every((v) => selectedValues.value.has(v));

  if (allSelected) {
    for (const row of rows) {
      const value = String(row[valueField]);
      selectedValues.value.delete(value);
      selectedItemsMap.value.delete(value);
    }
  } else {
    for (const row of rows) {
      const value = String(row[valueField]);
      selectedValues.value.add(value);
      selectedItemsMap.value.set(value, row);
    }
  }
  selectedValues.value = new Set(selectedValues.value);
};

// ===== 栅格模式（grid）相关逻辑 =====
const gridData = ref<any[]>([]);
const gridLoading = ref(false);
const gridPage = ref(1);
const gridTotal = ref(0);
const gridColumnsLocal = ref(props.gridColumns || 4);
const appearanceLocal = ref(props.appearanceScheme || 'card');

// 数据源字段中文名映射（用于卡片标题说明 / 卡片字段中文注释）
const fieldLabels = ref<Record<string, string>>({});

watch(
  () => [props.gridColumns, props.appearanceScheme],
  ([c, a]) => {
    gridColumnsLocal.value = Number(c) || 4;
    appearanceLocal.value = (a as string) || 'card';
  },
  { immediate: true },
);

// 构造列表查询参数（与 FormDataList.buildFilterQueryParams 约定一致）
function buildGridQueryParams(page: number, pageSize = 200): Record<string, any> {
  const params: Record<string, any> = { page, pageSize };
  const filters = props.initialFilters;
  if (filters) {
    Object.entries(filters).forEach(([field, config]) => {
      if (
        config &&
        typeof config === 'object' &&
        'type' in config &&
        'value' in config
      ) {
        const { type, value } = config as { type: string; value: any };
        if (value === undefined || value === null || value === '') return;
        if (type === 'eq') params[`${field}__eq`] = value;
        else if (type === 'in')
          params[`filter_${field}`] = Array.isArray(value)
            ? value.join(',')
            : value;
        else if (type === 'like') params[`${field}__like`] = value;
        else params[`${field}__${type}`] = value;
      }
    });
  }
  // 排序（可选，本地补丁 §080）：本函数同时被栅格列表与初始值标签解析复用，两处一并生效
  if (props.sortFields) {
    params.sortFields = props.sortFields;
    if (props.sortOrders) params.sortOrders = props.sortOrders;
  }
  return params;
}

async function fetchGridData(page = 1, append = false) {
  if (!props.formCode || props.sourceFiltersBlocked) return;
  gridLoading.value = true;
  try {
    const response = await requestClient.get(
      `/api/online_dev/form-data/${props.formCode}/list`,
      { params: buildGridQueryParams(page) },
    );
    const items = response?.items || [];
    const total = response?.total ?? items.length;
    if (append) gridData.value = gridData.value.concat(items);
    else gridData.value = items;
    gridTotal.value = total;
    gridPage.value = page;
  } catch (error) {
    console.error('栅格数据加载失败:', error);
  } finally {
    gridLoading.value = false;
  }
}

function loadGridMore() {
  void fetchGridData(gridPage.value + 1, true);
}

// 白名单可勾选判定：字段为空→看 emptySelectable；命中白名单→可选；否则不可选
function isCardSelectable(row: any): boolean {
  const field = props.selectableField;
  if (!field) return true;
  const v = row?.[field];
  if (v === null || v === undefined || v === '') return props.emptySelectable;
  return (props.selectableValues || []).map(String).includes(String(v));
}

function cardTitle(row: any): string {
  const tf = props.cardTitleField || props.valueField;
  return row?.[tf] != null ? String(row[tf]) : '';
}

function cardTitleLabel(): string {
  const tf = props.cardTitleField || props.valueField;
  return fieldLabels.value[tf] || '';
}

function cardSubFields(row: any): { field: string; label: string; value: string }[] {
  return (props.cardFields || []).map((f) => ({
    field: f,
    label: fieldLabels.value[f] || f,
    value: row?.[f] != null ? String(row[f]) : '',
  }));
}

async function loadFieldLabels() {
  if (!props.formCode) return;
  try {
    const meta: any = await getFormByCodeApi(props.formCode);
    const map: Record<string, string> = {};
    const collect = (items: any[]) => {
      if (!Array.isArray(items)) return;
      for (const it of items) {
        if (it?.field && it?.label) map[String(it.field)] = String(it.label);
        const children: any[] = [
          ...(it?.columns || []).flatMap((c: any) => c?.children || []),
          ...(it?.children || []),
          ...(it?.items || []).flatMap((s: any) => s?.children || []),
        ];
        if (children.length) collect(children);
      }
    };
    collect(meta?.form_config?.items || []);
    fieldLabels.value = map;
  } catch (e) {
    console.error('字段中文名加载失败:', e);
  }
}

function toggleCard(row: any) {
  if (!isCardSelectable(row)) return;
  handleRowSelect(row);
}
</script>

<template>
  <div class="form-selector">
    <!-- 使用 el-select 样式 -->
    <ElSelect
      :model-value="selectValue"
      :multiple="multiple"
      :placeholder="labelsLoading ? $t('common.loading') : placeholder"
      :disabled="disabled"
      :clearable="clearable"
      :loading="labelsLoading"
      :collapse-tags="collapseTags"
      :collapse-tags-tooltip="collapseTags"
      :max-collapse-tags="maxCollapseTags"
      :suffix-icon="Table2"
      class="w-full"
      popper-class="form-selector-popper-hidden"
      @click="openDialog"
      @clear="handleClear"
      @remove-tag="handleRemoveTag"
    >
      <ElOption
        v-for="item in selectOptions"
        :key="item.value"
        :label="item.label"
        :value="item.value"
      />
    </ElSelect>

    <!-- 选择弹窗 - 使用 FormDataList 组件 -->
    <ZqDialog
      v-model="dialogVisible"
      :title="dialogTitle"
      :width="dialogWidth"
      append-to-body
      destroy-on-close
      :show-fullscreen-button="false"
      content-height="100%"
      class="form-selector-dialog"
    >
      <div
        v-if="formCode"
        v-loading="loadingViewConfig"
        class="form-data-list-wrapper bg-background-deep p-3 rounded-[8px]"
      >
        <!-- 过滤依赖未就绪：不加载数据，避免主表联动字段为空时全表拉取 -->
        <div
          v-if="!filtersReady || sourceFiltersBlocked"
          class="no-form-code filter-not-ready"
        >
          {{ filtersHint || '请先填写主表关联字段后再选择数据' }}
        </div>
        <!-- 栅格卡片模式 -->
        <template v-else-if="displayMode === 'grid'">
          <div class="grid-toolbar">
            <span>列数</span>
            <input
              type="range"
              min="2"
              max="6"
              step="1"
              :value="gridColumnsLocal"
              @input="gridColumnsLocal = +($event.target as HTMLInputElement).value"
            />
            <span class="grid-cols-val">{{ gridColumnsLocal }}</span>
            <div class="scheme-btns">
              <button
                :class="{ active: appearanceLocal === 'card' }"
                @click="appearanceLocal = 'card'"
              >
                卡片
              </button>
              <button
                :class="{ active: appearanceLocal === 'bordered' }"
                @click="appearanceLocal = 'bordered'"
              >
                边框
              </button>
              <button
                :class="{ active: appearanceLocal === 'compact' }"
                @click="appearanceLocal = 'compact'"
              >
                紧凑
              </button>
            </div>
          </div>
          <div
            class="selector-grid"
            :class="'scheme-' + appearanceLocal"
            :style="{ '--cols': gridColumnsLocal }"
          >
            <div
              v-for="row in gridData"
              :key="String(row[valueField])"
              class="card"
              :class="{
                selected: selectedValues.has(String(row[valueField])),
                disabled: !isCardSelectable(row),
              }"
              @click="toggleCard(row)"
            >
              <div class="card-title-wrap">
                <div v-if="cardTitleLabel()" class="card-title-label">
                  {{ cardTitleLabel() }}
                </div>
                <div class="card-title">{{ cardTitle(row) }}</div>
              </div>
              <div
                v-for="cf in cardSubFields(row)"
                :key="cf.field"
                class="card-row"
              >
                <span class="card-row-label">{{ cf.label }}</span>
                <span class="card-row-value">{{ cf.value }}</span>
              </div>
              <span
                v-if="selectableField"
                class="card-badge"
                :class="isCardSelectable(row) ? 'ok' : 'disabled'"
              >
                {{
                  row[selectableField] == null || row[selectableField] === ''
                    ? '未录'
                    : String(row[selectableField])
                }}
              </span>
              <span v-if="!isCardSelectable(row)" class="card-disabled-tag">
                不可选
              </span>
            </div>
          </div>
          <div v-if="gridLoading" class="grid-hint">加载中…</div>
          <div v-else-if="gridData.length < gridTotal" class="grid-hint">
            <ElButton size="small" @click="loadGridMore">加载更多</ElButton>
          </div>
          <div v-else-if="gridData.length === 0" class="no-form-code">
            暂无数据
          </div>
        </template>

        <!-- 原表格列表模式 -->
        <FormDataList
          v-else
          :form-code="formCode"
          :view-config="resolvedViewConfig"
          :show-toolbar="false"
          :show-margin="false"
          :selection-mode="true"
          :selection-multiple="multiple"
          :selected-values="selectedValues"
          :selection-value-field="valueField"
          :initial-filters="initialFilters"
          :source-filter-params="sourceFilterParams"
          :source-filters-blocked="sourceFiltersBlocked"
          :selectable-field="selectableField"
          :selectable-values="selectableValues"
          :empty-selectable="emptySelectable"
          @row-select="handleRowSelect"
          @select-all="handleSelectAll"
        />
      </div>
      <div v-else class="no-form-code">
        {{ $t('form-design.attribute.selectFormFirst') }}
      </div>

      <template #footer>
        <div class="flex w-full items-center justify-between">
          <div class="text-sm text-[var(--el-text-color-secondary)]">
            {{
              $t('form-design.attribute.selectedCount', {
                count: selectedValues.size,
              })
            }}
          </div>
          <div class="flex gap-2">
            <ElButton @click="dialogVisible = false">
              {{ $t('common.cancel') }}
            </ElButton>
            <ElButton type="primary" @click="handleConfirm">
              {{ $t('common.ok') }}
            </ElButton>
          </div>
        </div>
      </template>
    </ZqDialog>
  </div>
</template>

<style scoped>
.form-selector {
  width: 100%;
}

.form-data-list-wrapper {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.no-form-code {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: var(--el-text-color-secondary);
}

.filter-not-ready {
  height: 180px;
  padding: 0 24px;
  color: var(--el-color-warning);
  text-align: center;
}

/* ===== 栅格卡片模式 ===== */
.grid-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.grid-cols-val {
  min-width: 16px;
  font-weight: 600;
  text-align: center;
}
.scheme-btns {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--el-border-color);
  border-radius: 8px;
}
.scheme-btns button {
  padding: 5px 10px;
  border: none;
  background: var(--el-bg-color, #fff);
  color: var(--el-text-color-regular);
  font-size: 13px;
  cursor: pointer;
}
.scheme-btns button + button {
  border-left: 1px solid var(--el-border-color);
}
.scheme-btns button.active {
  background: var(--el-color-primary);
  color: #fff;
}

.selector-grid {
  display: grid;
  grid-template-columns: repeat(var(--cols, 4), 1fr);
  gap: 12px;
}
.selector-grid .card {
  position: relative;
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 10px;
  background: var(--el-bg-color, #fff);
  cursor: pointer;
  transition: 0.12s;
  user-select: none;
}
.selector-grid .card:hover {
  border-color: var(--el-color-primary);
  box-shadow: 0 2px 8px rgb(24 95 165 / 12%);
}
.selector-grid .card.selected {
  border-color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
}
.selector-grid .card.selected::after {
  position: absolute;
  top: 8px;
  right: 10px;
  width: 20px;
  height: 20px;
  line-height: 20px;
  text-align: center;
  background: var(--el-color-primary);
  color: #fff;
  border-radius: 50%;
  font-size: 12px;
  content: '✓';
}
.selector-grid .card.disabled {
  background: var(--el-fill-color-light, #f1efef);
  color: var(--el-text-color-placeholder);
  border-style: dashed;
  cursor: not-allowed;
}
.selector-grid .card.disabled:hover {
  border-color: var(--el-border-color);
  box-shadow: none;
}
.card-title-wrap {
  margin-bottom: 8px;
}
.card-title-label {
  margin-bottom: 2px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
  letter-spacing: 0.5px;
}
.card-title {
  display: inline-block;
  padding: 2px 0 4px;
  border-bottom: 2px solid var(--el-color-primary-light-5);
  font-size: 22px;
  font-weight: 800;
  color: var(--el-color-primary);
  line-height: 1.15;
  letter-spacing: 0.5px;
}
.card-row {
  display: flex;
  gap: 6px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 1.7;
}
.card-row-label {
  color: var(--el-text-color-placeholder);
}
.card-badge {
  display: inline-block;
  margin-top: 6px;
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 11px;
}
.card-badge.ok {
  background: #eaf3de;
  color: #3b6d11;
}
.card-badge.disabled {
  background: var(--el-fill-color-light, #f1efef);
  color: var(--el-text-color-placeholder);
}
.card-disabled-tag {
  position: absolute;
  right: 10px;
  bottom: 8px;
  font-size: 11px;
  color: #b00;
}
/* scheme: bordered */
.selector-grid.scheme-bordered .card {
  padding: 10px;
  border-radius: 4px;
}
.selector-grid.scheme-bordered .card-title {
  font-size: 18px;
}
/* scheme: compact */
.selector-grid.scheme-compact {
  gap: 8px;
}
.selector-grid.scheme-compact .card {
  padding: 8px;
  border-radius: 6px;
}
.selector-grid.scheme-compact .card-title {
  margin-bottom: 2px;
  font-size: 16px;
}
.selector-grid.scheme-compact .card-row {
  line-height: 1.4;
}
.selector-grid.scheme-compact .card-badge {
  display: none;
}
.grid-hint {
  padding: 12px;
  text-align: center;
  color: var(--el-text-color-secondary);
}
</style>

<style>
/* 隐藏 el-select 的下拉菜单 */
.form-selector-popper-hidden {
  display: none !important;
}

.form-selector-dialog .el-dialog__body {
  padding: 0;
}

.form-selector-dialog.el-dialog {
  display: flex;
  flex-direction: column;
  height: 90vh;
  max-height: 90vh;
}

.form-selector-dialog .form-data-list-wrapper .form-data-list {
  flex: 1;
  min-height: 0;
}

.form-selector-dialog .form-data-split-layout,
.form-selector-dialog .fu-page-container {
  min-height: 0;
}
</style>
