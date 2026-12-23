<script setup lang="ts">
import type { MarkAssetAdapter } from '@zq/mark-editor';
import type { ZqMarkEditorFormEmits, ZqMarkEditorFormProps } from './types';

import { computed, watch } from 'vue';

import { preferences } from '@vben/preferences';

import {
  provideMarkAssetAdapter,
  setMarkEditorLocale,
  ZqMarkDocument,
} from '@zq/mark-editor';
import '@zq/mark-editor/style';

import { uploadFile } from '#/api/core/file';
import { getFileStreamUrl, getFileUrl } from '#/composables/useFileUrl';
import { loadMarkEditorFonts } from '#/utils/mark-editor-fonts';
import { runMarkEditorServerPdfExport } from '#/utils/mark-editor-export-pdf';

const ZQ_FILE_REF_RE = /^zq-file:(.+)$/i;

function toZqFileRef(id: string): string {
  return `zq-file:${id}`;
}

function parseZqFileRef(src: string): string | null {
  const m = ZQ_FILE_REF_RE.exec((src || '').trim());
  return m?.[1]?.trim() || null;
}

const props = withDefaults(defineProps<ZqMarkEditorFormProps>(), {
  modelValue: '',
  placeholder: '',
  disabled: false,
  readonly: false,
  minHeight: 360,
  width: '100%',
  documentTitle: '',
  showChromeBar: true,
  showToolbar: true,
  showExport: true,
  showSourceToggle: true,
  showOutline: true,
  outlineDefaultVisible: false,
  outlineDefaultPosition: 'right',
});

const emit = defineEmits<ZqMarkEditorFormEmits>();

const assetAdapter = computed<MarkAssetAdapter>(() => ({
  async uploadAsset(file) {
    const result = await uploadFile(file, { source: 'form' });
    const fileData = result as Record<string, unknown>;
    const id = String(fileData.id || fileData.file_id || '');
    if (!id) {
      throw new Error('upload failed');
    }
    return {
      url: toZqFileRef(id),
      id,
      name: file.name,
      size: file.size,
    };
  },
  async resolveUrl(src, opts) {
    const id = parseZqFileRef(src);
    if (id) {
      try {
        if (opts?.purpose === 'export') {
          return await getFileStreamUrl(id, 3600);
        }
        return await getFileUrl(id, 3600);
      } catch {
        return '';
      }
    }
    return src;
  },
  openUrl(url) {
    if (!url) return;
    void (async () => {
      const id = parseZqFileRef(url);
      const openTarget = id
        ? await getFileUrl(id, 3600).catch(() => url)
        : url;
      if (openTarget) {
        window.open(openTarget, '_blank', 'noopener,noreferrer');
      }
    })();
  },
  downloadBytes(bytes, fileName) {
    const blob = new Blob([bytes], {
      type: fileName.toLowerCase().endsWith('.pdf')
        ? 'application/pdf'
        : 'application/octet-stream',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    a.rel = 'noopener';
    document.body.append(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  async exportPdf(opts) {
    return runMarkEditorServerPdfExport(opts);
  },
  async listFonts() {
    return loadMarkEditorFonts();
  },
}));

provideMarkAssetAdapter(assetAdapter);

const markLocale = computed(() => preferences.app.locale);

watch(
  markLocale,
  (locale) => {
    if (locale) {
      setMarkEditorLocale(locale);
    }
  },
  { immediate: true },
);

const toolbarVisible = computed(() => {
  if (props.showChromeBar === false) return false;
  return props.showToolbar !== false;
});

function onUpdate(value: string) {
  emit('update:modelValue', value);
  emit('change', value);
}
</script>

<template>
  <div class="zq-mark-form-document-wrap" :style="{ width: width || '100%' }">
    <ZqMarkDocument
      class="zq-mark-form-document"
      :model-value="modelValue"
      :title="documentTitle"
      :placeholder="placeholder"
      :readonly="readonly"
      :disabled="disabled"
      :asset-adapter="assetAdapter"
      :locale="markLocale"
      :min-height="minHeight"
      :show-chrome-bar="toolbarVisible"
      :show-toolbar="toolbarVisible"
      :show-export="showExport"
      :show-source-toggle="showSourceToggle"
      :show-outline="showOutline"
      :outline-default-visible="outlineDefaultVisible"
      :outline-default-position="outlineDefaultPosition"
      @update:model-value="onUpdate"
    />
  </div>
</template>

<style scoped>
.zq-mark-form-document-wrap {
  min-width: 0;
}

.zq-mark-form-document {
  min-height: 320px;
  border: 1px solid var(--el-border-color);
  border-radius: var(--el-border-radius-base);
  background: var(--el-fill-color-blank);
}

.zq-mark-form-document :deep(.zq-mark-doc__tabbar) {
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.zq-mark-form-document :deep(.zq-mark-doc__body) {
  min-height: 240px;
}
</style>
