<script setup lang="ts">
import type { TreeNode } from '../types';

import type { DangerousActionType } from '../composables/use-database-manager-actions';

import { ref } from 'vue';

import { ArrowLeft, RotateCw } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage } from 'element-plus';

import { FuPage } from '#/components/fu-page';

import { provideDatabaseManagerActions } from '../composables/use-database-manager-actions';
import DatabaseTree from './database-tree.vue';
import DetailPanel from './detail-panel.vue';

defineOptions({ name: 'DatabaseManagerWorkspace' });

const props = withDefaults(
  defineProps<{
    connectionTitle?: string;
    rootConnectionCode?: string;
    showBack?: boolean;
  }>(),
  {
    connectionTitle: '',
    rootConnectionCode: undefined,
    showBack: false,
  },
);

const emit = defineEmits<{
  back: [];
}>();

const selectedNode = ref<null | TreeNode>(null);
const activeTab = ref('structure');
const refreshing = ref(false);
const treeRef = ref<InstanceType<typeof DatabaseTree>>();

function handleNodeSelect(node: null | TreeNode) {
  const prevId = selectedNode.value?.id;
  selectedNode.value = node;
  if (node?.id !== prevId) {
    activeTab.value = 'structure';
  }
}

function handleSwitchTab(tabName: string) {
  activeTab.value = tabName;
}

async function handleRefresh() {
  if (!treeRef.value?.handleRefresh) return;
  refreshing.value = true;
  await treeRef.value.handleRefresh();
  refreshing.value = false;
}

function copyName(name: string) {
  navigator.clipboard.writeText(name);
  ElMessage.success($t('database-manager.copiedToClipboard'));
}

provideDatabaseManagerActions({
  canWrite: (node) => treeRef.value?.canWriteOnNode?.(node) ?? false,
  copyName,
  navigateToObject: async (meta, type, label) => {
    await treeRef.value?.selectNodeByMeta?.(meta, type, label);
  },
  openCreateDatabase: (node) => {
    treeRef.value?.openCreateDatabase?.(node);
  },
  openCreateSchema: (node) => {
    treeRef.value?.openCreateSchema?.(node);
  },
  openCreateTable: (node) => {
    treeRef.value?.openCreateTable?.(node);
  },
  openDesignTable: (node) => {
    treeRef.value?.openDesignTable?.(node);
  },
  openDangerousAction: (node, action: DangerousActionType) => {
    if (action === 'renameDatabase') {
      treeRef.value?.renameDatabase?.(node);
      return;
    }
    if (action === 'renameSchema') {
      treeRef.value?.renameSchema?.(node);
      return;
    }
    if (action === 'dropDatabase') {
      treeRef.value?.openDropDatabase?.(node);
      return;
    }
    if (action === 'dropSchema') {
      treeRef.value?.openDropSchema?.(node);
      return;
    }
    treeRef.value?.openDropTable?.(node);
  },
  refreshNode: async (node) => {
    await treeRef.value?.refreshNode?.(node);
  },
  renameDatabase: (node) => {
    treeRef.value?.renameDatabase?.(node);
  },
  renameSchema: (node) => {
    treeRef.value?.renameSchema?.(node);
  },
  switchTab: (tabName) => {
    activeTab.value = tabName;
  },
});
</script>

<template>
  <FuPage
    left-width="300px"
    :left-min-width="250"
    :left-max-width="500"
    :left-padding="false"
    left-content-class="flex flex-col"
  >
    <template #left-header>
      <div class="flex min-w-0 items-center gap-2 pt-2 px-3">
        <div v-if="showBack" text class="shrink-0 flex items-center cursor-pointer" @click="emit('back')">
          <ArrowLeft class="mr-1 h-4 w-4" />
          {{ $t('database-connection.backToConnectionList') }}
        </div>
        <!-- <span
          v-if="showBack && connectionTitle"
          class="min-w-0 flex-1 truncate text-sm font-medium text-[var(--el-text-color-primary)]"
        >
          {{ connectionTitle }}
        </span>
        <ElButton circle class="ml-auto shrink-0" @click="handleRefresh">
          <RotateCw :size="16" :class="{ 'animate-spin': refreshing }" />
        </ElButton> -->
      </div>
    </template>

    <template #left>
      <div class="flex-1 overflow-auto px-5 pb-4">
        <DatabaseTree
          ref="treeRef"
          :selected-node="selectedNode"
          :root-connection-code="rootConnectionCode"
          @select="handleNodeSelect"
          @switch-tab="handleSwitchTab"
        />
      </div>
    </template>

    <template #right>
      <DetailPanel
        v-model:active-tab="activeTab"
        :selected-node="selectedNode"
      />
    </template>
  </FuPage>
</template>
