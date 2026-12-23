<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { SystemFileManagerApi } from '#/api/core/file';

import { nextTick, ref, watch } from 'vue';

import { Search } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
} from 'element-plus';


import { downloadFileById } from '#/composables/useFileUrl';
import { openFileSmart } from '#/utils/file-preview';

import {
  useFileSearch,
  type SearchFileKind,
  type SearchScope,
  type SearchSort,
  type SearchTypeFilter,
} from '../composables/useFileSearch';
import { useFileManager } from '../composables/useFileManager';
import FileSearchResults from './FileSearchResults.vue';

const visible = defineModel<boolean>({ default: false });

const props = defineProps<{
  /** 打开时预填关键词 */
  initialKeyword?: string;
}>();

const emit = defineEmits<{
  closed: [];
}>();

const searchInputRef = ref<InstanceType<typeof ElInput>>();
const searchInput = ref('');

const { locateToFolder } = useFileManager();

const {
  keyword,
  scope,
  sort,
  fileKind,
  typeFilter,
  items,
  total,
  loading,
  loadingMore,
  noMore,
  setKeyword,
  setScope,
  setSort,
  setFileKind,
  setTypeFilter,
  fetchSearch,
  loadMore,
  reset,
} = useFileSearch();

watch(keyword, (val) => {
  if (val !== searchInput.value) searchInput.value = val;
});

watch(searchInput, (val) => {
  if (val !== keyword.value) setKeyword(val);
});

watch(visible, async (open) => {
  if (open) {
    reset(props.initialKeyword?.trim() || '');
    searchInput.value = keyword.value;
    await nextTick();
    // Element Plus ElInput 暴露 focus()
    (searchInputRef.value as any)?.focus?.();
  } else {
    emit('closed');
  }
});

const getBreadcrumb = (item: SystemFileManagerApi.FileSearchResultItem) =>
  item.pathBreadcrumb || item.path_breadcrumb || [];

const isFolder = (item: SystemFileManagerApi.FileSearchResultItem) =>
  item.file_type === 'folder' || (item as any).type === 'folder';

const resolveLayoutView = (
  item: SystemFileManagerApi.FileSearchResultItem,
): 'files' | 'shared' => {
  const hint = item.layoutHint || item.layout_hint;
  if (hint === 'shared') return 'shared';
  if (hint === 'mine') return 'files';
  const perm = item.myPermission || item.my_permission;
  return perm === 'owner' ? 'files' : 'shared';
};

const buildTrail = (
  item: SystemFileManagerApi.FileSearchResultItem,
  includeSelf: boolean,
) => {
  const crumbs = getBreadcrumb(item);
  const layoutView = resolveLayoutView(item);
  const rootName =
    layoutView === 'shared'
      ? $t('file-manager.sharedWithMe')
      : $t('file-manager.myFiles');
  const trail: Array<{ id: null | string; name: string }> = [
    { id: null, name: rootName },
    ...crumbs.map((c) => ({ id: c.id, name: c.name })),
  ];
  if (includeSelf && item.id) {
    trail.push({ id: item.id, name: item.name });
  }
  return trail;
};

const closeDialog = () => {
  visible.value = false;
};

const goLocate = async (item: SystemFileManagerApi.FileSearchResultItem) => {
  const layoutView = resolveLayoutView(item);
  if (isFolder(item)) {
    await locateToFolder(item.id || null, buildTrail(item, true), layoutView);
  } else {
    const crumbs = getBreadcrumb(item);
    const parentId = item.parent_id || crumbs[crumbs.length - 1]?.id || null;
    await locateToFolder(parentId, buildTrail(item, false), layoutView);
  }
  closeDialog();
};

const handleOpen = async (
  item: SystemFileManagerApi.FileSearchResultItem,
) => {
  if (isFolder(item)) {
    await goLocate(item);
    return;
  }
  closeDialog();
  const rootId = item.parent_id || undefined;
  await openFileSmart(item.id!, item.name, item.file_ext, {
    ...(rootId ? { rootId: String(rootId) } : {}),
  });
};

const handleDownload = async (
  item: SystemFileManagerApi.FileSearchResultItem,
) => {
  if (!item.id || isFolder(item)) return;
  try {
    await downloadFileById(item.id, item.name || 'download');
  } catch {
    ElMessage.error($t('file-manager.downloadFailed'));
  }
};

