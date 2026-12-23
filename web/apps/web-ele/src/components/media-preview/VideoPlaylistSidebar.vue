<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';

import { ChevronLeft, ChevronRight, CirclePlay } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElSkeleton } from 'element-plus';

import type { SystemFileManagerApi } from '#/api/core/file';
import { getFileTypeIcon } from '#/assets/file-icons';

type PlaylistVideoItem = SystemFileManagerApi.FileItem;

const props = withDefaults(
  defineProps<{
    items: PlaylistVideoItem[];
    currentId: string;
    loading?: boolean;
    loadingMore?: boolean;
    hasMore?: boolean;
    total?: number;
    collapsed: boolean;
    /** 鼠标悬停播放区域时显示折叠态箭头 */
    hot?: boolean;
    /** 侧栏标题，默认通用「播放列表」 */
    title?: string;
  }>(),
  {
    loading: false,
    loadingMore: false,
    hasMore: false,
    total: 0,
    hot: false,
    title: '',
  },
);

const panelTitle = computed(
  () => props.title || $t('file-manager.mediaPlaylist'),
);

const countLabel = computed(() => {
  if (props.total > 0 && props.total !== props.items.length) {
    return `${props.items.length}/${props.total}`;
  }
  return String(props.items.length);
});

const emit = defineEmits<{
  'update:collapsed': [value: boolean];
  select: [item: PlaylistVideoItem];
  loadMore: [];
}>();

const listRef = ref<HTMLElement | null>(null);

const handleListScroll = () => {
  const el = listRef.value;
  if (!el || props.loadingMore || !props.hasMore) return;
  const remain = el.scrollHeight - el.scrollTop - el.clientHeight;
  if (remain < 80) {
    emit('loadMore');
  }
};

const formatSize = (size?: number) => {
  if (size == null || size < 0) return '';
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  if (size < 1024 * 1024 * 1024)
    return `${(size / (1024 * 1024)).toFixed(1)} MB`;
  return `${(size / (1024 * 1024 * 1024)).toFixed(2)} GB`;
};

const toggleCollapsed = () => {
  emit('update:collapsed', !props.collapsed);
};

const handleSelect = (item: PlaylistVideoItem) => {
  if (!item.id || item.id === props.currentId) return;
  emit('select', item);
};

watch(
  () => [props.currentId, props.items.length, props.collapsed] as const,
  async () => {
    if (props.collapsed || !props.currentId) return;
    await nextTick();
    const el = listRef.value?.querySelector(
      `[data-media-id="${props.currentId}"]`,
    ) as HTMLElement | null;
    el?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  },
);
</script>

<template>
  <aside
    class="media-playlist"
    :class="{
      'is-collapsed': collapsed,
      'is-expanded': !collapsed,
      'is-hot': hot,
    }"
  >
    <!-- 折叠：悬停显示展开箭头 -->
    <button
      v-if="collapsed"
      type="button"
      class="media-playlist__rail"
      :title="$t('file-manager.mediaPlaylistExpand')"
      @click="toggleCollapsed"
    >
      <ChevronLeft class="media-playlist__rail-icon" />
    </button>

    <!-- 展开：侧栏收起按钮 + 列表面板 -->
    <template v-else>
      <button
        type="button"
        class="media-playlist__rail media-playlist__rail--expand-edge"
        :title="$t('file-manager.mediaPlaylistCollapse')"
        @click="toggleCollapsed"
      >
        <ChevronRight class="media-playlist__rail-icon" />
      </button>
      <div class="media-playlist__panel">
        <div class="media-playlist__header">
          <span class="media-playlist__title">
            {{ panelTitle }}
          </span>
          <span class="media-playlist__count">{{ countLabel }}</span>
        </div>

        <div
          ref="listRef"
          class="media-playlist__list"
          @scroll.passive="handleListScroll"
        >
          <ElSkeleton
            v-if="loading && items.length === 0"
            animated
            :rows="4"
            class="px-2 py-2"
          />
          <template v-else>
            <button
              v-for="item in items"
              :key="item.id"
              type="button"
              :data-media-id="item.id"
              class="media-playlist__item"
              :class="{ 'is-active': item.id === currentId }"
              @click="handleSelect(item)"
            >
              <div class="media-playlist__thumb">
                <img
                  :src="getFileTypeIcon(item.file_ext || 'mp4')"
                  class="media-playlist__thumb-icon"
                  alt=""
                />
                <CirclePlay
                  v-if="item.id === currentId"
                  class="media-playlist__playing"
                />
              </div>
              <div class="media-playlist__meta">
                <div class="media-playlist__name" :title="item.name">
                  {{ item.name }}
                </div>
                <div
                  v-if="item.file_size || item.size"
                  class="media-playlist__size"
                >
                  {{ formatSize(item.file_size ?? item.size) }}
                </div>
              </div>
            </button>
            <div
              v-if="loadingMore"
              class="text-muted-foreground px-3 py-2 text-center text-xs"
            >
              {{ $t('common.loadMore') }}...
            </div>
          </template>
        </div>
      </div>
    </template>
  </aside>
</template>

