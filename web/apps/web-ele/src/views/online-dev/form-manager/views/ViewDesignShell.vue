<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { FormViewItem, FormViewsConfig } from './types';

import { computed, nextTick, ref, watch } from 'vue';

import { CirclePlus, Pencil, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElScrollbar,
  ElTag,
} from 'element-plus';
import { v4 as uuidv4 } from 'uuid';


import ListDesign from '../modules/list-design.vue';
import ViewTypePicker from '../modules/ViewTypePicker.vue';
import {
  FORM_VIEW_REGISTRY,
} from './registry';
import FormViewKanbanDesigner from './FormViewKanbanDesigner.vue';
import FormViewGanttDesigner from './FormViewGanttDesigner.vue';
import FormViewCalendarDesigner from './FormViewCalendarDesigner.vue';
import FormViewDataSourceDesigner from './FormViewDataSourceDesigner.vue';
import FormViewDesigner from './FormViewDesigner.vue';
import {
  cloneJsonData,
  createDefaultFormView,
  createDefaultListView,
  ensureDefaultListView,
  nextDefaultViewName,
  normalizeViewsConfig,
} from './views-config';
import {
  createDefaultFormViewConfig,
  createDefaultCalendarViewConfig,
  createDefaultDataSourceViewConfig,
  createDefaultGanttViewConfig,
  createDefaultKanbanViewConfig,
  normalizeDataSourceViewConfig,
} from './types';

const props = defineProps<{
  formCode?: string;
  formFields?: any[];
  formType?: 'normal' | 'workflow';
  /** 主表业务主键字段名 */
  pkField?: string;
  subTables?: Array<{
    alias?: string;
    foreignKey: string;
    relatedField?: string;
    tableName: string;
  }>;
}>();

const viewsConfig = ref<FormViewsConfig>({
  views: [createDefaultListView()],
  defaultViewId: undefined,
});

const activeViewId = ref<string>('');
const listDesignRef = ref<InstanceType<typeof ListDesign>>();
const renameDialogVisible = ref(false);
const createViewDialogVisible = ref(false);
const renamingViewId = ref('');
const renameInput = ref('');

const activeView = computed(() =>
  viewsConfig.value.views.find((view) => view.id === activeViewId.value),
);

const sortedViews = computed(() =>
  [...viewsConfig.value.views].sort((a, b) => a.sort - b.sort),
);

const listView = computed(() =>
  viewsConfig.value.views.find((view) => view.type === 'list'),
);

function selectView(viewId: string) {
  persistActiveDesigner();
  activeViewId.value = viewId;
  void nextTick(() => {
    loadActiveDesigner();
  });
}

function updateActiveViewConfig(config: Record<string, any>) {
  const view = viewsConfig.value.views.find(
    (item) => item.id === activeViewId.value,
  );
  if (!view) return;
  view.config = config;
}

function persistActiveDesigner() {
  const view = activeView.value;
  if (!view) return;

  if (view.type === 'list' && listDesignRef.value) {
    view.config = cloneJsonData(listDesignRef.value.getData());
  }
}

function loadActiveDesigner() {
  const view = activeView.value;
  if (!view) return;

  if (view.type === 'list') {
    void nextTick(() => {
      listDesignRef.value?.setData(view.config || {});
    });
  }
}

function defaultViewName(type: FormViewItem['type']) {
  const key = FORM_VIEW_REGISTRY[type]?.labelKey;
  const baseName = key ? $t(key) : type;
  return nextDefaultViewName(baseName, type, viewsConfig.value.views);
}

function handleCreateView(type: FormViewItem['type']) {
  const meta = FORM_VIEW_REGISTRY[type];
  if (!meta?.available) {
    return;
  }

  const nextSort =
    viewsConfig.value.views.reduce((max, view) => Math.max(max, view.sort), -1) +
    1;
  const name = defaultViewName(type);

  let view: FormViewItem;
  if (type === 'form') {
    view = {
      ...createDefaultFormView(name),
      sort: nextSort,
    };
  } else if (type === 'kanban') {
    view = {
      id: uuidv4(),
      name,
      type,
      sort: nextSort,
      config: createDefaultKanbanViewConfig(),
      publish: { enabled: true },
    };
  } else if (type === 'gantt') {
    view = {
      id: uuidv4(),
      name,
      type,
      sort: nextSort,
      config: createDefaultGanttViewConfig(),
      publish: { enabled: true },
    };
  } else if (type === 'calendar') {
    view = {
      id: uuidv4(),
      name,
      type,
      sort: nextSort,
      config: createDefaultCalendarViewConfig(),
      publish: { enabled: true },
    };
  } else if (type === 'dataSource') {
    view = {
      id: uuidv4(),
      name,
      type,
      sort: nextSort,
      config: createDefaultDataSourceViewConfig(),
      publish: { enabled: true },
    };
  } else if (type === 'list') {
    // 必须传入唯一 id；createDefaultListView 默认会落到同一 LEGACY id，导致多列表选中态互相影响
    view = {
      ...createDefaultListView({}, name, uuidv4()),
      sort: nextSort,
    };
  } else {
    view = {
      id: uuidv4(),
      name,
      type,
      sort: nextSort,
      config: {},
      publish: { enabled: false },
    };
  }

  viewsConfig.value.views.push(view);
  selectView(view.id);
  createViewDialogVisible.value = false;
}

