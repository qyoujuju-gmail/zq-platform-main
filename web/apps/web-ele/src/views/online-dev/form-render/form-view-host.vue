<script lang="ts" setup>
import type { FormMeta } from '#/api/online-dev/form-manager';
import type {
  FormViewFormConfig,
  FormViewItem,
} from '#/views/online-dev/form-manager/views/types';

import { computed, onActivated, onDeactivated, onUnmounted, provide, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { $t } from '@vben/locales';

import { getFormByCodeApi } from '#/api/online-dev/form-manager';
import { useFormRuntimeContext } from '#/components/global-ai-assistant/composables/useFormRuntimeContext';
import { ZqTabs, type ZqTabItem } from '@zq/ui';
import { normalizeViewTabsConfig } from '#/views/online-dev/form-manager/views/types';
import {
  findViewById,
  normalizeViewsConfig,
  resolveRuntimeViewTabs,
  resolveViewTabItems,
} from '#/views/online-dev/form-manager/views/views-config';
import { useFormLayoutCrud } from '#/views/online-dev/form-render/composables/useFormLayoutCrud';
import FormLayoutCrudPanel from '#/views/online-dev/form-render/components/FormLayoutCrudPanel.vue';
import {
  buildFormCrudNavigationTarget,
  mergeListViewConfig,
  resolveFormListContainerConfig,
} from '#/views/online-dev/form-render/utils/form-list-container-navigation';
import { getRowPk, resolveFormPkField } from '#/views/online-dev/form-render/utils/form-pk';

import FormDataCalendar from './components/FormDataCalendar.vue';
import FormDataKanban from './components/FormDataKanban.vue';
import FormDataGantt from './components/FormDataGantt.vue';
import FormDataList from './components/FormDataList.vue';
import FormDataDataSourceList from './components/FormDataDataSourceList.vue';
import FormPage from './form-page.vue';

defineOptions({ name: 'FormViewHost' });

const route = useRoute();
const router = useRouter();
const { setContext, clearContext, getContext } = useFormRuntimeContext();
/** 路由 KeepAlive 下页面是否处于激活态 */
const hostSurfaceActive = ref(true);
/**
 * 后端动态菜单的 path 是固定字面量（/form-render/{code}/v/{viewId}），
 * 因此不会像参数化核心路由一样生成 route.params。优先使用菜单 query，
 * 再兼容参数化路由，最后从路径中解析，保证菜单访问与直链访问均可用。
 */
function resolveViewRouteParams() {
  const formCodeFromQuery = route.query.formCode;
  const viewIdFromQuery = route.query.viewId;
  if (
    typeof formCodeFromQuery === 'string' &&
    typeof viewIdFromQuery === 'string'
  ) {
    return { formCode: formCodeFromQuery, viewId: viewIdFromQuery };
  }

  const formCodeFromParams = route.params.code;
  const viewIdFromParams = route.params.viewId;
  if (
    typeof formCodeFromParams === 'string' &&
    typeof viewIdFromParams === 'string'
  ) {
    return { formCode: formCodeFromParams, viewId: viewIdFromParams };
  }

  const match = route.path.match(/\/form-render\/([^/]+)\/v\/([^/]+)/);
  return {
    formCode: match?.[1] || '',
    viewId: match?.[2] || '',
  };
}

const formCode = computed(() => resolveViewRouteParams().formCode);
/** 路由入口 view（菜单/直链带来的），Tab 切换不改路由 */
const routeViewId = computed(() => resolveViewRouteParams().viewId);

const formMeta = ref<FormMeta | null>(null);
const loading = ref(false);
const pkField = computed(() => resolveFormPkField(formMeta.value));

provide(
  'codeGeneratorFormItems',
  computed(() => formMeta.value?.form_config?.items || []),
);
provide(
  'formDesignTableConfigs',
  computed(() => formMeta.value?.form_config?.tableConfigs || []),
);
/** 当前页内激活的视图（Tab 本地切换） */
const activeViewId = ref('');
/** keepAlive 模式下已访问过的 viewId（首次进入才挂载） */
const visitedViewIds = ref<string[]>([]);

const viewsConfig = computed(() =>
  normalizeViewsConfig(formMeta.value?.views_config, formMeta.value?.list_config),
);

const routeEntryView = computed<FormViewItem | undefined>(() =>
  findViewById(viewsConfig.value, routeViewId.value),
);

const activeView = computed<FormViewItem | undefined>(() =>
  findViewById(viewsConfig.value, activeViewId.value),
);

const hostTabsResolved = computed(() => {
  if (!routeViewId.value) return null;
  return resolveRuntimeViewTabs(
    viewsConfig.value,
    routeViewId.value,
    routeEntryView.value,
  );
});

/**
 * Tab 仅在「路由入口是开启了 viewTabs 的 list」时显示；
 * 本地切到看板等仍保留这组 Tab。直接打开其他视图菜单则不显示。
 */
const hostViewTabResolved = computed(() => {
  if (!hostTabsResolved.value) return [];
  return resolveViewTabItems(
    viewsConfig.value,
    hostTabsResolved.value.tabs,
    { ensureViewId: routeViewId.value },
  );
});

const showHostViewTabs = computed(() => hostViewTabResolved.value.length > 1);

/** 切换时是否缓存已打开视图（默认 true） */
const tabsKeepAlive = computed(() => {
  if (!showHostViewTabs.value || !hostTabsResolved.value) return false;
  return normalizeViewTabsConfig(hostTabsResolved.value.tabs).keepAlive !== false;
});

/** Tab 占用高度，传给各视图 Page 的 heightOffset 扣减，避免外层出现纵向滚动条 */
const VIEW_TABS_HEIGHT_OFFSET = 47;
const viewTabsExtraOffset = computed(() =>
  showHostViewTabs.value ? VIEW_TABS_HEIGHT_OFFSET : 0,
);
const listHeightOffset = computed(() => 26 + viewTabsExtraOffset.value);
const ganttCalendarHeightOffset = computed(
  () => 24 + viewTabsExtraOffset.value,
);
const dataSourceHeightOffset = computed(() => 26 + viewTabsExtraOffset.value);

const formDataListRefs = ref<Record<string, InstanceType<typeof FormDataList>>>({});

function setFormDataListRef(
  viewId: string,
  el: InstanceType<typeof FormDataList> | null,
) {
  if (el) {
    formDataListRefs.value[viewId] = el;
  } else {
    delete formDataListRefs.value[viewId];
  }
}

function reloadActiveList() {
  const ref = formDataListRefs.value[activeViewId.value];
  ref?.reload?.();
}

function resolveViewListConfig(viewId: string) {
  const view = getViewById(viewId);
  return resolveFormListContainerConfig(
    mergeListViewConfig(formMeta.value?.list_config, view?.config),
  );
}

const activeListAfterSaveAction = computed(() => {
  const view = activeView.value;
  if (!view || view.type !== 'list') return 'close' as const;
  const cfg = mergeListViewConfig(formMeta.value?.list_config, view.config);
  return (
    cfg.afterSaveAction ||
    (cfg.closeAfterSave === false ? 'editMode' : 'close')
  );
});

const layoutCrud = useFormLayoutCrud({
  formCode,
  formMeta,
  route,
  afterSaveAction: activeListAfterSaveAction,
  onBack: reloadActiveList,
});

const {
  layoutMode,
  layoutEditId,
  layoutLoading,
  layoutSaving,
  layoutFormRef,
  layoutFormData,
  layoutFieldPermissions,
  layoutFormContainerStyle,
  layoutPageTitle,
  layoutIsFormReadonly,
  layoutIsReadonly,
  formConf,
  handleLayoutBack,
  handleLayoutSave,
  openLayoutAdd,
  openLayoutView,
  openLayoutEdit,
} = layoutCrud;

const isLayoutConditionForActiveView = computed(() => {
  if (!activeViewId.value || activeView.value?.type !== 'list') return false;
  const cfg = resolveViewListConfig(activeViewId.value);
  return (
    cfg.containerType === 'layout' && cfg.layout?.renderMode === 'condition'
  );
});

function isAlternateContainerForView(viewId: string) {
  const type = resolveViewListConfig(viewId).containerType;
  return type === 'page' || type === 'layout';
}

function handleListAdd(viewId: string) {
  const container = resolveViewListConfig(viewId);
  if (container.containerType === 'layout' && container.layout?.renderMode === 'condition') {
    if (viewId === activeViewId.value) {
      openLayoutAdd();
    }
    return;
  }
  const target = buildFormCrudNavigationTarget({
    routePath: route.path,
    formCode: formCode.value,
    action: 'add',
    viewId,
    container,
  });
  if (target) {
    void router.push(target);
  }
}

function handleListView(viewId: string, row: any) {
  const container = resolveViewListConfig(viewId);
  if (container.containerType === 'layout' && container.layout?.renderMode === 'condition') {
    if (viewId === activeViewId.value) {
      openLayoutView(row);
    }
    return;
  }
  const recordId = getRowPk(row, pkField.value);
  if (recordId == null) return;
  const target = buildFormCrudNavigationTarget({
    routePath: route.path,
    formCode: formCode.value,
    action: 'view',
    recordId: String(recordId),
    viewId,
    container,
  });
  if (target) {
    void router.push(target);
  }
}

function handleListEdit(viewId: string, row: any) {
  const container = resolveViewListConfig(viewId);
  if (container.containerType === 'layout' && container.layout?.renderMode === 'condition') {
    if (viewId === activeViewId.value) {
      openLayoutEdit(row);
    }
    return;
  }
  const recordId = getRowPk(row, pkField.value);
  if (recordId == null) return;
  const target = buildFormCrudNavigationTarget({
    routePath: route.path,
    formCode: formCode.value,
    action: 'edit',
    recordId: String(recordId),
    viewId,
    container,
  });
  if (target) {
    void router.push(target);
  }
}

const layoutShowBackButton = computed(() => {
  if (!activeViewId.value) return true;
  return resolveViewListConfig(activeViewId.value).layout?.showBackButton ?? true;
});

const hostViewTabItems = computed<ZqTabItem[]>(() =>
  hostViewTabResolved.value.map((item) => ({
    key: item.id,
    label: item.name,
  })),
);

function getViewById(viewId: string): FormViewItem | undefined {
  return findViewById(viewsConfig.value, viewId);
}

function rememberVisited(viewId: string) {
  if (!viewId) return;
  if (!visitedViewIds.value.includes(viewId)) {
    visitedViewIds.value = [...visitedViewIds.value, viewId];
  }
}

function handleHostViewTabChange(targetViewId: string) {
  if (!targetViewId || targetViewId === activeViewId.value) return;
  if (layoutMode.value !== 'list') {
    handleLayoutBack();
  }
  activeViewId.value = targetViewId;
  if (tabsKeepAlive.value) {
    rememberVisited(targetViewId);
  }
}

function syncActiveFromRoute() {
  activeViewId.value = routeViewId.value || '';
  visitedViewIds.value = routeViewId.value ? [routeViewId.value] : [];
}

async function loadFormMeta() {
  if (!formCode.value) return;
  loading.value = true;
  try {
    formMeta.value = await getFormByCodeApi(formCode.value);
    syncAssistantContext();
  } finally {
    loading.value = false;
  }
}

function syncAssistantContext() {
  if (!hostSurfaceActive.value) return;
  if (!formCode.value) {
    clearContext();
    return;
  }
  const view = activeView.value;
  const viewType = view?.type || 'list';
  const currentViewId = activeViewId.value || routeViewId.value || undefined;
  const prev = getContext();
  // 仅当仍停留在同一 list 视图且弹窗增改中时，保留弹窗 mode（切走 Tab 则按新视图同步）
  const keepDialogMode =
    prev?.form_code === formCode.value &&
    (prev.mode === 'add' || prev.mode === 'edit') &&
    prev.view_type === 'list' &&
    !!prev.view_id &&
    prev.view_id === currentViewId;
  if (keepDialogMode) {
    setContext({
      form_code: formCode.value,
      form_name: formMeta.value?.name || prev?.form_name,
      view_id: prev?.view_id,
      view_type: 'list',
      view_name: prev?.view_name,
      mode: prev?.mode,
      record_id: prev?.record_id,
      permissions: prev?.permissions,
    });
    return;
  }
  const mode =
    viewType === 'form'
      ? 'add'
      : viewType === 'list'
        ? 'list'
        : undefined;
  setContext({
    form_code: formCode.value,
    form_name: formMeta.value?.name || undefined,
    view_id: currentViewId,
    view_type: viewType,
    view_name: view?.name || undefined,
    mode,
    record_id: undefined,
  });
}

void loadFormMeta();
syncActiveFromRoute();

watch(
  () => formCode.value,
  () => {
    void loadFormMeta();
  },
);

watch(
  () => routeViewId.value,
  () => {
    syncActiveFromRoute();
  },
);

watch(
  activeViewId,
  (id) => {
    if (tabsKeepAlive.value && id) {
      rememberVisited(id);
    }
    syncAssistantContext();
  },
  { immediate: true },
);

watch(
  () => formMeta.value?.name,
  () => {
    syncAssistantContext();
  },
);

onActivated(() => {
  hostSurfaceActive.value = true;
  syncAssistantContext();
});

onDeactivated(() => {
  hostSurfaceActive.value = false;
  clearContext(formCode.value || undefined);
});

onUnmounted(() => {
  hostSurfaceActive.value = false;
  clearContext(formCode.value || undefined);
});
</script>

<template>
  <div v-loading="loading" class="flex h-full min-h-0 flex-col">
    <div
      v-if="showHostViewTabs"
      class="mx-3 mt-2 shrink-0"
    >
      <ZqTabs
        :items="hostViewTabItems"
        :model-value="activeViewId"
        width="fit-content"
        @change="handleHostViewTabChange"
      />
    </div>

    <div class="min-h-0 min-w-0 flex-1 overflow-hidden">
      <FormLayoutCrudPanel
        v-if="isLayoutConditionForActiveView && layoutMode !== 'list'"
        :form-code="formCode"
        :form-meta="formMeta"
        :layout-mode="layoutMode"
        :layout-edit-id="layoutEditId"
        :layout-loading="layoutLoading"
        :layout-saving="layoutSaving"
        :layout-form-data="layoutFormData"
        :layout-field-permissions="layoutFieldPermissions"
        :layout-form-container-style="layoutFormContainerStyle"
        :layout-page-title="layoutPageTitle"
        :layout-is-form-readonly="layoutIsFormReadonly"
        :layout-is-readonly="layoutIsReadonly"
        :form-conf="formConf"
        :show-back-button="layoutShowBackButton"
        v-model:layout-form-ref="layoutFormRef"
        @back="handleLayoutBack"
        @save="handleLayoutSave"
      />

      <!-- 缓存模式：已访问 Tab 用 v-show 切换，不销毁 -->
      <template v-if="tabsKeepAlive">
        <div
          v-for="vid in visitedViewIds"
          v-show="vid === activeViewId"
          :key="vid"
          class="h-full min-h-0 min-w-0"
        >
          <FormDataList
            v-if="getViewById(vid)?.type === 'list'"
            v-show="
              vid !== activeViewId ||
              !isLayoutConditionForActiveView ||
              layoutMode === 'list'
            "
            :ref="(el) => setFormDataListRef(vid, el as InstanceType<typeof FormDataList> | null)"
            :form-code="formCode"
            :view-id="vid"
            :view-config="getViewById(vid)?.config || {}"
            :use-export-config="true"
            :hide-view-tabs="true"
            :height-offset="listHeightOffset"
            :assistant-active="hostSurfaceActive && vid === activeViewId"
            :on-add="isAlternateContainerForView(vid) ? () => handleListAdd(vid) : undefined"
            :on-view="isAlternateContainerForView(vid) ? (row) => handleListView(vid, row) : undefined"
            :on-edit="isAlternateContainerForView(vid) ? (row) => handleListEdit(vid, row) : undefined"
          />

          <FormPage
            v-else-if="getViewById(vid)?.type === 'form'"
            class="min-h-0 h-full flex-1"
            :form-code="formCode"
            :view-id="vid"
            :form-view-config="(getViewById(vid)?.config as FormViewFormConfig)"
            standalone
            :assistant-active="hostSurfaceActive && vid === activeViewId"
          />

          <FormDataKanban
            v-else-if="getViewById(vid)?.type === 'kanban'"
            class="h-full min-w-0"
            :form-code="formCode"
            :view-id="vid"
            :view-config="(getViewById(vid)?.config as Record<string, any>) || {}"
          />

          <FormDataGantt
            v-else-if="getViewById(vid)?.type === 'gantt'"
            :form-code="formCode"
            :view-id="vid"
            :view-config="(getViewById(vid)?.config as Record<string, any>) || {}"
            :height-offset="ganttCalendarHeightOffset"
          />

          <FormDataCalendar
            v-else-if="getViewById(vid)?.type === 'calendar'"
            :form-code="formCode"
            :view-id="vid"
            :view-config="(getViewById(vid)?.config as Record<string, any>) || {}"
            :height-offset="ganttCalendarHeightOffset"
          />

          <FormDataDataSourceList
            v-else-if="getViewById(vid)?.type === 'dataSource'"
            :form-code="formCode"
            :view-id="vid"
            :view-config="(getViewById(vid)?.config as Record<string, any>) || {}"
            :height-offset="dataSourceHeightOffset"
          />
        </div>
      </template>

      <!-- 非缓存：每次切换重建 -->
      <template v-else>
        <FormDataList
          v-if="activeView?.type === 'list'"
          v-show="!isLayoutConditionForActiveView || layoutMode === 'list'"
          :key="`list-${activeViewId}`"
          :ref="(el) => setFormDataListRef(activeViewId, el as InstanceType<typeof FormDataList> | null)"
          :form-code="formCode"
          :view-id="activeViewId"
          :view-config="activeView.config || {}"
          :use-export-config="true"
          :hide-view-tabs="true"
          :height-offset="listHeightOffset"
          :assistant-active="hostSurfaceActive"
          :on-add="
            isAlternateContainerForView(activeViewId)
              ? () => handleListAdd(activeViewId)
              : undefined
          "
          :on-view="
            isAlternateContainerForView(activeViewId)
              ? (row) => handleListView(activeViewId, row)
              : undefined
          "
          :on-edit="
            isAlternateContainerForView(activeViewId)
              ? (row) => handleListEdit(activeViewId, row)
              : undefined
          "
        />

        <FormPage
          v-else-if="activeView?.type === 'form'"
          :key="`form-${activeViewId}`"
          class="min-h-0 flex-1"
          :form-code="formCode"
          :view-id="activeViewId"
          :form-view-config="(activeView.config as FormViewFormConfig)"
          standalone
          :assistant-active="hostSurfaceActive"
        />

        <FormDataKanban
          v-else-if="activeView?.type === 'kanban'"
          :key="`kanban-${activeViewId}`"
          class="h-full min-w-0"
          :form-code="formCode"
          :view-id="activeViewId"
          :view-config="(activeView.config as Record<string, any>) || {}"
        />

        <FormDataGantt
          v-else-if="activeView?.type === 'gantt'"
          :key="`gantt-${activeViewId}`"
          :form-code="formCode"
          :view-id="activeViewId"
          :view-config="(activeView.config as Record<string, any>) || {}"
          :height-offset="ganttCalendarHeightOffset"
        />

        <FormDataCalendar
          v-else-if="activeView?.type === 'calendar'"
          :key="`calendar-${activeViewId}`"
          :form-code="formCode"
          :view-id="activeViewId"
          :view-config="(activeView.config as Record<string, any>) || {}"
          :height-offset="ganttCalendarHeightOffset"
        />

        <FormDataDataSourceList
          v-else-if="activeView?.type === 'dataSource'"
          :key="`ds-${activeViewId}`"
          :form-code="formCode"
          :view-id="activeViewId"
          :view-config="(activeView.config as Record<string, any>) || {}"
          :height-offset="dataSourceHeightOffset"
        />

        <div
          v-else-if="!loading"
          class="text-muted-foreground flex h-full items-center justify-center text-sm"
        >
          {{ $t('form-manager.views.viewNotFound') }}
        </div>
      </template>
    </div>
  </div>
</template>
