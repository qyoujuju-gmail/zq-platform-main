<script setup lang="ts">
import { ZqDialog } from '#/components/zq-dialog';
import type { HttpKeyValueItem, HttpNodeConfig } from '../../shared/httpNodeConfig';

import { computed, onMounted, ref, watch } from 'vue';

import { Download, Plus, Send, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElCheckbox,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTabPane,
  ElTabs,
  ElTag,
} from 'element-plus';
import type { HttpNodeTestResult } from '#/api/ai-platform/ai-platform';
import { httpNodeParseCurlApi, httpNodeTestApi } from '#/api/ai-platform/ai-platform';
import { CodeEditor } from '#/components/zq-form/code-editor';

import SmartInput from '../components/SmartInput.vue';
import {
  buildHttpRequestPreview,
  migrateLegacyHttpConfig,
} from '../../shared/httpNodeConfig';

const props = defineProps<{ data: any; nodeId: string }>();
const emit = defineEmits(['update']);

const form = ref<HttpNodeConfig>(
  migrateLegacyHttpConfig({
    label: $t('ai-platform.workflow.panels.http.label'),
    ...props.data,
  }),
);

const testing = ref(false);
const testResult = ref<HttpNodeTestResult | null>(null);
const testError = ref('');
const curlDialogVisible = ref(false);
const curlText = ref('');

const authTypeOptions = computed(() => [
  { label: $t('ai-platform.workflow.panels.http.authNone'), value: 'none' },
  { label: 'Bearer Token', value: 'bearer' },
  { label: 'Basic Auth', value: 'basic_auth' },
  { label: 'API Key', value: 'api_key' },
]);

const bodyTypeOptions = computed(() => [
  { label: $t('ai-platform.workflow.panels.http.bodyTypeNone'), value: 'none' },
  { label: 'JSON', value: 'json' },
  { label: 'Form Data', value: 'form-data' },
  {
    label: 'x-www-form-urlencoded',
    value: 'x-www-form-urlencoded',
  },
  { label: 'Raw', value: 'raw' },
]);

const keyPositionOptions = computed(() => [
  { label: 'Header', value: 'header' },
  { label: 'Query', value: 'query' },
]);

const errorHandlingOptions = computed(() => [
  { label: $t('ai-platform.workflow.panels.http.errorStop'), value: 'stop' },
  {
    label: $t('ai-platform.workflow.panels.http.errorContinue'),
    value: 'continue',
  },
]);

const showBodyTab = computed(() => !['GET', 'DELETE'].includes(form.value.method || 'GET'));

const isFormBody = computed(() =>
  ['form-data', 'x-www-form-urlencoded'].includes(form.value.body_type || ''),
);

const requestPreview = computed(() => buildHttpRequestPreview(form.value));

const outputVar = computed(
  () => form.value.output_variable?.trim() || 'http_response',
);

interface TestDisplayInfo {
  alertType: 'error' | 'success' | 'warning';
  statusCode?: number;
  elapsedTime?: number;
  isOk: boolean;
  errorMessage?: string;
  responseBody?: unknown;
  responseHeaders?: Record<string, string>;
  requestInfo?: Record<string, unknown>;
}

const testDisplay = computed<TestDisplayInfo | null>(() => {
  if (testError.value) {
    return {
      alertType: 'error',
      isOk: false,
      errorMessage: testError.value,
    };
  }
  if (!testResult.value) {
    return null;
  }

  const result = testResult.value;
  const varName = outputVar.value;
  const statusCode =
    result.metadata?.response?.status_code ??
    result.output_variables?.[`${varName}_status`];
  const isOk =
    result.output_variables?.[`${varName}_ok`] === true && result.success !== false;
  const responseBody = result.output;
  const responseHeaders =
    result.metadata?.response?.headers ??
    result.output_variables?.[`${varName}_headers`];
  const resolvedStatusCode =
    typeof statusCode === 'number' && statusCode > 0 ? statusCode : undefined;

  return {
    alertType: isOk ? 'success' : result.success ? 'warning' : 'error',
    statusCode: resolvedStatusCode,
    elapsedTime: result.elapsed_time,
    isOk,
    errorMessage: result.error || result.metadata?.error,
    responseBody,
    responseHeaders,
    requestInfo: result.metadata?.request,
  };
});

function formatJson(value: unknown) {
  if (value === undefined || value === null) {
    return '';
  }
  if (typeof value === 'string') {
    return value;
  }
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}

watch(
  form,
  (val) => {
    emit('update', val);
  },
  { deep: true },
);

