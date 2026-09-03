<script lang="ts" setup>
import type { VbenFormSchema } from '@vben/common-ui';
import type { Recordable } from '@vben/types';

import { computed, markRaw, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { AuthenticationCodeLogin, z } from '@vben/common-ui';
import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  getCaptchaApi,
  getLoginCaptchaRequiredApi,
  sendSmsCodeApi,
} from '#/api/core/auth';
import { getPreferencesConfigApi } from '#/api/core/ui-config';
import { useAuthStore } from '#/store';

import CaptchaField from './captcha-field.vue';

defineOptions({ name: 'CodeLogin' });

const authStore = useAuthStore();
const route = useRoute();
const router = useRouter();

const loading = ref(false);
const captchaRequired = ref(false);
const captchaLoading = ref(false);
const captchaId = ref('');
const captchaImage = ref('');
const CODE_LENGTH = 6;

const passwordLoginPath = computed(() => {
  const params = new URLSearchParams({ mode: 'password' });
  if (route.query.redirect) {
    params.set('redirect', String(route.query.redirect));
  }
  return `/auth/login?${params.toString()}`;
});

function parseLoginErrorDetail(error: any): {
  captchaRequired?: boolean;
  message?: string;
} {
  const detail = error?.response?.data?.detail ?? error?.detail;
  if (typeof detail === 'object' && detail) {
    return detail;
  }
  if (typeof detail === 'string') {
    return { message: detail };
  }
  return {};
}

async function refreshCaptcha() {
  const formApi = codeLoginRef.value?.getFormApi();
  captchaLoading.value = true;
  try {
    const result = await getCaptchaApi();
    captchaId.value = result.captchaId;
    captchaImage.value = result.imageBase64;
    await formApi?.setFieldValue('captchaCode', '');
  } catch (error: any) {
    if (error?.response?.status !== 429) {
      ElMessage.error($t('authentication.captchaLoadError'));
    }
  } finally {
    captchaLoading.value = false;
  }
}

async function syncCaptchaRequired(
  mobile?: string,
  options?: { refresh?: boolean },
) {
  const formApi = codeLoginRef.value?.getFormApi();
  const values = formApi ? await formApi.getValues() : {};
  const phone = (mobile ?? values.phoneNumber ?? '').trim();

  if (!/^1\d{10}$/.test(phone)) {
    captchaRequired.value = false;
    captchaId.value = '';
    captchaImage.value = '';
    return;
  }

  try {
    const result = await getLoginCaptchaRequiredApi(phone);
    captchaRequired.value = result.captchaRequired;
    if (captchaRequired.value) {
      const forceRefresh = options?.refresh === true;
      const skipRefresh = options?.refresh === false;
      if (forceRefresh) {
        await refreshCaptcha();
      } else if (!skipRefresh && !captchaId.value) {
        await refreshCaptcha();
      }
    } else {
      captchaId.value = '';
      captchaImage.value = '';
      await formApi?.setFieldValue('captchaCode', '');
    }
  } catch {
    captchaRequired.value = false;
  }
}

onMounted(async () => {
  try {
    const config = await getPreferencesConfigApi();
    if (!config?.loginConfig?.enableSmsLogin) {
      ElMessage.warning($t('authentication.smsLoginDisabled'));
      await router.replace('/auth/login');
      return;
    }
  } catch {
    await router.replace('/auth/login');
  }
});

const codeLoginRef = ref<InstanceType<typeof AuthenticationCodeLogin>>();

const formSchema = computed((): VbenFormSchema[] => {
  return [
    {
      component: 'VbenInput',
      componentProps: {
        placeholder: $t('authentication.mobile'),
        onBlur: (e: FocusEvent) => {
          const target = e.target as HTMLInputElement | null;
          void syncCaptchaRequired(target?.value || '');
        },
      },
      fieldName: 'phoneNumber',
      label: $t('authentication.mobile'),
      rules: z
        .string()
        .min(1, { message: $t('authentication.mobileTip') })
        .refine((v) => /^1\d{10}$/.test(v), {
          message: $t('authentication.mobileErrortip'),
        }),
    },
    ...(captchaRequired.value
      ? [
          {
            component: markRaw(CaptchaField),
            componentProps: {
              image: captchaImage.value,
              loading: captchaLoading.value,
              onRefresh: refreshCaptcha,
            },
            fieldName: 'captchaCode',
            label: $t('authentication.captcha'),
            rules: z
              .string()
              .min(1, { message: $t('authentication.captchaTip') }),
          },
        ]
      : []),
    {
      component: 'VbenPinInput',
      componentProps: {
        codeLength: CODE_LENGTH,
        createText: (countdown: number) => {
          return countdown > 0
            ? $t('authentication.sendText', [countdown])
            : $t('authentication.sendCode');
        },
        placeholder: $t('authentication.code'),
        handleSendCode: handleSendCode,
      },
      fieldName: 'code',
      label: $t('authentication.code'),
      rules: z.string().length(CODE_LENGTH, {
        message: $t('authentication.codeTip', [CODE_LENGTH]),
      }),
    },
  ];
});

