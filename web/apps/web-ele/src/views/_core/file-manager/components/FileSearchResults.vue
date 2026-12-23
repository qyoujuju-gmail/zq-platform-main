<script setup lang="ts">
import type { SystemFileManagerApi } from '#/api/core/file';

import { computed } from 'vue';

import { Download, FolderOpen, MoreHorizontal } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElEmpty,
  ElInfiniteScroll as vInfiniteScroll,
  ElSkeleton,
} from 'element-plus';

import { getItemFileIcon } from '#/assets/file-icons';

const props = defineProps<{
  items: SystemFileManagerApi.FileSearchResultItem[];
  keyword: string;
  loading?: boolean;
  loadingMore?: boolean;
  noMore?: boolean;
  total?: number;
}>();

const emit = defineEmits<{
  open: [item: SystemFileManagerApi.FileSearchResultItem];
  locate: [item: SystemFileManagerApi.FileSearchResultItem];
  download: [item: SystemFileManagerApi.FileSearchResultItem];
  loadMore: [];
}>();

const scrollDisabled = computed(
  () => !!(props.loading || props.loadingMore || props.noMore),
);

const isFolder = (item: SystemFileManagerApi.FileSearchResultItem) =>
  item.file_type === 'folder' || (item as any).type === 'folder';

const getBreadcrumb = (item: SystemFileManagerApi.FileSearchResultItem) =>
  item.pathBreadcrumb || item.path_breadcrumb || [];

const pathLabel = (item: SystemFileManagerApi.FileSearchResultItem) => {
  const crumbs = getBreadcrumb(item);
  if (!crumbs.length) {
    const hint = item.layoutHint || item.layout_hint;
    return hint === 'shared'
      ? $t('file-manager.sharedWithMe')
      : $t('file-manager.myFiles');
  }
  return crumbs.map((c) => c.name).join(' / ');
};

const escapeHtml = (value: string) =>
  value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');

const highlightName = (name: string) => {
  const raw = name || '';
  const q = props.keyword.trim();
  if (!q) return escapeHtml(raw);
  const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`(${escaped})`, 'ig');
  return raw
    .split(re)
    .map((part) => {
      if (part && part.toLowerCase() === q.toLowerCase()) {
        return `<mark class="bg-primary/20 text-foreground rounded-sm px-0.5">${escapeHtml(part)}</mark>`;
      }
      return escapeHtml(part);
    })
    .join('');
};

const formatSize = (size?: number) => {
  if (size == null || size <= 0) return '-';
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  if (size < 1024 * 1024 * 1024)
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  return `${(size / (1024 * 1024 * 1024)).toFixed(1)} GB`;
};

const formatTime = (item: SystemFileManagerApi.FileSearchResultItem) => {
  const raw =
    item.updated_time ||
    (item as any).sys_update_datetime ||
    (item as any).sys_create_datetime ||
    '';
  return raw ? String(raw).replace('T', ' ').slice(0, 19) : '-';
};

const emptyDescription = computed(() => {
  if (!props.keyword.trim()) return $t('file-manager.searchMinLength');
  return $t('file-manager.searchEmpty');
});
</script>

<template>
  <div class="flex h-full flex-col overflow-hidden">
    <div
      v-if="keyword.trim() && !loading"
      class="text-muted-foreground border-border border-b px-4 py-2 text-sm"
    >
      {{
        $t('file-manager.searchResultCount', {
          q: keyword.trim(),
          count: total ?? items.length,
        })
      }}
    </div>

    <div
      v-infinite-scroll="() => emit('loadMore')"
      class="flex-1 overflow-y-auto p-2"
      :infinite-scroll-disabled="scrollDisabled"
      :infinite-scroll-distance="80"
    >
      <ElSkeleton v-if="loading && !items.length" animated :rows="6" />

      <ElEmpty
        v-else-if="!items.length"
        :description="emptyDescription"
        class="py-16"
      />

      <ul v-else class="space-y-1">
        <li
          v-for="item in items"
          :key="item.id"
          class="hover:bg-accent group flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 transition-colors"
          @click="emit('open', item)"
          @dblclick="emit('open', item)"
        >
          <img
            :src="getItemFileIcon(item)"
            class="size-9 flex-shrink-0 object-contain"
            alt=""
          />
          <div class="min-w-0 flex-1">
            <div
              class="text-foreground truncate text-sm font-medium"
              v-html="highlightName(item.name)"
            ></div>
            <div class="text-muted-foreground mt-0.5 truncate text-xs">
              {{ pathLabel(item) }}
              <span v-if="!isFolder(item)" class="mx-1">·</span>
              <span v-if="!isFolder(item)">{{
                formatSize(item.file_size || (item as any).size)
              }}</span>
              <span class="mx-1">·</span>
              <span>{{ formatTime(item) }}</span>
            </div>
          </div>

          <div
            class="flex flex-shrink-0 items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100"
            @click.stop
          >
            <ElButton
              text
              circle
              size="small"
              :title="$t('file-manager.locateInFolder')"
              @click="emit('locate', item)"
            >
              <FolderOpen class="size-4" />
            </ElButton>
            <ElButton
              v-if="!isFolder(item)"
              text
              circle
              size="small"
              :title="$t('file-manager.download')"
              @click="emit('download', item)"
            >
              <Download class="size-4" />
            </ElButton>
            <ElDropdown trigger="click">
              <ElButton text circle size="small">
                <MoreHorizontal class="size-4" />
              </ElButton>
              <template #dropdown>
                <ElDropdownMenu>
                  <ElDropdownItem @click="emit('open', item)">
                    {{ $t('file-manager.open') }}
                  </ElDropdownItem>
                  <ElDropdownItem @click="emit('locate', item)">
                    {{ $t('file-manager.locateInFolder') }}
                  </ElDropdownItem>
                  <ElDropdownItem
                    v-if="!isFolder(item)"
                    @click="emit('download', item)"
                  >
                    {{ $t('file-manager.download') }}
                  </ElDropdownItem>
                </ElDropdownMenu>
              </template>
            </ElDropdown>
          </div>
        </li>
      </ul>

      <div
        v-if="loadingMore"
        class="text-muted-foreground py-3 text-center text-xs"
      >
        {{ $t('common.loading') }}
      </div>
    </div>
  </div>
</template>
