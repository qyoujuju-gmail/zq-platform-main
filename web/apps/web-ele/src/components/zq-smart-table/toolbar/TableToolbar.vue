<script setup lang="ts">
import type { RowHeight } from '#/types/zq-smart-table/table';

import { computed, ref, watch } from 'vue';

import { Trash2 } from '@vben/icons';
import { useI18n } from '@vben/locales';

import {
  Check,
  Delete,
  Download,
  Filter,
  FolderOpened,
  Grid,
  Hide,
  Plus,
  Promotion,
  Rank,
  RefreshLeft,
  RefreshRight,
  Search,
  Sort,
  Upload,
} from '@element-plus/icons-vue';
import { ElMessage, ElMessageBox } from 'element-plus';

import { exportTableApi, importTableApi } from '#/api/smart-table';
import { useTableStore } from '#/store/zq-smart-table';

import TrashDrawer from '../table/TrashDrawer.vue';
import ConditionalFormatPanel from './ConditionalFormatPanel.vue';
import FieldVisibilityPanel from './FieldVisibilityPanel.vue';
import FilterPanel from './FilterPanel.vue';
import GroupPanel from './GroupPanel.vue';
import SortPanel from './SortPanel.vue';
import ExportDialog from './ExportDialog.vue';

const { t } = useI18n();
const tableStore = useTableStore();

const showFilter = ref(false);
const showSort = ref(false);
const showGroup = ref(false);
const showFieldVisibility = ref(false);
const showConditionalFormat = ref(false);
const showRowHeight = ref(false);
const searchText = ref('');
const showSearch = ref(false);

const currentRowHeight = computed<RowHeight>({
  get: () => tableStore.activeView?.rowHeight ?? 'medium',
  set: (val: RowHeight) => {
    if (tableStore.activeView) {
      tableStore.activeView.rowHeight = val;
      tableStore.saveActiveViewConfig();
    }
  },
});

watch(searchText, (val) => {
  tableStore.searchText = val;
  tableStore.reloadRecordsDebounced();
});

function handleAddRecord() {
  tableStore.addRecord();
}

function handleResetData() {
  ElMessageBox.confirm(t('toolbar.resetDataConfirm'), t('toolbar.resetData'), {
    confirmButtonText: t('toolbar.confirmReset'),
    cancelButtonText: t('common.cancel'),
    type: 'warning',
  })
    .then(() => {
      tableStore.clearStorage();
    })
    .catch(() => {});
}

const hiddenFieldCount = () => {
  const table = tableStore.activeTable;
  const view = tableStore.activeView;
  if (!table || !view) return 0;
  return table.fields.length - view.visibleFieldIds.length;
};

function toggleZebra() {
  const view = tableStore.activeView;
  if (view) {
    view.zebra = !view.zebra;
    tableStore.saveActiveViewConfig();
  }
}

const exportLoading = ref(false);

async function handleExport(format: 'csv' | 'xlsx' | 'async' = 'csv') {
  const table = tableStore.activeTable;
  if (!table) return;

  if (format === 'async') {
    showExportDialog.value = true;
    return;
  }
  exportLoading.value = true;
  try {
    const res = await exportTableApi(table.id, format);
    const blob = res instanceof Blob ? res : new Blob([res as any]);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${table.name}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    console.error('[SmartTable] Export failed', error);
    ElMessage.error(t('toolbar.exportFailed'));
  } finally {
    exportLoading.value = false;
  }
}

const showTrash = ref(false);
const showExportDialog = ref(false);

const importFileRef = ref<HTMLInputElement | null>(null);

function triggerImport() {
  importFileRef.value?.click();
}

async function handleFileImport(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;

  const table = tableStore.activeTable;
  if (!table) return;

  try {
    const raw = await importTableApi(table.id, file);
    const data = (raw as any)?.data ?? raw;
    ElMessage.success(data?.message || t('toolbar.importSuccess'));
    await tableStore.reloadRecords();
  } catch (error) {
    console.error('[SmartTable] Import failed', error);
    ElMessage.error(t('toolbar.importFailed'));
  } finally {
    if (importFileRef.value) importFileRef.value.value = '';
  }
}
</script>

