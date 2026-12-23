<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElForm, ElFormItem, ElInput, ElMessage } from 'element-plus';

import { createFolder } from '#/api/core/file';

import { useFileManager } from '../composables/useFileManager';

const {
  createFolderDialogVisible,
  currentFolderId,
  fetchFiles,
  bumpTree,
  canUploadHere,
} = useFileManager();

const form = ref({
  name: '',
});
const loading = ref(false);

watch(createFolderDialogVisible, (val) => {
  if (val) {
    form.value.name = '';
  }
});

const handleClose = () => {
  createFolderDialogVisible.value = false;
};

const handleSubmit = async () => {
  if (!form.value.name) {
    ElMessage.warning($t('file-manager.pleaseEnterFolderName'));
    return;
  }
  if (!canUploadHere.value) {
    ElMessage.warning($t('file-manager.dragUploadDisabled'));
    return;
  }

  loading.value = true;
  try {
    await createFolder({
      name: form.value.name,
      parent_id: currentFolderId.value || undefined,
    });
    ElMessage.success($t('file-manager.createSuccess'));
    createFolderDialogVisible.value = false;
    bumpTree();
    fetchFiles();
  } catch (error) {
    console.error(error);
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <ZqDialog
    v-model="createFolderDialogVisible"
    :title="$t('file-manager.newFolder')"
    width="400px"
    :confirm-loading="loading"
    :confirm-text="$t('file-manager.confirm')"
    :cancel-text="$t('file-manager.cancel')"
    :show-fullscreen-button="false"
    @confirm="handleSubmit"
    @cancel="handleClose"
  >
    <ElForm :model="form" @submit.prevent="handleSubmit">
      <ElFormItem :label="$t('file-manager.folderName')">
        <ElInput
          v-model="form.name"
          :placeholder="$t('file-manager.pleaseEnterFolderName')"
          autofocus
          @keyup.enter="handleSubmit"
        />
      </ElFormItem>
    </ElForm>
  </ZqDialog>
</template>
