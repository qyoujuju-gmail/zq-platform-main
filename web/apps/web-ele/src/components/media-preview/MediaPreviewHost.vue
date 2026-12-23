<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue';

import {
  closeMediaPreview,
  setMediaPreviewHostMounted,
  useMediaPreview,
} from '#/composables/useMediaPreview';

import MediaPreviewDialog from './MediaPreviewDialog.vue';

const {
  visible,
  fileId,
  fileName,
  fileExt,
  kind,
  openSeq,
  playlistQuery,
  playlistSeed,
  formContext,
} = useMediaPreview();
const localVisible = ref(false);

// 在 setup 同步标记已挂载，避免业务页 onMounted 抢先打开时误走新标签页
setMediaPreviewHostMounted(true);

onUnmounted(() => {
  setMediaPreviewHostMounted(false);
  closeMediaPreview();
});

watch(
  visible,
  (val) => {
    localVisible.value = val;
  },
  { immediate: true },
);

watch(localVisible, (val) => {
  if (!val && visible.value) {
    closeMediaPreview();
  }
});
</script>

<template>
  <MediaPreviewDialog
    v-model="localVisible"
    :file-id="fileId"
    :file-name="fileName"
    :file-ext="fileExt"
    :kind="kind"
    :open-seq="openSeq"
    :playlist-query="playlistQuery"
    :playlist-seed="playlistSeed"
    :form-context="formContext"
  />
</template>