watch(
  () => form.value.body_type,
  (bodyType) => {
    if (bodyType === 'form-data' || bodyType === 'x-www-form-urlencoded') {
      if (!Array.isArray(form.value.body)) {
        form.value.body = [];
      }
    } else if (bodyType === 'json' || bodyType === 'raw') {
      if (typeof form.value.body !== 'string') {
        form.value.body = '';
      }
    }
  },
);

function ensureAuthConfig() {
  if (!form.value.auth_config) {
    form.value.auth_config = {};
  }
}

onMounted(() => {
  ensureAuthConfig();
});

watch(
  () => form.value.auth_type,
  () => {
    ensureAuthConfig();
  },
);

function addHeader() {
  form.value.headers = [...(form.value.headers || []), { key: '', value: '', enabled: true }];
}

function removeHeader(index: number) {
  form.value.headers?.splice(index, 1);
}

function addParam() {
  form.value.params = [...(form.value.params || []), { key: '', value: '', enabled: true }];
}

function removeParam(index: number) {
  form.value.params?.splice(index, 1);
}

function addFormBodyItem() {
  const items = Array.isArray(form.value.body) ? form.value.body : [];
  form.value.body = [...items, { key: '', value: '', enabled: true }];
}

function removeFormBodyItem(index: number) {
  if (Array.isArray(form.value.body)) {
    form.value.body.splice(index, 1);
  }
}

function formBodyItems(): HttpKeyValueItem[] {
  return Array.isArray(form.value.body) ? form.value.body : [];
}

function validateJsonBodyBeforeTest(): boolean {
  const method = (form.value.method || 'GET').toUpperCase();
  const bodyType = form.value.body_type || 'json';
  if (
    !['POST', 'PUT', 'PATCH'].includes(method) ||
    bodyType !== 'json' ||
    typeof form.value.body !== 'string' ||
    !form.value.body.trim()
  ) {
    return true;
  }
  // 含模板变量时跳过静态 JSON 校验
  if (form.value.body.includes('{{')) {
    return true;
  }
  try {
    JSON.parse(form.value.body);
    return true;
  } catch {
    ElMessage.warning($t('ai-platform.workflow.editor.validation.httpInvalidJson'));
    return false;
  }
}

async function handleTestRequest() {
  if (!form.value.url?.trim()) {
    ElMessage.warning($t('ai-platform.workflow.panels.http.testNoUrlHint'));
    return;
  }
  if (!validateJsonBodyBeforeTest()) {
    return;
  }
  testing.value = true;
  testResult.value = null;
  testError.value = '';
  try {
    const res = await httpNodeTestApi({
      config: form.value as Record<string, any>,
      mock_variables: {},
    });
    testResult.value = res;
    if (res.success) {
      ElMessage.success($t('ai-platform.workflow.panels.http.testSuccess'));
    } else {
      ElMessage.warning(res.error || $t('ai-platform.workflow.panels.http.testFailed'));
    }
  } catch (error: any) {
    testError.value =
      error?.message || $t('ai-platform.workflow.panels.http.testFailed');
    ElMessage.error(testError.value);
  } finally {
    testing.value = false;
  }
}

async function handleImportCurl() {
  if (!curlText.value.trim()) {
    return;
  }
  try {
    const parsed = await httpNodeParseCurlApi(curlText.value);
    form.value = migrateLegacyHttpConfig({
      ...form.value,
      ...parsed,
      headers: [
        ...(form.value.headers || []),
        ...normalizeHttpItems(parsed.headers),
      ],
    });
    curlDialogVisible.value = false;
    curlText.value = '';
    ElMessage.success($t('ai-platform.workflow.panels.http.curlImportSuccess'));
  } catch (error: any) {
    ElMessage.error(error?.message || $t('ai-platform.workflow.panels.http.curlImportFailed'));
  }
}

function normalizeHttpItems(items: any): HttpKeyValueItem[] {
  if (!Array.isArray(items)) return [];
  return items.map((item) => ({
    key: item.key || '',
    value: item.value || '',
    enabled: item.enabled !== false,
  }));
}
</script>

