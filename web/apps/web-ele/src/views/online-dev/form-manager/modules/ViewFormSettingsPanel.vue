<script lang="ts" setup>
import type { ViewFormSettings } from '../utils/view-form-settings';

import { computed } from 'vue';

import { ElForm } from 'element-plus';

import ListDefaultSortFilterPanel from './ListDefaultSortFilterPanel.vue';
import type { ListDefaultSortFilterFieldOption } from './ListDefaultSortFilterPanel.vue';
import ListFormContainerSettingsPanel from './ListFormContainerSettingsPanel.vue';

const props = withDefaults(
  defineProps<{
    availableFields: ListDefaultSortFilterFieldOption[];
    layoutRouteOnly?: boolean;
    layoutRouteOnlyTip?: string;
    showDataQuery?: boolean;
    hideSqlMode?: boolean;
  }>(),
  {
    layoutRouteOnly: false,
    layoutRouteOnlyTip: '',
    showDataQuery: true,
    hideSqlMode: false,
  },
);

const settings = defineModel<ViewFormSettings>({ required: true });

const dataQuery = computed({
  get: () => settings.value.dataQuery,
  set: (value) => {
    settings.value = { ...settings.value, dataQuery: value };
  },
});

const container = computed({
  get: () => settings.value.container,
  set: (value) => {
    settings.value = { ...settings.value, container: value };
  },
});
</script>

<template>
  <ElForm label-position="top" size="small" class="view-form-settings-panel">
    <ListFormContainerSettingsPanel
      v-model="container"
      :layout-route-only="layoutRouteOnly"
      :layout-route-only-tip="layoutRouteOnlyTip"
    >
      <template v-if="props.showDataQuery" #before-form-actions>
        <ListDefaultSortFilterPanel
          v-model="dataQuery"
          :available-fields="availableFields"
          :hide-sql-mode="props.hideSqlMode"
        />
      </template>
    </ListFormContainerSettingsPanel>
  </ElForm>
</template>
