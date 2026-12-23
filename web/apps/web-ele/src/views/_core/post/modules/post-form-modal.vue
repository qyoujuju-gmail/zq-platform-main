<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { Post, PostCreateInput } from '#/api/core/post';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import { ElButton } from 'element-plus';

import { useVbenForm } from '#/adapter/form';
import { createPostApi, updatePostApi } from '#/api/core/post';

import { useFormSchema } from '../data';

const emit = defineEmits<{
  success: [isEdit: boolean];
}>();
const formData = ref<Post>();
const visible = ref(false);
const confirmLoading = ref(false);
const getTitle = computed(() => {
  return formData.value?.id
    ? $t('ui.actionTitle.edit', [$t('post.name')])
    : $t('ui.actionTitle.create', [$t('post.name')]);
});

const [Form, formApi] = useVbenForm({
  layout: 'vertical',
  schema: useFormSchema(),
  showDefaultActions: false,
});

function toFormValues(data: Post) {
  return {
    name: data.name,
    code: data.code,
    post_type: data.post_type,
    post_level: data.post_level,
    status: data.status,
    description: data.description ?? '',
    dept_id: data.dept_id ?? '',
  };
}

function toSubmitPayload(values: Record<string, any>): PostCreateInput {
  return {
    name: values.name,
    code: values.code,
    post_type: values.post_type,
    post_level: values.post_level,
    status: values.status,
    description: values.description || undefined,
    dept_id: values.dept_id || undefined,
  };
}

async function resetForm() {
  await formApi.resetForm();
  if (formData.value) {
    await formApi.setValues(toFormValues(formData.value), false);
  }
}

async function onSubmit() {
  const { valid } = await formApi.validate();
  if (valid) {
    confirmLoading.value = true;
    const isEdit = Boolean(formData.value?.id);
    try {
      const values = await formApi.getValues<Record<string, any>>();
      const payload = toSubmitPayload(values);
      await (isEdit && formData.value?.id
        ? updatePostApi(formData.value.id, payload)
        : createPostApi(payload));
      visible.value = false;
      emit('success', isEdit);
    } finally {
      confirmLoading.value = false;
    }
  }
}

async function open(data?: Post) {
  visible.value = true;
  await formApi.resetForm();
  if (data) {
    formData.value = data;
    await formApi.setValues(toFormValues(data), false);
  } else {
    formData.value = undefined;
  }
}

defineExpose({
  open,
});
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="getTitle"
    :confirm-loading="confirmLoading"
    @confirm="onSubmit"
  >
    <Form class="mx-4" />
    <template #footer-left>
      <ElButton type="primary" @click="resetForm">
        {{ $t('common.reset') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>
