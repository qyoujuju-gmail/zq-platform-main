<script lang="ts" setup>
import type { OperationLog } from '#/api/core/operation-log';

import { computed, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElDescriptions,
  ElDescriptionsItem,
  ElTag,
} from 'element-plus';

import { JsonEditor } from '#/components/json-editor';
import { ZqDrawer } from '#/components/zq-drawer';

import {
  getBusinessTypeOptions,
  getModuleOptions,
  getStatusOptions,
} from '../data';

interface Props {
  log?: OperationLog;
}

const props = defineProps<Props>();

const visible = ref(false);

const statusOptions = getStatusOptions();
const moduleOptions = getModuleOptions();
const businessTypeOptions = getBusinessTypeOptions();

const requestParamsJson = computed(() => {
  if (!props.log?.request_params) return '';
  try {
    return JSON.stringify(props.log.request_params, null, 2);
  } catch {
    return String(props.log.request_params);
  }
});

function getOptionLabel(
  value: any,
  options: Array<{ label: string; value: any; type?: string }>,
) {
  return options.find((item) => item.value === value)?.label || String(value ?? '-');
}

function getOptionType(
  value: any,
  options: Array<{ label: string; value: any; type?: string }>,
) {
  return options.find((item) => item.value === value)?.type || 'info';
}

function open() {
  visible.value = true;
}

function close() {
  visible.value = false;
}

defineExpose({ open, close });
</script>

<template>
  <ZqDrawer
    v-model="visible"
    :title="$t('operationLog.detailTitle')"
    size="720px"
    :show-footer="false"
  >
    <template v-if="log">
      <ElDescriptions :column="1" border>
        <ElDescriptionsItem :label="$t('operationLog.operatorName')">
          {{ log.operator_name || '-' }}
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.operator_id"
          :label="$t('operationLog.operatorId')"
        >
          {{ log.operator_id }}
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.module')">
          <ElTag :type="getOptionType(log.module, moduleOptions) as any" size="small">
            {{ log.module_display || getOptionLabel(log.module, moduleOptions) }}
          </ElTag>
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.titleField')">
          {{ log.title || '-' }}
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.businessType')">
          <ElTag
            :type="getOptionType(log.business_type, businessTypeOptions) as any"
            size="small"
          >
            {{
              log.business_type_display ||
              getOptionLabel(log.business_type, businessTypeOptions)
            }}
          </ElTag>
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.method')">
          {{ log.method }}
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.requestUrl')">
          <div class="max-w-full break-all text-sm">
            {{ log.request_url }}
          </div>
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.status')">
          <ElTag :type="getOptionType(log.status, statusOptions) as any" size="small">
            {{ log.status_display || getOptionLabel(log.status, statusOptions) }}
          </ElTag>
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.response_code !== undefined"
          :label="$t('operationLog.responseCode')"
        >
          {{ log.response_code }}
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.error_msg"
          :label="$t('operationLog.errorMsg')"
        >
          {{ log.error_msg }}
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.cost_time !== undefined"
          :label="$t('operationLog.costTimeMs')"
        >
          {{ log.cost_time }}
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.clientIp')">
          {{ log.client_ip || '-' }}
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.browser_type"
          :label="$t('operationLog.browserType')"
        >
          {{ log.browser_type }}
        </ElDescriptionsItem>
        <ElDescriptionsItem v-if="log.os_type" :label="$t('operationLog.osType')">
          {{ log.os_type }}
        </ElDescriptionsItem>
        <ElDescriptionsItem
          v-if="log.user_agent"
          :label="$t('operationLog.userAgent')"
        >
          <div class="max-w-full break-all text-sm">
            {{ log.user_agent }}
          </div>
        </ElDescriptionsItem>
        <ElDescriptionsItem :label="$t('operationLog.operationTime')">
          {{ log.sys_create_datetime }}
        </ElDescriptionsItem>
      </ElDescriptions>

      <div v-if="requestParamsJson" class="mt-4">
        <div class="mb-2 text-sm font-medium">
          {{ $t('operationLog.requestParams') }}
        </div>
        <JsonEditor
          :model-value="requestParamsJson"
          readonly
          :show-format-button="false"
          :show-validation="false"
          :min-height="240"
        />
      </div>
    </template>
    <template v-else>
      <div class="py-8 text-center text-[var(--el-text-color-secondary)]">
        {{ $t('operationLog.noData') }}
      </div>
    </template>
  </ZqDrawer>
</template>
