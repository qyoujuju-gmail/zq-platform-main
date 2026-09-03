<script setup lang="ts">
import type { TreeNode } from '../types';

import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { getTablesApi, getViewsApi } from '#/api/core/database-manager';

import { useDatabaseManagerActions } from '../composables/use-database-manager-actions';
import ObjectListTable from './object-list-table.vue';

interface Props {
  node: TreeNode;
  objectType: 'table' | 'view';
}

const props = defineProps<Props>();

const actions = useDatabaseManagerActions();
const loading = ref(false);
const items = ref<any[]>([]);

async function loadObjects() {
  if (!props.node.meta?.dbName || !props.node.meta?.database) {
    return;
  }

  loading.value = true;
  try {
    if (props.objectType === 'table') {
      items.value = await getTablesApi(
        props.node.meta.dbName,
        props.node.meta.database,
        props.node.meta.schema,
      );
    } else {
      items.value = await getViewsApi(
        props.node.meta.dbName,
        props.node.meta.database,
        props.node.meta.schema,
      );
    }
  } catch (error) {
    console.error('Failed to load objects:', error);
    ElMessage.error($t('database-manager.loadObjectListFailed'));
  } finally {
    loading.value = false;
  }
}

async function handleSelect(name: string) {
  if (!props.node.meta) {
    return;
  }
  await actions.navigateToObject(
    props.node.meta,
    props.objectType,
    name,
  );
}

watch(
  () => props.node,
  () => {
    loadObjects();
  },
  { immediate: true },
);
</script>

<template>
  <ObjectListTable
    :items="items"
    :loading="loading"
    :object-type="objectType"
    @select="handleSelect"
  />
</template>
