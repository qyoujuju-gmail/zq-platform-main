<script setup lang="ts">
import { computed, inject, ref, watch } from 'vue';

import {
  ChevronRight,
  ArrowUpDown,
  Clock,
  FileAudio,
  FileText,
  FileVideo,
  Home,
  Images,
  Move,
  LayoutGrid,
  List,
  Plus,
  RotateCw,
  Search,
  Trash2,
  Upload,
} from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElBreadcrumb,
  ElBreadcrumbItem,
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElPopover,
} from 'element-plus';

import {
  batchDelete,
  clearRecentOpened,
  emptyTrash,
  purgeTrashItems,
  removeRecentOpened,
  restoreTrashItems,
} from '#/api/core/file';

import type {
  BrowseFileKind,
  BrowseSortBy,
  BrowseSortOrder,
} from '../composables/browseQuery';
import {
  canManageItem,
  isLibraryView,
  useFileManager,
} from '../composables/useFileManager';
import { useFileUploader } from '../composables/useFileUploader';
import { FILE_GLOBAL_SEARCH_KEY } from '../search-context';

import CreateFileMenu from './CreateFileMenu.vue';
import FileFilterPopover from './FileFilterPopover.vue';
import FileSortDropdown from './FileSortDropdown.vue';
import UploadListPanel from './UploadListPanel.vue';

const {
  displayMode,
  layoutView,
  breadcrumbs,
  currentFolderId,
  selectedFileIds,
  fileList,
  keyword,
  fileKinds,
  sortBy,
  sortOrder,
  setKeyword,
  setFileKinds,
  setSort,
  navigateToFolder,
  openCreateFolderDialog,
  openCreateFileDialog,
  openMoveDialog,
  fetchFiles,
  clearSelection,
  bumpTree,
  canUploadHere,
} = useFileManager();

const { uploading, panelVisible, uploadFiles } = useFileUploader();

const globalSearch = inject<{ openGlobalSearch: (preset?: string) => void }>(
  FILE_GLOBAL_SEARCH_KEY,
);

const canOperate = (item: any) => canManageItem(item);

const operableSelectedIds = computed(() =>
  [...selectedFileIds.value].filter((id) => {
    const item = fileList.value.find((f) => f.id === id);
    return item ? canOperate(item) : false;
  }),
);

const fileInputRef = ref<HTMLInputElement | null>(null);
const folderInputRef = ref<HTMLInputElement | null>(null);
const deleting = ref(false);

const openGlobalSearch = () => {
  // 避免关闭弹窗后焦点回到只读输入框再次触发打开
  const active = document.activeElement as HTMLElement | null;
  active?.blur?.();
  globalSearch?.openGlobalSearch();
};

const isTrash = computed(() => layoutView.value === 'trash');
const isRecent = computed(() => layoutView.value === 'recent');
const isLibrary = computed(() => isLibraryView(layoutView.value));
/** 我的文件 / 与我共享 / 最近打开 支持类型筛选 */
const showTypeFilter = computed(
  () =>
    !isTrash.value &&
    !isLibrary.value &&
    (layoutView.value === 'files' ||
      layoutView.value === 'shared' ||
      layoutView.value === 'recent'),
);
/** 回收站不提供排序 */
const showSort = computed(() => !isTrash.value);
const filterActive = computed(() => (fileKinds.value?.length || 0) > 0);

const handleFilterConfirm = (kinds: BrowseFileKind[]) => {
  const prev = (fileKinds.value || []).join(',');
  const next = kinds.join(',');
  setFileKinds(kinds);
  if (prev === next) return;
  clearSelection();
  fetchFiles();
};

const handleSortChange = (payload: {
  sortBy: BrowseSortBy;
  sortOrder: BrowseSortOrder;
}) => {
  if (
    payload.sortBy === (sortBy.value || 'default') &&
    payload.sortOrder === (sortOrder.value || 'desc')
  ) {
    return;
  }
  setSort(payload.sortBy, payload.sortOrder);
  clearSelection();
  fetchFiles();
};

