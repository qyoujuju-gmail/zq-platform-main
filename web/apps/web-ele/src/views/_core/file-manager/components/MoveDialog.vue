<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import { Home, Share2 } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElMessage, ElTree } from 'element-plus';

import { getFileList, getSharedFileList, moveItems } from '#/api/core/file';
import { folderIcon } from '#/assets/file-icons';

import {
  canEditItem,
  canViewItem,
  itemPermission,
  useFileManager,
} from '../composables/useFileManager';

const {
  moveDialogVisible,
  moveTargetIds,
  fileList,
  fetchFiles,
  clearSelection,
  bumpTree,
} = useFileManager();

const loading = ref(false);
/** null = 我的文件根；undefined = 尚未选择 */
const selectedTargetId = ref<null | string | undefined>(undefined);
const treeKey = ref(0);

const excludeIds = computed(() => new Set(moveTargetIds.value));

/** 非本人创建项不能移到「我的文件」全局根（与后端一致） */
const canSelectMyRoot = computed(() => {
  for (const id of moveTargetIds.value) {
    const item = fileList.value.find((f) => f.id === id);
    if (item && itemPermission(item) !== 'owner') {
      return false;
    }
  }
  return true;
});

const treeProps = {
  label: 'name',
  children: 'children',
  isLeaf: 'isLeaf',
};

watch(moveDialogVisible, (val) => {
  if (val) {
    selectedTargetId.value = undefined;
    treeKey.value += 1;
  }
});

function mapFolderNode(item: any) {
  return {
    id: item.id!,
    name: item.name,
    kind: 'folder',
    isLeaf: !item.has_children,
    // view 可展开浏览；仅 edit/manage/owner 可作为移动目标
    selectable: canEditItem(item),
  };
}

const loadNode = async (node: any, resolve: (data: any[]) => void) => {
  if (node.level === 0) {
    return resolve([
      {
        id: 'root',
        name: $t('file-manager.myFiles'),
        kind: 'my-root',
        isLeaf: false,
        selectable: canSelectMyRoot.value,
      },
      {
        id: 'shared-root',
        name: $t('file-manager.sharedWithMe'),
        kind: 'shared-root',
        isLeaf: false,
        selectable: false,
      },
    ]);
  }

  try {
    const data = node.data;
    let folders: any[] = [];

    if (data.id === 'shared-root') {
      const res = await getSharedFileList({
        type: 'folder',
        page: 1,
        pageSize: 100,
      });
      folders = res.items
        .filter(
          (item: any) =>
            item.id &&
            !excludeIds.value.has(item.id) &&
            canViewItem(item),
        )
        .map(mapFolderNode);
    } else {
      const parentId = data.id === 'root' ? null : data.id;
      const res = await getFileList({
        parent_id: parentId,
        type: 'folder',
        page: 1,
        pageSize: 100,
      });
      folders = res.items
        .filter((item: any) => {
          if (!item.id || excludeIds.value.has(item.id)) return false;
          return canViewItem(item);
        })
        .map(mapFolderNode);
    }
    resolve(folders);
  } catch (error) {
    console.error(error);
    resolve([]);
  }
};

const handleNodeClick = (data: any) => {
  if (data.id === 'shared-root') {
    selectedTargetId.value = undefined;
    return;
  }
  if (data.id === 'root' && !canSelectMyRoot.value) {
    selectedTargetId.value = undefined;
    ElMessage.info($t('file-manager.cannotMoveSharedToRoot'));
    return;
  }
  if (data.id !== 'root' && excludeIds.value.has(data.id)) {
    ElMessage.warning($t('file-manager.moveFailed'));
    return;
  }
  // 仅可写目录可作为目标；view 目录仅用于展开
  if (data.id !== 'root' && data.selectable === false) {
    selectedTargetId.value = undefined;
    ElMessage.info($t('file-manager.moveTargetNeedEdit'));
    return;
  }
  selectedTargetId.value = data.id === 'root' ? null : data.id;
};

const handleClose = () => {
  moveDialogVisible.value = false;
};

const handleConfirm = async () => {
  if (moveTargetIds.value.length === 0) return;
  if (selectedTargetId.value === undefined) {
    ElMessage.warning($t('file-manager.selectTargetFolder'));
    return;
  }

  if (
    selectedTargetId.value &&
    excludeIds.value.has(selectedTargetId.value)
  ) {
    ElMessage.warning($t('file-manager.moveFailed'));
    return;
  }

  loading.value = true;
  try {
    await moveItems({
      ids: moveTargetIds.value,
      targetFolderId: selectedTargetId.value,
    });
    ElMessage.success($t('file-manager.moveSuccess'));
    moveDialogVisible.value = false;
    clearSelection();
    bumpTree();
    fetchFiles();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.moveFailed'));
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <ZqDialog
    v-model="moveDialogVisible"
    :title="$t('file-manager.moveTo')"
    width="480px"
    :confirm-loading="loading"
    @confirm="handleConfirm"
    @cancel="handleClose"
  >
    <div class="max-h-[360px] overflow-y-auto">
      <ElTree
        :key="treeKey"
        lazy
        :load="loadNode"
        :props="treeProps"
        :expand-on-click-node="false"
        node-key="id"
        highlight-current
        @node-click="handleNodeClick"
      >
        <template #default="{ data, node }">
          <span class="flex items-center gap-2 py-1">
            <Home v-if="data.id === 'root'" class="size-4" />
            <Share2 v-else-if="data.id === 'shared-root'" class="size-4" />
            <img
              v-else
              :src="folderIcon"
              class="size-4 object-contain"
              alt=""
            />
            <span
              class="truncate text-sm"
              :class="{
                'text-primary font-medium':
                  (data.id === 'root' && selectedTargetId === null) ||
                  data.id === selectedTargetId,
                'text-muted-foreground':
                  data.id === 'shared-root' ||
                  data.selectable === false ||
                  (data.id === 'root' && !canSelectMyRoot),
              }"
            >
              {{ node.label }}
            </span>
          </span>
        </template>
      </ElTree>
    </div>
  </ZqDialog>
</template>
