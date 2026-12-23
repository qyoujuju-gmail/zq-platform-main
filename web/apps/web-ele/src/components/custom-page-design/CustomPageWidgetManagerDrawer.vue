<script setup lang="ts">

import type { DashboardWidget, WidgetMaterial } from '#/components/dashboard-design/store/dashboardDesignStore';



import { computed, ref, watch } from 'vue';



import { useDebounceFn } from '@vueuse/core';



import { Plus, Trash2 } from '@vben/icons';

import { $t } from '@vben/locales';



import { v4 as uuidv4 } from 'uuid';

import {

  ElButton,

  ElDrawer,

  ElDropdown,

  ElDropdownItem,

  ElDropdownMenu,

  ElEmpty,

  ElMessage,

  ElMessageBox,

  ElOption,

  ElSelect,

  ElTable,

  ElTableColumn,

} from 'element-plus';



import AttributePanel from '#/components/dashboard-design/components/AttributePanel.vue';

import { useDashboardDesignStore } from '#/components/dashboard-design/store/dashboardDesignStore';



import {

  buildPgWidgetSnippet,

  buildTwoColumnChartLayout,

  getCustomPageChartLayoutCss,

  getCustomPageWidgetMaterialGroups,

} from './customPageWidgetUtils';



const props = defineProps<{
  modelValue: boolean;
  widgets: DashboardWidget[];
  missingWidgetIds?: string[];
}>();



const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  'update:widgets': [widgets: DashboardWidget[]];
  'insert-template': [snippet: string];
  'sync-missing': [];
}>();



const dashboardDesignStore = useDashboardDesignStore();

const selectedWidgetId = ref<string>('');

const showAttribute = ref(false);

const layoutWidgetIds = ref<[string, string]>(['', '']);



const drawerVisible = computed({

  get: () => props.modelValue,

  set: (val) => emit('update:modelValue', val),

});



const materialGroups = computed(() => getCustomPageWidgetMaterialGroups());



const selectedWidget = computed(() =>

  props.widgets.find((item) => item.i === selectedWidgetId.value),

);



const canInsertTwoColumnLayout = computed(
  () =>
    layoutWidgetIds.value[0] &&
    layoutWidgetIds.value[1] &&
    layoutWidgetIds.value[0] !== layoutWidgetIds.value[1],
);



watch(

  () => props.modelValue,

  (visible) => {

    if (!visible) {

      selectedWidgetId.value = '';

      showAttribute.value = false;

      return;

    }

    const ids = props.widgets.slice(0, 2).map((item) => item.i);

    layoutWidgetIds.value = [ids[0] || '', ids[1] || ''];

    dashboardDesignStore.importConfig(

      JSON.stringify({

        id: 'custom-page-widgets',

        name: 'custom-page',

        columns: 12,

        rowHeight: 30,

        margin: [10, 10],

        widgets: props.widgets,

      }),

    );

  },

);



function syncWidgetsFromStore() {

  const config = JSON.parse(dashboardDesignStore.exportConfig());

  emit('update:widgets', config.widgets || []);

}



const debouncedSyncWidgets = useDebounceFn(syncWidgetsFromStore, 300);



watch(

  () => dashboardDesignStore.dashboardConfig,

  () => {

    if (!props.modelValue) return;

    debouncedSyncWidgets();

  },

  { deep: true },

);



function importWidgetsToStore(widgets: DashboardWidget[]) {

  dashboardDesignStore.importConfig(

    JSON.stringify({

      id: 'custom-page-widgets',

      name: 'custom-page',

      columns: 12,

      rowHeight: 30,

      margin: [10, 10],

      widgets,

    }),

  );

}



function createWidget(material: WidgetMaterial) {

  const id = uuidv4();

  const widget: DashboardWidget = {

    id,

    i: id,

    type: material.type,

    x: 0,

    y: 0,

    w: material.defaultW,

    h: material.defaultH,

    minW: material.minW,

    minH: material.minH,

    title: material.title,

    props: JSON.parse(JSON.stringify(material.defaultProps)),

  };

  const next = [...props.widgets, widget];

  emit('update:widgets', next);

  selectedWidgetId.value = id;

  importWidgetsToStore(next);

  dashboardDesignStore.setActive(id);

  showAttribute.value = true;

  ElMessage.success($t('page-manager.customPage.widgetAdded'));

}



function handleSelectWidget(row: DashboardWidget) {

  selectedWidgetId.value = row.i;

  dashboardDesignStore.setActive(row.i);

  showAttribute.value = true;

}



async function handleDeleteWidget(row: DashboardWidget) {

  try {

    await ElMessageBox.confirm(

      $t('page-manager.customPage.deleteWidgetConfirm', { name: row.title || row.i }),

      $t('common.confirm'),

      { type: 'warning' },

    );

    const next = props.widgets.filter((item) => item.i !== row.i);

    emit('update:widgets', next);

    importWidgetsToStore(next);

    if (selectedWidgetId.value === row.i) {

      selectedWidgetId.value = '';

      showAttribute.value = false;

    }

  } catch {

    // cancelled

  }

}