const libraryTitle = computed(() => {
  switch (layoutView.value) {
    case 'videos':
      return { icon: FileVideo, label: $t('file-manager.myVideos') };
    case 'images':
      return { icon: Images, label: $t('file-manager.myImages') };
    case 'audio':
      return { icon: FileAudio, label: $t('file-manager.myAudio') };
    case 'documents':
      return { icon: FileText, label: $t('file-manager.myDocuments') };
    default:
      return null;
  }
});

/** 分类库内名称筛选（与后端 name 参数对应） */
const libraryFilter = ref('');
let libraryFilterTimer: ReturnType<typeof setTimeout> | undefined;

watch(layoutView, () => {
  libraryFilter.value = '';
  if (libraryFilterTimer) {
    clearTimeout(libraryFilterTimer);
    libraryFilterTimer = undefined;
  }
});

watch(
  keyword,
  (val) => {
    const next = val || '';
    if (isLibrary.value && libraryFilter.value !== next) {
      libraryFilter.value = next;
    }
  },
  { immediate: true },
);

const applyLibraryFilter = (value: string) => {
  if (libraryFilterTimer) clearTimeout(libraryFilterTimer);
  libraryFilterTimer = setTimeout(() => {
    setKeyword(value.trim());
    clearSelection();
    fetchFiles();
  }, 300);
};

const handleLibraryFilterUpdate = (value: string | number) => {
  const text = String(value ?? '');
  libraryFilter.value = text;
  applyLibraryFilter(text);
};

const handleLibraryFilterClear = () => {
  libraryFilter.value = '';
  if (libraryFilterTimer) clearTimeout(libraryFilterTimer);
  setKeyword('');
  clearSelection();
  fetchFiles();
};

// 合并同一次交互里 layoutView + currentFolderId 的连续变更，避免重复请求
let fetchScheduled = false;
const scheduleFetch = () => {
  if (fetchScheduled) return;
  fetchScheduled = true;
  queueMicrotask(() => {
    fetchScheduled = false;
    fetchFiles();
  });
};

watch(layoutView, () => {
  clearSelection();
  scheduleFetch();
});

watch(currentFolderId, () => {
  if (!isTrash.value && !isRecent.value && !isLibrary.value) scheduleFetch();
});

const handleBreadcrumbClick = (id: null | string, name: string) => {
  navigateToFolder(id, name);
};

const handleCreateFolder = () => {
  openCreateFolderDialog();
};

const handleCreateFile = (typeId: string) => {
  openCreateFileDialog(typeId);
};

const handleUploadFile = () => {
  fileInputRef.value?.click();
};

const handleUploadFolder = () => {
  folderInputRef.value?.click();
};

const handleBatchDelete = async () => {
  const ids = operableSelectedIds.value;
  if (ids.length === 0) {
    ElMessage.warning($t('file-manager.noOperableItems'));
    return;
  }

  try {
    await ElMessageBox.confirm(
      $t('file-manager.batchDeleteConfirm', {
        count: ids.length,
      }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );

    deleting.value = true;
    await batchDelete({ ids });
    ElMessage.success($t('file-manager.movedToTrash'));
    clearSelection();
    bumpTree();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') {
      console.error(error);
    }
  } finally {
    deleting.value = false;
  }
};

const handleBatchMove = () => {
  const ids = operableSelectedIds.value;
  if (ids.length === 0) {
    ElMessage.warning($t('file-manager.noOperableItems'));
    return;
  }
  openMoveDialog(ids);
};

const handleBatchRestore = async () => {
  if (selectedFileIds.value.size === 0) return;
  try {
    deleting.value = true;
    await restoreTrashItems([...selectedFileIds.value]);
    ElMessage.success($t('file-manager.restoreSuccess'));
    clearSelection();
    bumpTree();
    fetchFiles();
  } catch (error) {
    console.error(error);
  } finally {
    deleting.value = false;
  }
};

