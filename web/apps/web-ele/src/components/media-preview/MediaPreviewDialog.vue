<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { computed, ref, watch } from 'vue';

import { Download, ExternalLink } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElEmpty, ElMessage, ElSkeleton } from 'element-plus';

import type { SystemFileManagerApi } from '#/api/core/file';

import {
  fetchMediaPlaylistPage,
  MEDIA_PLAYLIST_PAGE_SIZE,
  normalizeMediaPlaylistItems,
  type MediaPlaylistItem,
  type MediaPlaylistQuery,
} from '#/composables/mediaPlaylist';
import { openMediaPreview } from '#/composables/useMediaPreview';
import {
  downloadFileById,
  getFileStreamUrl,
} from '#/composables/useFileUrl';
import { openMediaPreviewPage } from '#/utils/file-preview';

import AudioPlayerCard from './AudioPlayerCard.vue';
import {
  readPlaybackMode,
  writePlaybackMode,
  type MediaPlaybackMode,
} from './playback-mode';
import VideoJsPlayer from './VideoJsPlayer.vue';
import VideoPlaylistSidebar from './VideoPlaylistSidebar.vue';

type PlaylistVideoItem = SystemFileManagerApi.FileItem;

/** 媒体预览令牌有效期（秒）：长视频避免中途过期 */
const MEDIA_URL_EXPIRES_IN = 4 * 60 * 60;
const PLAYLIST_COLLAPSE_KEY = 'zq-media-playlist-collapsed';

const props = withDefaults(
  defineProps<{
    modelValue: boolean;
    fileId: string;
    fileName?: string;
    fileExt?: string;
    kind: 'audio' | 'video';
    /** 每次打开递增，用于同文件重开 / 失败重试 */
    openSeq?: number;
    /** 独立页模式：不使用弹层，直接铺满内容区 */
    embedded?: boolean;
    /** 嵌入模式是否显示内置顶栏（外层已有工具栏时可关） */
    showToolbar?: boolean;
    /**
     * 播放列表数据源（library / folder）。
     * 缺省按同目录（folder）分页拉取。
     */
    playlistQuery?: MediaPlaylistQuery | null;
    /** 首屏乐观列表，首包返回后替换 */
    playlistSeed?: MediaPlaylistItem[] | null;
    /** 表单附件业务上下文 */
    formContext?: import('#/composables/useFileUrl').FormFileContext | null;
  }>(),
  {
    openSeq: 0,
    embedded: false,
    showToolbar: true,
    playlistQuery: null,
    playlistSeed: null,
    formContext: null,
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  /** 嵌入页切换同目录视频 */
  select: [item: PlaylistVideoItem];
}>();

const loading = ref(false);
const streamUrl = ref('');
const playError = ref(false);
/** 成功拿到流地址后递增，驱动播放器 key */
const playerEpoch = ref(0);
let loadSeq = 0;

const playlistLoading = ref(false);
const playlistLoadingMore = ref(false);
const playlistItems = ref<PlaylistVideoItem[]>([]);
const playlistPage = ref(0);
const playlistTotal = ref(0);
const playlistTotalReliable = ref(true);
const playlistRawExhausted = ref(true);
/** folder 源解析后的 parentId，供续载与新标签页 */
const resolvedParentId = ref<null | string | undefined>(undefined);
const playlistCollapsed = ref(readPlaylistCollapsed());
const playbackMode = ref<MediaPlaybackMode>(readPlaybackMode());
/** 列表切换 / 播完连播时自动播放下一项 */
const autoplayOnLoad = ref(false);
let playlistSeq = 0;

const activePlaylistQuery = computed<MediaPlaylistQuery>(() => {
  return props.playlistQuery || { source: 'folder' };
});

const playlistHasMore = computed(() => {
  if (playlistTotalReliable.value) {
    return playlistItems.value.length < playlistTotal.value;
  }
  return !playlistRawExhausted.value;
});

const loopCurrent = computed(() => playbackMode.value === 'loop-one');

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val: boolean) => emit('update:modelValue', val),
});

