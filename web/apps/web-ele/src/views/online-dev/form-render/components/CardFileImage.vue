<script lang="ts" setup>
import { computed, ref, watch } from 'vue';

import { ElImage, ElImageViewer } from 'element-plus';

import { getFileUrl } from '#/composables/useFileUrl';

const props = withDefaults(
  defineProps<{
    value?: null | string | string[];
    size?: number;
  }>(),
  {
    value: null,
    size: 32,
  },
);

const fileIds = computed(() => {
  const value = props.value;
  if (!value) return [];
  if (Array.isArray(value)) return value.filter(Boolean);
  if (typeof value === 'string') return [value];
  return [];
});

const imageUrl = ref('');
const showViewer = ref(false);
const previewUrls = ref<string[]>([]);

async function loadImageUrl(fileId: string) {
  if (!fileId) {
    imageUrl.value = '';
    return;
  }
  try {
    imageUrl.value = await getFileUrl(fileId);
  } catch {
    imageUrl.value = '';
  }
}

watch(
  () => fileIds.value[0],
  (fileId) => {
    loadImageUrl(fileId || '');
  },
  { immediate: true },
);

async function handlePreview() {
  const ids = fileIds.value;
  if (ids.length === 0) return;

  const urls = await Promise.all(
    ids.map(async (id) => {
      try {
        return await getFileUrl(id);
      } catch {
        return '';
      }
    }),
  );
  previewUrls.value = urls.filter(Boolean);
  if (previewUrls.value.length > 0) {
    showViewer.value = true;
  }
}
</script>

<template>
  <div v-if="fileIds.length > 0" class="inline-flex items-center gap-1">
    <ElImage
      v-if="imageUrl"
      :src="imageUrl"
      fit="contain"
      :style="{
        width: `${size}px`,
        height: `${size}px`,
        cursor: 'pointer',
        borderRadius: '4px',
        backgroundColor: 'var(--el-fill-color-blank)',
      }"
      @click="handlePreview"
    />
    <div
      v-else
      class="inline-block rounded"
      :style="{
        width: `${size}px`,
        height: `${size}px`,
        backgroundColor: 'var(--el-fill-color-light)',
        animation: 'el-skeleton-loading 1.4s ease infinite',
      }"
    />
    <span v-if="fileIds.length > 1" class="text-xs text-gray-400">
      +{{ fileIds.length - 1 }}
    </span>
    <ElImageViewer
      v-if="showViewer"
      :url-list="previewUrls"
      @close="showViewer = false"
    />
  </div>
</template>