const onScopeChange = (v: string) => setScope(v as SearchScope);
const onTypeFilterChange = (v: string) => {
  const next = (v === 'all' ? '' : v) as SearchTypeFilter;
  setTypeFilter(next);
  if (next === 'folder' && fileKind.value) {
    setFileKind('');
  }
};
const onFileKindChange = (v: string) => {
  const next = (v === 'all' ? '' : v) as SearchFileKind;
  setFileKind(next);
  if (next && typeFilter.value === 'folder') {
    setTypeFilter('');
  }
};
const onSortChange = (v: string) => setSort(v as SearchSort);
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="$t('file-manager.globalSearch')"
    width="860px"
    content-height="580px"
    class="file-search-dialog-root"
    :show-footer="false"
    :destroy-on-close="true"
    :close-on-click-modal="true"
  >
    <div class="file-search-dialog flex h-full min-h-[540px] flex-col gap-3">
      <!-- 第一行：搜索框 -->
      <ElInput
        ref="searchInputRef"
        v-model="searchInput"
        clearable
        size="large"
        class="file-search-input w-full"
        :placeholder="$t('file-manager.globalSearchPlaceholder')"
        @keyup.enter="fetchSearch(true)"
      >
        <template #prefix>
          <Search class="text-muted-foreground size-[18px]" />
        </template>
      </ElInput>

      <!-- 第二行：筛选条件 -->
      <div
        class="border-border bg-muted/30 file-search-toolbar flex shrink-0 items-center justify-between gap-4 rounded-lg border px-4 py-2.5"
      >
        <div class="flex min-w-0 flex-1 items-center gap-5">
          <div class="file-search-filter-item">
            <span class="file-search-filter-label">
              {{ $t('file-manager.searchFilterLabel.scope') }}
            </span>
            <ElSelect
              :model-value="scope"
              size="small"
              class="file-search-filter file-search-filter--scope"
              @update:model-value="onScopeChange"
            >
              <ElOption value="all" :label="$t('file-manager.searchScope.all')" />
              <ElOption value="mine" :label="$t('file-manager.searchScope.mine')" />
              <ElOption
                value="shared"
                :label="$t('file-manager.searchScope.shared')"
              />
            </ElSelect>
          </div>

          <div class="file-search-filter-item">
            <span class="file-search-filter-label">
              {{ $t('file-manager.searchFilterLabel.type') }}
            </span>
            <ElSelect
              :model-value="typeFilter || 'all'"
              size="small"
              class="file-search-filter file-search-filter--type"
              @update:model-value="onTypeFilterChange"
            >
              <ElOption value="all" :label="$t('file-manager.searchType.all')" />
              <ElOption value="file" :label="$t('file-manager.searchType.file')" />
              <ElOption
                value="folder"
                :label="$t('file-manager.searchType.folder')"
              />
            </ElSelect>
          </div>

          <div class="file-search-filter-item">
            <span class="file-search-filter-label">
              {{ $t('file-manager.searchFilterLabel.kind') }}
            </span>
            <ElSelect
              :model-value="fileKind || 'all'"
              size="small"
              class="file-search-filter file-search-filter--kind"
              @update:model-value="onFileKindChange"
            >
              <ElOption
                value="all"
                :label="$t('file-manager.searchFileKind.all')"
              />
              <ElOption
                value="image"
                :label="$t('file-manager.searchFileKind.image')"
              />
              <ElOption
                value="video"
                :label="$t('file-manager.searchFileKind.video')"
              />
              <ElOption
                value="audio"
                :label="$t('file-manager.searchFileKind.audio')"
              />
              <ElOption
                value="doc"
                :label="$t('file-manager.searchFileKind.doc')"
              />
              <ElOption
                value="code"
                :label="$t('file-manager.searchFileKind.code')"
              />
              <ElOption
                value="archive"
                :label="$t('file-manager.searchFileKind.archive')"
              />
              <ElOption
                value="other"
                :label="$t('file-manager.searchFileKind.other')"
              />
            </ElSelect>
          </div>
        </div>

        <div class="file-search-filter-item shrink-0">
          <span class="file-search-filter-label">
            {{ $t('file-manager.searchFilterLabel.sort') }}
          </span>
          <ElSelect
            :model-value="sort"
            size="small"
            class="file-search-filter file-search-filter--sort"
            @update:model-value="onSortChange"
          >
            <ElOption
              value="relevance"
              :label="$t('file-manager.searchSort.relevance')"
            />
            <ElOption
              value="updated_desc"
              :label="$t('file-manager.searchSort.updated')"
            />
            <ElOption
              value="name_asc"
              :label="$t('file-manager.searchSort.name')"
            />
            <ElOption
              value="size_desc"
              :label="$t('file-manager.searchSort.size')"
            />
          </ElSelect>
        </div>
      </div>

      <div
        class="border-border file-search-results min-h-[400px] flex-1 overflow-hidden rounded-lg border"
      >
        <FileSearchResults
          :items="items"
          :keyword="keyword"
          :loading="loading"
          :loading-more="loadingMore"
          :no-more="noMore"
          :total="total"
          @open="handleOpen"
          @locate="goLocate"
          @download="handleDownload"
          @load-more="loadMore"
        />
      </div>
    </div>
  </ZqDialog>
</template>

<style scoped>
:deep(.file-search-dialog-root.el-dialog) {
  min-height: 640px;
}

.file-search-input :deep(.el-input__wrapper) {
  box-shadow: none;
  padding-left: 14px;
  padding-right: 14px;
}

.file-search-filter-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.file-search-filter-label {
  color: hsl(var(--muted-foreground));
  flex-shrink: 0;
  font-size: 12px;
  line-height: 1;
  white-space: nowrap;
}

.file-search-filter {
  flex-shrink: 0;
}

.file-search-filter--scope {
  width: 132px;
}

.file-search-filter--type {
  width: 108px;
}

.file-search-filter--kind {
  width: 120px;
}

.file-search-filter--sort {
  width: 132px;
}

.file-search-filter :deep(.el-select__wrapper) {
  border-radius: 8px;
  box-shadow: none;
}

.file-search-filter :deep(.el-select__selected-item) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

@media (max-width: 768px) {
  .file-search-toolbar {
    align-items: flex-start;
    flex-direction: column;
    gap: 12px;
  }

  .file-search-toolbar > div:first-child {
    flex-wrap: wrap;
    gap: 12px;
  }
}
</style>