<template>
  <div
    v-if="tableStore.activeTable && tableStore.activeView"
    class="toolbar-bar flex items-center gap-2 px-4 py-2"
  >
    <!-- Filter -->
    <el-popover
      v-model:visible="showFilter"
      placement="bottom-start"
      :width="400"
      trigger="click"
    >
      <template #reference>
        <el-button
          size="small"
          text
          :type="tableStore.activeView.filters.length > 0 ? 'primary' : ''"
        >
          <el-icon class="mr-1"><Filter /></el-icon>
          {{ t('toolbar.filter') }}
          <el-badge
            v-if="tableStore.activeView.filters.length > 0"
            :value="tableStore.activeView.filters.length"
            class="ml-1"
          />
        </el-button>
      </template>
      <FilterPanel @close="showFilter = false" />
    </el-popover>

    <!-- Sort -->
    <el-popover
      v-model:visible="showSort"
      placement="bottom-start"
      :width="400"
      trigger="click"
    >
      <template #reference>
        <el-button
          size="small"
          text
          :type="tableStore.activeView.sorts.length > 0 ? 'primary' : ''"
        >
          <el-icon class="mr-1"><Sort /></el-icon>
          {{ t('toolbar.sort') }}
          <el-badge
            v-if="tableStore.activeView.sorts.length > 0"
            :value="tableStore.activeView.sorts.length"
            class="ml-1"
          />
        </el-button>
      </template>
      <SortPanel @close="showSort = false" />
    </el-popover>

    <!-- Group -->
    <el-popover
      v-model:visible="showGroup"
      placement="bottom-start"
      :width="360"
      trigger="click"
    >
      <template #reference>
        <el-button
          size="small"
          text
          :type="tableStore.activeView.groups.length > 0 ? 'primary' : ''"
        >
          <el-icon class="mr-1"><FolderOpened /></el-icon>
          {{ t('toolbar.group') }}
          <el-badge
            v-if="tableStore.activeView.groups.length > 0"
            :value="tableStore.activeView.groups.length"
            class="ml-1"
          />
        </el-button>
      </template>
      <GroupPanel @close="showGroup = false" />
    </el-popover>

    <!-- Hide Fields -->
    <el-popover
      v-model:visible="showFieldVisibility"
      placement="bottom-start"
      :width="280"
      trigger="click"
    >
      <template #reference>
        <el-button
          size="small"
          text
          :type="hiddenFieldCount() > 0 ? 'primary' : ''"
        >
          <el-icon class="mr-1"><Hide /></el-icon>
          {{ t('toolbar.hideFields') }}
          <el-badge
            v-if="hiddenFieldCount() > 0"
            :value="hiddenFieldCount()"
            class="ml-1"
          />
        </el-button>
      </template>
      <FieldVisibilityPanel @close="showFieldVisibility = false" />
    </el-popover>

    <!-- Row Height -->
    <el-popover
      v-model:visible="showRowHeight"
      placement="bottom-start"
      :width="140"
      trigger="click"
    >
      <template #reference>
        <el-button size="small" text>
          <el-icon class="mr-1"><Rank /></el-icon>
          {{ t('toolbar.rowHeight') }}
        </el-button>
      </template>
      <div class="row-height-menu">
        <div
          v-for="item in [
            { key: 'short', label: t('toolbar.rowHeightShort') },
            { key: 'medium', label: t('toolbar.rowHeightMedium') },
            { key: 'tall', label: t('toolbar.rowHeightTall') },
            { key: 'extraTall', label: t('toolbar.rowHeightExtraTall') },
          ] as const"
          :key="item.key"
          class="row-height-item"
          :class="{ active: currentRowHeight === item.key }"
          @click="
            currentRowHeight = item.key as any;
            showRowHeight = false;
          "
        >
          <span>{{ item.label }}</span>
          <el-icon
            v-if="currentRowHeight === item.key"
            class="row-height-check"
          >
            <Check />
          </el-icon>
        </div>
      </div>
    </el-popover>

    <!-- Zebra stripes toggle -->
    <el-button
      size="small"
      text
      :type="tableStore.activeView?.zebra ? 'primary' : ''"
      @click="toggleZebra"
    >
      <el-icon class="mr-1"><Grid /></el-icon>
      {{ t('toolbar.zebra') }}
    </el-button>

    <!-- Conditional Format -->
    <el-popover
      v-model:visible="showConditionalFormat"
      placement="bottom-start"
      :width="420"
      trigger="click"
    >
      <template #reference>
        <el-button
          size="small"
          text
          :type="
            tableStore.activeView?.conditionalFormats?.length ? 'primary' : ''
          "
        >
          <el-icon class="mr-1"><Promotion /></el-icon>
          {{ t('toolbar.conditionalFormat') }}
          <el-badge
            v-if="tableStore.activeView?.conditionalFormats?.length"
            :value="tableStore.activeView.conditionalFormats!.length"
            class="ml-1"
          />
        </el-button>
      </template>
      <ConditionalFormatPanel @close="showConditionalFormat = false" />
    </el-popover>

    <div class="flex-1"></div>

    <!-- Search -->
    <div v-if="showSearch" class="flex items-center gap-1">
      <el-input
        v-model="searchText"
        size="small"
        :placeholder="t('toolbar.search')"
        style="width: 200px"
        clearable
        :prefix-icon="Search"
        @clear="
          () => {
            searchText = '';
            showSearch = false;
          }
        "
      />
    </div>
    <el-button v-else size="small" text @click="showSearch = true">
      <el-icon><Search /></el-icon>
    </el-button>

    <!-- Undo / Redo -->
    <el-button
      size="small"
      text
      :disabled="!tableStore.canUndo"
      @click="tableStore.undo()"
    >
      <el-icon><RefreshLeft /></el-icon>
    </el-button>
    <el-button
      size="small"
      text
      :disabled="!tableStore.canRedo"
      @click="tableStore.redo()"
    >
      <el-icon><RefreshRight /></el-icon>
    </el-button>

    <!-- Export -->
    <el-dropdown
      v-if="tableStore.canExport"
      trigger="click"
      @command="handleExport"
    >
      <el-button size="small" text :loading="exportLoading">
        <el-icon class="mr-1"><Download /></el-icon>
        {{ t('toolbar.export') }}
      </el-button>
      <template #dropdown>
        <el-dropdown-menu>
          <el-dropdown-item command="csv">CSV</el-dropdown-item>
          <el-dropdown-item command="xlsx">Excel (.xlsx)</el-dropdown-item>
          <el-dropdown-item divided command="async">
            <el-icon class="mr-1"><Download /></el-icon>
            {{ t('toolbar.exportAsync') }}
          </el-dropdown-item>
        </el-dropdown-menu>
      </template>
    </el-dropdown>

    <!-- Import -->
    <el-tooltip
      v-if="tableStore.canImport"
      :content="t('toolbar.import')"
      placement="bottom"
    >
      <el-button size="small" text @click="triggerImport">
        <el-icon><Upload /></el-icon>
      </el-button>
    </el-tooltip>
    <input
      ref="importFileRef"
      type="file"
      accept=".csv,.xlsx,.xls"
      style="display: none"
      @change="handleFileImport"
    />

    <!-- Trash -->
    <el-tooltip :content="t('trash.title')" placement="bottom">
      <el-button size="small" text @click="showTrash = true">
        <Trash2 class="h-4 w-4" />
      </el-button>
    </el-tooltip>

    <!-- Reset Data -->
    <el-tooltip
      v-if="tableStore.canManageTable"
      :content="t('toolbar.resetSampleData')"
      placement="bottom"
    >
      <el-button size="small" text @click="handleResetData">
        <el-icon><Delete /></el-icon>
      </el-button>
    </el-tooltip>

    <!-- Add Record -->
    <el-button
      v-if="tableStore.canAddRecord"
      size="small"
      type="primary"
      @click="handleAddRecord"
    >
      <el-icon class="mr-1"><Plus /></el-icon>
      {{ t('table.addRecord') }}
    </el-button>

    <TrashDrawer v-model:visible="showTrash" />
    <ExportDialog v-model:visible="showExportDialog" />
  </div>
</template>

<style scoped>
.toolbar-bar {
  background: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.toolbar-bar :deep(.el-button.is-text:not(.el-button--primary)) {
  color: var(--el-text-color-secondary);
}
</style>

<style>
.row-height-menu {
  margin: -12px;
  padding: 4px;
}

.row-height-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--el-text-color-primary);
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
}

.row-height-item:hover {
  background: var(--el-fill-color-light);
}

.row-height-item.active {
  color: var(--el-color-primary);
  font-weight: 500;
}

.row-height-check {
  font-size: 14px;
  color: var(--el-color-primary);
}
</style>
