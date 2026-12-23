<script lang="ts" setup>
/**
 * 列表字段配置面板（list / dataSource 共用）
 * dataSource 模式隐藏：显示名称、头像、关联虚拟字段
 */
import { computed, ref, watch } from 'vue';

import { GripVertical, TableProperties, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElInput,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElSelect,
  ElSwitch,
} from 'element-plus';
import draggable from 'vuedraggable';

import { ZqTabs, type ZqTabItem } from '@zq/ui';
import type { ListColumnLeaf } from '../types/list-column';
import {
  createDefaultListCellPopoverConfig,
  isListColumnGroup,
} from '../types/list-column';

import ListHeaderDesignPanel from './ListHeaderDesignPanel.vue';
import ListColumnCellPopoverConfig from './ListColumnCellPopoverConfig.vue';

const columns = defineModel<any[]>('columns', { default: () => [] });

const props = withDefaults(
  defineProps<{
    mode?: 'dataSource' | 'form';
    showSummary?: boolean;
    availableFields?: Array<{ field: string; label: string }>;
  }>(),
  {
    mode: 'form',
    showSummary: true,
    availableFields: () => [],
  },
);

const listFieldConfigTab = ref('list');
const listFieldTabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'list',
    label: $t('form-manager.listDesign.listDesignTab'),
  },
  {
    key: 'header',
    label: $t('form-manager.listDesign.headerDesignTab'),
  },
]);

function collectLeafRefs(nodes: any[]): ListColumnLeaf[] {
  const result: ListColumnLeaf[] = [];
  for (const node of nodes || []) {
    if (isListColumnGroup(node)) {
      result.push(...collectLeafRefs(node.children || []));
    } else if (node?.field) {
      result.push(node as ListColumnLeaf);
    }
  }
  return result;
}

/** 保证叶子列有 cellPopover 对象，供 v-model 绑定（不在 computed getter 里改状态） */
function ensureLeafCellPopovers(nodes: any[]) {
  for (const node of nodes || []) {
    if (isListColumnGroup(node)) {
      ensureLeafCellPopovers(node.children || []);
      continue;
    }
    if (node?.field && !node.cellPopover) {
      node.cellPopover = createDefaultListCellPopoverConfig();
    }
  }
}

watch(
  columns,
  (value) => {
    ensureLeafCellPopovers(value || []);
  },
  { immediate: true },
);

const leafColumns = computed({
  get: () => collectLeafRefs(columns.value || []),
  set: (leaves: ListColumnLeaf[]) => {
    const hasGroup = (columns.value || []).some((n) => isListColumnGroup(n));
    if (!hasGroup) {
      columns.value = leaves;
      return;
    }
    // 有分组时：按 field 映射更新叶子属性，顺序仍由 header 树决定
    const map = new Map(leaves.map((l) => [l.field, l]));
    function walk(nodes: any[]): any[] {
      return nodes.map((node) => {
        if (isListColumnGroup(node)) {
          return { ...node, children: walk(node.children || []) };
        }
        return map.get(node.field) || node;
      });
    }
    columns.value = walk(columns.value || []);
  },
});

function removeColumn(field: string) {
  function filterNodes(nodes: any[]): any[] {
    return nodes
      .map((node) => {
        if (isListColumnGroup(node)) {
          return {
            ...node,
            children: filterNodes(node.children || []),
          };
        }
        return node;
      })
      .filter((node) => {
        if (isListColumnGroup(node)) return true;
        return node.field !== field;
      });
  }
  columns.value = filterNodes(columns.value || []);
}

function onLeafDragEnd() {
  // leafColumns setter 已处理扁平；分组场景顺序由 header 面板维护
}
</script>