const title = computed(
  () => props.fileName || $t('file-manager.mediaPreviewTitle'),
);

const isActive = computed(() => props.embedded || props.modelValue);

/** 音视频预览始终展示一体侧栏（含仅 1 项）；表单业务上下文仅播当前附件 */
const showPlaylist = computed(
  () =>
    !props.formContext &&
    (props.kind === 'video' || props.kind === 'audio'),
);

const dialogWidth = computed(() => (showPlaylist.value ? '920px' : '520px'));

const playlistTitle = computed(() =>
  props.kind === 'audio'
    ? $t('file-manager.mediaPlaylistAudio')
    : $t('file-manager.mediaPlaylistVideo'),
);

/** 列表加载失败时仍展示当前媒体，保持侧栏一体 */
const displayPlaylistItems = computed(() => {
  if (playlistItems.value.length > 0) return playlistItems.value;
  if (!props.fileId || !showPlaylist.value) return [];
  return [
    {
      id: props.fileId,
      name: props.fileName || props.fileId,
      path: '',
      file_type: 'file' as const,
      file_ext: props.fileExt,
    },
  ];
});

const showUnsupported = computed(
  () =>
    isActive.value &&
    !loading.value &&
    (playError.value || !streamUrl.value),
);

const showPlayer = computed(
  () =>
    isActive.value &&
    !loading.value &&
    !playError.value &&
    !!streamUrl.value,
);

const emptyDescription = computed(() =>
  playError.value && !streamUrl.value
    ? $t('file-manager.mediaPreviewLoadFailed')
    : $t('file-manager.mediaPreviewUnsupported'),
);

const playerKey = computed(
  () => `${props.fileId}-${props.kind}-${props.openSeq}-${playerEpoch.value}`,
);

function readPlaylistCollapsed(): boolean {
  try {
    // 默认收起；仅显式存 '0' 时展开
    return localStorage.getItem(PLAYLIST_COLLAPSE_KEY) !== '0';
  } catch {
    return true;
  }
}

const theaterHot = ref(false);
const handleTheaterEnter = () => {
  theaterHot.value = true;
};
const handleTheaterLeave = () => {
  theaterHot.value = false;
};

const handlePlaylistCollapsedUpdate = (val: boolean) => {
  playlistCollapsed.value = val;
  try {
    localStorage.setItem(PLAYLIST_COLLAPSE_KEY, val ? '1' : '0');
  } catch {
    // ignore
  }
};

const resetState = () => {
  loadSeq += 1;
  streamUrl.value = '';
  playError.value = false;
  loading.value = false;
  autoplayOnLoad.value = false;
};

const resetPlaylist = () => {
  playlistSeq += 1;
  playlistItems.value = [];
  playlistLoading.value = false;
  playlistLoadingMore.value = false;
  playlistPage.value = 0;
  playlistTotal.value = 0;
  playlistTotalReliable.value = true;
  playlistRawExhausted.value = true;
  resolvedParentId.value = undefined;
};

const loadStream = async () => {
  if (!props.fileId || !isActive.value) return;
  const seq = ++loadSeq;
  loading.value = true;
  playError.value = false;
  streamUrl.value = '';
  try {
    const url = await getFileStreamUrl(
      props.fileId,
      MEDIA_URL_EXPIRES_IN,
      props.formContext || undefined,
    );
    if (seq !== loadSeq) return;
    if (!url) {
      throw new Error('empty stream url');
    }
    streamUrl.value = url;
    playerEpoch.value += 1;
  } catch (error) {
    if (seq !== loadSeq) return;
    console.error(error);
    playError.value = true;
    ElMessage.error($t('file-manager.mediaPreviewLoadFailed'));
  } finally {
    if (seq === loadSeq) {
      loading.value = false;
    }
  }
};

const ensureCurrentInPlaylist = (items: PlaylistVideoItem[]) => {
  if (
    props.fileId &&
    !items.some((item) => item.id === props.fileId)
  ) {
    items.unshift({
      id: props.fileId,
      name: props.fileName || props.fileId,
      path: '',
      file_type: 'file',
      file_ext: props.fileExt,
    } as SystemFileManagerApi.FileItem);
  }
  return items;
};

