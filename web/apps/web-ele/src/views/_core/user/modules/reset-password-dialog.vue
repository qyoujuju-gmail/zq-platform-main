<script lang="ts" setup>
import { ZqDialog } from '#/components/zq-dialog';
import type { User } from '#/api/core';
import type { PasswordPolicy } from '#/utils/password-policy';

import { computed, nextTick, ref } from 'vue';

import { Copy, Wand2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
} from 'element-plus';

import { getPasswordPolicyApi, resetUserPasswordApi } from '#/api/core';

import {
  firstPasswordPolicyErrorMessage,
  generatePasswordByPolicy,
} from '#/utils/password-policy';

defineOptions({ name: 'ResetPasswordDialog' });

const visible = ref(false);
const loading = ref(false);
const phase = ref<'form' | 'result'>('form');
const user = ref<User | null>(null);
const policy = ref<PasswordPolicy | null>(null);
const password = ref('');
const resultPassword = ref('');
const passwordInputRef = ref<InstanceType<typeof ElInput>>();

const title = computed(() =>
  phase.value === 'result'
    ? $t('user.resetPasswordResultTitle')
    : $t('user.resetPasswordTitle'),
);

function open(row: User) {
  user.value = row;
  password.value = '';
  resultPassword.value = '';
  phase.value = 'form';
  visible.value = true;
  loadPolicy();
}

async function loadPolicy() {
  try {
    policy.value = await getPasswordPolicyApi();
  } catch {
    policy.value = {
      enablePasswordComplexity: false,
      minLength: 6,
      maxLength: 64,
    };
  }
}

function handleGenerate() {
  password.value = generatePasswordByPolicy(policy.value, {
    username: user.value?.username,
  });
  nextTick(() => {
    passwordInputRef.value?.focus?.();
  });
}

async function handleConfirm() {
  if (phase.value === 'result') {
    visible.value = false;
    return;
  }

  const row = user.value;
  if (!row) return;

  const pwd = password.value;
  const err = firstPasswordPolicyErrorMessage(pwd, policy.value, $t as any, {
    username: row.username,
  });
  if (err) {
    ElMessage.warning(err);
    return;
  }

  loading.value = true;
  try {
    await resetUserPasswordApi(row.id, {
      new_password: pwd,
      confirm_password: pwd,
    });
    resultPassword.value = pwd;
    phase.value = 'result';
    ElMessage.success(
      $t('user.resetPasswordSuccess', [row.name || row.username]),
    );
  } catch (error: any) {
    const detail = error?.response?.data?.detail || error?.message;
    ElMessage.error(
      typeof detail === 'string' && detail
        ? detail
        : $t('user.resetPasswordError'),
    );
  } finally {
    loading.value = false;
  }
}

async function handleCopy() {
  try {
    await navigator.clipboard.writeText(resultPassword.value);
    ElMessage.success($t('common.copied'));
  } catch {
    ElMessage.error($t('user.resetPasswordCopyError'));
  }
}

function handleClosed() {
  phase.value = 'form';
  password.value = '';
  resultPassword.value = '';
  user.value = null;
}

defineExpose({ open });
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="title"
    width="440px"
    :confirm-loading="loading"
    :confirm-text="
      phase === 'result' ? $t('common.confirm') : $t('user.resetPasswordSubmit')
    "
    :cancel-text="$t('common.cancel')"
    :show-cancel-button="phase === 'form'"
    :show-fullscreen-button="false"
    destroy-on-close
    @confirm="handleConfirm"
    @closed="handleClosed"
  >
    <template v-if="phase === 'form'">
      <ElForm label-position="top" @submit.prevent>
        <ElFormItem :label="$t('user.newPassword')">
          <div class="flex w-full gap-2">
            <ElInput
              ref="passwordInputRef"
              v-model="password"
              type="text"
              show-password
              clearable
              class="flex-1"
              :placeholder="$t('user.resetPasswordPlaceholder')"
              @keyup.enter="handleConfirm"
            />
            <ElButton :icon="Wand2" @click="handleGenerate">
              {{ $t('user.generatePassword') }}
            </ElButton>
          </div>
        </ElFormItem>
      </ElForm>
    </template>

    <template v-else>
      <p class="mb-3 text-sm text-[var(--el-text-color-secondary)]">
        {{
          $t('user.resetPasswordResultHint', [
            user?.name || user?.username || '',
          ])
        }}
      </p>
      <div
        class="flex items-center gap-2 rounded-lg bg-[var(--el-fill-color-light)] px-3 py-2.5"
      >
        <code
          class="min-w-0 flex-1 break-all font-mono text-base text-[var(--el-text-color-primary)]"
        >
          {{ resultPassword }}
        </code>
        <ElButton :icon="Copy" size="small" @click="handleCopy">
          {{ $t('common.copy') }}
        </ElButton>
      </div>
    </template>
  </ZqDialog>
</template>