<style scoped>
/* 悬浮卡片：覆盖在播放器右侧，不占布局、不贴边 */
.media-playlist {
  position: absolute;
  z-index: 40;
  display: flex;
  flex-direction: row;
  align-items: stretch;
  color: rgb(255 255 255 / 92%);
  pointer-events: none;
}

.media-playlist.is-collapsed {
  top: 0;
  right: 0;
  bottom: 0;
  width: 0;
  overflow: visible;
}

.media-playlist.is-expanded {
  top: 0.75rem;
  right: 0.75rem;
  bottom: 0.75rem;
  width: min(268px, 38%);
  max-height: calc(100% - 1.5rem);
}

.media-playlist__rail,
.media-playlist__panel {
  pointer-events: auto;
}

.media-playlist__rail {
  position: absolute;
  top: 50%;
  right: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 56px;
  padding: 0;
  color: rgb(255 255 255 / 88%);
  cursor: pointer;
  background: rgb(22 22 22 / 72%);
  border: 1px solid rgb(255 255 255 / 14%);
  border-radius: 8px 0 0 8px;
  box-shadow: -2px 0 12px rgb(0 0 0 / 32%);
  opacity: 0;
  pointer-events: none;
  transform: translateY(-50%);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  transition:
    opacity 0.15s ease,
    background-color 0.15s ease,
    color 0.15s ease,
    box-shadow 0.15s ease;
}

.media-playlist.is-collapsed.is-hot .media-playlist__rail,
.media-playlist__rail:focus-visible {
  opacity: 1;
  pointer-events: auto;
}

.media-playlist__rail--expand-edge {
  right: auto;
  left: 0;
  opacity: 1;
  pointer-events: auto;
  border-radius: 8px 0 0 8px;
  transform: translate(calc(-100% - 0.35rem), -50%);
  box-shadow: -4px 0 16px rgb(0 0 0 / 36%);
}

.media-playlist__rail:hover {
  color: #fff;
  background: rgb(32 32 32 / 88%);
}

.media-playlist__rail-icon {
  width: 1rem;
  height: 1rem;
}

.media-playlist__panel {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  overflow: hidden;
  background: rgb(18 18 18 / 78%);
  border: 1px solid rgb(255 255 255 / 14%);
  border-radius: 12px;
  box-shadow:
    0 12px 40px rgb(0 0 0 / 42%),
    0 2px 8px rgb(0 0 0 / 28%);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
}

.media-playlist__header {
  display: flex;
  flex-shrink: 0;
  gap: 0.5rem;
  align-items: center;
  justify-content: space-between;
  padding: 0.7rem 0.85rem;
  border-bottom: 1px solid rgb(255 255 255 / 8%);
  background: rgb(255 255 255 / 4%);
  border-radius: 12px 12px 0 0;
}

.media-playlist__title {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  font-size: 0.8125rem;
  font-weight: 600;
  white-space: nowrap;
}

.media-playlist__count {
  flex-shrink: 0;
  font-size: 0.75rem;
  color: rgb(255 255 255 / 55%);
}

.media-playlist__list {
  flex: 1;
  min-height: 0;
  padding: 0.5rem;
  overflow-y: auto;
}

.media-playlist__list::-webkit-scrollbar {
  width: 6px;
}

.media-playlist__list::-webkit-scrollbar-thumb {
  background: rgb(255 255 255 / 18%);
  border-radius: 999px;
}

.media-playlist__list::-webkit-scrollbar-thumb:hover {
  background: rgb(255 255 255 / 28%);
}

.media-playlist__item {
  display: flex;
  gap: 0.625rem;
  align-items: flex-start;
  width: 100%;
  padding: 0.5rem;
  margin-bottom: 0.25rem;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: 0.5rem;
  transition: background-color 0.15s ease;
}

.media-playlist__item:hover {
  background: rgb(255 255 255 / 8%);
}

.media-playlist__item.is-active {
  background: color-mix(in srgb, var(--el-color-primary) 28%, transparent);
}

.media-playlist__thumb {
  position: relative;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 3.5rem;
  height: 2.5rem;
  overflow: hidden;
  background: rgb(0 0 0 / 45%);
  border: 1px solid rgb(255 255 255 / 8%);
  border-radius: 0.375rem;
}

.media-playlist__thumb-icon {
  width: 1.75rem;
  height: 1.75rem;
  object-fit: contain;
}

.media-playlist__playing {
  position: absolute;
  right: 0.2rem;
  bottom: 0.2rem;
  width: 0.85rem;
  height: 0.85rem;
  color: var(--el-color-primary);
  filter: drop-shadow(0 0 2px rgb(0 0 0 / 60%));
}

.media-playlist__meta {
  flex: 1;
  min-width: 0;
  padding-top: 0.1rem;
}

.media-playlist__name {
  display: -webkit-box;
  overflow: hidden;
  -webkit-line-clamp: 2;
  font-size: 0.8125rem;
  line-height: 1.35;
  color: rgb(255 255 255 / 88%);
  -webkit-box-orient: vertical;
}

.media-playlist__item.is-active .media-playlist__name {
  font-weight: 600;
  color: #fff;
}

.media-playlist__size {
  margin-top: 0.25rem;
  font-size: 0.7rem;
  color: rgb(255 255 255 / 45%);
}

:deep(.el-skeleton__item) {
  background: rgb(255 255 255 / 10%);
}
</style>