const handleBatchPurge = async () => {
  if (selectedFileIds.value.size === 0) return;
  try {
    await ElMessageBox.confirm(
      $t('file-manager.batchPermanentDeleteConfirm', {
        count: selectedFileIds.value.size,
      }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    deleting.value = true;
    await purgeTrashItems([...selectedFileIds.value]);
    ElMessage.success($t('file-manager.permanentDeleteSuccess'));
    clearSelection();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') console.error(error);
  } finally {
    deleting.value = false;
  }
};

const handleEmptyTrash = async () => {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.emptyTrashConfirm'),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    deleting.value = true;
    await emptyTrash();
    ElMessage.success($t('file-manager.emptyTrashSuccess'));
    clearSelection();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') console.error(error);
  } finally {
    deleting.value = false;
  }
};

const handleBatchRemoveFromRecent = async () => {
  const ids = [...selectedFileIds.value];
  if (ids.length === 0) return;
  try {
    await ElMessageBox.confirm(
      $t('file-manager.batchRemoveFromRecentConfirm', {
        count: ids.length,
      }),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    deleting.value = true;
    await Promise.all(ids.map((id) => removeRecentOpened(id)));
    ElMessage.success($t('file-manager.removeFromRecentSuccess'));
    clearSelection();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') console.error(error);
  } finally {
    deleting.value = false;
  }
};

const handleClearRecent = async () => {
  try {
    await ElMessageBox.confirm(
      $t('file-manager.clearRecentConfirm'),
      $t('file-manager.tip'),
      {
        type: 'warning',
        confirmButtonText: $t('file-manager.confirm'),
        cancelButtonText: $t('file-manager.cancel'),
      },
    );
    deleting.value = true;
    await clearRecentOpened();
    ElMessage.success($t('file-manager.clearRecentSuccess'));
    clearSelection();
    fetchFiles();
  } catch (error) {
    if (error !== 'cancel') console.error(error);
  } finally {
    deleting.value = false;
  }
};

const handleFileChange = async (event: Event) => {
  const target = event.target as HTMLInputElement;
  const files = target.files;
  if (!files || files.length === 0) return;
  try {
    await uploadFiles(files);
  } finally {
    target.value = '';
  }
};
</script>

<template>
  <div class="">
    <div class="flex items-center justify-between px-4 py-3">
      <input
        ref="fileInputRef"
        type="file"
        multiple
        class="hidden"
        @change="handleFileChange"
      />
      <input
        ref="folderInputRef"
        type="file"
        webkitdirectory
        class="hidden"
        @change="handleFileChange"
      />

      <div class="mr-4 flex flex-1 items-center overflow-hidden">
        <template v-if="isTrash">
          <span class="text-foreground flex items-center gap-2 font-medium">
            <Trash2 class="size-4" />
            {{ $t('file-manager.trash') }}
          </span>
        </template>
        <template v-else-if="isRecent">
          <span class="text-foreground flex items-center gap-2 font-medium">
            <Clock class="size-4" />
            {{ $t('file-manager.recentOpened') }}
          </span>
        </template>
        <template v-else-if="isLibrary && libraryTitle">
          <span class="text-foreground flex items-center gap-2 font-medium">
            <component :is="libraryTitle.icon" class="size-4" />
            {{ libraryTitle.label }}
          </span>
        </template>
        <ElBreadcrumb v-else :separator-icon="ChevronRight">
          <ElBreadcrumbItem
            v-for="(item, index) in breadcrumbs"
            :key="item.id || 'root'"
          >
            <span
              class="hover:text-primary flex cursor-pointer items-center gap-1"
              :class="{
                'text-foreground font-bold': index === breadcrumbs.length - 1,
              }"
              @click="handleBreadcrumbClick(item.id, item.name)"
            >
              <Home v-if="index === 0" class="size-4" />
              {{ item.name }}
            </span>
          </ElBreadcrumbItem>
        </ElBreadcrumb>
      </div>

      <div class="file-toolbar-actions">
        <ElInput
          v-if="isLibrary"
          clearable
          size="default"
          :model-value="libraryFilter"
          :placeholder="$t('file-manager.libraryFilterPlaceholder')"
          class="file-toolbar-search"
          @update:model-value="handleLibraryFilterUpdate"
          @clear="handleLibraryFilterClear"
        >
          <template #prefix>
            <Search class="size-4" />
          </template>
        </ElInput>
        <ElInput
          v-else-if="!isTrash && !isRecent"
          readonly
          size="default"
          tabindex="0"
          :model-value="''"
          :placeholder="$t('file-manager.globalSearchPlaceholder')"
          class="file-toolbar-search cursor-pointer"
          @click="openGlobalSearch()"
          @keydown.enter.prevent="openGlobalSearch()"
          @keydown.space.prevent="openGlobalSearch()"
        >
          <template #prefix>
            <Search class="size-4" />
          </template>
        </ElInput>

        <div class="file-toolbar-cluster">
          <div class="file-toolbar-segment" role="group">
            <button
              type="button"
              class="file-toolbar-segment__btn"
              :class="{ 'is-active': displayMode === 'grid' }"
              :title="$t('file-manager.gridView')"
              @click="displayMode = 'grid'"
            >
              <LayoutGrid class="size-4" />
            </button>
            <button
              type="button"
              class="file-toolbar-segment__btn"
              :class="{ 'is-active': displayMode === 'list' }"
              :title="$t('file-manager.listView')"
              @click="displayMode = 'list'"
            >
              <List class="size-4" />
            </button>
          </div>

          <FileFilterPopover
            v-if="showTypeFilter"
            :model-value="fileKinds || []"
            :active="filterActive"
            @confirm="handleFilterConfirm"
          />
          <FileSortDropdown
            v-if="showSort"
            :sort-by="sortBy || 'default'"
            :sort-order="sortOrder || 'desc'"
            @change="handleSortChange"
          />

          <ElButton circle size="default" :title="$t('common.refresh')" @click="fetchFiles">
            <template #icon>
              <RotateCw class="size-4" />
            </template>
          </ElButton>

          <ElPopover
            v-model:visible="panelVisible"
            placement="bottom-end"
            :width="400"
            :popper-options="{
              modifiers: [{ name: 'offset', options: { offset: [180, 8] } }],
            }"
            trigger="click"
            :show-arrow="false"
            :teleported="true"
            popper-class="upload-list-popper"
          >
            <template #reference>
              <ElButton
                circle
                size="default"
                class="upload-list-badge"
                :title="$t('file-manager.uploadList')"
                :type="panelVisible ? 'primary' : 'default'"
              >
                <template #icon>
                  <ArrowUpDown
                    class="size-4"
                    :class="{ 'animate-pulse': uploading }"
                  />
                </template>
              </ElButton>
            </template>
            <UploadListPanel />
          </ElPopover>
        </div>

        <div v-if="isTrash" class="file-toolbar-primary">
          <ElButton
            v-if="selectedFileIds.size > 0"
            type="primary"
            plain
            size="default"
            :loading="deleting"
            @click="handleBatchRestore"
          >
            {{ $t('file-manager.batchRestore') }}
          </ElButton>
          <ElButton
            v-if="selectedFileIds.size > 0"
            type="danger"
            plain
            size="default"
            :loading="deleting"
            @click="handleBatchPurge"
          >
            <Trash2 v-if="!deleting" class="mr-1.5 size-4" />
            {{ $t('file-manager.permanentDelete') }}
          </ElButton>
          <ElButton
            type="danger"
            plain
            size="default"
            :loading="deleting"
            @click="handleEmptyTrash"
          >
            {{ $t('file-manager.emptyTrash') }}
          </ElButton>
        </div>
        <div v-else-if="isRecent" class="file-toolbar-primary">
          <ElButton
            v-if="selectedFileIds.size > 0"
            type="danger"
            plain
            size="default"
            :loading="deleting"
            @click="handleBatchRemoveFromRecent"
          >
            {{ $t('file-manager.removeFromRecent') }}
          </ElButton>
          <ElButton
            type="danger"
            plain
            size="default"
            :loading="deleting"
            :disabled="fileList.length === 0"
            @click="handleClearRecent"
          >
            {{ $t('file-manager.clearRecent') }}
          </ElButton>
        </div>
        <div
          v-else-if="
            selectedFileIds.size > 0 || canUploadHere
          "
          class="file-toolbar-primary"
        >
          <ElButton
            v-if="selectedFileIds.size > 0"
            type="primary"
            plain
            size="default"
            @click="handleBatchMove"
          >
            <Move class="mr-1.5 size-4" />
            {{ $t('file-manager.batchMove') }}
          </ElButton>
          <ElButton
            v-if="selectedFileIds.size > 0"
            type="danger"
            plain
            size="default"
            :loading="deleting"
            @click="handleBatchDelete"
          >
            <Trash2 v-if="!deleting" class="mr-1.5 size-4" />
            {{ $t('file-manager.batchDelete') }}
          </ElButton>

          <ElDropdown v-if="canUploadHere" trigger="click">
            <ElButton
              type="primary"
              plain
              size="default"
              class="hidden sm:inline-flex"
            >
              <Plus class="mr-1.5 size-4" />
              {{ $t('file-manager.new') }}
            </ElButton>
            <template #dropdown>
              <CreateFileMenu
                @folder="handleCreateFolder"
                @file="handleCreateFile"
              />
            </template>
          </ElDropdown>

          <ElDropdown v-if="canUploadHere" trigger="click">
            <ElButton
              type="primary"
              size="default"
              class="hidden sm:inline-flex"
            >
              <Upload class="mr-1.5 size-4" />
              {{ $t('file-manager.upload') }}
            </ElButton>
            <template #dropdown>
              <ElDropdownMenu>
                <ElDropdownItem @click="handleUploadFile">
                  {{ $t('file-manager.uploadFile') }}
                </ElDropdownItem>
                <ElDropdownItem @click="handleUploadFolder">
                  {{ $t('file-manager.uploadFolder') }}
                </ElDropdownItem>
              </ElDropdownMenu>
            </template>
          </ElDropdown>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.file-toolbar-actions {
  --ft-h: 32px;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 8px;
}

