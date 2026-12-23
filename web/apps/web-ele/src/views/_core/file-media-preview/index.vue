<script setup lang="ts">
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { ArrowLeft, Download } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage } from 'element-plus';

import { recordRecentOpened } from '#/api/core/file';
import {
  MediaPreviewDialog,
  type PlaylistVideoItem,
} from '#/components/media-preview';
import {
  playlistQueryFromRoute,
  playlistQueryToRouteParams,
} from '#/composables/mediaPlaylist';
import { downloadFileById } from '#/composables/useFileUrl';
import {
  formFileContextFromQuery,
  getMediaKind,
} from '#/utils/file-preview';

const route = useRoute();
const router = useRouter();

const fileId = computed(() => route.params.id as string);
const fileName = computed(() => (route.query.name as string) || '');
const fileExt = computed(() => (route.query.ext as string) || '');
const kind = computed(
  () => getMediaKind(fileName.value, fileExt.value) || 'video',
);
const formFileContext = computed(() =>
  formFileContextFromQuery(route.query as Record<string, unknown>),
);

const playlistQuery = computed(() =>
  playlistQueryFromRoute(route.query as Record<string, unknown>),
);

const handleBack = () => {
  if (window.history.length > 1) {
    router.back();
  } else {
    window.close();
  }
};

const handleDownload = async () => {
  if (!fileId.value) return;
  try {
    await downloadFileById(
      fileId.value,
      fileName.value || 'download',
      3600,
      formFileContext.value,
    );
  } catch (error) {
    console.error(error);
    ElMessage.error($t('file-manager.downloadFailed'));
  }
};

const handleSelectPlaylistVideo = (item: PlaylistVideoItem) => {
  if (!item.id || item.id === fileId.value) return;
  void recordRecentOpened(item.id).catch(() => {
    // ignore
  });
  const ctx = playlistQueryToRouteParams(playlistQuery.value);
  const formCtx = formFileContext.value;
  void router.replace({
    name: 'FileMediaPreview',
    params: { id: item.id },
    query: {
      name: item.name || undefined,
      ext: item.file_ext || undefined,
      ...ctx,
      ...(formCtx
        ? { formCode: formCtx.formCode, pk: formCtx.pk }
        : {}),
    },
  });
};
</script>

<template>
  <div class="bg-background flex h-screen flex-col">
    <div class="border-border flex items-center gap-2 border-b px-3 py-2">
      <ElButton text @click="handleBack">
        <ArrowLeft class="mr-1 size-4" />
        {{ $t('common.back') }}
      </ElButton>
      <span
        class="min-w-0 flex-1 truncate text-sm font-medium"
        :title="fileName || $t('file-manager.mediaPreviewTitle')"
      >
        {{ fileName || $t('file-manager.mediaPreviewTitle') }}
      </span>
      <ElButton size="small" @click="handleDownload">
        <Download class="mr-1 size-4" />
        {{ $t('file-manager.download') }}
      </ElButton>
    </div>
    <div class="min-h-0 flex-1">
      <MediaPreviewDialog
        :model-value="true"
        embedded
        :show-toolbar="false"
        :file-id="fileId"
        :file-name="fileName"
        :file-ext="fileExt"
        :kind="kind"
        :playlist-query="playlistQuery"
        :form-context="formFileContext"
        @select="handleSelectPlaylistVideo"
      />
    </div>
  </div>
</template>
