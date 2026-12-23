<script lang="ts" setup>
import type { ListColumnNode } from '#/views/online-dev/form-manager/types/list-column';

import { computed, ref } from 'vue';

import { Plus } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessageBox, ElTable } from 'element-plus';

import {
  createListColumnGroup,
  dissolveListColumnGroup,
} from '#/utils/list-column-tree';
import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';

import ListColumnTreeLevel from './ListColumnTreeLevel.vue';
import PreviewHeaderColumn from './PreviewHeaderColumn.vue';

const listColumns = defineModel<ListColumnNode[]>({ required: true });

const collapsedGroupIds = ref<Set<string>>(new Set());

const previewColumns = computed(() => buildPreviewColumns(listColumns.value));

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
      return {
        prop: node.field,
        label: node.label || node.field,
        minWidth: 100,
      };
    })
    .filter(Boolean);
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
  walk(listColumns.value);
  collapsedGroupIds.value = ids;
}

function handleAddRootGroup() {
  listColumns.value = [
    ...listColumns.value,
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
    listColumns.value = dissolveListColumnGroup(listColumns.value, groupId);
  } catch {
    // cancelled
  }
}
</script>

<template>
  <div class="flex flex-col gap-3">
    <div class="flex flex-wrap items-center gap-2">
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

    <p class="text-muted-foreground text-xs">
      {{ $t('form-manager.listDesign.dragIntoGroupTip') }}
    </p>

    <ListColumnTreeLevel
      v-model="listColumns"
      :collapsed-group-ids="collapsedGroupIds"
      :depth="0"
      @toggle-collapse="toggleCollapse"
      @add-child-group="handleAddChildGroup"
      @delete-group="handleDeleteGroup"
    >
      <template #leaf="{ element }">
        <slot name="leaf" :element="element" />
      </template>
    </ListColumnTreeLevel>
  </div>
</template>
