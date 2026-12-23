<script setup lang="ts">
import { computed, nextTick, onMounted, provide, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { Page } from '@vben/common-ui';

import CreateFileDialog from './components/CreateFileDialog.vue';
import CreateFolderDialog from './components/CreateFolderDialog.vue';
import FileList from './components/FileList.vue';
import FileSearchDialog from './components/FileSearchDialog.vue';
import FileToolbar from './components/FileToolbar.vue';
import FolderTree from './components/FolderTree.vue';
import MoveDialog from './components/MoveDialog.vue';
import NameConflictDialog from './components/NameConflictDialog.vue';
import { provideFileManager } from './composables/useFileManager';
import { consumeLocateIntent } from './composables/useFileSearch';
import {
  createFileUploader,
  provideFileUploader,
} from './composables/useFileUploader';
import {
  FILE_GLOBAL_SEARCH_KEY,
  type FileGlobalSearchContext,
} from './search-context';

const route = useRoute();
const router = useRouter();
const fileManager = provideFileManager();

/** 无基础布局时没有 Layout 去更新 --vben-content-height，需改用视口高度铺满 */
const isNoBasicLayout = computed(() => Boolean(route.meta?.noBasicLayout));

const searchDialogVisible = ref(false);
const searchDialogKeyword = ref('');

const openGlobalSearch = async (preset = '') => {
  searchDialogKeyword.value = preset;
  if (searchDialogVisible.value) {
    // 已打开时强制走一遍关闭再开，确保 reset / 预填生效
    searchDialogVisible.value = false;
    await nextTick();
  }
  searchDialogVisible.value = true;
};

provide<FileGlobalSearchContext>(FILE_GLOBAL_SEARCH_KEY, { openGlobalSearch });

provideFileUploader(
  createFileUploader({
    getParentId: () => fileManager.currentFolderId.value,
    onSuccess: () => {
      fileManager.fetchFiles();
      fileManager.bumpTree();
    },
    canUpload: () => fileManager.canUploadHere.value,
  }),
);

onMounted(async () => {
  const intent = consumeLocateIntent();
  if (intent) {
    await fileManager.locateToFolder(
      intent.folderId,
      intent.breadcrumbTrail,
      intent.layoutView,
    );
  }

  // 兼容 /tool/file/search 跳转：?globalSearch=1&q=
  if (route.query.globalSearch === '1') {
    const q = Array.isArray(route.query.q)
      ? String(route.query.q[0] ?? '')
      : String(route.query.q ?? '');
    openGlobalSearch(q.trim());
    const nextQuery = { ...route.query };
    delete nextQuery.globalSearch;
    delete nextQuery.q;
    router.replace({ path: route.path, query: nextQuery });
  }
});
</script>

<template>
  <component
    :is="isNoBasicLayout ? 'div' : Page"
    v-bind="isNoBasicLayout ? {} : { autoContentHeight: true }"
    :class="
      isNoBasicLayout
        ? 'bg-background-deep box-border flex h-dvh w-full overflow-hidden p-3'
        : undefined
    "
  >
    <div class="flex h-full min-h-0 w-full gap-3 overflow-hidden">
      <aside
        class="bg-background border-border flex w-56 flex-shrink-0 flex-col overflow-hidden rounded-[10px]"
      >
        <FolderTree />
      </aside>
      <div
        class="bg-background flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden rounded-[10px]"
      >
        <FileToolbar />
        <div class="relative min-h-0 flex-1 overflow-hidden">
          <FileList />
        </div>
      </div>
      <CreateFolderDialog />
      <CreateFileDialog />
      <MoveDialog />
      <NameConflictDialog />
      <FileSearchDialog
        v-model="searchDialogVisible"
        :initial-keyword="searchDialogKeyword"
      />
    </div>
  </component>
</template>