const buildFetchQuery = (): MediaPlaylistQuery => {
  const q = activePlaylistQuery.value;
  if (q.source === 'folder' && resolvedParentId.value !== undefined) {
    return { source: 'folder', parentId: resolvedParentId.value };
  }
  return q;
};

const loadPlaylistInitial = async () => {
  if (!props.fileId || !isActive.value || !showPlaylist.value) {
    resetPlaylist();
    return;
  }
  const seq = ++playlistSeq;
  playlistLoadingMore.value = false;
  playlistPage.value = 0;
  playlistTotal.value = 0;
  resolvedParentId.value = undefined;

  // 首屏乐观渲染，减少白屏
  if (props.playlistSeed?.length) {
    playlistItems.value = ensureCurrentInPlaylist(
      normalizeMediaPlaylistItems(props.playlistSeed, props.kind),
    );
  } else {
    playlistItems.value = [];
  }

  playlistLoading.value = true;
  try {
    const result = await fetchMediaPlaylistPage(buildFetchQuery(), 1, {
      pageSize: MEDIA_PLAYLIST_PAGE_SIZE,
      resolveParentFromFileId: props.fileId,
      mediaKind: props.kind,
    });
    if (seq !== playlistSeq) return;
    if (result.parentId !== undefined) {
      resolvedParentId.value = result.parentId;
    }
    playlistItems.value = ensureCurrentInPlaylist(result.items);
    playlistTotal.value = result.total;
    playlistTotalReliable.value = result.totalReliable;
    playlistRawExhausted.value =
      result.rawPageCount < MEDIA_PLAYLIST_PAGE_SIZE;
    playlistPage.value = 1;

    // folder 场景：前几页可能全是非媒体文件，自动续载直到有媒体或耗尽
    while (
      seq === playlistSeq &&
      !playlistTotalReliable.value &&
      !playlistRawExhausted.value &&
      playlistItems.value.filter((i) => i.id !== props.fileId).length === 0
    ) {
      const more = await fetchMediaPlaylistPage(
        buildFetchQuery(),
        playlistPage.value + 1,
        {
          pageSize: MEDIA_PLAYLIST_PAGE_SIZE,
          resolveParentFromFileId: props.fileId,
          mediaKind: props.kind,
        },
      );
      if (seq !== playlistSeq) return;
      const seen = new Set(playlistItems.value.map((i) => i.id));
      playlistItems.value = [
        ...playlistItems.value,
        ...more.items.filter((i) => i.id && !seen.has(i.id)),
      ];
      playlistPage.value += 1;
      playlistRawExhausted.value =
        more.rawPageCount < MEDIA_PLAYLIST_PAGE_SIZE;
    }
  } catch (error) {
    if (seq !== playlistSeq) return;
    console.error(error);
    if (!playlistItems.value.length) {
      playlistItems.value = [];
    }
  } finally {
    if (seq === playlistSeq) {
      playlistLoading.value = false;
    }
  }
};

const loadPlaylistMore = async () => {
  if (
    !props.fileId ||
    !isActive.value ||
    !showPlaylist.value ||
    playlistLoading.value ||
    playlistLoadingMore.value ||
    !playlistHasMore.value ||
    playlistPage.value < 1
  ) {
    return;
  }
  const seq = playlistSeq;
  const nextPage = playlistPage.value + 1;
  playlistLoadingMore.value = true;
  try {
    const result = await fetchMediaPlaylistPage(buildFetchQuery(), nextPage, {
      pageSize: MEDIA_PLAYLIST_PAGE_SIZE,
      resolveParentFromFileId: props.fileId,
      mediaKind: props.kind,
    });
    if (seq !== playlistSeq) return;
    const seen = new Set(playlistItems.value.map((i) => i.id));
    const appended = result.items.filter((i) => i.id && !seen.has(i.id));
    playlistItems.value = [...playlistItems.value, ...appended];
    playlistTotal.value = result.total;
    playlistTotalReliable.value = result.totalReliable;
    playlistRawExhausted.value =
      result.rawPageCount < MEDIA_PLAYLIST_PAGE_SIZE;
    playlistPage.value = nextPage;
  } catch (error) {
    if (seq !== playlistSeq) return;
    console.error(error);
  } finally {
    if (seq === playlistSeq) {
      playlistLoadingMore.value = false;
    }
  }
};

