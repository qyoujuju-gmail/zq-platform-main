<script lang="ts" setup>
import { computed, ref, watch } from 'vue';

import { ElImage, ElImageViewer } from 'element-plus';

import { IMAGE_PREVIEW_Z_INDEX } from '#/components/zq-form/shared/imagePreviewZIndex';
import { getFileUrl, type FormFileContext } from '#/composables/useFileUrl';
import { parseListLikeValue } from '#/components/zq-form/shared/parseListLikeValue';

const props = withDefaults(
  defineProps<{
    value?: null | string | string[];
    size?: number;
    formCode?: string;
    recordPk?: string | number | null;
  }>(),
  {
    value: null,
    size: 32,
  },
);

const fileIds = computed(() => parseListLikeValue(props.value));

const formFileContext = computed<FormFileContext | undefined>(() => {
  if (props.formCode && props.recordPk != null && props.recordPk !== '') {
    return { formCode: props.formCode, pk: String(props.recordPk) };
  }
  return undefined;
});

const imageUrl = ref('');
const loadFailed = ref(false);
const showViewer = ref(false);
const previewUrls = ref<string[]>([]);

async function resolveUrl(fileId: string) {
  const ctx = formFileContext.value;
  // 已声明表单业务读：等 pk 就绪后再请求，绝不回退文件 ACL
  if (props.formCode) {
    if (!ctx) return '';
    return getFileUrl(fileId, 3600, ctx);
  }
  return getFileUrl(fileId);
}

async function loadImageUrl(fileId: string) {
  if (!fileId) {
    imageUrl.value = '';
    loadFailed.value = false;
    return;
  }
  try {
    const url = await resolveUrl(fileId);
    imageUrl.value = url;
    loadFailed.value = !url;
  } catch {
    imageUrl.value = '';
    loadFailed.value = true;
  }
}

watch(
  () =>
    [
      fileIds.value[0],
      props.formCode,
      props.recordPk == null ? '' : String(props.recordPk),
    ] as const,
  ([fileId]) => {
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
        return await resolveUrl(id);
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
        ...(loadFailed
          ? {}
          : { animation: 'el-skeleton-loading 1.4s ease infinite' }),
      }"
    />
    <span v-if="fileIds.length > 1" class="text-xs text-gray-400">
      +{{ fileIds.length - 1 }}
    </span>
    <Teleport to="body">
      <ElImageViewer
        v-if="showViewer"
        :url-list="previewUrls"
        :z-index="IMAGE_PREVIEW_Z_INDEX"
        @close="showViewer = false"
      />
    </Teleport>
  </div>
</template>
