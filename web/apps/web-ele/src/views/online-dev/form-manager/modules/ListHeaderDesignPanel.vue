<script lang="ts" setup>
import type {
  ListColumnLeaf,
  ListColumnNode,
} from '#/views/online-dev/form-manager/types/list-column';

import { computed, ref } from 'vue';

import { GripVertical, Plus, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessageBox, ElTable } from 'element-plus';
import draggable from 'vuedraggable';

import {
  createListColumnGroup,
  dissolveListColumnGroup,
  flattenListColumns,
} from '#/utils/list-column-tree';
import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';

import ListColumnTreeLevel from './ListColumnTreeLevel.vue';
import PreviewHeaderColumn from './PreviewHeaderColumn.vue';

const props = defineProps<{
  leafConfigs: ListColumnLeaf[];
}>();

const headerTree = defineModel<ListColumnNode[]>({ required: true });

const collapsedGroupIds = ref<Set<string>>(new Set());

const previewColumns = computed(() => buildPreviewColumns(headerTree.value));

const fieldsInHeader = computed(
  () => new Set(flattenListColumns(headerTree.value).map((item) => item.field)),
);

function buildPreviewColumns(nodes: ListColumnNode[]): any[] {
  return nodes
    .map((node) => {
      if (isListColumnGroup(node)) {
        const children = buildPreviewColumns(node.children || []);
        if (!children.length) return null;
        return {
          label: node.label || $t('form-manager.listDesign.columnGroup'),
          children,
        };
      }

      const config = props.leafConfigs.find((item) => item.field === node.field);
      return {
        prop: node.field,
        label: config?.label || node.label || node.field,
        minWidth: 100,
      };
    })
    .filter(Boolean);
}

function cloneColumnStub(item: ListColumnLeaf) {
  return {
    type: 'field' as const,
    field: item.field,
    label: item.label,
  };
}

function toggleCollapse(groupId: string) {
  const next = new Set(collapsedGroupIds.value);
  if (next.has(groupId)) next.delete(groupId);
  else next.add(groupId);
  collapsedGroupIds.value = next;
}

function expandAll() {
  collapsedGroupIds.value = new Set();
}

function collapseAll() {
  const ids = new Set<string>();
  const walk = (nodes: ListColumnNode[]) => {
    nodes.forEach((node) => {
      if (isListColumnGroup(node)) {
        ids.add(node.id);
        walk(node.children || []);
      }
    });
  };
  walk(headerTree.value);
  collapsedGroupIds.value = ids;
}

function handleAddRootGroup() {
  headerTree.value = [
    ...headerTree.value,
    createListColumnGroup($t('form-manager.listDesign.newColumnGroup')),
  ];
}

function handleAddChildGroup(parent: ListColumnNode) {
  if (!isListColumnGroup(parent)) return;
  parent.children = [
    ...(parent.children || []),
    createListColumnGroup($t('form-manager.listDesign.newColumnGroup')),
  ];
}

async function handleDeleteGroup(groupId: string) {
  try {
    await ElMessageBox.confirm(
      $t('form-manager.listDesign.deleteGroupConfirm'),
      $t('common.prompt'),
      { type: 'warning' },
    );
    headerTree.value = dissolveListColumnGroup(headerTree.value, groupId);
  } catch {
    // cancelled
  }
}

function removeFieldFromHeader(field: string) {
  headerTree.value = removeFieldFromTree(headerTree.value, field);
}

function removeFieldFromTree(
  nodes: ListColumnNode[],
  fieldName: string,
): ListColumnNode[] {
  return nodes
    .map((node) => {
      if (isListColumnGroup(node)) {
        return {
          ...node,
          children: removeFieldFromTree(node.children || [], fieldName),
        };
      }
      return node;
    })
    .filter((node) => isListColumnGroup(node) || node.field !== fieldName);
}

