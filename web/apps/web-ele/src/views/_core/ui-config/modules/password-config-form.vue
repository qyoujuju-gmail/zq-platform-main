<script lang="ts" setup>
import type { PreferencesConfig } from '#/api/core/ui-config';

import { computed, onMounted, ref } from 'vue';

import {
  Block,
  NumberFieldItem,
  SwitchItem,
} from '@vben/layouts/preferences-blocks';
import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  getPreferencesConfigApi,
  mergePreferencesConfig,
  updatePreferencesConfigApi,
} from '#/api/core/ui-config';

defineOptions({ name: 'PasswordConfigForm' });

const loading = ref(false);

/** 登录密码传输加密，默认关闭 */
const enableLoginPasswordEncrypt = ref(false);

/** 密码复杂度，默认关闭 */
const enablePasswordComplexity = ref(false);
const minLength = ref(8);
const maxLength = ref(64);
const requireUppercase = ref(true);
const requireLowercase = ref(true);
const requireDigit = ref(true);
const requireSpecialChar = ref(false);
const forbidUsername = ref(true);

const showComplexityRules = computed(() => enablePasswordComplexity.value);

async function loadConfig() {
  loading.value = true;
  try {
    const data = await getPreferencesConfigApi();
    const cfg = data?.passwordConfig;
    enableLoginPasswordEncrypt.value =
      cfg?.enableLoginPasswordEncrypt ?? false;
    enablePasswordComplexity.value = cfg?.enablePasswordComplexity ?? false;
    minLength.value = cfg?.minLength ?? 8;
    maxLength.value = cfg?.maxLength ?? 64;
    requireUppercase.value = cfg?.requireUppercase ?? true;
    requireLowercase.value = cfg?.requireLowercase ?? true;
    requireDigit.value = cfg?.requireDigit ?? true;
    requireSpecialChar.value = cfg?.requireSpecialChar ?? false;
    forbidUsername.value = cfg?.forbidUsername ?? true;
  } catch {
    enableLoginPasswordEncrypt.value = false;
    enablePasswordComplexity.value = false;
    minLength.value = 8;
    maxLength.value = 64;
    requireUppercase.value = true;
    requireLowercase.value = true;
    requireDigit.value = true;
    requireSpecialChar.value = false;
    forbidUsername.value = true;
  } finally {
    loading.value = false;
  }
}

function buildConfig(): PreferencesConfig {
  let min = Math.min(64, Math.max(6, Number(minLength.value) || 8));
  let max = Math.min(64, Math.max(6, Number(maxLength.value) || 64));
  if (max < min) {
    max = min;
  }
  minLength.value = min;
  maxLength.value = max;

  return {
    passwordConfig: {
      enableLoginPasswordEncrypt: enableLoginPasswordEncrypt.value,
      enablePasswordComplexity: enablePasswordComplexity.value,
      minLength: min,
      maxLength: max,
      requireUppercase: requireUppercase.value,
      requireLowercase: requireLowercase.value,
      requireDigit: requireDigit.value,
      requireSpecialChar: requireSpecialChar.value,
      forbidUsername: forbidUsername.value,
    },
  };
}

async function save() {
  if (loading.value) return;
  try {
    if (
      enablePasswordComplexity.value &&
      !requireLowercase.value &&
      !requireUppercase.value &&
      !requireDigit.value &&
      !requireSpecialChar.value
    ) {
      ElMessage.warning(
        $t('ui-config.passwordConfig.complexityNoCharRuleWarning'),
      );
    }
    const currentConfig = (await getPreferencesConfigApi()) ?? {};
    const newConfig = mergePreferencesConfig(currentConfig, buildConfig());
    await updatePreferencesConfigApi(newConfig);
    ElMessage.success($t('ui-config.saveSuccess'));
  } catch {
    ElMessage.error($t('ui-config.saveError'));
  }
}

function reset() {
  loadConfig();
}

defineExpose({ reset, save });

onMounted(() => {
  loadConfig();
});
</script>

<template>
  <div v-loading="loading" class="p-6">
    <Block :title="$t('ui-config.passwordConfig.sections.transport')">
      <SwitchItem
        v-model="enableLoginPasswordEncrypt"
        :tip="$t('ui-config.passwordConfig.enableLoginPasswordEncryptTip')"
      >
        {{ $t('ui-config.passwordConfig.enableLoginPasswordEncrypt') }}
      </SwitchItem>
    </Block>

    <Block :title="$t('ui-config.passwordConfig.sections.complexity')">
      <SwitchItem
        v-model="enablePasswordComplexity"
        :tip="$t('ui-config.passwordConfig.enablePasswordComplexityTip')"
      >
        {{ $t('ui-config.passwordConfig.enablePasswordComplexity') }}
      </SwitchItem>

      <template v-if="showComplexityRules">
        <NumberFieldItem
          v-model="minLength"
          :min="6"
          :max="64"
          :step="1"
          :tip="$t('ui-config.passwordConfig.minLengthTip')"
        >
          {{ $t('ui-config.passwordConfig.minLength') }}
        </NumberFieldItem>

        <NumberFieldItem
          v-model="maxLength"
          :min="6"
          :max="64"
          :step="1"
          :tip="$t('ui-config.passwordConfig.maxLengthTip')"
        >
          {{ $t('ui-config.passwordConfig.maxLength') }}
        </NumberFieldItem>

        <SwitchItem
          v-model="requireLowercase"
          :tip="$t('ui-config.passwordConfig.requireLowercaseTip')"
        >
          {{ $t('ui-config.passwordConfig.requireLowercase') }}
        </SwitchItem>

        <SwitchItem
          v-model="requireUppercase"
          :tip="$t('ui-config.passwordConfig.requireUppercaseTip')"
        >
          {{ $t('ui-config.passwordConfig.requireUppercase') }}
        </SwitchItem>

        <SwitchItem
          v-model="requireDigit"
          :tip="$t('ui-config.passwordConfig.requireDigitTip')"
        >
          {{ $t('ui-config.passwordConfig.requireDigit') }}
        </SwitchItem>

        <SwitchItem
          v-model="requireSpecialChar"
          :tip="$t('ui-config.passwordConfig.requireSpecialCharTip')"
        >
          {{ $t('ui-config.passwordConfig.requireSpecialChar') }}
        </SwitchItem>

        <SwitchItem
          v-model="forbidUsername"
          :tip="$t('ui-config.passwordConfig.forbidUsernameTip')"
        >
          {{ $t('ui-config.passwordConfig.forbidUsername') }}
        </SwitchItem>
      </template>
    </Block>
  </div>
</template>
