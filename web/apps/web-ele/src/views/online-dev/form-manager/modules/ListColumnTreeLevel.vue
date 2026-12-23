<script lang="ts" setup>
import type { ListColumnNode } from '#/views/online-dev/form-manager/types/list-column';

import { watch } from 'vue';

import { ChevronDown, ChevronRight, FolderPlus, GripVertical, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElInput, ElRadio, ElRadioGroup } from 'element-plus';
import draggable from 'vuedraggable';

import { isListColumnGroup } from '#/views/online-dev/form-manager/types/list-column';

defineOptions({ name: 'ListColumnTreeLevel' });

const nodes = defineModel<ListColumnNode[]>({ required: true });

const props = withDefaults(
  defineProps<{
    collapsedGroupIds: Set<string>;
    depth: number;
    dragGroup?: string;
  }>(),
  {
    dragGroup: 'list-columns',
  },
);

const emit = defineEmits<{
  (e: 'toggle-collapse', groupId: string): void;
  (e: 'add-child-group', node: ListColumnNode): void;
  (e: 'delete-group', groupId: string): void;
  (e: 'change'): void;
}>();

function getNodeKey(node: ListColumnNode) {
  return isListColumnGroup(node) ? node.id : node.field;
}

function ensureGroupChildren(items: ListColumnNode[]) {
  for (const node of items) {
    if (isListColumnGroup(node)) {
      if (!node.children) {
        node.children = [];
      } else {
        ensureGroupChildren(node.children);
      }
    }
  }
}

watch(
  nodes,
  (value) => {
    if (value?.length) ensureGroupChildren(value);
  },
  { deep: true, immediate: true },
);
</script>

<template>
  <draggable
    v-model="nodes"
    :item-key="getNodeKey"
    handle=".drag-handle"
    :group="props.dragGroup"
    :animation="200"
    @change="() => emit('change')"
    class="flex flex-col gap-3"
    :class="props.depth > 0 ? 'border-border ml-4 border-l pl-3' : ''"
  >
    <template #item="{ element }">
      <div v-if="isListColumnGroup(element)" class="flex flex-col gap-2">
        <div
          class="border-border bg-muted/20 flex items-center gap-2 rounded-md border px-3 py-2"
        >
          <div class="drag-handle text-muted-foreground cursor-move">
            <GripVertical class="h-4 w-4" />
          </div>
          <ElButton
            link
            class="!p-0"
            @click="emit('toggle-collapse', element.id)"
          >
            <ChevronDown
              v-if="!props.collapsedGroupIds.has(element.id)"
              class="h-4 w-4"
            />
            <ChevronRight v-else class="h-4 w-4" />
          </ElButton>
          <span class="text-muted-foreground text-xs">
            {{ $t('form-manager.listDesign.columnGroup') }}
          </span>
          <ElInput
            v-model="element.label"
            size="small"
            class="max-w-[200px]"
            :placeholder="$t('form-manager.listDesign.groupName')"
          />
          <ElRadioGroup
            v-model="element.headerAlign"
            size="small"
            class="ml-2"
          >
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
          <div class="flex-1" />
          <ElButton
            size="small"
            link
            :icon="FolderPlus"
            @click="emit('add-child-group', element)"
          >
            {{ $t('form-manager.listDesign.addChildGroup') }}
          </ElButton>
          <ElButton
            size="small"
            link
            type="danger"
            :icon="Trash2"
            @click="emit('delete-group', element.id)"
          />
        </div>

        <div v-show="!props.collapsedGroupIds.has(element.id)">
          <ListColumnTreeLevel
            v-model="element.children"
            :drag-group="props.dragGroup"
            :collapsed-group-ids="props.collapsedGroupIds"
            :depth="props.depth + 1"
            @toggle-collapse="(id) => emit('toggle-collapse', id)"
            @add-child-group="(node) => emit('add-child-group', node)"
            @delete-group="(id) => emit('delete-group', id)"
            @change="() => emit('change')"
          >
            <template #leaf="slotProps">
              <slot name="leaf" v-bind="slotProps" />
            </template>
          </ListColumnTreeLevel>
        </div>
      </div>

      <div v-else>
        <slot name="leaf" :element="element" />
      </div>
    </template>
  </draggable>
</template>