function openCreateViewDialog() {
  createViewDialogVisible.value = true;
}

function handleCreateViewFromPicker(type: FormViewItem['type']) {
  handleCreateView(type);
}

function openRenameDialog(view: FormViewItem) {
  renamingViewId.value = view.id;
  renameInput.value = view.name;
  renameDialogVisible.value = true;
}

function handleRenameConfirm() {
  const name = renameInput.value.trim();
  if (!name) {
    ElMessage.warning($t('form-manager.views.viewNameRequired'));
    return;
  }

  const view = viewsConfig.value.views.find(
    (item) => item.id === renamingViewId.value,
  );
  if (view) {
    view.name = name;
  }
  renameDialogVisible.value = false;
}

async function handleDeleteView(view: FormViewItem) {
  if (view.type === 'list') {
    const listCount = viewsConfig.value.views.filter((item) => item.type === 'list').length;
    if (listCount <= 1) {
      ElMessage.warning($t('form-manager.views.keepOneListView'));
      return;
    }
  }

  try {
    await ElMessageBox.confirm(
      $t('form-manager.views.deleteConfirm', { name: view.name }),
      $t('common.confirm'),
      { type: 'warning' },
    );
  } catch {
    return;
  }

  persistActiveDesigner();

  viewsConfig.value.views = viewsConfig.value.views.filter(
    (item) => item.id !== view.id,
  );

  // 从其他 list 的 viewTabs 中清掉已删视图，避免配置残留
  for (const item of viewsConfig.value.views) {
    if (item.type !== 'list') continue;
    const tabs = item.config?.viewTabs;
    if (!tabs || !Array.isArray(tabs.viewIds)) continue;
    item.config = {
      ...item.config,
      viewTabs: {
        ...tabs,
        viewIds: tabs.viewIds.filter((id: string) => id !== view.id),
      },
    };
  }

  if (activeViewId.value === view.id) {
    const fallback = sortedViews.value[0];
    activeViewId.value = fallback?.id || '';
    loadActiveDesigner();
  } else if (activeView.value?.type === 'list') {
    // 当前仍是 list：刷新设计器里的可选视图列表与已选 viewIds
    loadActiveDesigner();
  }
}

function normalizeViewConfigs(views: FormViewItem[]): FormViewItem[] {
  return views.map((view) => {
    if (view.type === 'dataSource') {
      return {
        ...view,
        config: normalizeDataSourceViewConfig(view.config as any),
      };
    }
    return view;
  });
}

function getData(): FormViewsConfig {
  persistActiveDesigner();
  const normalized = ensureDefaultListView({
    ...viewsConfig.value,
    defaultViewId:
      viewsConfig.value.defaultViewId ||
      viewsConfig.value.views.find((view) => view.type === 'list')?.id,
    views: normalizeViewConfigs(viewsConfig.value.views),
  });
  return cloneJsonData(normalized);
}

function setData(data?: FormViewsConfig | null, listConfig?: Record<string, any>) {
  viewsConfig.value = normalizeViewsConfig(data, listConfig);
  viewsConfig.value = ensureDefaultListView(viewsConfig.value);
  viewsConfig.value = {
    ...viewsConfig.value,
    views: normalizeViewConfigs(viewsConfig.value.views),
  };
  activeViewId.value =
    viewsConfig.value.defaultViewId || viewsConfig.value.views[0]?.id || '';
  void nextTick(() => {
    loadActiveDesigner();
  });
}

defineExpose({
  getData,
  setData,
});

watch(
  () => props.formFields,
  () => {
    if (activeView.value?.type === 'list') {
      loadActiveDesigner();
    }
  },
);
</script>

