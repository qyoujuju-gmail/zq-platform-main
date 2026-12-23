<script lang="ts" setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { useRoute } from 'vue-router';

import { $t } from '@vben/locales';

import { ElEmpty } from 'element-plus';

import DashboardRenderer from '#/components/dashboard-design/DashboardRenderer.vue';
import CustomPageHost from '#/components/custom-page-design/CustomPageHost.vue';
import { normalizeCustomPageConfig } from '#/components/custom-page-design/customPageConfig';
import {
  getCustomPagePreviewStorageKey,
  readCustomPagePreviewPayload,
  subscribeCustomPagePreview,
  type CustomPagePreviewPayload,
} from '#/components/custom-page-design/customPagePreviewSync';
import type { CustomPageConfig } from '#/components/custom-page-design/types';
import { PAGE_TYPE_CUSTOM } from '#/components/custom-page-design/types';

const route = useRoute();
const sessionId = String(route.query.sid || '');
const pageType = ref<string>('dashboard');
const pageConfig = ref<CustomPageConfig | Record<string, any> | null>(null);
const pageName = ref('');
const pageCode = ref('');
const renderVersion = ref(0);
const ready = ref(false);
const loadFailed = ref(false);
const unsubscribe = ref<(() => void) | null>(null);

const isCustomPage = computed(() => pageType.value === PAGE_TYPE_CUSTOM);
const customPageConfig = computed(() =>
  isCustomPage.value && pageConfig.value
    ? normalizeCustomPageConfig(pageConfig.value)
    : null,
);
const dashboardConfig = computed(() => {
  if (isCustomPage.value || !pageConfig.value) return '';
  return JSON.stringify(pageConfig.value);
});

function applyPayload(payload: CustomPagePreviewPayload) {
  pageType.value = payload.pageType || PAGE_TYPE_CUSTOM;
  pageConfig.value = JSON.parse(JSON.stringify(payload.pageConfig || {}));
  pageName.value = payload.pageName || '';
  pageCode.value = payload.pageCode || '';
  renderVersion.value += 1;
  ready.value = true;
  loadFailed.value = false;
}

function loadPayload() {
  const payload = readCustomPagePreviewPayload(sessionId);
  if (!payload?.pageConfig) {
    loadFailed.value = true;
    ready.value = false;
    return;
  }
  applyPayload(payload);
}

onMounted(() => {
  if (!sessionId) {
    loadFailed.value = true;
    return;
  }

  loadPayload();

  const unsubscribeChannel = subscribeCustomPagePreview(sessionId, applyPayload);
  const storageKey = getCustomPagePreviewStorageKey(sessionId);
  const handleStorage = (event: StorageEvent) => {
    if (event.key !== storageKey || !event.newValue) return;
    try {
      applyPayload(JSON.parse(event.newValue) as CustomPagePreviewPayload);
    } catch {
      // ignore malformed payload
    }
  };
  window.addEventListener('storage', handleStorage);

  unsubscribe.value = () => {
    unsubscribeChannel();
    window.removeEventListener('storage', handleStorage);
  };
});

onUnmounted(() => {
  unsubscribe.value?.();
});
</script>

<template>
  <div class="page-preview-window h-screen w-full overflow-auto bg-[var(--el-bg-color-page)]">
    <CustomPageHost
      v-if="ready && isCustomPage && customPageConfig"
      :key="`custom-${renderVersion}`"
      :config="customPageConfig"
      :page-code="pageCode"
      preview-mode
    />
    <DashboardRenderer
      v-else-if="ready && dashboardConfig"
      :key="`dashboard-${renderVersion}`"
      :config="dashboardConfig"
    />
    <ElEmpty v-else :description="$t('page-manager.customPage.previewExpired')" />
  </div>
</template>
