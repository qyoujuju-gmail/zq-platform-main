<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElForm, ElFormItem, ElInput, ElMessage } from 'element-plus';

import { renameItem } from '#/api/core/file';

import { useFileManager } from '../composables/useFileManager';

const props = defineProps<{
  item: null | { file_type?: string; id: string; name: string; type?: string };
  visible: boolean;
}>();

const emit = defineEmits(['update:visible', 'success']);

const { fetchFiles, bumpTree } = useFileManager();
const loading = ref(false);
const form = ref({
  name: '',
});
const dialogVisible = ref(props.visible);

watch(
  () => props.visible,
  (val) => {
    dialogVisible.value = val;
    if (val && props.item) {
      form.value.name = props.item.name;
    }
  },
);

watch(dialogVisible, (val) => {
  emit('update:visible', val);
});

const handleClose = () => {
  dialogVisible.value = false;
};

const handleSubmit = async () => {
  if (!props.item) return;
  if (!form.value.name) {
    ElMessage.warning($t('file-manager.pleaseEnterName'));
    return;
  }

  loading.value = true;
  try {
    await renameItem(props.item.id, {
      name: form.value.name,
    });
    ElMessage.success($t('file-manager.renameSuccess'));
    dialogVisible.value = false;
    emit('success');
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
    v-model="dialogVisible"
    :title="$t('file-manager.rename')"
    width="400px"
    :confirm-loading="loading"
    :confirm-text="$t('file-manager.confirm')"
    :cancel-text="$t('file-manager.cancel')"
    :show-fullscreen-button="false"
    @confirm="handleSubmit"
    @cancel="handleClose"
  >
    <ElForm :model="form" @submit.prevent="handleSubmit">
      <ElFormItem :label="$t('file-manager.name')">
        <ElInput
          v-model="form.name"
          :placeholder="$t('file-manager.pleaseEnterName')"
          autofocus
          @keyup.enter="handleSubmit"
        />
      </ElFormItem>
    </ElForm>
  </ZqDialog>
</template>
