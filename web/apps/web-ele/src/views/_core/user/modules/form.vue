<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { User } from '#/api/core';

import { computed, ref } from 'vue';

import { Copy } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElMessage } from 'element-plus';

import { useVbenForm } from '#/adapter/form';
import { createUserApi, updateUserApi } from '#/api/core';

import { getFormSchema } from '../data';

const emit = defineEmits<{
  success: [];
}>();

const formData = ref<User>();
const visible = ref(false);
const confirmLoading = ref(false);

const resultVisible = ref(false);
const resultPassword = ref('');
const resultUsername = ref('');

const [Form, formApi] = useVbenForm({
  layout: 'vertical',
  commonConfig: {
    colon: true,
    componentProps: {
      class: 'w-full',
    },
  },
  schema: getFormSchema(),
  showDefaultActions: false,
  wrapperClass: 'grid-cols-2 gap-x-6 gap-y-1',
});

async function open(data?: User) {
  visible.value = true;
  await formApi.resetForm();
  if (data) {
    formData.value = data;
    await formApi.setValues(formData.value, false);
  } else {
    formData.value = undefined;
  }
}

defineExpose({
  open,
});

const getDialogTitle = computed(() =>
  formData.value?.id
    ? $t('ui.actionTitle.edit', [$t('user.name')])
    : $t('ui.actionTitle.create', [$t('user.name')]),
);

async function onSubmit() {
  const { valid } = await formApi.validate();
  if (valid) {
    confirmLoading.value = true;
    const data = await formApi.getValues<Omit<User, 'id'>>();
    try {
      if (formData.value?.id) {
        await updateUserApi(formData.value.id, data);
        visible.value = false;
        emit('success');
      } else {
        const created = await createUserApi(data);
        visible.value = false;
        emit('success');
        if (created?.initialPassword) {
          resultUsername.value = created.name || created.username || '';
          resultPassword.value = created.initialPassword;
          resultVisible.value = true;
        }
      }
    } finally {
      confirmLoading.value = false;
    }
  }
}

async function handleCopyPassword() {
  try {
    await navigator.clipboard.writeText(resultPassword.value);
    ElMessage.success($t('common.copied'));
  } catch {
    ElMessage.error($t('user.resetPasswordCopyError'));
  }
}

function handleResultClosed() {
  resultPassword.value = '';
  resultUsername.value = '';
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="getDialogTitle"
    :confirm-loading="confirmLoading"
    width="920px"
    destroy-on-close
    @confirm="onSubmit"
  >
    <Form class="mx-4" />
  </ZqDialog>

  <ZqDialog
    v-model="resultVisible"
    :title="$t('user.initialPasswordTitle')"
    width="440px"
    :confirm-text="$t('common.confirm')"
    :show-cancel-button="false"
    :show-fullscreen-button="false"
    destroy-on-close
    @confirm="resultVisible = false"
    @closed="handleResultClosed"
  >
    <p class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
      {{ $t('user.initialPasswordHint', [resultUsername]) }}
    </p>
    <div
      class="flex items-center gap-2 rounded-lg bg-[var(--el-fill-color-light)] px-3 py-2.5"
    >
      <code
        class="min-w-0 flex-1 break-all font-mono text-base text-[var(--el-text-color-primary)]"
      >
        {{ resultPassword }}
      </code>
      <ElButton :icon="Copy" size="small" @click="handleCopyPassword">
        {{ $t('common.copy') }}
      </ElButton>
    </div>
  </ZqDialog>
</template>