<template>
  <div class="flex h-full min-h-0 w-full gap-3 overflow-hidden bg-background-deep">
    <aside
      class="bg-background flex w-[220px] shrink-0 flex-col rounded-[8px] mb-3"
    >
      <div class="flex items-center justify-between gap-1 border-b px-3 py-2.5">
        <span class="text-sm font-medium">
          {{ $t('form-manager.views.panelTitle') }}
        </span>
        <ElButton type="primary" size="small" :icon="CirclePlus" @click="openCreateViewDialog">
          {{ $t('form-manager.views.createView') }}
        </ElButton>
      </div>

      <ElScrollbar class="min-h-0 flex-1">
        <div class="flex flex-col gap-1.5 p-2">
          <button
            v-for="view in sortedViews"
            :key="view.id"
            type="button"
            class="group hover:bg-accent flex w-full items-center gap-1 rounded-md border px-2 py-1.5 text-left transition"
            :class="
              activeViewId === view.id
                ? 'border-primary bg-primary/5'
                : 'border-transparent'
            "
            @click="selectView(view.id)"
          >
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="truncate text-sm font-medium">{{ view.name }}</span>
              </div>
              <ElTag size="small" class="mt-1">
                {{ $t(FORM_VIEW_REGISTRY[view.type].labelKey) }}
              </ElTag>
            </div>
            <div
              class="flex shrink-0 items-center opacity-0 transition-opacity group-hover:opacity-100"
              @click.stop
            >
              <ElButton
                text
                size="small"
                class="!min-w-0 !px-1"
                :icon="Pencil"
                @click="openRenameDialog(view)"
              />
              <ElButton
                v-if="
                  view.type !== 'list' ||
                  sortedViews.filter((v) => v.type === 'list').length > 1
                "
                text
                size="small"
                class="!min-w-0 !px-1"
                type="danger"
                :icon="Trash2"
                @click="handleDeleteView(view)"
              />
            </div>
          </button>
        </div>
      </ElScrollbar>
    </aside>

    <div class="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
      <div
        v-if="activeView?.type === 'list'"
        class="h-full min-h-0 overflow-hidden"
      >
        <ListDesign
          ref="listDesignRef"
          embedded
          :form-code="formCode"
          :form-fields="formFields"
          :form-type="formType"
          :pk-field="pkField || 'id'"
          :sub-tables="subTables"
          :available-views="sortedViews"
          :current-view-id="activeViewId"
        />
      </div>

      <div
        v-else-if="activeView?.type === 'form'"
        class="bg-card mb-3 flex h-[calc(100%-12px)] min-h-0 flex-col overflow-hidden rounded-[8px]"
      >
        <FormViewDesigner
          :model-value="(activeView.config as any) || createDefaultFormViewConfig()"
          @update:model-value="activeView.config = $event"
        />
      </div>

      <div
        v-else-if="activeView?.type === 'kanban'"
        class="h-full min-h-0 overflow-hidden"
      >
        <FormViewKanbanDesigner
          embedded
          :model-value="(activeView.config as any) || createDefaultKanbanViewConfig()"
          :form-fields="formFields || []"
          @update:model-value="activeView.config = $event"
        />
      </div>

      <div
        v-else-if="activeView?.type === 'gantt'"
        class="h-full min-h-0 overflow-hidden"
      >
        <FormViewGanttDesigner
          embedded
          :model-value="(activeView.config as any) || createDefaultGanttViewConfig()"
          :form-fields="formFields || []"
          @update:model-value="activeView.config = $event"
        />
      </div>

      <div
        v-else-if="activeView?.type === 'calendar'"
        class="h-full min-h-0 overflow-hidden"
      >
        <FormViewCalendarDesigner
          embedded
          :model-value="(activeView.config as any) || createDefaultCalendarViewConfig()"
          :form-fields="formFields || []"
          @update:model-value="activeView.config = $event"
        />
      </div>

      <div
        v-else-if="activeView?.type === 'dataSource'"
        class="h-full min-h-0 overflow-hidden"
      >
        <FormViewDataSourceDesigner
          embedded
          :model-value="
            (activeView.config as any) || createDefaultDataSourceViewConfig()
          "
          @update:model-value="updateActiveViewConfig"
        />
      </div>

      <div
        v-else-if="activeView"
        class="bg-card mt-4 flex h-[calc(100%-16px)] items-center justify-center rounded-[8px] border"
      >
        <div class="text-muted-foreground text-sm">
          {{ $t('form-manager.views.comingSoon') }}
        </div>
      </div>
    </div>

    <ZqDialog
      v-model="createViewDialogVisible"
      :title="$t('form-manager.views.createViewDialogTitle')"
      width="660px"
      :show-footer="false"
    >
      <ViewTypePicker @select="handleCreateViewFromPicker" />
    </ZqDialog>

    <ZqDialog
      v-model="renameDialogVisible"
      :title="$t('form-manager.views.renameViewTitle')"
      width="420px"
      @confirm="handleRenameConfirm"
    >
      <ElFormItem :label="$t('form-manager.views.publish.viewName')">
        <ElInput
          v-model="renameInput"
          :placeholder="$t('form-manager.views.viewNamePlaceholder')"
          maxlength="50"
          show-word-limit
          @keyup.enter="handleRenameConfirm"
        />
      </ElFormItem>
    </ZqDialog>
  </div>
</template>
