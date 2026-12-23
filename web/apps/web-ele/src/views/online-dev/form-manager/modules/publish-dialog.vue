<script lang="ts" setup>
import type { FormPublishInput, FormMeta, ViewMenuPublishInput } from '#/api/online-dev/form-manager';
import type { FormViewsConfig } from '#/views/online-dev/form-manager/views/types';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElDialog, ElMessage, ElMessageBox, ElScrollbar } from 'element-plus';

import {
  getFormDetailApi,
  publishFormApi,
  publishFormViewsApi,
  unpublishFormViewsApi,
} from '#/api/online-dev/form-manager';
import {
  getLegacyListPublishConfig,
  getPublishedViewIds,
  normalizeViewsConfig,
  resolveLegacyDefaultPublishedViewId,
} from '#/views/online-dev/form-manager/views/views-config';

import PublishViewMenusEditor from './PublishViewMenusEditor.vue';

interface Props {
  modelValue: boolean;
  formId: string;
  formName: string;
  formCode: string;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  published: [];
  'update:modelValue': [value: boolean];
}>();

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const loading = ref(false);
const detailLoading = ref(false);
const loadFailed = ref(false);
const publishLoadingId = ref('');
const unpublishLoadingId = ref('');
const formDetail = ref<FormMeta | null>(null);

const detailReady = computed(() => !detailLoading.value && !!formDetail.value);

const formIsPublished = computed(() => formDetail.value?.status === 'published');

const viewsConfig = computed(() =>
  normalizeViewsConfig(formDetail.value?.views_config, formDetail.value?.list_config),
);

const publishedViewIds = computed(() =>
  getPublishedViewIds(
    viewsConfig.value,
    formDetail.value?.list_config,
    formDetail.value?.status,
  ),
);

const dialogTitle = computed(() =>
  formIsPublished.value
    ? $t('form-manager.publishDialog.manageTitle')
    : $t('form-manager.publishDialog.title'),
);

function buildViewMenusFromConfig(
  config: FormViewsConfig,
  listConfig?: Record<string, any> | null,
): ViewMenuPublishInput[] {
  const legacyPublish = getLegacyListPublishConfig(listConfig);
  const legacyViewId = resolveLegacyDefaultPublishedViewId(config, listConfig);

  return config.views.map((view, index) => {
    const useLegacyPublish =
      legacyViewId === view.id && Object.keys(legacyPublish).length > 0;

    return {
      view_id: view.id,
      enabled: view.publish?.enabled !== false,
      menu_name:
        view.publish?.menu_name ||
        (useLegacyPublish ? legacyPublish.menu_name : undefined) ||
        view.name ||
        props.formName,
      menu_parent_id:
        view.publish?.menu_parent_id ??
        (useLegacyPublish ? legacyPublish.menu_parent_id : undefined),
      menu_icon:
        view.publish?.menu_icon ||
        (useLegacyPublish ? legacyPublish.menu_icon : undefined) ||
        (view.type === 'form'
          ? 'lucide:file-edit'
          : view.type === 'gantt'
            ? 'lucide:chart-gantt'
            : view.type === 'kanban'
              ? 'lucide:columns-3'
              : view.type === 'calendar'
                ? 'lucide:calendar'
                : 'lucide:file-text'),
      menu_order:
        view.publish?.menu_order ??
        (useLegacyPublish ? legacyPublish.menu_order : undefined) ??
        index,
    };
  });
}

const viewMenus = ref<ViewMenuPublishInput[]>([]);

async function loadFormDetail() {
  detailLoading.value = true;
  loadFailed.value = false;
  try {
    formDetail.value = await getFormDetailApi(props.formId);
    viewMenus.value = buildViewMenusFromConfig(
      viewsConfig.value,
      formDetail.value?.list_config,
    );
  } catch (error: any) {
    formDetail.value = null;
    viewMenus.value = [];
    loadFailed.value = true;
    ElMessage.error(error?.message || $t('common.loadFailed'));
  } finally {
    detailLoading.value = false;
  }
}

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      formDetail.value = null;
      viewMenus.value = [];
      loadFailed.value = false;
      void loadFormDetail();
    }
  },
  { immediate: true },
);

