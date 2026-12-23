<script setup lang="ts">
import { onUnmounted, ref, watch } from 'vue';

import {
  closeCodePreview,
  setCodePreviewHostMounted,
  useCodePreview,
} from '#/composables/useCodePreview';

import CodePreviewDialog from './CodePreviewDialog.vue';

const {
  visible,
  fileId,
  fileName,
  fileExt,
  mode,
  openSeq,
  formContext,
} = useCodePreview();
const localVisible = ref(false);

// 在 setup 同步标记已挂载，避免业务页 onMounted 抢先打开时误走新标签页
setCodePreviewHostMounted(true);

onUnmounted(() => {
  setCodePreviewHostMounted(false);
  closeCodePreview();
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
    closeCodePreview();
  }
});
</script>

<template>
  <CodePreviewDialog
    v-model="localVisible"
    :file-id="fileId"
    :file-name="fileName"
    :file-ext="fileExt"
    :mode="mode"
    :open-seq="openSeq"
    :form-context="formContext"
  />
</template>
