<script lang="ts" setup>
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElDialog, ElEmpty, ElMessage } from 'element-plus';

import { getPageDetailApi } from '#/api/online-dev/page-manager';
import CustomPageHost from '#/components/custom-page-design/CustomPageHost.vue';
import { normalizeCustomPageConfig } from '#/components/custom-page-design/customPageConfig';
import { PAGE_TYPE_CUSTOM } from '#/components/custom-page-design/types';
import DashboardRenderer from '#/components/dashboard-design/DashboardRenderer.vue';

interface Props {
  modelValue: boolean;
  pageId?: null | string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const loading = ref(false);
const pageConfig = ref<Record<string, any>>({});
const pageName = ref('');
const pageCode = ref('');
const pageType = ref('dashboard');

const isCustomPage = computed(() => pageType.value === PAGE_TYPE_CUSTOM);
const customPageConfig = computed(() =>
  isCustomPage.value ? normalizeCustomPageConfig(pageConfig.value) : null,
);
const dashboardConfig = computed(() =>
  !isCustomPage.value && Object.keys(pageConfig.value).length > 0
    ? JSON.stringify(pageConfig.value)
    : '',
);

watch(
  () => props.modelValue,
  async (visible) => {
    if (visible && props.pageId) {
      await loadPageData(props.pageId);
    } else {
      pageConfig.value = {};
      pageName.value = '';
      pageCode.value = '';
      pageType.value = 'dashboard';
    }
  },
);

async function loadPageData(pageId: string) {
  loading.value = true;
  try {
    const page = await getPageDetailApi(pageId);
    pageName.value = page.name;
    pageCode.value = page.code;
    pageType.value = page.page_type || 'dashboard';
    pageConfig.value = page.page_config || {};
  } catch (error: any) {
    ElMessage.error(error?.message || $t('page-manager.editor.loadFailed'));
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="pageName || $t('page-manager.preview')"
    width="90%"
    top="5vh"
    destroy-on-close
  >
    <div v-loading="loading" class="min-h-[60vh]">
      <CustomPageHost
        v-if="isCustomPage && customPageConfig"
        :config="customPageConfig"
        :page-code="pageCode"
        preview-mode
      />
      <DashboardRenderer v-else-if="dashboardConfig" :config="dashboardConfig" />
      <ElEmpty v-else :description="$t('common.noData')" />
    </div>
  </ElDialog>
</template>