async function handlePublish() {
  if (detailLoading.value || !detailReady.value) {
    return;
  }

  const enabledMenus = viewMenus.value.filter((item) => item.enabled && item.menu_name);
  if (!enabledMenus.length) {
    ElMessage.warning($t('form-manager.views.publish.atLeastOne'));
    return;
  }

  loading.value = true;
  try {
    const payload: FormPublishInput = { view_menus: enabledMenus };
    await publishFormApi(props.formId, payload);
    ElMessage.success($t('form-manager.publishDialog.success'));
    emit('published');
    dialogVisible.value = false;
  } catch (error: any) {
    ElMessage.error(error?.message || $t('form-manager.publishDialog.failed'));
  } finally {
    loading.value = false;
  }
}

async function handlePublishView(viewId: string) {
  const row = viewMenus.value.find((item) => item.view_id === viewId);
  if (!row?.menu_name) {
    ElMessage.warning($t('form-manager.views.publish.atLeastOne'));
    return;
  }

  publishLoadingId.value = viewId;
  try {
    await publishFormViewsApi(props.formId, {
      view_menus: [{ ...row, enabled: true }],
    });
    await loadFormDetail();
    ElMessage.success($t('form-manager.publishDialog.success'));
    emit('published');
  } catch (error: any) {
    ElMessage.error(error?.message || $t('form-manager.publishDialog.failed'));
  } finally {
    publishLoadingId.value = '';
  }
}

async function handleUnpublishView(viewId: string) {
  const view = viewsConfig.value.views.find((item) => item.id === viewId);
  const viewName = view?.name || viewId;

  try {
    await ElMessageBox.confirm(
      $t('form-manager.views.publish.unpublishViewConfirm', { name: viewName }),
      $t('form-manager.views.publish.unpublishViewTitle'),
      { type: 'warning' },
    );
  } catch {
    return;
  }

  unpublishLoadingId.value = viewId;
  try {
    await unpublishFormViewsApi(props.formId, {
      view_ids: [viewId],
    });
    await loadFormDetail();
    ElMessage.success(
      $t('form-manager.views.publish.unpublishViewSuccess', { name: viewName }),
    );
    emit('published');
  } catch (error: any) {
    ElMessage.error(error?.message || $t('form-manager.unpublishFailed'));
  } finally {
    unpublishLoadingId.value = '';
  }
}
</script>

<template>
  <ElDialog
    v-model="dialogVisible"
    :title="dialogTitle"
    width="960px"
    destroy-on-close
    align-center
    append-to-body
  >
    <ElScrollbar v-loading="detailLoading" max-height="60vh" class="min-h-[240px]">
      <div class="pr-4 py-2">
        <PublishViewMenusEditor
          v-if="detailReady"
          v-model:view-menus="viewMenus"
          :form-code="formCode"
          :form-name="formName"
          :views-config="viewsConfig"
          :manage-mode="formIsPublished"
          :published-view-ids="publishedViewIds"
          :publish-loading-id="publishLoadingId"
          :unpublish-loading-id="unpublishLoadingId"
          @publish-view="handlePublishView"
          @unpublish-view="handleUnpublishView"
        />

        <div
          v-else-if="loadFailed"
          class="text-muted-foreground flex min-h-[200px] flex-col items-center justify-center gap-3 text-sm"
        >
          <span>{{ $t('common.loadFailed') }}</span>
          <ElButton type="primary" link @click="loadFormDetail">
            {{ $t('common.refresh') }}
          </ElButton>
        </div>
      </div>
    </ElScrollbar>

    <template v-if="!formIsPublished" #footer>
      <ElButton @click="dialogVisible = false">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton
        type="primary"
        :loading="loading"
        :disabled="detailLoading || !detailReady"
        @click="handlePublish"
      >
        {{ $t('form-manager.publishDialog.confirmPublish') }}
      </ElButton>
    </template>
  </ElDialog>
</template>

<style>
.z-popup {
  z-index: 2100 !important;
}
</style>