async function handleSendCode() {
  const formApi = codeLoginRef.value?.getFormApi();
  if (!formApi) return;

  try {
    await formApi.validateField('phoneNumber');

    const values = await formApi.getValues();
    if (!/^1\d{10}$/.test(values.phoneNumber || '')) {
      throw new Error($t('authentication.mobileErrortip'));
    }

    await syncCaptchaRequired(values.phoneNumber, { refresh: false });
    if (captchaRequired.value && !captchaId.value) {
      await refreshCaptcha();
    }

    if (captchaRequired.value) {
      await formApi.validateField('captchaCode');
    }

    const latestValues = await formApi.getValues();
    if (captchaRequired.value && !latestValues.captchaCode?.trim()) {
      throw new Error($t('authentication.captchaTip'));
    }

    if (captchaRequired.value) {
      if (!captchaId.value) {
        await refreshCaptcha();
        if (!captchaId.value) {
          throw new Error($t('authentication.captchaLoadError'));
        }
      }
    }

    const payload: Record<string, string> = {
      mobile: latestValues.phoneNumber,
    };
    if (captchaRequired.value) {
      payload.captcha_id = captchaId.value;
      payload.captcha_code = latestValues.captchaCode;
    }

    await sendSmsCodeApi(payload);

    ElMessage.success($t('authentication.sendCodeSuccess'));
    if (captchaRequired.value) {
      await refreshCaptcha();
    }
  } catch (error: any) {
    const status = error?.response?.status;
    const detail = error?.response?.data?.detail ?? error?.detail;
    const message =
      error?.message ||
      (typeof detail === 'object' ? detail?.message : detail) ||
      $t('authentication.sendCodeFailed');
    ElMessage.error(
      typeof message === 'string' ? message : $t('authentication.sendCodeFailed'),
    );
    const values = await formApi.getValues().catch(() => ({}));
    if (status === 400 || needCaptchaFromDetail(error)) {
      captchaRequired.value = true;
      await syncCaptchaRequired(values.phoneNumber, { refresh: true });
    } else if (captchaRequired.value) {
      await refreshCaptcha();
    }
    throw error;
  }
}

function needCaptchaFromDetail(error: any): boolean {
  const detail = error?.response?.data?.detail ?? error?.detail;
  return typeof detail === 'object' && !!detail?.captchaRequired;
}

async function handleLogin(values: Recordable<any>) {
  const redirect = route.query.redirect as string | undefined;

  loading.value = true;
  try {
    const params = {
      mobile: values.phoneNumber,
      code: values.code,
    };
    if (redirect) {
      await authStore.authSmsLogin(params, async () => {
        await router.push(decodeURIComponent(redirect));
      });
    } else {
      await authStore.authSmsLogin(params);
    }
  } catch (error: any) {
    const { message, captchaRequired: needCaptcha } =
      parseLoginErrorDetail(error);
    const detail = error?.response?.data?.detail ?? error?.detail;
    const errorMessage =
      message ||
      (typeof detail === 'string' ? detail : undefined) ||
      $t('authentication.sendCodeFailed');
    ElMessage.error(errorMessage);

    if (needCaptcha) {
      captchaRequired.value = true;
    }
    await syncCaptchaRequired(values.phoneNumber, { refresh: true });
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <AuthenticationCodeLogin
    ref="codeLoginRef"
    :form-schema="formSchema"
    :loading="loading || authStore.loginLoading"
    :login-path="passwordLoginPath"
    :back-button-text="$t('authentication.passwordLogin')"
    @submit="handleLogin"
  />
</template>