function insertWidgetSnippet(row: DashboardWidget) {

  const snippet = buildPgWidgetSnippet(row.i);

  navigator.clipboard?.writeText(snippet);

  ElMessage.success($t('page-manager.customPage.widgetSnippetCopied'));

}



function insertTwoColumnLayout() {

  if (!canInsertTwoColumnLayout.value) return;

  const template = buildTwoColumnChartLayout(layoutWidgetIds.value);

  const style = getCustomPageChartLayoutCss();

  emit(

    'insert-template',

    `<template>\n${template}\n</template>\n\n<style>\n${style}\n</style>\n`,

  );

  ElMessage.success($t('page-manager.customPage.layoutInserted'));

}



function handleClose() {

  syncWidgetsFromStore();

  drawerVisible.value = false;

}

</script>



<template>

  <ElDrawer

    v-model="drawerVisible"

    :title="$t('page-manager.customPage.widgetManagerTitle')"

    size="720px"

    destroy-on-close

    @close="handleClose"

  >

    <div class="mb-3 flex items-center justify-between gap-2">

      <span class="text-sm text-[var(--el-text-color-secondary)]">

        {{ $t('page-manager.customPage.widgetManagerDesc') }}

      </span>

      <ElDropdown trigger="click" @command="createWidget">

        <ElButton type="primary" :icon="Plus">

          {{ $t('page-manager.customPage.addWidget') }}

        </ElButton>

        <template #dropdown>

          <ElDropdownMenu>

            <template v-for="group in materialGroups" :key="group.category">

              <ElDropdownItem divided disabled>

                {{ $t(group.labelKey) }}

              </ElDropdownItem>

              <ElDropdownItem

                v-for="material in group.materials"

                :key="material.type"

                :command="material"

              >

                {{ material.title }}

              </ElDropdownItem>

            </template>

          </ElDropdownMenu>

        </template>

      </ElDropdown>

    </div>

    <div
      v-if="missingWidgetIds?.length"
      class="mb-4 rounded border border-[var(--el-color-warning-light-5)] bg-[var(--el-color-warning-light-9)] p-3"
    >
      <div class="mb-2 text-sm text-[var(--el-text-color-primary)]">
        {{ $t('page-manager.customPage.missingWidgetsHint', { ids: missingWidgetIds.join(', ') }) }}
      </div>
      <ElButton size="small" type="warning" @click="emit('sync-missing')">
        {{ $t('page-manager.customPage.syncMissingWidgets') }}
      </ElButton>
    </div>

    <div

      v-if="widgets.length >= 2"

      class="mb-4 rounded border border-[var(--el-border-color-lighter)] p-3"

    >

      <div class="mb-2 text-sm font-medium">

        {{ $t('page-manager.customPage.insertTwoColumnLayout') }}

      </div>

      <div class="mb-2 flex flex-wrap items-center gap-2">

        <ElSelect v-model="layoutWidgetIds[0]" size="small" class="w-48">

          <ElOption

            v-for="item in widgets"

            :key="`left-${item.i}`"

            :label="item.title || item.i"

            :value="item.i"

          />

        </ElSelect>

        <ElSelect v-model="layoutWidgetIds[1]" size="small" class="w-48">

          <ElOption

            v-for="item in widgets"

            :key="`right-${item.i}`"

            :label="item.title || item.i"

            :value="item.i"

          />

        </ElSelect>

        <ElButton

          size="small"

          type="primary"

          :disabled="!canInsertTwoColumnLayout"

          @click="insertTwoColumnLayout"

        >

          {{ $t('page-manager.customPage.insertLayoutToEditor') }}

        </ElButton>

      </div>

    </div>



    <ElTable

      v-if="widgets.length"

      :data="widgets"

      size="small"

      border

      stripe

      highlight-current-row

      class="mb-4"

      @row-click="handleSelectWidget"

    >

      <ElTableColumn prop="title" :label="$t('page-manager.customPage.widgetTitle')" />

      <ElTableColumn prop="type" :label="$t('page-manager.customPage.widgetType')" width="140" />

      <ElTableColumn prop="i" :label="$t('page-manager.customPage.widgetId')" width="220" />

      <ElTableColumn :label="$t('page-manager.actions')" width="180">

        <template #default="{ row }">

          <ElButton size="small" link @click.stop="insertWidgetSnippet(row)">

            {{ $t('page-manager.customPage.copySnippet') }}

          </ElButton>

          <ElButton size="small" link type="danger" :icon="Trash2" @click.stop="handleDeleteWidget(row)" />

        </template>

      </ElTableColumn>

    </ElTable>

    <ElEmpty v-else :description="$t('page-manager.customPage.noWidgets')" />



    <div v-if="showAttribute && selectedWidget" class="border-t border-[var(--el-border-color-lighter)] pt-4">

      <h4 class="mb-3 text-sm font-semibold">

        {{ $t('page-manager.customPage.widgetConfigTitle') }}

      </h4>

      <p class="mb-3 text-xs text-[var(--el-text-color-secondary)]">

        {{ $t('page-manager.customPage.paramBindingHint') }}

      </p>

      <AttributePanel />

    </div>

  </ElDrawer>

</template>


