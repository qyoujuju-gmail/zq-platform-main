<script lang="ts" setup>
import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { ArrowLeft, Save } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage, ElTag } from 'element-plus';

import {
  getPageDetailApi,
  updatePageApi,
} from '#/api/online-dev/page-manager';
import CustomPageEditorWorkspace from '#/components/custom-page-design/CustomPageEditorWorkspace.vue';
import CustomPageHost from '#/components/custom-page-design/CustomPageHost.vue';
import {
  normalizeCustomPageConfig,
  validateCustomPageConfig,
} from '#/components/custom-page-design/customPageConfig';
import { provisionMissingPageWidgets } from '#/components/custom-page-design/customPageWidgetUtils';
import type { CustomPageConfig } from '#/components/custom-page-design/types';
import { PAGE_TYPE_CUSTOM } from '#/components/custom-page-design/types';
import { useAppContextStore } from '#/store/app-context';

type EditorViewMode = 'edit' | 'preview';

const route = useRoute();
const router = useRouter();
const appContextStore = useAppContextStore();

const pageId = route.params.id as string;
const loading = ref(false);
const pageLoaded = ref(false);
const pageName = ref('');
const pageCode = ref('');
const pageConfig = ref<CustomPageConfig>(normalizeCustomPageConfig({}));
const viewMode = ref<EditorViewMode>('preview');
const previewRenderKey = ref(0);

const viewSteps = computed(() => [
  {
    title: $t('page-manager.customPage.viewModePreview'),
    value: 'preview' as const,
  },
  {
    title: $t('page-manager.customPage.viewModeEdit'),
    value: 'edit' as const,
  },
]);

const currentStepIndex = computed(() =>
  viewSteps.value.findIndex((step) => step.value === viewMode.value),
);

function preparePreviewConfig() {
  const provisioned = provisionMissingPageWidgets(
    pageConfig.value.templateHtml,
    pageConfig.value.widgets || [],
  );
  if (provisioned.createdIds.length) {
    pageConfig.value = { ...pageConfig.value, widgets: provisioned.widgets };
    ElMessage.success(
      $t('page-manager.customPage.widgetsAutoCreated', {
        ids: provisioned.createdIds.join(', '),
      }),
    );
  }
  previewRenderKey.value += 1;
}

watch(viewMode, (mode) => {
  if (mode === 'preview') {
    preparePreviewConfig();
  }
});

watch(pageLoaded, (loaded) => {
  if (loaded && viewMode.value === 'preview') {
    preparePreviewConfig();
  }
});

async function loadPageData() {
  if (!pageId) return;
  pageLoaded.value = false;
  loading.value = true;
  try {
    const page = await getPageDetailApi(pageId);
    if (page.page_type !== PAGE_TYPE_CUSTOM) {
      router.replace(
        appContextStore.getContextPath(`/online-dev/page-manager/editor/${pageId}`),
      );
      return;
    }
    pageName.value = page.name;
    pageCode.value = page.code;
    pageConfig.value = normalizeCustomPageConfig(page.page_config);
    pageLoaded.value = true;
  } catch (error: any) {
    ElMessage.error(error?.message || $t('page-manager.editor.loadFailed'));
  } finally {
    loading.value = false;
  }
}

async function handleSave() {
  const provisioned = provisionMissingPageWidgets(
    pageConfig.value.templateHtml,
    pageConfig.value.widgets || [],
  );
  if (provisioned.createdIds.length) {
    pageConfig.value = { ...pageConfig.value, widgets: provisioned.widgets };
    ElMessage.success(
      $t('page-manager.customPage.widgetsAutoCreated', {
        ids: provisioned.createdIds.join(', '),
      }),
    );
  }
  const errors = validateCustomPageConfig(pageConfig.value);
  if (errors.length) {
    ElMessage.warning(errors[0]);
    return;
  }
  loading.value = true;
  try {
    await updatePageApi(pageId, {
      page_config: pageConfig.value,
    });
    ElMessage.success($t('page-manager.saveSuccess'));
  } catch (error: any) {
    ElMessage.error(error?.message || $t('common.saveFailed'));
  } finally {
    loading.value = false;
  }
}

function handleBack() {
  router.push(appContextStore.getContextPath('/online-dev/page-manager'));
}

onMounted(() => {
  loadPageData();
});
</script>

<template>
  <div v-loading="loading" class="flex h-screen w-full flex-col">
    <header
      class="bg-background-deep relative z-10 m-3 flex h-14 shrink-0 items-center justify-between rounded-[8px] px-4 shadow-sm"
    >
      <div class="flex items-center gap-4">
        <ElButton link :icon="ArrowLeft" @click="handleBack" />
        <div v-if="pageName" class="flex flex-col">
          <div class="flex items-center gap-2">
            <span class="text-base font-medium">{{ pageName }}</span>
            <ElTag size="small" type="warning">
              {{ $t('page-manager.pageType.custom') }}
            </ElTag>
          </div>
          <span class="text-xs text-[var(--el-text-color-secondary)]">{{ pageCode }}</span>
        </div>
      </div>

      <div
        v-if="pageLoaded"
        class="absolute left-1/2 flex -translate-x-1/2 items-center"
      >
        <template v-for="(step, index) in viewSteps" :key="step.value">
          <div
            class="flex cursor-pointer items-center px-4 py-1"
            @click="viewMode = step.value"
          >
            <div
              class="flex items-center justify-center rounded-full border px-3 py-1 text-sm transition-all"
              :class="[
                index === currentStepIndex
                  ? 'bg-primary/10 border-primary text-primary font-medium'
                  : 'border-border text-muted-foreground bg-transparent',
              ]"
            >
              {{ step.title }}
            </div>
          </div>
          <div
            v-if="index < viewSteps.length - 1"
            class="bg-border h-[1px] w-8"
            :class="{ 'bg-primary/50': index < currentStepIndex }"
          ></div>
        </template>
      </div>

      <ElButton type="primary" :icon="Save" @click="handleSave">
        {{ $t('common.save') }}
      </ElButton>
    </header>

    <div class="min-h-0 flex-1 overflow-hidden px-3 pb-3">
      <CustomPageEditorWorkspace
        v-if="pageLoaded"
        v-show="viewMode === 'edit'"
        v-model:page-config="pageConfig"
        :page-name="pageName"
        :page-code="pageCode"
        class="h-full"
      />
      <div
        v-if="pageLoaded && viewMode === 'preview'"
        class="custom-page-inline-preview h-full overflow-auto rounded-[8px] bg-[var(--el-bg-color-page)] shadow-sm"
      >
        <CustomPageHost
          :key="previewRenderKey"
          :config="pageConfig"
          :page-code="pageCode"
          preview-mode
        />
      </div>
    </div>
  </div>
</template>