/** 切到末尾附近或连播前，确保下一页已加载 */
const ensurePlaylistWindow = async () => {
  const idx = playlistItems.value.findIndex((i) => i.id === props.fileId);
  const nearEnd =
    idx < 0 || idx >= playlistItems.value.length - 3;
  if (nearEnd && playlistHasMore.value) {
    await loadPlaylistMore();
  }
};

const playlistQueryKey = computed(() => {
  const q = props.playlistQuery;
  const sort = `${q?.sortBy || 'default'}:${q?.sortOrder || 'desc'}`;
  if (!q) return `${props.kind}:folder::${sort}`;
  if (q.source === 'library') {
    return `${props.kind}:library:${q.kind}:${q.name || ''}:${sort}`;
  }
  return `${props.kind}:folder:${q.parentId ?? ''}:${q.fileKinds || ''}:${sort}`;
});

// 播放列表：仅数据源 / 打开态变化时重载（切曲不重拉）
watch(
  () =>
    [props.modelValue, props.embedded, playlistQueryKey.value] as const,
  ([visible]) => {
    if (visible || props.embedded) {
      void loadPlaylistInitial();
    } else {
      resetPlaylist();
    }
  },
  { immediate: true },
);

// 流媒体：文件切换时重载
watch(
  () =>
    [
      props.modelValue,
      props.fileId,
      props.kind,
      props.embedded,
      props.openSeq,
    ] as const,
  ([visible, id]) => {
    if ((visible || props.embedded) && id) {
      autoplayOnLoad.value = true;
      void loadStream();
      void ensurePlaylistWindow();
    } else if (!visible && !props.embedded) {
      resetState();
    }
  },
  { immediate: true },
);

const handleClose = () => {
  // 仅关闭，状态交给 @closed 清理，避免关闭瞬间闪 Empty
  dialogVisible.value = false;
};

const handleDownload = async () => {
  if (!props.fileId) return;
  try {
    await downloadFileById(
      props.fileId,
      props.fileName || 'download',
      3600,
      props.formContext || undefined,
    );
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.downloadFailed'));
  }
};

const handleOpenInNewTab = () => {
  if (!props.fileId) return;
  const q = buildFetchQuery();
  const queryForPage: MediaPlaylistQuery =
    q.source === 'folder'
      ? {
          source: 'folder',
          parentId:
            resolvedParentId.value !== undefined
              ? resolvedParentId.value
              : q.parentId,
        }
      : q;
  openMediaPreviewPage(props.fileId, props.fileName, props.fileExt, {
    playlistQuery: queryForPage,
    formContext: props.formContext || undefined,
  });
};

const handleMediaError = () => {
  if (loading.value || !streamUrl.value) return;
  playError.value = true;
};

const handleRetry = () => {
  if (!props.fileId || !isActive.value) return;
  autoplayOnLoad.value = true;
  void loadStream();
};

const handlePlaybackModeUpdate = (mode: MediaPlaybackMode) => {
  playbackMode.value = mode;
  writePlaybackMode(mode);
};

const getNextPlaylistItem = (
  loopAll = false,
): PlaylistVideoItem | null => {
  const items = displayPlaylistItems.value;
  if (items.length === 0) return null;
  const idx = items.findIndex((item) => item.id === props.fileId);
  if (idx < 0) return items[0] || null;
  if (idx < items.length - 1) return items[idx + 1] || null;
  return loopAll ? items[0] || null : null;
};

const handleSelectMedia = (item: PlaylistVideoItem) => {
  if (!item.id || item.id === props.fileId) return;
  autoplayOnLoad.value = true;
  if (props.embedded) {
    emit('select', item);
    return;
  }
  openMediaPreview({
    fileId: item.id,
    fileName: item.name,
    fileExt: item.file_ext,
    kind: props.kind,
  });
};

