<script lang="ts" setup>
import { ref } from 'vue';

import { Download, Plus, Save, Search, Upload } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDropdown,
  ElDropdownItem,
  ElDropdownMenu,
  ElInput,
  ElMessage,
  ElTooltip,
} from 'element-plus';

import {
  downloadDictItemTemplateApi,
  exportDictItemExcelApi,
} from '#/api/core/dict';

import DictItemImportDialog from './dict-item-import-dialog.vue';

const props = defineProps<{
  dictCode?: string;
  dictId?: string;
  hasPendingChanges?: boolean;
  savingAll?: boolean;
}>();

const emit = defineEmits<{
  add: [];
  imported: [];
  saveAll: [];
}>();

const searchKeyword = defineModel<string>('searchKeyword', { default: '' });

const showImportDialog = ref(false);

function downloadBlob(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  window.URL.revokeObjectURL(url);
}

async function handleExport() {
  if (!props.dictId) return;
  try {
    const blob = await exportDictItemExcelApi(props.dictId);
    const filename = props.dictCode
      ? `dict_items_${props.dictCode}.xlsx`
      : `dict_items_${Date.now()}.xlsx`;
    downloadBlob(blob as Blob, filename);
    ElMessage.success($t('dict.itemImportExport.exportSuccess'));
  } catch {
    ElMessage.error($t('dict.itemImportExport.exportFailed'));
  }
}

async function handleDownloadTemplate() {
  try {
    const blob = await downloadDictItemTemplateApi();
    downloadBlob(blob as Blob, 'dict_item_template.xlsx');
  } catch {
    ElMessage.error($t('dict.itemImportExport.exportFailed'));
  }
}

function handleOpenImport() {
  showImportDialog.value = true;
}

function handleImported() {
  emit('imported');
}
</script>

<template>
  <div class="flex items-center gap-2">
    <DictItemImportDialog
      v-model="showImportDialog"
      :dict-id="dictId"
      :dict-code="dictCode"
      @imported="handleImported"
    />

    <ElInput
      v-model="searchKeyword"
      :placeholder="$t('common.search')"
      clearable
      :prefix-icon="Search"
      :disabled="!dictId"
      class="w-40"
    />
    <ElTooltip :content="$t('common.add')" placement="top">
      <ElButton :icon="Plus" :disabled="!dictId" @click="emit('add')" />
    </ElTooltip>
    <ElDropdown trigger="click" :disabled="!dictId">
      <ElButton :icon="Download" :disabled="!dictId" />
      <template #dropdown>
        <ElDropdownMenu>
          <ElDropdownItem @click="handleExport">
            {{ $t('dict.itemImportExport.export') }}
          </ElDropdownItem>
          <ElDropdownItem @click="handleDownloadTemplate">
            {{ $t('dict.itemImportExport.downloadTemplate') }}
          </ElDropdownItem>
          <ElDropdownItem @click="handleOpenImport">
            <span class="inline-flex items-center gap-1">
              <Upload class="size-3.5" />
              {{ $t('dict.itemImportExport.import') }}
            </span>
          </ElDropdownItem>
        </ElDropdownMenu>
      </template>
    </ElDropdown>
    <ElTooltip :content="$t('dict.saveAll')" placement="top">
      <ElButton
        :icon="Save"
        :type="hasPendingChanges ? 'primary' : 'default'"
        :class="{ 'dict-save-all-pending': hasPendingChanges }"
        :loading="savingAll"
        :disabled="!dictId || !hasPendingChanges"
        @click="emit('saveAll')"
      />
    </ElTooltip>
  </div>
</template>

<style scoped>
.dict-save-all-pending:not(.is-disabled) {
  box-shadow: 0 0 0 1px var(--el-color-primary-light-7);
}
</style>
