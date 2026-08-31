<script lang="ts" setup>
import type { PreferencesConfig } from '#/api/core/ui-config';

import { onMounted, ref } from 'vue';

import { Block, NumberFieldItem, SwitchItem } from '@vben/layouts/preferences-blocks';
import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  getPreferencesConfigApi,
  mergePreferencesConfig,
  updatePreferencesConfigApi,
} from '#/api/core/ui-config';

defineOptions({ name: 'LogConfigForm' });

const loading = ref(false);

const enableOperationLog = ref(true);
const maxBodySize = ref(4096);
const retentionDays = ref(90);
const recordGetRequests = ref(true);
const excludeHighFrequency = ref(true);

async function loadConfig() {
  loading.value = true;
  try {
    const data = await getPreferencesConfigApi();

    enableOperationLog.value = data?.logConfig?.enableOperationLog ?? true;
    maxBodySize.value = data?.logConfig?.maxBodySize ?? 4096;
    retentionDays.value = data?.logConfig?.retentionDays ?? 90;
    recordGetRequests.value = data?.logConfig?.recordGetRequests ?? true;
    excludeHighFrequency.value = data?.logConfig?.excludeHighFrequency ?? true;
  } catch {
    enableOperationLog.value = true;
    maxBodySize.value = 4096;
    retentionDays.value = 90;
    recordGetRequests.value = true;
    excludeHighFrequency.value = true;
  } finally {
    loading.value = false;
  }
}

function buildConfig(): PreferencesConfig {
  return {
    logConfig: {
      enableOperationLog: enableOperationLog.value,
      maxBodySize: maxBodySize.value,
      retentionDays: retentionDays.value,
      recordGetRequests: recordGetRequests.value,
      excludeHighFrequency: excludeHighFrequency.value,
    },
  };
}

async function save() {
  if (loading.value) return;
  try {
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
    <Block :title="$t('ui-config.logConfig.sections.basic')">
      <SwitchItem
        v-model="enableOperationLog"
        :tip="$t('ui-config.logConfig.enableOperationLogTip')"
      >
        {{ $t('ui-config.logConfig.enableOperationLog') }}
      </SwitchItem>

      <NumberFieldItem
        v-model="maxBodySize"
        :min="256"
        :max="65536"
        :step="256"
        :tip="$t('ui-config.logConfig.maxBodySizeTip')"
      >
        {{ $t('ui-config.logConfig.maxBodySize') }}
      </NumberFieldItem>

      <NumberFieldItem
        v-model="retentionDays"
        :min="1"
        :max="3650"
        :step="1"
        :tip="$t('ui-config.logConfig.retentionDaysTip')"
      >
        {{ $t('ui-config.logConfig.retentionDays') }}
      </NumberFieldItem>
    </Block>

    <Block :title="$t('ui-config.logConfig.sections.filter')">
      <SwitchItem
        v-model="recordGetRequests"
        :tip="$t('ui-config.logConfig.recordGetRequestsTip')"
      >
        {{ $t('ui-config.logConfig.recordGetRequests') }}
      </SwitchItem>

      <SwitchItem
        v-model="excludeHighFrequency"
        :tip="$t('ui-config.logConfig.excludeHighFrequencyTip')"
      >
        {{ $t('ui-config.logConfig.excludeHighFrequency') }}
      </SwitchItem>
    </Block>
  </div>
</template>