/** 按播放模式处理播完行为 */
const handleMediaEnded = async () => {
  const mode = playbackMode.value;
  if (mode === 'stop') return;
  if (mode === 'loop-one') {
    autoplayOnLoad.value = true;
    playerEpoch.value += 1;
    return;
  }
  await ensurePlaylistWindow();
  let next = getNextPlaylistItem(false);
  if (!next && playlistHasMore.value) {
    await loadPlaylistMore();
    next = getNextPlaylistItem(false);
  }
  if (!next && mode === 'loop-all') {
    next = getNextPlaylistItem(true);
  }
  if (!next) return;
  if (next.id === props.fileId) {
    autoplayOnLoad.value = true;
    playerEpoch.value += 1;
    return;
  }
  handleSelectMedia(next);
};
</script>

<template>
  <div v-if="embedded" class="flex h-full min-h-0 flex-col">
    <div
      v-if="showToolbar"
      class="border-border bg-background flex items-center justify-between gap-3 border-b px-4 py-3"
    >
      <div class="min-w-0 flex-1 truncate text-sm font-medium" :title="title">
        {{ title }}
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <ElButton size="small" @click="handleDownload">
          <Download class="mr-1 size-4" />
          {{ $t('file-manager.download') }}
        </ElButton>
      </div>
    </div>
    <div
      v-if="kind === 'audio'"
      class="media-theater media-theater--audio media-theater--embedded"
      @mouseenter="handleTheaterEnter"
      @mouseleave="handleTheaterLeave"
    >
      <div class="media-theater__stage media-theater__stage--audio">
        <ElSkeleton
          v-if="loading"
          animated
          class="w-full max-w-xl px-6"
          :rows="4"
        />
        <div
          v-else-if="showUnsupported"
          class="flex flex-col items-center gap-4 px-6"
        >
          <ElEmpty :description="emptyDescription">
            <div class="flex gap-2">
              <ElButton @click="handleRetry">
                {{ $t('file-manager.retry') }}
              </ElButton>
              <ElButton type="primary" @click="handleDownload">
                {{ $t('file-manager.download') }}
              </ElButton>
            </div>
          </ElEmpty>
        </div>
        <AudioPlayerCard
          v-else-if="showPlayer"
          class="media-theater__audio-card"
          :player-key="playerKey"
          :src="streamUrl"
          :file-name="title"
          :file-ext="fileExt"
          :autoplay="autoplayOnLoad"
          :loop="loopCurrent"
          :playback-mode="playbackMode"
          @error="handleMediaError"
          @ended="handleMediaEnded"
          @update:playback-mode="handlePlaybackModeUpdate"
        />
      </div>
      <VideoPlaylistSidebar
        v-if="showPlaylist"
        :items="displayPlaylistItems"
        :current-id="fileId"
        :loading="playlistLoading"
        :loading-more="playlistLoadingMore"
        :has-more="playlistHasMore"
        :total="playlistTotal"
        :collapsed="playlistCollapsed"
        :hot="theaterHot"
        :title="playlistTitle"
        @update:collapsed="handlePlaylistCollapsedUpdate"
        @select="handleSelectMedia"
        @load-more="loadPlaylistMore"
      />
    </div>
    <div
      v-else
      class="media-theater media-theater--embedded"
      @mouseenter="handleTheaterEnter"
      @mouseleave="handleTheaterLeave"
    >
      <div class="media-theater__stage">
        <ElSkeleton
          v-if="loading"
          animated
          class="w-full max-w-xl px-6"
          :rows="4"
        />
        <div
          v-else-if="showUnsupported"
          class="flex flex-col items-center gap-4 px-6"
        >
          <ElEmpty :description="emptyDescription">
            <div class="flex gap-2">
              <ElButton @click="handleRetry">
                {{ $t('file-manager.retry') }}
              </ElButton>
              <ElButton type="primary" @click="handleDownload">
                {{ $t('file-manager.download') }}
              </ElButton>
            </div>
          </ElEmpty>
        </div>
        <VideoJsPlayer
          v-else-if="showPlayer"
          :key="playerKey"
          class="media-theater__player"
          :src="streamUrl"
          kind="video"
          :file-ext="fileExt"
          :autoplay="autoplayOnLoad"
          :loop="loopCurrent"
          :playback-mode="playbackMode"
          @error="handleMediaError"
          @ended="handleMediaEnded"
          @update:playback-mode="handlePlaybackModeUpdate"
        />
      </div>
      <VideoPlaylistSidebar
        v-if="showPlaylist"
        :items="displayPlaylistItems"
        :current-id="fileId"
        :loading="playlistLoading"
        :loading-more="playlistLoadingMore"
        :has-more="playlistHasMore"
        :total="playlistTotal"
        :collapsed="playlistCollapsed"
        :hot="theaterHot"
        :title="playlistTitle"
        @update:collapsed="handlePlaylistCollapsedUpdate"
        @select="handleSelectMedia"
        @load-more="loadPlaylistMore"
      />
    </div>
  </div>

  <ZqDialog
    v-else
    v-model="dialogVisible"
    :title="title"
    :width="dialogWidth"
    :show-footer="false"
    :show-fullscreen-button="false"
    :default-fullscreen="false"
    :close-on-click-modal="true"
    :destroy-on-close="true"
    :append-to-body="true"
    :max-height="showPlaylist ? '85vh' : undefined"
    @cancel="handleClose"
    @closed="
      () => {
        resetState();
        resetPlaylist();
      }
    "
  >
    <template #header-extra>
      <ElButton
        text
        size="small"
        :title="$t('file-manager.openInNewTab')"
        @click="handleOpenInNewTab"
      >
        <ExternalLink class="size-4" />
      </ElButton>
      <ElButton
        text
        size="small"
        :title="$t('file-manager.download')"
        @click="handleDownload"
      >
        <Download class="size-4" />
      </ElButton>
    </template>

    <div
      v-if="kind === 'audio'"
      class="media-theater media-theater--audio media-theater--dialog"
      @mouseenter="handleTheaterEnter"
      @mouseleave="handleTheaterLeave"
    >
      <div class="media-theater__stage media-theater__stage--audio">
        <ElSkeleton v-if="loading" animated class="w-full p-4" :rows="4" />
        <div
          v-else-if="showUnsupported"
          class="flex w-full flex-col items-center gap-4 py-8"
        >
          <ElEmpty :description="emptyDescription">
            <div class="flex gap-2">
              <ElButton @click="handleRetry">
                {{ $t('file-manager.retry') }}
              </ElButton>
              <ElButton type="primary" @click="handleDownload">
                {{ $t('file-manager.download') }}
              </ElButton>
            </div>
          </ElEmpty>
        </div>
        <AudioPlayerCard
          v-else-if="showPlayer"
          class="media-theater__audio-card"
          :player-key="playerKey"
          :src="streamUrl"
          :file-name="title"
          :file-ext="fileExt"
          :autoplay="autoplayOnLoad"
          :loop="loopCurrent"
          :playback-mode="playbackMode"
          @error="handleMediaError"
          @ended="handleMediaEnded"
          @update:playback-mode="handlePlaybackModeUpdate"
        />
      </div>
      <VideoPlaylistSidebar
        v-if="showPlaylist"
        :items="displayPlaylistItems"
        :current-id="fileId"
        :loading="playlistLoading"
        :loading-more="playlistLoadingMore"
        :has-more="playlistHasMore"
        :total="playlistTotal"
        :collapsed="playlistCollapsed"
        :hot="theaterHot"
        :title="playlistTitle"
        @update:collapsed="handlePlaylistCollapsedUpdate"
        @select="handleSelectMedia"
        @load-more="loadPlaylistMore"
      />
    </div>
    <div
      v-else
      class="media-theater media-theater--dialog"
      @mouseenter="handleTheaterEnter"
      @mouseleave="handleTheaterLeave"
    >
      <div class="media-theater__stage">
        <ElSkeleton
          v-if="loading"
          animated
          class="w-full p-4"
          :rows="4"
        />
        <div
          v-else-if="showUnsupported"
          class="flex w-full flex-col items-center gap-4 py-8"
        >
          <ElEmpty :description="emptyDescription">
            <div class="flex gap-2">
              <ElButton @click="handleRetry">
                {{ $t('file-manager.retry') }}
              </ElButton>
              <ElButton type="primary" @click="handleDownload">
                {{ $t('file-manager.download') }}
              </ElButton>
            </div>
          </ElEmpty>
        </div>
        <VideoJsPlayer
          v-else-if="showPlayer"
          :key="playerKey"
          class="media-theater__player"
          :src="streamUrl"
          kind="video"
          :file-ext="fileExt"
          :autoplay="autoplayOnLoad"
          :loop="loopCurrent"
          :playback-mode="playbackMode"
          @error="handleMediaError"
          @ended="handleMediaEnded"
          @update:playback-mode="handlePlaybackModeUpdate"
        />
      </div>
      <VideoPlaylistSidebar
        v-if="showPlaylist"
        :items="displayPlaylistItems"
        :current-id="fileId"
        :loading="playlistLoading"
        :loading-more="playlistLoadingMore"
        :has-more="playlistHasMore"
        :total="playlistTotal"
        :collapsed="playlistCollapsed"
        :hot="theaterHot"
        :title="playlistTitle"
        @update:collapsed="handlePlaylistCollapsedUpdate"
        @select="handleSelectMedia"
        @load-more="loadPlaylistMore"
      />
    </div>
  </ZqDialog>