<template>
  <ElForm label-position="top" size="small" class="space-y-4">
    <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
      <ElInput
        v-model="form.label"
        :placeholder="$t('ai-platform.workflow.panels.http.placeholder')"
      />
    </ElFormItem>

    <div class="mb-4 space-y-2">
      <div class="flex gap-2">
        <ElSelect
          v-model="form.method"
          placeholder="Method"
          style="width: 100px; flex-shrink: 0"
        >
          <ElOption value="GET" label="GET" />
          <ElOption value="POST" label="POST" />
          <ElOption value="PUT" label="PUT" />
          <ElOption value="DELETE" label="DELETE" />
          <ElOption value="PATCH" label="PATCH" />
        </ElSelect>
        <SmartInput
          v-model="form.url"
          :current-node-id="nodeId"
          class="min-w-0 flex-1"
          placeholder="https://api.example.com"
        />
        <ElButton
          type="primary"
          :icon="Send"
          :loading="testing"
          :title="$t('ai-platform.workflow.panels.http.testConnection')"
          style="flex-shrink: 0"
          @click="handleTestRequest"
        />
      </div>

      <div
        v-if="testDisplay"
        class="border-border bg-card space-y-3 rounded-md border p-3"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="text-sm font-medium">
            {{ $t('ai-platform.workflow.panels.http.testResult') }}
          </span>
          <div class="flex items-center gap-2">
            <ElTag
              v-if="testDisplay.statusCode !== undefined"
              :type="testDisplay.isOk ? 'success' : 'danger'"
              size="small"
            >
              {{ $t('ai-platform.workflow.panels.http.testStatus') }}:
              {{ testDisplay.statusCode }}
            </ElTag>
            <ElTag v-if="testDisplay.elapsedTime !== undefined" type="info" size="small">
              {{ $t('ai-platform.workflow.panels.http.testElapsed') }}:
              {{ testDisplay.elapsedTime }}ms
            </ElTag>
          </div>
        </div>

        <ElAlert
          v-if="testDisplay.errorMessage"
          :title="$t('ai-platform.workflow.panels.http.testError')"
          :type="testDisplay.alertType"
          :closable="false"
          show-icon
        >
          {{ testDisplay.errorMessage }}
        </ElAlert>

        <div v-if="testDisplay.requestInfo">
          <div class="text-muted-foreground mb-1 text-xs font-medium">
            {{ $t('ai-platform.workflow.panels.http.testRequestInfo') }}
          </div>
          <pre class="bg-muted max-h-32 overflow-auto rounded p-2 text-xs">{{
            formatJson(testDisplay.requestInfo)
          }}</pre>
        </div>

        <div v-if="testDisplay.responseBody !== undefined && testDisplay.responseBody !== null">
          <div class="text-muted-foreground mb-1 text-xs font-medium">
            {{ $t('ai-platform.workflow.panels.http.testResponseBody') }}
          </div>
          <pre class="bg-muted max-h-48 overflow-auto rounded p-2 text-xs">{{
            formatJson(testDisplay.responseBody)
          }}</pre>
        </div>

        <div v-if="testDisplay.responseHeaders">
          <div class="text-muted-foreground mb-1 text-xs font-medium">
            {{ $t('ai-platform.workflow.panels.http.testResponseHeaders') }}
          </div>
          <pre class="bg-muted max-h-32 overflow-auto rounded p-2 text-xs">{{
            formatJson(testDisplay.responseHeaders)
          }}</pre>
        </div>
      </div>

      <div
        class="border-border bg-muted flex flex-wrap items-center gap-2 rounded border p-2"
      >
        <span class="text-muted-foreground w-20 shrink-0 text-xs font-medium">
          {{ $t('ai-platform.workflow.panels.http.auth') }}
        </span>
        <ElSelect
          v-model="form.auth_type"
          size="small"
          style="width: 120px"
          @change="ensureAuthConfig"
        >
          <ElOption
            v-for="opt in authTypeOptions"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>

        <template v-if="form.auth_type === 'bearer'">
          <SmartInput
            v-model="form.auth_config!.token"
            :current-node-id="nodeId"
            class="min-w-0 flex-1"
            size="small"
            :placeholder="$t('ai-platform.workflow.panels.http.bearerToken')"
          />
        </template>

        <template v-if="form.auth_type === 'basic_auth'">
          <ElInput
            v-model="form.auth_config!.username"
            size="small"
            class="w-28"
            :placeholder="$t('ai-platform.workflow.panels.http.username')"
          />
          <ElInput
            v-model="form.auth_config!.password"
            size="small"
            class="min-w-0 flex-1"
            type="password"
            show-password
            :placeholder="$t('ai-platform.workflow.panels.http.password')"
          />
        </template>

        <template v-if="form.auth_type === 'api_key'">
          <ElInput
            v-model="form.auth_config!.key_name"
            size="small"
            class="w-24"
            placeholder="Key"
          />
          <ElSelect
            v-model="form.auth_config!.key_position"
            size="small"
            style="width: 90px"
          >
            <ElOption
              v-for="opt in keyPositionOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </ElSelect>
          <SmartInput
            v-model="form.auth_config!.key_value"
            :current-node-id="nodeId"
            size="small"
            class="min-w-0 flex-1"
            placeholder="Value"
          />
        </template>
      </div>
    </div>

    <ElTabs type="border-card" class="http-tabs">
      <ElTabPane :label="$t('ai-platform.workflow.panels.http.tabParams')">
        <div class="space-y-2">
          <div
            v-for="(item, index) in form.params"
            :key="index"
            class="flex items-center gap-2"
          >
            <ElCheckbox v-model="item.enabled" />
            <ElInput v-model="item.key" placeholder="Key" size="small" />
            <SmartInput
              v-model="item.value"
              :current-node-id="nodeId"
              placeholder="Value"
              size="small"
              class="min-w-0 flex-1"
            />
            <ElButton
              link
              type="danger"
              :icon="Trash2"
              @click="removeParam(index)"
            />
          </div>
          <ElButton link type="primary" :icon="Plus" @click="addParam">
            {{ $t('ai-platform.workflow.panels.http.addParam') }}
          </ElButton>
        </div>
      </ElTabPane>

      <ElTabPane :label="$t('ai-platform.workflow.panels.http.tabHeaders')">
        <div class="space-y-2">
          <div
            v-for="(item, index) in form.headers"
            :key="index"
            class="flex items-center gap-2"
          >
            <ElCheckbox v-model="item.enabled" />
            <ElInput v-model="item.key" placeholder="Key" size="small" />
            <SmartInput
              v-model="item.value"
              :current-node-id="nodeId"
              placeholder="Value"
              size="small"
              class="min-w-0 flex-1"
            />
            <ElButton
              link
              type="danger"
              :icon="Trash2"
              @click="removeHeader(index)"
            />
          </div>
          <ElButton link type="primary" :icon="Plus" @click="addHeader">
            {{ $t('ai-platform.workflow.panels.http.addHeader') }}
          </ElButton>
        </div>
      </ElTabPane>

      <ElTabPane
        v-if="showBodyTab"
        :label="$t('ai-platform.workflow.panels.http.tabBody')"
      >
        <ElFormItem :label="$t('ai-platform.workflow.panels.http.bodyType')">
          <ElSelect v-model="form.body_type" style="width: 100%">
            <ElOption
              v-for="opt in bodyTypeOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </ElSelect>
        </ElFormItem>

        <template v-if="form.body_type === 'json'">
          <CodeEditor
            v-model="form.body"
            language="json"
            height="200px"
            placeholder='{"key": "value"}'
            :fold-gutter="true"
            :bracket-matching="true"
          />
          <div class="text-muted-foreground mt-1 text-xs">
            {{ $t('ai-platform.workflow.panels.http.bodyHint') }}
          </div>
        </template>

        <template v-else-if="form.body_type === 'raw'">
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.rawContentType')">
            <ElInput
              v-model="form.raw_content_type"
              placeholder="text/plain"
            />
          </ElFormItem>
          <SmartInput
            v-model="form.body"
            :current-node-id="nodeId"
            type="textarea"
            :rows="6"
            :placeholder="$t('ai-platform.workflow.panels.http.rawBodyPlaceholder')"
          />
        </template>

        <template v-else-if="isFormBody">
          <div class="space-y-2">
            <div
              v-for="(item, index) in formBodyItems()"
              :key="index"
              class="flex items-center gap-2"
            >
              <ElCheckbox v-model="item.enabled" />
              <ElInput v-model="item.key" placeholder="Key" size="small" />
              <SmartInput
                v-model="item.value"
                :current-node-id="nodeId"
                placeholder="Value"
                size="small"
                class="min-w-0 flex-1"
              />
              <ElButton
                link
                type="danger"
                :icon="Trash2"
                @click="removeFormBodyItem(index)"
              />
            </div>
            <ElButton link type="primary" :icon="Plus" @click="addFormBodyItem">
              {{ $t('ai-platform.workflow.panels.http.addFormField') }}
            </ElButton>
          </div>
        </template>
      </ElTabPane>

      <ElTabPane :label="$t('ai-platform.workflow.panels.http.settings')">
        <ElFormItem :label="$t('ai-platform.workflow.panels.http.timeout')">
          <ElInputNumber
            v-model="form.timeout"
            :min="1"
            :max="300"
            size="small"
          />
        </ElFormItem>

        <div class="grid grid-cols-2 gap-3">
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.connectTimeout')">
            <ElInputNumber
              v-model="form.connect_timeout"
              :min="1"
              :max="300"
              size="small"
              :placeholder="$t('ai-platform.workflow.panels.http.optional')"
            />
          </ElFormItem>
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.readTimeout')">
            <ElInputNumber
              v-model="form.read_timeout"
              :min="1"
              :max="300"
              size="small"
              :placeholder="$t('ai-platform.workflow.panels.http.optional')"
            />
          </ElFormItem>
        </div>

        <div class="grid grid-cols-2 gap-3">
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.retryCount')">
            <ElInputNumber v-model="form.retry_count" :min="0" :max="10" size="small" />
          </ElFormItem>
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.retryInterval')">
            <ElInputNumber
              v-model="form.retry_interval_ms"
              :min="0"
              :max="60000"
              :step="500"
              size="small"
            />
          </ElFormItem>
        </div>

        <ElFormItem :label="$t('ai-platform.workflow.panels.http.errorHandling')">
          <ElSelect v-model="form.error_handling" style="width: 100%">
            <ElOption
              v-for="opt in errorHandlingOptions"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </ElSelect>
        </ElFormItem>

        <div class="mb-3 flex flex-wrap gap-4">
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.raiseForStatus')" class="mb-0">
            <ElSwitch v-model="form.raise_for_status" />
          </ElFormItem>
          <ElFormItem :label="$t('ai-platform.workflow.panels.http.verifySsl')" class="mb-0">
            <ElSwitch v-model="form.verify_ssl" />
          </ElFormItem>
          <ElFormItem
            :label="$t('ai-platform.workflow.panels.http.followRedirects')"
            class="mb-0"
          >
            <ElSwitch v-model="form.follow_redirects" />
          </ElFormItem>
        </div>

        <ElFormItem :label="$t('ai-platform.workflow.panels.http.outputVariable')">
          <ElInput v-model="form.output_variable" placeholder="http_response" />
        </ElFormItem>

        <ElFormItem :label="$t('ai-platform.workflow.panels.http.outputVariables')">
          <div class="bg-muted/50 space-y-2 rounded-md p-3 text-xs">
            <div class="flex items-start gap-2">
              <code class="bg-primary/10 text-primary rounded px-1.5 py-0.5 font-mono">{{
                outputVar
              }}</code>
              <span class="text-muted-foreground flex-1">{{
                $t('ai-platform.workflow.panels.http.outputBodyDesc')
              }}</span>
            </div>
            <div class="flex items-start gap-2">
              <code class="bg-primary/10 text-primary rounded px-1.5 py-0.5 font-mono">{{
                `${outputVar}_status`
              }}</code>
              <span class="text-muted-foreground flex-1">{{
                $t('ai-platform.workflow.panels.http.outputStatusDesc')
              }}</span>
            </div>
            <div class="flex items-start gap-2">
              <code class="bg-primary/10 text-primary rounded px-1.5 py-0.5 font-mono">{{
                `${outputVar}_headers`
              }}</code>
              <span class="text-muted-foreground flex-1">{{
                $t('ai-platform.workflow.panels.http.outputHeadersDesc')
              }}</span>
            </div>
            <div class="flex items-start gap-2">
              <code class="bg-primary/10 text-primary rounded px-1.5 py-0.5 font-mono">{{
                `${outputVar}_ok`
              }}</code>
              <span class="text-muted-foreground flex-1">{{
                $t('ai-platform.workflow.panels.http.outputOkDesc')
              }}</span>
            </div>
          </div>
        </ElFormItem>

        <div class="flex flex-wrap gap-2">
          <ElButton :icon="Download" @click="curlDialogVisible = true">
            {{ $t('ai-platform.workflow.panels.http.importCurl') }}
          </ElButton>
        </div>
      </ElTabPane>
    </ElTabs>

    <ElFormItem :label="$t('ai-platform.workflow.panels.http.requestPreview')">
      <pre class="bg-muted max-h-48 overflow-auto rounded p-2 text-xs">{{
        JSON.stringify(requestPreview, null, 2)
      }}</pre>
    </ElFormItem>
  </ElForm>

  <ZqDialog
    v-model="curlDialogVisible"
    :title="$t('ai-platform.workflow.panels.http.importCurl')"
    width="640px"
  >
    <ElInput
      v-model="curlText"
      type="textarea"
      :rows="8"
      :placeholder="$t('ai-platform.workflow.panels.http.curlPlaceholder')"
    />
    <template #footer>
      <ElButton @click="curlDialogVisible = false">
        {{ $t('common.cancel') }}
      </ElButton>
      <ElButton type="primary" @click="handleImportCurl">
        {{ $t('common.confirm') }}
      </ElButton>
    </template>
  </ZqDialog>
</template>

<style scoped>
:deep(.http-tabs .el-tabs__content) {
  padding: 12px;
}
</style>