.file-toolbar-search {
  width: 10rem;
}

@media (min-width: 640px) {
  .file-toolbar-search {
    width: 14rem;
  }
}

.file-toolbar-search :deep(.el-input__wrapper) {
  height: var(--ft-h);
  min-height: var(--ft-h);
  border-radius: calc(var(--ft-h) / 2);
}

.file-toolbar-cluster {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-toolbar-cluster > :deep(*),
.file-toolbar-cluster :deep(.el-button),
.file-toolbar-cluster :deep(.el-tooltip__trigger) {
  margin-left: 0;
}

.file-toolbar-primary {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-toolbar-primary :deep(.el-button),
.file-toolbar-primary :deep(.el-dropdown) {
  margin-left: 0;
}

.file-toolbar-segment {
  display: inline-flex;
  align-items: center;
  height: var(--ft-h);
  min-width: 4.5rem;
  padding: 2px 4px;
  gap: 4px;
  border: 1px solid var(--el-border-color);
  border-radius: calc(var(--ft-h) / 2);
  background: var(--el-fill-color-blank);
}

.file-toolbar-segment__btn {
  display: inline-flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  min-width: calc(var(--ft-h) - 4px);
  height: calc(var(--ft-h) - 6px);
  padding: 0 6px;
  border: none;
  border-radius: calc((var(--ft-h) - 6px) / 2);
  background: transparent;
  color: var(--el-text-color-regular);
  cursor: pointer;
  transition:
    background-color 0.15s ease,
    color 0.15s ease;
}

.file-toolbar-segment__btn:hover {
  background: var(--el-fill-color-light);
  color: var(--el-text-color-primary);
}

.file-toolbar-segment__btn.is-active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.file-toolbar-actions :deep(.el-button) {
  height: var(--ft-h);
  min-height: var(--ft-h);
}

/* Element Plus 默认 .el-button + .el-button { margin-left: 12px }，改由 gap 控制间距 */
.file-toolbar-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.file-toolbar-actions :deep(.el-button.is-circle) {
  width: var(--ft-h);
  height: var(--ft-h);
  padding: 0;
}

.file-toolbar-actions :deep(.el-button .el-icon),
.file-toolbar-actions :deep(.el-button [class*='size-4']) {
  width: 1rem;
  height: 1rem;
}

.file-toolbar-cluster :deep(.el-dropdown),
.file-toolbar-primary :deep(.el-dropdown) {
  display: inline-flex;
  align-items: center;
  line-height: 1;
}

.file-toolbar-cluster :deep(.el-dropdown > span),
.file-toolbar-primary :deep(.el-dropdown > span) {
  display: inline-flex;
  align-items: center;
  line-height: 1;
}
</style>

<style>
.upload-list-popper.el-popper {
  padding: 12px 10px !important;
  border-radius: 12px !important;
  border: 1px solid var(--el-border-color-lighter) !important;
  box-shadow: var(--el-box-shadow-dark) !important;
}
</style>