</template>

<style scoped>
.media-theater {
  position: relative;
  display: flex;
  overflow: hidden;
  background: #000;
  border-radius: 0.5rem;
}

.media-theater--audio {
  background: var(--el-bg-color-page);
}

.media-theater--embedded {
  flex: 1;
  min-height: 0;
  border-radius: 0;
}

.media-theater--dialog {
  width: 100%;
}

.media-theater--audio.media-theater--dialog {
  min-height: min(70vh, 420px);
}

/* 全屏目标是 theater：播放器 + 列表同屏可用 */
.media-theater:fullscreen,
.media-theater:-webkit-full-screen {
  width: 100%;
  height: 100%;
  border-radius: 0;
}

.media-theater:fullscreen .media-theater__stage,
.media-theater:-webkit-full-screen .media-theater__stage {
  width: 100%;
  height: 100%;
}

.media-theater:fullscreen .media-theater__player,
.media-theater:-webkit-full-screen .media-theater__player,
.media-theater:fullscreen :deep(.zq-videojs-player),
.media-theater:-webkit-full-screen :deep(.zq-videojs-player),
.media-theater:fullscreen :deep(.zq-videojs-player.is-video),
.media-theater:-webkit-full-screen :deep(.zq-videojs-player.is-video) {
  width: 100%;
  max-width: none;
  height: 100% !important;
  max-height: none;
  min-height: 100% !important;
  aspect-ratio: auto;
}

.media-theater__stage {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 1;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-width: 0;
  min-height: 0;
  background: #000;
}

.media-theater__stage--audio {
  padding: 1rem;
  background: transparent;
}

.media-theater__audio-card {
  width: min(100%, 36rem);
}

.media-theater__player {
  width: 100%;
  height: 100%;
}

/* 弹窗：沿用播放器默认 16:9 */
.media-theater--dialog .media-theater__player {
  width: 100%;
  height: auto;
  min-height: 0;
}

.media-theater--embedded .media-theater__player {
  min-height: 320px;
}

/* 嵌入页 / 全屏：铺满可用区域，不再锁 16:9 */
.media-theater--embedded :deep(.zq-videojs-player.is-video) {
  width: 100%;
  max-width: none;
  height: 100%;
  max-height: none;
  min-height: inherit;
  aspect-ratio: auto;
  margin-inline: 0;
}

.media-theater :deep(.el-empty__description) {
  color: rgb(255 255 255 / 65%);
}

.media-theater--audio :deep(.el-empty__description) {
  color: var(--el-text-color-secondary);
}
</style>