function onHeaderTreeChange() {
  const seen = new Set<string>();
  const dedupe = (nodes: ListColumnNode[]): ListColumnNode[] => {
    const result: ListColumnNode[] = [];
    for (const node of nodes) {
      if (isListColumnGroup(node)) {
        const children = dedupe(node.children || []);
        result.push({ ...node, children });
        continue;
      }
      if (seen.has(node.field)) continue;
      seen.add(node.field);
      result.push(node);
    }
    return result;
  };
  const next = dedupe(headerTree.value);
  if (JSON.stringify(next) !== JSON.stringify(headerTree.value)) {
    headerTree.value = next;
  }
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <div
      v-if="previewColumns.length > 0"
      class="border-border bg-muted/30 overflow-x-auto rounded-lg border p-3"
    >
      <div class="text-muted-foreground mb-2 text-xs">
        {{ $t('form-manager.listDesign.headerPreview') }}
      </div>
      <ElTable
        :data="[{ _preview: true }, { _preview: true }]"
        border
        size="small"
      >
        <PreviewHeaderColumn
          v-for="(col, idx) in previewColumns"
          :key="col.prop || col.label || idx"
          :col="col"
        />
      </ElTable>
    </div>

    <div class="grid min-h-[320px] grid-cols-1 gap-4 lg:grid-cols-2">
      <div class="border-border flex flex-col rounded-lg border">
        <div class="border-border border-b px-3 py-2">
          <span class="text-foreground text-sm font-medium">
            {{ $t('form-manager.listDesign.availableColumns') }}
          </span>
          <p class="text-muted-foreground mt-1 text-xs">
            {{ $t('form-manager.listDesign.dragToHeaderTip') }}
          </p>
        </div>
        <div class="flex-1 p-3">
          <draggable
            :model-value="leafConfigs"
            item-key="field"
            handle=".palette-drag-handle"
            :sort="false"
            :group="{ name: 'header-columns', pull: 'clone', put: false }"
            :clone="cloneColumnStub"
            class="flex flex-col gap-2"
            @update:model-value="() => {}"
          >
            <template #item="{ element }">
              <div
                class="border-border bg-background hover:border-primary flex cursor-move items-center gap-2 rounded-md border px-3 py-2 transition-colors"
                :class="{
                  'opacity-50': fieldsInHeader.has(element.field),
                }"
              >
                <div
                  class="palette-drag-handle text-muted-foreground hover:text-foreground"
                >
                  <GripVertical class="h-4 w-4" />
                </div>
                <div class="min-w-0 flex-1">
                  <div class="text-foreground truncate text-sm">
                    {{ element.label }}
                  </div>
                  <div class="text-muted-foreground truncate text-xs">
                    {{ element.field }}
                  </div>
                </div>
              </div>
            </template>
          </draggable>
          <div
            v-if="leafConfigs.length === 0"
            class="text-muted-foreground py-8 text-center text-xs"
          >
            {{ $t('form-manager.listDesign.noListFields') }}
          </div>
        </div>
      </div>

      <div class="border-border flex flex-col rounded-lg border">
        <div class="border-border flex items-start justify-between gap-2 border-b px-3 py-2">
          <div class="min-w-0">
            <span class="text-foreground text-sm font-medium">
              {{ $t('form-manager.listDesign.headerStructure') }}
            </span>
            <p class="text-muted-foreground mt-1 text-xs">
              {{ $t('form-manager.listDesign.dragIntoGroupTip') }}
            </p>
          </div>
          <div class="flex shrink-0 flex-wrap items-center justify-end gap-1">
            <ElButton size="small" :icon="Plus" @click="handleAddRootGroup">
              {{ $t('form-manager.listDesign.addColumnGroup') }}
            </ElButton>
            <ElButton size="small" link @click="expandAll">
              {{ $t('form-manager.listDesign.expandAll') }}
            </ElButton>
            <ElButton size="small" link @click="collapseAll">
              {{ $t('form-manager.listDesign.collapseAll') }}
            </ElButton>
          </div>
        </div>
        <div class="flex-1 p-3">
          <ListColumnTreeLevel
            v-model="headerTree"
            drag-group="header-columns"
            :collapsed-group-ids="collapsedGroupIds"
            :depth="0"
            @toggle-collapse="toggleCollapse"
            @add-child-group="handleAddChildGroup"
            @delete-group="handleDeleteGroup"
            @change="onHeaderTreeChange"
          >
            <template #leaf="{ element }">
              <div
                class="border-border bg-background flex items-center gap-2 rounded-md border px-3 py-2"
              >
                <div class="drag-handle text-muted-foreground cursor-move">
                  <GripVertical class="h-4 w-4" />
                </div>
                <div class="min-w-0 flex-1">
                  <div class="text-foreground truncate text-sm">
                    {{
                      leafConfigs.find((item) => item.field === element.field)
                        ?.label || element.label
                    }}
                  </div>
                  <div class="text-muted-foreground truncate text-xs">
                    {{ element.field }}
                  </div>
                </div>
                <ElButton
                  link
                  type="danger"
                  size="small"
                  :icon="Trash2"
                  @click="removeFieldFromHeader(element.field)"
                />
              </div>
            </template>
          </ListColumnTreeLevel>
          <div
            v-if="headerTree.length === 0"
            class="text-muted-foreground border-border rounded-md border border-dashed py-12 text-center text-xs"
          >
            {{ $t('form-manager.listDesign.headerDropPlaceholder') }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
