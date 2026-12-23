<script lang="ts" setup>
import type { UserChangePasswordInput } from '#/api/core';
import type { PasswordPolicy } from '#/utils/password-policy';

import { computed, onMounted, reactive, ref } from 'vue';

import { $t } from '@vben/locales';
import { useUserStore } from '@vben/stores';

import { ElButton, ElForm, ElFormItem, ElInput, ElMessage } from 'element-plus';

import { changePasswordApi, getPasswordPolicyApi } from '#/api/core';
import {
  buildPasswordPolicyHint,
  firstPasswordPolicyErrorMessage,
  mapPasswordPolicyError,
  validatePasswordByPolicy,
} from '#/utils/password-policy';

defineOptions({ name: 'PasswordForm' });

const emit = defineEmits<{
  success: [];
}>();

const userStore = useUserStore();
const loading = ref(false);
const policy = ref<PasswordPolicy | null>(null);
const policyReady = ref(false);

const passwordForm = reactive<UserChangePasswordInput>({
  old_password: '',
  new_password: '',
  confirm_password: '',
});

const passwordFormRef = ref<InstanceType<typeof ElForm>>();

const policyHint = computed(() =>
  buildPasswordPolicyHint(policy.value, $t as any),
);

const passwordRules = computed(() => ({
  old_password: [
    {
      required: true,
      message: $t('ui.formRules.required', [$t('user.oldPassword')]),
      trigger: 'blur',
    },
  ],
  new_password: [
    {
      required: true,
      message: $t('ui.formRules.required', [$t('user.newPassword')]),
      trigger: 'blur',
    },
    {
      validator: (_rule: any, value: string, callback: (e?: Error) => void) => {
        if (!value) {
          callback();
          return;
        }
        const codes = validatePasswordByPolicy(value, policy.value, {
          username: userStore.userInfo?.username,
        });
        if (codes.length > 0) {
          callback(
            new Error(
              mapPasswordPolicyError(codes[0]!, policy.value, $t as any),
            ),
          );
          return;
        }
        callback();
      },
      trigger: 'blur',
    },
  ],
  confirm_password: [
    {
      required: true,
      message: $t('ui.formRules.required', [$t('user.confirmPassword')]),
      trigger: 'blur',
    },
    {
      validator: (_rule: any, value: string, callback: (e?: Error) => void) => {
        if (value === passwordForm.new_password) {
          callback();
        } else {
          callback(new Error($t('user.passwordNotMatch')));
        }
      },
      trigger: 'blur',
    },
  ],
}));

async function loadPolicy() {
  policyReady.value = false;
  try {
    policy.value = await getPasswordPolicyApi();
  } catch {
    policy.value = {
      enablePasswordComplexity: false,
      minLength: 6,
      maxLength: 64,
    };
  } finally {
    policyReady.value = true;
  }
}

async function handleChangePassword() {
  if (!passwordFormRef.value || !policyReady.value) return;

  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return;

    if (passwordForm.new_password !== passwordForm.confirm_password) {
      ElMessage.error($t('user.passwordNotMatch'));
      return;
    }

    if (passwordForm.new_password === passwordForm.old_password) {
      ElMessage.error($t('user.passwordSameAsOld'));
      return;
    }

    const policyError = firstPasswordPolicyErrorMessage(
      passwordForm.new_password,
      policy.value,
      $t as any,
      { username: userStore.userInfo?.username },
    );
    if (policyError) {
      ElMessage.error(policyError);
      return;
    }

    loading.value = true;
    try {
      await changePasswordApi({ ...passwordForm });
      ElMessage.success($t('user.changePasswordSuccess'));
      Object.assign(passwordForm, {
        old_password: '',
        new_password: '',
        confirm_password: '',
      });
      passwordFormRef.value?.resetFields();
      emit('success');
    } catch (error: any) {
      const detail =
        error?.response?.data?.detail ||
        error?.message ||
        $t('user.changePasswordError');
      ElMessage.error(
        typeof detail === 'string' ? detail : $t('user.changePasswordError'),
      );
    } finally {
      loading.value = false;
    }
  });
}

function handleReset() {
  passwordFormRef.value?.resetFields();
}

onMounted(() => {
  loadPolicy();
});
</script>

<template>
  <ElForm
    ref="passwordFormRef"
    :model="passwordForm"
    :rules="passwordRules"
    label-width="120px"
    label-position="right"
  >
    <ElFormItem :label="$t('user.oldPassword')" prop="old_password">
      <ElInput
        v-model="passwordForm.old_password"
        type="password"
        :placeholder="$t('user.oldPasswordPlaceholder')"
        show-password
        clearable
      />
    </ElFormItem>

    <ElFormItem :label="$t('user.newPassword')" prop="new_password">
      <ElInput
        v-model="passwordForm.new_password"
        type="password"
        :placeholder="$t('user.newPasswordPlaceholder')"
        show-password
        clearable
      />
      <p class="text-muted-foreground mt-1 text-xs">
        {{ policyHint }}
      </p>
    </ElFormItem>

    <ElFormItem :label="$t('user.confirmPassword')" prop="confirm_password">
      <ElInput
        v-model="passwordForm.confirm_password"
        type="password"
        :placeholder="$t('user.confirmPasswordPlaceholder')"
        show-password
        clearable
      />
    </ElFormItem>

    <ElFormItem>
      <ElButton
        type="primary"
        :loading="loading"
        :disabled="!policyReady"
        @click="handleChangePassword"
      >
        {{ $t('common.save') }}
      </ElButton>
      <ElButton @click="handleReset">
        {{ $t('common.reset') }}
      </ElButton>
    </ElFormItem>
  </ElForm>
</template>