<template>
  <div class="bg-card min-h-[350px] rounded-lg">
    <div class="border-border border-b px-4 py-3">
      <h3 class="font-medium">
        {{ $t('form-manager.listDesign.listConfigTitle') }}
      </h3>
    </div>
    <div class="p-4">
      <div v-if="leafColumns.length > 0" class="flex flex-col gap-3">
        <ZqTabs
          v-model="listFieldConfigTab"
          :items="listFieldTabItems"
          width="fit-content"
          :item-width="120"
        />

        <div v-show="listFieldConfigTab === 'list'">
          <draggable
            v-model="leafColumns"
            item-key="field"
            handle=".drag-handle"
            :animation="200"
            class="flex flex-col gap-3"
            @end="onLeafDragEnd"
          >
            <template #item="{ element }">
              <div
                class="border-border bg-background hover:border-primary rounded-lg border transition-colors"
              >
                <div
                  class="border-border flex items-center gap-2 border-b p-3"
                >
                  <div
                    class="drag-handle text-muted-foreground hover:text-foreground flex cursor-move items-center justify-center"
                  >
                    <GripVertical class="h-4 w-4" />
                  </div>
                  <div class="w-32">
                    <ElInput
                      v-model="element.label"
                      size="small"
                      :placeholder="$t('form-manager.listDesign.columnName')"
                      clearable
                    />
                  </div>
                  <div
                    class="text-muted-foreground w-28 truncate text-xs"
                    :title="element.field"
                  >
                    {{ element.field }}
                  </div>
                  <div class="flex-1"></div>
                  <div class="flex items-center gap-1">
                    <span class="text-muted-foreground text-xs">{{
                      $t('form-manager.listDesign.width')
                    }}</span>
                    <ElInput
                      v-model="element.width"
                      size="small"
                      class="!w-16"
                      placeholder="auto"
                      clearable
                    />
                  </div>
                  <div class="flex items-center gap-1">
                    <span class="text-muted-foreground text-xs">{{
                      $t('form-manager.listDesign.min')
                    }}</span>
                    <ElInput
                      v-model="element.minWidth"
                      size="small"
                      class="!w-16"
                      placeholder="--"
                      clearable
                    />
                  </div>
                  <ElRadioGroup v-model="element.align" size="small">
                    <ElRadio label="left">
                      {{ $t('form-manager.listDesign.left') }}
                    </ElRadio>
                    <ElRadio label="center">
                      {{ $t('form-manager.listDesign.center') }}
                    </ElRadio>
                    <ElRadio label="right">
                      {{ $t('form-manager.listDesign.right') }}
                    </ElRadio>
                  </ElRadioGroup>
                  <ElSelect
                    v-model="element.fixed"
                    size="small"
                    class="!w-20"
                    clearable
                  >
                    <ElOption
                      :label="$t('form-manager.listDesign.noFixed')"
                      :value="false"
                    />
                    <ElOption
                      :label="$t('form-manager.listDesign.fixedLeft')"
                      value="left"
                    />
                    <ElOption
                      :label="$t('form-manager.listDesign.fixedRight')"
                      value="right"
                    />
                  </ElSelect>
                  <ElButton
                    link
                    type="danger"
                    :icon="Trash2"
                    @click="removeColumn(element.field)"
                  />
                </div>

                <div class="flex flex-wrap items-center gap-x-4 gap-y-2 p-3">
                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.resizable" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.resizable')
                    }}</span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElSwitch
                      v-model="element.showOverflowTooltip"
                      size="small"
                    />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.overflowTooltip')
                    }}</span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.ellipsis" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.ellipsis')
                    }}</span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.copyable" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.copyable')
                    }}</span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.showAsTag" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.showAsTag')
                    }}</span>
                  </div>

                  <div class="flex items-center gap-1">
                    <span class="text-muted-foreground text-xs">{{
                      $t('form-manager.listDesign.formatter')
                    }}</span>
                    <ElSelect
                      v-model="element.formatter"
                      size="small"
                      class="!w-24"
                    >
                      <ElOption
                        :label="$t('form-manager.listDesign.none')"
                        value="none"
                      />
                      <ElOption
                        :label="$t('form-manager.listDesign.formatDate')"
                        value="date"
                      />
                      <ElOption
                        :label="$t('form-manager.listDesign.formatDateTime')"
                        value="datetime"
                      />
                      <ElOption
                        :label="$t('form-manager.listDesign.formatMoney')"
                        value="money"
                      />
                      <ElOption
                        :label="$t('form-manager.listDesign.formatNumber')"
                        value="number"
                      />
                      <ElOption
                        :label="$t('form-manager.listDesign.formatPercent')"
                        value="percent"
                      />
                    </ElSelect>
                  </div>
                  <div class="flex items-center gap-1">
                    <span class="text-muted-foreground text-xs">{{
                      $t('form-manager.listDesign.prefix')
                    }}</span>
                    <ElInput
                      v-model="element.prefix"
                      size="small"
                      class="!w-16"
                      clearable
                    />
                  </div>
                  <div class="flex items-center gap-1">
                    <span class="text-muted-foreground text-xs">{{
                      $t('form-manager.listDesign.suffix')
                    }}</span>
                    <ElInput
                      v-model="element.suffix"
                      size="small"
                      class="!w-16"
                      clearable
                    />
                  </div>

                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.sortable" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.sortable')
                    }}</span>
                  </div>
                  <div class="flex items-center gap-1">
                    <ElSwitch v-model="element.filterable" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.filterable')
                    }}</span>
                  </div>

                  <div
                    v-if="props.showSummary"
                    class="flex items-center gap-1"
                  >
                    <ElSwitch v-model="element.isNumeric" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.enableSummary')
                    }}</span>
                  </div>
                  <div
                    v-if="props.showSummary && element.isNumeric"
                    class="flex items-center gap-1"
                  >
                    <ElSwitch v-model="element.summaryEnabled" size="small" />
                    <span class="text-xs">{{
                      $t('form-manager.listDesign.showSummary')
                    }}</span>
                  </div>

                  <div class="w-full basis-full pt-1">
                    <ListColumnCellPopoverConfig
                      v-model="element.cellPopover"
                      :available-fields="
                        props.availableFields.length
                          ? props.availableFields
                          : leafColumns.map((c) => ({
                              field: c.field,
                              label: c.label || c.field,
                            }))
                      "
                    />
                  </div>
                </div>
              </div>
            </template>
          </draggable>
        </div>

        <div v-show="listFieldConfigTab === 'header'">
          <ListHeaderDesignPanel
            v-model="columns"
            :leaf-configs="leafColumns"
          />
        </div>
      </div>

      <div
        v-else
        class="text-muted-foreground flex min-h-[270px] flex-col items-center justify-center py-8"
      >
        <div class="bg-muted mb-2 rounded-full p-4">
          <TableProperties class="h-8 w-8 opacity-50" />
        </div>
        <span class="text-sm">{{
          $t('form-manager.listDesign.noListFields')
        }}</span>
        <span class="text-xs opacity-70">{{
          $t('form-manager.listDesign.selectListTip')
        }}</span>
      </div>
    </div>
  </div>
</template>
