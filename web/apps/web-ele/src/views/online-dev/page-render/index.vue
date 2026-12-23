<script lang="ts" setup>
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';

import { ElEmpty, ElMessage, ElScrollbar } from 'element-plus';

import { getPageByCodeApi } from '#/api/online-dev/page-manager';
import CustomPageHost from '#/components/custom-page-design/CustomPageHost.vue';
import { normalizeCustomPageConfig } from '#/components/custom-page-design/customPageConfig';
import { PAGE_TYPE_CUSTOM } from '#/components/custom-page-design/types';
import DashboardRenderer from '#/components/dashboard-design/DashboardRenderer.vue';

defineOptions({ name: 'PageRender' });

const route = useRoute();
const loading = ref(false);
const pageConfig = ref<Record<string, any> | string>('');
const pageName = ref('');
const pageCode = ref('');
const pageType = ref('dashboard');

const isCustomPage = computed(() => pageType.value === PAGE_TYPE_CUSTOM);
const customPageConfig = computed(() =>
  isCustomPage.value ? normalizeCustomPageConfig(pageConfig.value) : null,
);
const dashboardConfig = computed(() => {
  if (isCustomPage.value) return '';
  if (typeof pageConfig.value === 'string') {
    return pageConfig.value;
  }
  if (
    pageConfig.value &&
    typeof pageConfig.value === 'object' &&
    Object.keys(pageConfig.value).length > 0
  ) {
    return JSON.stringify(pageConfig.value);
  }
  return '';
});

function getPageCode(): string {
  if (route.query.pageCode) {
    return route.query.pageCode as string;
  }
  if (route.params.code) {
    return route.params.code as string;
  }
  const pathParts = route.path.split('/').filter(Boolean);
  const length = pathParts.length;
  if (length >= 2 && pathParts[length - 2] === 'page-render') {
    return pathParts[length - 1] || '';
  }
  return '';
}

async function loadPageData() {
  const code = getPageCode();
  if (!code) {
    ElMessage.error('页面编码不能为空');
    return;
  }

  pageCode.value = code;
  loading.value = true;

  try {
    const page = await getPageByCodeApi(code);
    pageName.value = page.name;
    pageType.value = page.page_type || 'dashboard';
    pageConfig.value = page.page_config || {};
  } catch (error: any) {
    ElMessage.error(error?.message || '加载页面失败');
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadPageData();
});

watch(
  () => route.fullPath,
  () => {
    loadPageData();
  },
);
</script>

<template>
  <ElScrollbar class="rounded-[8px] py-3">
    <div v-loading="loading" class="min-h-[calc(100vh-120px)] rounded-[8px] px-3">
      <CustomPageHost
        v-if="isCustomPage && customPageConfig"
        :config="customPageConfig"
        :page-code="pageCode"
      />
      <DashboardRenderer
        v-else-if="dashboardConfig"
        :config="dashboardConfig"
      />
      <ElEmpty v-else-if="!loading" description="暂无页面配置" />
    </div>
  </ElScrollbar>
</template>
